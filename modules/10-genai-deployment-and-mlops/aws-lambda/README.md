# Penguin API on AWS: the smallest real deployment

`../deploy-demo/` ran the penguin model on the laptop. This folder puts the
**same** model and the **same** `app.py` on AWS, so anyone with the link and
the token can use it.

It is a tiny version of how the student early-warning project is deployed.
Everything big was removed; the shape stayed.

| Big project (early warning) | This folder (penguins) | Why it exists |
|---|---|---|
| Model trained, checked by a gate, saved | `model.joblib` from `../deploy-demo/train.py` | Train once, use many times |
| FastAPI app with input checks | `app.py` (copied unchanged) | Other programs can ask for answers |
| Docker image + Lambda Web Adapter | `Dockerfile` (one extra line) | Same box on the laptop and on AWS |
| Image stored in ECR | Step 4 | AWS needs the box somewhere to pull from |
| AWS Lambda runs the box | Step 6 | Runs only when called; nothing to switch off |
| HTTP API with rate limits | Function URL + max 5 at once (steps 7, 8) | A web address, and a cap on cost |
| GitHub OIDC, Terraform, 3 roles | One role, typed by hand (step 5) | Fewer moving parts for a first deploy |
| Weekly batch lists into S3 | Not built; see "How a deployed model is used" | |
| Drift report every week | `../deploy-demo/drift_check.py` | Is the world still like the training data? |

```
laptop                      AWS (Sydney)
------                      ------------
model.joblib + app.py
     |  docker build
     v
penguin-api image  --push-->  ECR (image store)
                                  |
                                  v
                              Lambda (runs the image when called)
                                  ^
                                  |  https://...lambda-url...on.aws/predict
call_api.py / phone app  ---------+  with x-token header
```

## Files

| File | Job |
|---|---|
| `app.py` | The API. Identical to `../deploy-demo/app.py` |
| `model.joblib` | The trained pipeline. Not in Git: make it first (below) |
| `requirements.txt` | Only what the API needs at run time (no pytest, no Streamlit) |
| `Dockerfile` | The `../deploy-demo` recipe plus the Lambda Web Adapter line |
| `call_api.py` | A client: what a real app does with the deployed model |

## Run it on the laptop first

Make the model first. `train.py` lives in `../deploy-demo/`; copy what it saves into this folder:

```
cd modules/10-genai-deployment-and-mlops/deploy-demo
python train.py
cp model.joblib ../aws-lambda/
cd ../aws-lambda
```

Then build and run the box:

```
docker build --platform linux/arm64 --provenance=false -t penguin-api .
docker run -p 8080:8080 -e API_TOKEN=localtest123 penguin-api
```

In a second terminal:

```
export API_URL=http://127.0.0.1:8080
export API_TOKEN=localtest123
python call_api.py
```

Printed on 2 Dec 2026 (Mac mini, Docker 29.8.2):

```
Health: {'status': 'ok'}
39.1 mm bill -> {'species': 'Adelie', 'confidence': 0.99}
46.5 mm bill -> {'species': 'Gentoo', 'confidence': 0.997}
49.5 mm bill -> {'species': 'Chinstrap', 'confidence': 0.973}
```

## Deploy to AWS

**Status: run end to end on 2 Dec 2026** on the teaching account. Two fixes
found on the way are already in the commands below: braces around
`${ACCOUNT_ID}` (zsh), and the second permission in step 8.

Every command runs from this folder, in **one** terminal (the `export` lines
only live in the window where you type them).

### Step 0. Names and a token (not on screen)

```
aws login --profile my-teaching-account   # your own profile name

export AWS_PROFILE=my-teaching-account
export AWS_REGION=ap-southeast-2
export ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
export REPO=penguin-api
export IMAGE=${ACCOUNT_ID}.dkr.ecr.${AWS_REGION}.amazonaws.com/${REPO}:v1

# A long random password for the API. Never put it in code or Git.
export API_TOKEN=$(openssl rand -hex 16)
```

These lines print nothing, so the account ID and token stay off screen.

**Always write `${NAME}`, with braces, before a `:`.** On a Mac (zsh),
`$ACCOUNT_ID:role` is read as `$ACCOUNT_ID` plus the `:r` modifier and turns
into `...ole`. AWS then rejects the role name. Braces stop that.

### Step 1. An image store (ECR)

```
aws ecr create-repository --repository-name $REPO --query repository.repositoryUri
```

### Step 2. Let Docker log in to it

```
aws ecr get-login-password | docker login --username AWS --password-stdin ${ACCOUNT_ID}.dkr.ecr.${AWS_REGION}.amazonaws.com
```

### Step 3. Build the box

```
docker build --platform linux/arm64 --provenance=false -t $IMAGE .
```

`arm64` matches both the Mac mini's chip and the cheaper Lambda type.
`--provenance=false` stops Docker adding an extra record that Lambda refuses.

### Step 4. Upload the box

```
docker push $IMAGE
```

### Step 5. A role: what the function is allowed to do

