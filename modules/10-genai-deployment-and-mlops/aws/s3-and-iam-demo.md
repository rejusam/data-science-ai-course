# Module 10 AWS demo: S3 and IAM

Written 2 Dec 2026. Slides 29 (S3 buckets) and 31 (IAM). About 15 minutes.
Use your own AWS account and the CLI profile from Step 5 of
`aws-console-walkthrough.md`. Region `ap-southeast-2` (Sydney).

**The story.** In `notebooks/deployment.ipynb` we saved the model to `model.joblib` on the laptop.
A laptop is not where a deployed model lives. Today: put that file in the
cloud (S3), check nobody else can read it, then write the rule that says
exactly who can (IAM).

Every step has a console way (clicks, good for showing) and a CLI way
(commands, good for repeating). Pick one per step; you do not need both.

---

## Before class (5 minutes, not on screen)

1. Log in, because the login session expires:
   ```
   aws login --profile yourname-admin
   ```
2. Open a terminal in `modules/10-genai-deployment-and-mlops` and set three names. Change `rj` to
   anything you like; the bucket name must be unique in the whole world.
   ```
   export AWS_PROFILE=yourname-admin
   export AWS_REGION=ap-southeast-2
   export BUCKET=iod-m10-demo-rj-2026
   ```
3. Check `deploy-demo/model.joblib` exists (running `notebooks/deployment.ipynb` makes it).
4. In the browser, open the S3 console **before** sharing your screen. The
   S3 home page lists the account's other buckets, and their names end in
   the account ID. Share only once you are on the page you want to show.

Do **not** run `aws sts get-caller-identity` on screen: it prints the
account ID.

---

## Step 1. Bucket names are global (slide 29: "should be globally unique")

**Ask first:** can I call my bucket `test`?

```
aws s3 mb s3://test
```

It fails, because someone in the world already owns `test`. Bucket names are
shared by every AWS customer, like web addresses. Now make ours:

```
aws s3 mb s3://$BUCKET
```

Console: S3 → **Create bucket** → name → region **Asia Pacific (Sydney)** →
leave every other setting as it is → **Create bucket**.

## Step 2. Upload the model (slide 29: "objects and keys")

```
aws s3 cp deploy-demo/model.joblib s3://$BUCKET/models/penguin/model.joblib
aws s3 ls s3://$BUCKET --recursive
```

Console: open the bucket → **Upload** → **Add files** → `model.joblib` →
**Upload**.

**Teaching point.** The console shows `models/` and `penguin/` as folders.
They are not. The whole string `models/penguin/model.joblib` is one name,
called the **key**. The slashes are just characters. That is slide 29's
"there is no hierarchical structure". Prefixes still help, and Step 5 uses one.

## Step 3. Private by default

**Ask first:** the file is on the internet now. Can anyone download it?

```
curl -I https://$BUCKET.s3.$AWS_REGION.amazonaws.com/models/penguin/model.joblib
```

Expect `HTTP/1.1 403 Forbidden`. Then show why:

```
aws s3api get-public-access-block --bucket $BUCKET
```

All four settings say `true`. Since 2023, new buckets block public access
unless you switch it off. Console: bucket → **Permissions** tab → "Block
public access: On".

**Teaching point.** Leaving a bucket public has caused many real data leaks.
The safe setting is now the default; do not turn it off for a model file.

## Step 4. Share one file for a few minutes (a presigned link)

How do you give one person the file without making the bucket public?

```
aws s3 presign s3://$BUCKET/models/penguin/model.joblib --expires-in 120
```

Paste the printed link into the browser: it downloads. After 2 minutes the
same link gives `AccessDenied`. Show that at the end of the demo.

The link carries a signature made from your login. Keep the time short and
do not paste the link into Slack or chat.

## Step 5. IAM: write the rule (slide 31: "policy = a document listing permissions")

