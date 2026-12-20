# Winter Readiness Kit Planner

Tell it who is at home, how cold the nights get, what heating and bedding you already have, and what you can spend. It returns a priority-ordered shopping plan with a reason for every item, a cost range, and an explicit list of what it still needs to know.

Built for **AWS Winter Hacks (WeMakeDevs x AWS)**, December 2026.

![The plan screen](docs/screenshot-plan.png)

Repo: https://github.com/mdzayedansari906-ship-it/winter-readiness-kit-planner
Demo video (1:49): https://youtu.be/cjbHYb_kzIk
Live demo: **http://winter-readiness-planner-181274013046-2026.s3-website.ap-south-1.amazonaws.com**
API behind it: `https://w1xo8ft683.execute-api.ap-south-1.amazonaws.com` (HTTP API + Lambda, `ap-south-1`, free tier). HTTPS variant of the site: https://winter-readiness-planner-181274013046-2026.s3.ap-south-1.amazonaws.com/index.html (the website endpoint is the canonical one because it serves `index.html` at `/`).

---

## The idea

Most winter help is a generic list: "buy blankets, buy a heater". That wastes money when the budget is small, and it ignores the two things that decide what actually matters: who is in the house (infants and elderly people lose heat faster) and what is already there.

This tool turns those facts into an ordered plan, and it is deliberately careful about the two things such a tool usually gets wrong:

* **No invented data.** Prices are default bands that the user is told to replace with local prices. No weather API, no scraped shop prices, no "average household" numbers.
* **No invented certainty.** If the budget, the existing blankets or the night temperature is missing, the plan says so, marks the affected items, and withholds the advice it cannot justify (for example, it will not recommend a heater when it does not know how cold it gets). It never claims anyone is eligible for a government scheme or relief kit.

## How it works

1. The browser form builds a small JSON payload.
2. `POST /plan` on API Gateway invokes a Python Lambda.
3. `backend/planner/engine.py` validates the input, derives the severity of the winter, computes needs per person, subtracts what is already owned, prices the gaps in ranges, sorts them by priority and allocates the budget cheapest-essential-first.
4. Every line carries `reasons` (plain language), `evidence` (the exact input facts it came from), a `confidence` flag and an affordability state.
5. The frontend renders the plan, the missing-information panel and the safety notes.

There is no LLM in the decision path. The same input always produces the same plan, which is what makes the advice checkable and the tests meaningful.

## Architecture

```
            Browser (static HTML/CSS/JS)
            |
            |  POST /plan  (JSON)
            v
   +-----------------------------+
   | API Gateway (HTTP API)      |   routes: GET /health, POST /plan, CORS
   +--------------+--------------+
                  |  Lambda proxy integration
                  v
   +-----------------------------+
   | AWS Lambda (Python 3.12)    |   handler.py -> planner/engine.py
   |   validate -> rules ->      |   stateless, stdlib only, 16 KB body cap
   |   price -> prioritise ->    |
   |   budget allocation         |
   +--------------+--------------+
                  |
                  v
        JSON plan back to the browser

   Static site: S3 bucket, static website hosting (index.html, app.js, styles.css, config.js)
   Logs: CloudWatch Logs (invocation errors only; request bodies are not logged)
```

### Where AWS does the work

| AWS service | What it does in this project | Why it is the right tool |
| --- | --- | --- |
| **AWS Lambda** (`handler.py`) | Runs the whole planning engine on every request. Cold start is the only latency; there is no server to keep alive. | The engine is a pure function: no disk, no database, no session. Scale-to-zero fits a hackathon demo and a public tool. |
| **Amazon API Gateway** (HTTP API) | Exposes `GET /health` and `POST /plan`, handles CORS preflight, and proxies the request to Lambda. | Keeps the API URL separate from the static site so the frontend can be re-uploaded without touching the backend. |
| **Amazon S3** (static website hosting) | Serves the frontend: HTML, CSS, JS, and `config.js` which holds the API URL. | Static files, no server, a public URL a judge can open in one click. |
| **Amazon CloudWatch Logs** | Captures Lambda invocations and any exception with a stack trace. | Debugging without adding logging of personal input to the code. |

Request flow for one plan: S3 serves the page -> browser posts JSON to API Gateway -> Lambda validates and computes -> JSON returns -> browser renders. No data is stored anywhere; the Lambda writes nothing.

## Run it locally (no AWS needed)

```bash
cd backend
python3 local_server.py          # http://127.0.0.1:8000
```

Open http://127.0.0.1:8000 and answer the four steps (about 30 seconds).

Shortcuts for demos and screenshots:

* `http://127.0.0.1:8000/?demo=1` fills a sample household and jumps straight to the plan.
* `http://127.0.0.1:8000/?demo=2` sends a thin household to show the missing-information path.
* `http://127.0.0.1:8000/?demo=3` opens the wizard on step 2 with sample values.
The local server serves the same static files and calls the same engine as the Lambda.

Run the tests:

```bash
cd backend
python3 -m unittest discover -s tests -v      # 22 tests, stdlib only
```

## API

`POST /plan`

