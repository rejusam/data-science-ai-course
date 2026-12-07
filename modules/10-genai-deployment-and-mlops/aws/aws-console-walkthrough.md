# AWS console walkthrough (with the deployment notebook)

A live tour of a real deployed model on AWS. Use it after `notebooks/deployment.ipynb`.
In that notebook the students built every piece on their laptop. Here they see the same pieces running in the cloud.

The project shown is my student early-warning model (public OULAD data, no real students).

- Region: Asia Pacific (Sydney), `ap-southeast-2`
- Every resource name starts with `ssew-`

Time: about 25 minutes.

AWS renames console buttons from time to time. Click through every path below once before class.

---

## 0. How to create your own AWS account (students, before or after class)

Do this at home, not live in class. It takes about 20 minutes.
AWS asks for a credit or debit card, even for the free plan.

### Step 1: Sign up

1. Go to https://aws.amazon.com/ and click **Create an AWS account**.
2. Enter an email address and an account name. This email becomes the **root user**.
3. Choose a plan. Read the current terms first:
   https://aws.amazon.com/free/ and https://aws.amazon.com/free/terms/
   - **Free plan**: for learning. The account closes after 6 months, or when the free credits run out.
   - **Paid plan**: you pay for what you use.
4. Finish the card and phone checks.

### Step 2: Protect the root user

The root user can do everything, including close the account. Lock it down.

1. Sign in as root.
2. Top right: your account name > **Security credentials**.
3. Turn on **MFA** (an authenticator app on your phone).
4. Do **not** create access keys for root.

### Step 3: Create an everyday user

You use this user every day. You only use root for billing and account settings.

1. Search bar > **IAM** > **Users** > **Create user**.
2. User name: for example `yourname-admin`.
3. Tick **Provide user access to the AWS Management Console**. Set a password.
4. Permissions: **Attach policies directly** > tick `AdministratorAccess`.
5. Create the user. Write down the **sign-in URL** shown at the end. It looks like
   `https://<your-account-number>.signin.aws.amazon.com/console`
6. Sign out. Sign in again with the new user, using that URL.
7. Turn on MFA for this user too: IAM > Users > your user > **Security credentials** > **Assign MFA device**.
8. Do **not** create access keys.

On the Free plan, do **not** turn on AWS Organizations, Control Tower or IAM Identity Center.
The free-plan terms move an account that joins an organization to the Paid plan.

### Step 4: Set a budget alert

So you never get a surprise bill.

1. Search bar > **Billing and Cost Management** > **Budgets** > **Create budget**.
2. Choose **Use a template** > **Zero spend budget**, or a monthly budget of a few dollars.
3. Enter your email. AWS emails you when you go over.

### Step 5: Sign in from the terminal (optional)

You need AWS CLI version 2.32 or newer. Check with `aws --version`.

```bash
aws login --profile yourname-admin     # opens the browser; sign in as your everyday user
aws sts get-caller-identity --profile yourname-admin
```

The second command prints your account number. If it shows it, you are in.
`aws login` gives you short-lived access, so no secret key is saved on your laptop.

### Step 6: Region

Top right of the console you choose a **region**: where in the world your things are stored and run.

- **Asia Pacific (Sydney)** `ap-southeast-2`: the region this project uses. All services are there.
- **Asia Pacific (New Zealand)** `ap-southeast-6`, in Auckland: opened in 2025. It is **opt-in**:
  you must turn it on first (top right: your account name > **Account** > scroll to **AWS Regions** > **Enable**).
  This can take a few minutes, sometimes hours.
  How-to: https://docs.aws.amazon.com/accounts/latest/reference/manage-acct-regions.html
  Not every service is there yet. Check: https://aws.amazon.com/about-aws/global-infrastructure/regional-product-services/
  Source: https://aws.amazon.com/blogs/aws/now-open-aws-asia-pacific-new-zealand-region

Always check the region first. Wrong region = "where did my things go?"

---

## 1. The big picture (2 minutes)

Show this on the board:

```
Student data ──► GitHub Actions ──► Docker image (ECR) ──► Lambda ──► API Gateway ──► Web page
                      │                                                    ▲
                      └──► Risk lists (S3)                                 └── anyone can call it
```

Say: "This is the deployment notebook, but each box now lives on AWS."