A policy is a short JSON document: **who** may do **which actions** on
**which things**. This one says "read and write files under `models/`, and
nothing else":

```
cat > /tmp/model-bucket-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "ReadAndWriteModelFilesOnly",
      "Effect": "Allow",
      "Action": ["s3:GetObject", "s3:PutObject"],
      "Resource": "arn:aws:s3:::$BUCKET/models/*"
    }
  ]
}
EOF
cat /tmp/model-bucket-policy.json
```

Walk through it line by line: `Effect` = allow, `Action` = get and put a
file, `Resource` = only keys starting with `models/` in this bucket.

## Step 6. Test the rule without giving it to anyone

The policy simulator answers "would this policy allow that?" without creating
a user, a key or anything else. **Ask first** before each run.

Policies are passed as a string, `"$(cat ...)"`. Do not use
`file://` here: it fails with `Policy input list item 1 has invalid content`.

```
POLICY="$(cat /tmp/model-bucket-policy.json)"

# Read, write or delete the model file?
aws iam simulate-custom-policy \
    --policy-input-list "$POLICY" \
    --action-names s3:GetObject s3:PutObject s3:DeleteObject \
    --resource-arns "arn:aws:s3:::$BUCKET/models/penguin/model.joblib" \
    --query 'EvaluationResults[].[EvalActionName,EvalDecision]' \
    --output table
```

Prints (tested 2 Dec on this account):

```
|  s3:GetObject    |  allowed       |
|  s3:PutObject    |  allowed       |
|  s3:DeleteObject |  implicitDeny  |
```

```
# Read a file outside models/?
aws iam simulate-custom-policy \
    --policy-input-list "$POLICY" \
    --action-names s3:GetObject \
    --resource-arns "arn:aws:s3:::$BUCKET/secrets/passwords.csv" \
    --query 'EvaluationResults[].[EvalActionName,EvalDecision]' \
    --output table

# Delete the whole bucket?
aws iam simulate-custom-policy \
    --policy-input-list "$POLICY" \
    --action-names s3:DeleteBucket \
    --resource-arns "arn:aws:s3:::$BUCKET" \
    --query 'EvaluationResults[].[EvalActionName,EvalDecision]' \
    --output table
```

Both print `implicitDeny`.

**Teaching point.** `implicitDeny` means "nobody said yes", so the answer is
no. In AWS everything starts as no; a policy adds the few yeses you need.
That is **least privilege**, the same idea as the `x-token` check in
`deploy-demo/app.py`: the 401 there and `implicitDeny` here both mean
"you have not been given this".

Then connect to slide 31: this policy would be attached to a **role** (for
example, the role a SageMaker notebook or the penguin API container runs as),
not to a person. A role has no password and no long-lived key to leak.

Console alternative: IAM → **Policies** → **Create policy** → **JSON** tab →
paste → show the editor's summary of allowed actions → **Cancel** (do not
save; nothing needs creating).

## Step 7. Tidy up (on screen: it is part of the lesson)

```
curl -I "<the presigned link from Step 4>"     # now expired: 403
aws s3 rb s3://$BUCKET --force                 # deletes the file, then the bucket
rm /tmp/model-bucket-policy.json
```

Console: bucket → **Empty** → type `permanently delete` → then **Delete** →
type the bucket name.

**Teaching point.** In the cloud you pay for what you leave behind. A 2 KB
file costs almost nothing; a forgotten SageMaker endpoint in Lab 10.2 does not.

---

## Notes

- Not run end to end yet. Step 6 (simulator) was run and printed what is
  shown above. Steps 1-5 and 7 create and delete real resources, so they were
  not run during writing. Do one full rehearsal before class.
- If `aws` asks for the login again mid-demo, the session expired: rerun
  `aws login --profile yourname-admin`.
- Students on the new Free plan can do Steps 1-4 and 6 in their own
  accounts; S3 is included in the Free plan
  (see `free-aws-account.md`).