```json
{
  "household": {"adults": 2, "children": 1, "elderly": 1, "infants": 0},
  "climate": {"night_temp_c": 4, "power_reliability": "frequent_outages"},
  "heating": {"primary": "none", "water_heating": "none"},
  "supplies": {"bedding_units": 2, "warm_layers_per_person": 1, "hot_water_bag": false},
  "health": {"respiratory_condition": true},
  "budget_inr": 5000
}
```

Only `household.adults` is strictly required. Response (shortened):

```json
{
  "status": "ok",
  "summary": "4 people, severe nights: 5 items, about ₹8,850–₹17,600 at default price bands. Your budget of ₹5,000 does not cover the full plan.",
  "severity": {"level": "severe", "source": "night_temp_c=4"},
  "plan": [
    {
      "item_key": "room_heater",
      "item": "Electric room heater with tip-over cut-off",
      "quantity": 1,
      "line_cost_inr": {"low": 1200, "high": 2800},
      "priority": 1,
      "priority_label": "Essential",
      "reasons": ["You reported no heating arrangement and severe cold nights, ..."],
      "evidence": ["heating.primary=none", "night_temp_c=4"],
      "confidence": "stated_input",
      "affordable_quantity": 1,
      "affordability": "covered"
    }
  ],
  "budget": {"verdict": "short", "shortfall_inr": 3850, "fallbacks": ["..."]},
  "missing_information": [],
  "safety_notes": ["..."],
  "disclaimer": "This is a planning aid, not a quote and not medical advice. ..."
}
```

`status` is one of `ok`, `insufficient_evidence`, `invalid_input`. `GET /health` returns `{"status": "ok"}`.

## Price bands

`backend/planner/prices.py` holds one band per item (low/high, INR). They are planning ranges for India in December 2026, not quotes, and the UI says so. To use your own prices, edit that file: it is the only place prices appear.

## Publish to GitHub (the submission needs a public repo)

```bash
cd winter-readiness-kit-planner
git init
git add .
git commit -m "Winter Readiness Kit Planner: rules-based plan with AWS Lambda, API Gateway and S3"
git branch -M main
git remote add origin https://github.com/<your-github-username>/winter-readiness-kit-planner.git
git push -u origin main
```

Create the empty public repo on GitHub first (no README, no .gitignore), then run the commands.

## Run it the AWS way (SAM)

`template.yaml` defines the backend as AWS infrastructure: one Lambda function, the HTTP API with both routes, and the S3 bucket for the frontend. AWS SAM is AWS's open-source tool, so the Lambda package can be built and checked without an account. Verified on this project with SAM CLI 1.175.0:

```bash
sam validate --lint      # template.yaml is a valid SAM Template
sam build                # Build Succeeded -> .aws-sam/build/PlannerFunction
```

`sam local start-api` runs the real Lambda in a container (needs Docker) and serves `http://127.0.0.1:3000/plan`. Details: **[deploy/SAM_LOCAL.md](deploy/SAM_LOCAL.md)**.

## Deploy

Two paths, same result:

* **One command:** `sam build && sam deploy --guided`, then upload `frontend/` to the bucket it creates. Outputs give `ApiUrl`, `WebsiteBucketName` and `WebsiteUrl`.
* **No CLI:** **[deploy/CONSOLE_STEPS.md](deploy/CONSOLE_STEPS.md)** - Lambda zip upload, API Gateway routes and CORS, S3 static website hosting, and the one line in `frontend/config.js` that connects them.

`tools/make_lambda_zip.sh` builds the upload zip for the console path (it must have `handler.py` at the root).

## Project layout

```
backend/
  handler.py            Lambda entry point (routes, CORS, body limits)
  local_server.py       local dev server: same engine, no AWS
  planner/
    engine.py           rules, priorities, budget allocation, missing-info handling
    prices.py           default price bands (the only place prices live)
    validate.py         input validation, separate from planning
  tests/test_engine.py  22 unit tests
frontend/
  index.html            four-step form + results shell (inline SVG icons)
  app.js                payload building, fetch, rendering
  styles.css            dark winter theme, responsive
  config.js             API base URL (empty = same origin, local dev)
template.yaml         AWS SAM: Lambda + HTTP API + S3 bucket + bucket policy
deploy/SAM_LOCAL.md   build and run the Lambda with AWS SAM, deploy in one command
deploy/CONSOLE_STEPS.md AWS console deployment, no CLI
submission/WRITEUP.md   short write-up for the submission form
submission/VIDEO_SCRIPT.md  timed script for the <3 minute demo
sample_input.json       the demo household
```

## Limits and next steps

* Price bands are static. A real version would let a user override them per item, or read a local price feed where one exists.
* The rules encode warmth and safety reasoning, not medical advice. Cold-related health risk is handled with plain safety notes, not diagnosis.
* Weather is not fetched, by design: the user states the night temperature, or the plan says it does not know.
* Next: save a plan as a printable checklist, add an Odia/Hindi UI, and let a local NGO reuse the same engine with their own price list.

No third-party code: the backend is Python standard library only, and the frontend is plain HTML, CSS and JavaScript with no libraries, so there is nothing to credit or license beyond this repository.

AI tools used while building: Instinct, the assistant the author works with (planning, code, tests, documentation), with every rule, number and test reviewed and run by hand.

Not affiliated with AWS or WeMakeDevs; built for their December 2026 hackathon.