```
aws iam create-role \
    --role-name penguin-api-role \
    --assume-role-policy-document '{"Version":"2012-10-17","Statement":[{"Effect":"Allow","Principal":{"Service":"lambda.amazonaws.com"},"Action":"sts:AssumeRole"}]}'

aws iam attach-role-policy \
    --role-name penguin-api-role \
    --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole
```

The only permission: write its own logs. It cannot read S3, other functions,
anything. That is least privilege (slide 31). Wait 10 seconds before step 6;
a brand-new role takes a moment to be ready.

### Step 6. Create the function

```
aws lambda create-function \
    --function-name penguin-api \
    --package-type Image \
    --code ImageUri=${IMAGE} \
    --role arn:aws:iam::${ACCOUNT_ID}:role/penguin-api-role \
    --architectures arm64 \
    --memory-size 1024 \
    --timeout 30 \
    --environment "Variables={API_TOKEN=${API_TOKEN}}" \
    --query State

aws lambda wait function-active-v2 --function-name penguin-api
```

### Step 7. Cap the cost: at most 5 copies at once

```
aws lambda put-function-concurrency --function-name penguin-api --reserved-concurrent-executions 5
```

If someone floods the link, calls queue up and fail instead of starting
hundreds of copies.

### Step 8. Give it a web address

```
aws lambda create-function-url-config --function-name penguin-api --auth-type NONE

aws lambda add-permission \
    --function-name penguin-api \
    --statement-id public-url \
    --action lambda:InvokeFunctionUrl \
    --principal "*" \
    --function-url-auth-type NONE

aws lambda add-permission \
    --function-name penguin-api \
    --statement-id public-invoke \
    --action lambda:InvokeFunction \
    --principal "*" \
    --invoked-via-function-url

export API_URL=$(aws lambda get-function-url-config --function-name penguin-api --query FunctionUrl --output text)
echo $API_URL
```

`NONE` means AWS does not check who calls; `app.py` checks the token instead.

Both permissions are needed. With only the first, every call returns
`403 Forbidden. Invoking a Function URL requires both the
lambda:InvokeFunctionUrl and lambda:InvokeFunction permissions.`

### Step 9. Use it

```
python call_api.py
```

It prints the same four lines as on the laptop. Each call was also timed
separately on 2 Dec 2026:

```
first /health call (cold start):  200 in 17.1 s
second /health call (warm):       200 in 0.16 s
/predict with token:              {"species":"Gentoo","confidence":0.997}  200 in 0.26 s
/predict without token:           {"detail":"Wrong or missing token"}  401
/predict with body_mass_g = -5:   422
```

The first call is slow because AWS has to fetch the box and start it: a
**cold start**. The copy then stays warm for a while, so later calls are
fast. After some quiet minutes AWS stops the copy and the next caller waits
again. That is the latency idea from slide 39, seen live.

### Step 10. Take it down (do this the same day)

```
aws lambda delete-function --function-name penguin-api
aws iam detach-role-policy --role-name penguin-api-role --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole
aws iam delete-role --role-name penguin-api-role
aws ecr delete-repository --repository-name $REPO --force
aws logs delete-log-group --log-group-name /aws/lambda/penguin-api
```

## How a deployed model is used in real life

A deployed model is just a service other things call. There are two common
ways, and most real systems use both.

**1. On demand (real time): one question, one answer, now.**
Something happens, a program calls the API, the answer comes back in under a
second.

| Real example | Who calls the model | What comes back |
|---|---|---|
| Card payment | The bank's payment system, at every tap | "Looks like fraud: block / allow" |
| Penguins | A ranger's phone app after measuring a bird | Species and how sure |
| Early warning | The demo page's "what if" sliders | One student's risk and reasons |

**2. Batch (scheduled): many rows, on a timetable.**
A job wakes up (every night, every Monday), scores a whole file, and saves
the results for people to act on.

| Real example | When | Result |
|---|---|---|
| Early warning | Every week of the course | A ranked list per module for student advisors |
| Penguins | After each weekly field survey | A CSV of every bird measured and its species |
| Shops | Every night | Tomorrow's stock order |

**Around both, every real deployment also needs:**

- **Access control.** Who may call it (the token here, IAM roles on AWS).
- **Input checks.** `app.py` rejects a -5 g penguin (422) before the model sees it.
- **Monitoring.** Is it up (`/health`)? Has the data changed (`drift_check.py`)?
- **A way back.** The image is tagged `v1`; a bad `v2` can be swapped back to `v1`.
- **Retraining.** When drift shows up, train again, check, and deploy `v2`
  the same way.
- **Privacy.** No inputs are logged here. With real people's data, decide
  what is stored, where, and for how long, before going live (in New Zealand:
  the Privacy Act 2020, and the Health Information Privacy Code for health data).

## Cost

Lambda charges per call and per millisecond of run time; when nobody calls
it, it costs nothing. ECR charges a little per GB stored each month for the
image. Step 7 caps how much can run at once (5 copies), and step 10 removes everything.
Check prices on the AWS pricing pages; they are not copied here.