| In the deployment notebook | In this AWS project |
|---|---|
| `model.joblib` | The model files are copied into the Docker image |
| `Dockerfile` | The image is stored in **ECR** (repository `ssew-api`) |
| `app.py` (FastAPI) | Runs inside **Lambda** (function `ssew-api`) |
| `uvicorn` on your laptop | **API Gateway** gives it a public web address |
| `.github/workflows/ci.yml` | GitHub Actions builds and deploys, using an **IAM role** |
| Saving results to a file | Weekly risk lists are saved in **S3** |

---

## 2. S3 buckets (5 minutes)

Click path: search bar at the top > type **S3** > **Buckets**.

Show two buckets:

- `ssew-risk-lists-<account-id>`
- `ssew-tfstate-<account-id>`

Points to make:

1. **Names are globally unique.** No one else in the world can use these names. That is why the account number is part of the name.
2. **S3 stores files. It does not run code.** It is storage, not a computer.
3. **There are no real folders.** Open `ssew-risk-lists-...` and click into `risk-lists/` > `2014J/` > `week-12/`.
   Say: "These look like folders. They are not. Each file has one long name, called a **key**, such as
   `risk-lists/2014J/week-12/<file>`. The console just splits the name at the `/` to make it look like folders."
4. **The buckets are private.** Click the bucket > **Permissions** tab. Show "Block all public access: On".

Ask the class: "Why would a list of at-risk students never be in a public bucket?"

---

## 3. IAM: who can do what (8 minutes)

Click path: search bar > type **IAM**.

### User

Left menu > **Users** > the everyday admin user.

- A **user** is one person.
- Show: MFA is on. There are no access keys.
- Say: "I log in with a password plus a phone code. There is no secret key saved on my laptop."

### Group

Left menu > **User groups**.

- A **group** is a set of users who get the same permissions.
- This project has one person, so it has no groups. Say that.

### Role

Left menu > **Roles**. Type `ssew` in the search box. Show three roles:

| Role | Who uses it | What for |
|---|---|---|
| `ssew-lambda` | The Lambda function | Write its own logs |
| `ssew-github-deploy` | GitHub Actions | Deploy a new model version |
| `ssew-github-score` | GitHub Actions | Write the weekly risk lists to S3 |

Say: "A **role** is not a person. A program borrows it for a short time, then the permission runs out."

Ask the class: "GitHub deploys to my AWS account. Where is the password stored?"
Answer: nowhere. GitHub proves who it is, and AWS gives it a short-lived role (this is called OIDC).

### Policy

Click `ssew-github-deploy` > **Permissions** tab > open the policy `deploy` > view **JSON**.

Point to three things:

1. `"Effect": "Allow"` plus a list of `"Action"`: what it may do.
2. `"Resource"`: it may only touch `ssew-api`, nothing else in the account.
3. The `"Effect": "Deny"` block called `NoFunctionUrl`: something it may never do.

Say: "This is **least privilege**: give only what the job needs."

---

## 4. Lambda, ECR and API Gateway (5 minutes)

### ECR (where the Docker image lives)

Search bar > **ECR** > Repositories > `ssew-api`.
Show the list of images. Say: "This is the result of `docker build` from the deployment notebook, stored in the cloud."

### Lambda (where the code runs)

Search bar > **Lambda** > Functions > `ssew-api`.

- Package type: **Image**. Lambda runs our Docker image.
- Lambda only runs when a request arrives. With no requests, nothing runs and nothing is charged for compute.

### API Gateway (the public address)

Search bar > **API Gateway** > `ssew-api` > **Routes**.

Only two routes are open:

- `GET /health`
- `POST /v1/score`

Live demo in a terminal:

```bash
curl https://<api-id>.execute-api.ap-southeast-2.amazonaws.com/health
curl -i https://<api-id>.execute-api.ap-southeast-2.amazonaws.com/docs
```

The first line returns `"status":"ok"`. The second returns `404`.
Say: "In the deployment notebook, `/docs` was open. Here I closed it. Only the routes I list are open."

---

## 5. AWS services for machine learning (2 minutes)

This project does not use SageMaker. A small scikit-learn model fits in Lambda, which is cheaper.

Say: "Pick the smallest service that does the job.
SageMaker is for bigger models, GPUs, or many experiments.
Rekognition, Comprehend and Textract are ready-made models: you send data, you get an answer, you train nothing."

---

## 6. Wrap-up questions

1. Which AWS service stores files but cannot run code?
2. What is the difference between a user and a role?
3. Why does GitHub not need a password to deploy here?
4. In the deployment notebook, which file became the image in ECR?

---

## Do not show on screen

- Billing and the budget alert email
- IAM > Users > Security credentials page
- The MFA code or your phone
- Terraform state files
