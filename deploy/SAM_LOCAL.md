# Run it with AWS SAM (Lambda locally, and deploy later)

`template.yaml` in the project root defines the whole backend as AWS infrastructure: one Lambda function, an HTTP API with the two routes, and the S3 bucket that serves the frontend. AWS SAM is an AWS open-source tool, so the Lambda package can be built and checked without an AWS account.

Verified on this project with AWS SAM CLI 1.175.0:

```
$ sam validate --lint
template.yaml is a valid SAM Template

$ sam build
Building codeuri: .../backend runtime: python3.12 architecture: x86_64 functions: PlannerFunction
Build Succeeded
Built Artifacts : .aws-sam/build
```

## 1. Install SAM CLI (one time)

macOS, either:

```bash
brew install aws-sam-cli
```

or download the installer from https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/install-sam-cli.html and run the .pkg.

Check it: `sam --version`.

## 2. Build the Lambda package

```bash
cd winter-readiness-kit-planner
sam validate --lint
sam build
```

`sam build` copies `backend/` into `.aws-sam/build/PlannerFunction/` exactly as Lambda will receive it: `handler.py` at the root with the `planner/` package beside it. That folder is the deployable artifact.

## 3. Optional: run the API locally

Needs Docker Desktop running (SAM starts the Lambda in a container):

```bash
sam local start-api
```

It serves `http://127.0.0.1:3000/health` and `POST http://127.0.0.1:3000/plan`, and prints a Lambda invocation line for every request. To point the frontend at it:

1. In `frontend/config.js` set `API_BASE: "http://127.0.0.1:3000"`.
2. In another terminal: `cd frontend && python3 -m http.server 8000`
3. Open http://127.0.0.1:8000

Without Docker, skip this step: `python3 backend/local_server.py` runs the same handler logic in-process (no AWS tooling involved, so it is the fallback, not the demo).

Quick API check either way:

```bash
curl -s -X POST http://127.0.0.1:3000/plan -H 'Content-Type: application/json' -d @sample_input.json | head -c 400
```

## 4. Deploy later, in one command

When there is an AWS account:

```bash
sam build
sam deploy --guided
```

Answers to expect: stack name `winter-planner`, region `ap-south-1`, confirm changes before deploy `Y`, allow SAM to create IAM roles `Y`, no auth for the API `N`.

The outputs give you:

* `ApiUrl` - put it in `frontend/config.js` as `API_BASE` (no trailing slash)
* `WebsiteBucketName` - upload `index.html`, `app.js`, `styles.css`, `config.js` to it
* `WebsiteUrl` - the public site

That is the same result as `deploy/CONSOLE_STEPS.md`, with less clicking.

## What is in the template

| Resource | Type | Why |
| --- | --- | --- |
| `PlannerFunction` | `AWS::Serverless::Function` | The planning engine, Python 3.12, 256 MB, 10 s, handler `handler.lambda_handler` |
| `PlannerApi` | `AWS::Serverless::HttpApi` | HTTP API with `POST /plan` and `GET /health`, CORS open for the static site |
| `WebsiteBucket` | `AWS::S3::Bucket` | Static website hosting for the frontend |
| `WebsiteBucketPolicy` | `AWS::S3::BucketPolicy` | Public read of the site objects only |
