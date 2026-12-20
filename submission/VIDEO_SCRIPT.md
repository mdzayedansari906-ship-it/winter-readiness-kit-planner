# Demo video script - target 2:45, hard limit 3:00

The form asks the video to cover: the project, the tech stack and architecture, how AWS is used, and optionally what you learned. This script does all four.

Record at 1080p with your voice. macOS: `Cmd+Shift+5` -> Record Entire Screen (or a selected portion) -> Record. Keep the browser zoom at 110-125%.

Before you record, have open:
1. The repo page on GitHub (README visible).
2. A terminal in the project folder.
3. The app running: `cd backend && python3 local_server.py` then http://127.0.0.1:8000/?demo=1 in a tab (press Back/refresh to start clean).

| Time | On screen | Say (in your own words) |
| --- | --- | --- |
| 0:00-0:12 | The app, top of the page | "This is the Winter Readiness Kit Planner. Winter help usually arrives as one generic list: blankets, a heater. That does not tell a family on a small budget what to buy first." |
| 0:12-0:30 | Step 1: tap + on Children and Elderly so it reads 2 adults, 1 child, 1 elderly. Next. Step 2: type 4, tap Often for power cuts. Next. | "So I ask four short things: who lives at home, how cold the nights get, how the room is heated, and what they already own. Four people here, including a child and an elderly parent." |
| 0:30-0:40 | Step 3: tap Nothing yet, No geyser. Step 4: blankets 2, budget 5000, press See my plan. | "A four degree night, power cuts, no heater, two blankets already, five thousand rupees to spend." |
| 0:40-1:00 | Results. Point at the cost figure and the red badge. | "It returns a priority list: the heater first, then thermal layers, then blankets, with a cost range. Ranges, not quotes. The badge is the honest part: five thousand covers the essentials, the full plan is about three thousand eight hundred short." |
| 1:00-1:15 | Tap the heater row so it expands | "Every row explains itself: no heating arrangement and severe cold nights, so one room gets heated. Those little tags are the exact answers that produced it, so nothing is a black box." |
| 1:15-1:35 | Open `http://127.0.0.1:8000/?demo=2` | "Now the part I care about most. Same tool, but I only give it three adults and a six degree night. It does not invent the rest: it lists heating, power and budget as answers it did not guess, and says what each one would change. No heater advice without knowing the heating." |
| 1:35-2:05 | Terminal: `sam validate --lint`, then `sam build`, then open `template.yaml` and scroll to `PlannerFunction`, `PlannerApi`, `WebsiteBucket` | "The engine is a Python Lambda function. This is the AWS SAM template: one Lambda, an HTTP API with the two routes, and an S3 bucket for the site. SAM is AWS's open-source tool, so it validates and builds the exact Lambda package without an account. Here is the build output, and this is the artifact Lambda would receive." |
| 2:05-2:25 | Editor: `backend/handler.py` (routes), then `backend/planner/engine.py` (the rules), then run the tests: `cd backend && python3 -m unittest discover -s tests` | "The handler is plain Python: two routes, CORS, a size limit, no state. The rules are deterministic, so the same answers always give the same plan, and twenty-two tests pin that, including the missing-information cases. No LLM writes the advice." |
| 2:25-2:45 | Back to the app results, then the GitHub README | "Deterministic rules, honest gaps, and AWS doing the work: Lambda for the engine, API Gateway for the API, S3 for the site, all defined in one SAM template. Deploy is one command when the account is ready. Thanks for watching." |

## If Docker is installed (optional upgrade, 20 seconds)

Instead of only `sam build`, you can run `sam local start-api` in the terminal and show:

* the terminal printing a Lambda invocation for `POST /plan`
* the same app in the browser with `API_BASE` set to `http://127.0.0.1:3000`

That is the strongest version of the AWS section: a real Lambda container answering the app. If Docker is not installed, the script above is the version to record; do not install Docker tonight.

## Checklist before uploading

* Under 3:00 (aim 2:45).
* YouTube, Public or Unlisted.
* Open the link in a signed-out browser window before submitting.
* Title: "Winter Readiness Kit Planner - Winter Hacks 2026 demo".
* Description: repo link + "Built with AWS Lambda, API Gateway and S3, defined with AWS SAM."

## If something breaks on camera

* If the API fails, do not debug live: say "the API is not responding, here is the same plan from a local run", switch to the tab that already has the results, and continue.
* If `sam` is not installed, skip the terminal block and show `template.yaml` plus the README architecture section instead. Do not spend recording time installing tools.
