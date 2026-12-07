# Getting a free AWS account for Module 10

AWS gives new customers **up to US$200 of free credit**: US$100 when you sign up,
and up to US$100 more for trying a few services. On the **Free plan** you cannot
be charged. You need about **10 minutes**.

![The AWS sign-up page on 30 Nov 2026](aws-signup-screen-2026-11-30.png)

## Before you start

- **Only new customers get the credit.** If you have *ever* had an AWS account,
  AWS will put you on the Paid plan instead. If that happens, tell Reju before
  you go any further.
- Use your **personal** email, Google, GitHub, Apple or Amazon login. Pick one you
  will still own after the course.
- Have your phone nearby. AWS sometimes asks for extra checks.

## The steps

1. Open **https://signin.aws.amazon.com/signup?request_type=builderId**
2. Type your email and choose **Continue with email**, *or* click **Google**,
   **GitHub**, **Apple** or **Amazon** and log in there.
   Leave the lower box, **"Continue with advanced features"**, alone.
3. Type your **name** and choose **Continue**.
4. AWS emails you a **code**. Type it in and choose **Continue**.
5. Make a **strong password** (at least 8 characters, with a mix of capital
   letters, small letters, numbers and symbols). Choose **Continue**.
6. Fill in your **contact details**. Choose **New Zealand** as the country.
   This puts your work in the Sydney data centre (`ap-southeast-2`).
7. **If AWS asks for a card:** AWS holds US$1 for 3-5 days to check the card is
   real. It is not a charge, and nothing is charged while you stay on the Free plan.
8. AWS sets up your first **project** and opens the **AWS Console**. Done.

## Check your credit is there

In the Console, search for **Billing and Cost Management** and open its home page.
It shows your credit balance and how many days your Free plan has left.

## Earn the extra US$100 (optional)

On the Console home page, find the **Explore AWS** box. Each activity there earns
**US$20**, up to US$100. Start with **"Set up a cost budget using AWS Budgets"**:
it uses none of your credit. The others (EC2, Bedrock, Lambda, RDS, DynamoDB)
spend a little credit while they run.

## Rules that keep you safe

- **Do not click "Upgrade plan"**. It moves you to the Paid plan, where real
  charges can happen. **"Activate advanced features"** needs the Paid plan too,
  so leave it alone.
- **Turn on MFA** (a code from your phone as well as your password) in
  **AWS Settings**.
- **Stop what you start.** A SageMaker notebook uses credit for every hour it is
  running, even when you are not looking at it. Stop it at the end of each lab.
- **Never paste AWS keys or passwords** into a notebook, a GitHub repo or Slack.
- **No real people's photos or personal details** in Rekognition or any other
  AWS service. Use the sample images from the lab. Faces are personal
  information under the NZ Privacy Act 2020.

## What happens later

The Free plan ends **6 months after you sign up, or when the credit runs out**,
whichever comes first. AWS then closes the account and keeps your files for
90 days. Nothing is charged unless you choose to upgrade.

## What the Module 10 labs can use on this account

| Service | Free plan? |
|---|---|
| SageMaker AI (notebooks) | Yes |
| S3 (file storage) | Yes |
| Rekognition (images) | Yes |
| Polly (text to speech), Lex (chatbots), Bedrock | Yes |
| Textract, Transcribe | No: Paid plan only |
| Comprehend | No: not on this kind of account |

Source: AWS, "Supported AWS services for Sign up for AWS (new)", read 30 Nov 2026.
