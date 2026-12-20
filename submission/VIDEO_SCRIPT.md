# Demo video script - target 2:50, hard limit 3:00

Record at 1080p. Two browser tabs ready: the deployed site, and the AWS console with the Lambda, API Gateway and S3 pages already open. Talk while you click; do not read a script word for word, keep the numbers on screen.

| Time | On screen | Say (in your own words) |
| --- | --- | --- |
| 0:00-0:12 | Deployed site, top of page | "This is the Winter Readiness Kit Planner. Winter help is usually one generic list: blankets, a heater. That does not tell a family with a small budget what to buy first." |
| 0:12-0:24 | Step 1: tap + on Children and Elderly so it reads 2 adults, 1 child, 1 elderly. Press **Next** | "So I ask four short things: who lives there, how cold the nights get, how the room is heated, and what they already own. Four people here, including a child and an elderly parent." |
| 0:24-0:40 | Step 2: type 4 in the temperature box, tap **Often** for power cuts, Next. Step 3: tap **Nothing yet**, **No geyser**, Next. Step 4: blankets 2, budget 5000, press **See my plan** | "A four degree night, power cuts, no heater at home, two blankets already, five thousand rupees to spend." |
| 0:40-0:58 | Results appear; scroll slowly through the list | "It comes back with a priority list: the heater first, then thermal layers, then blankets. Each row shows the quantity and the cost range." |
| 0:58-1:10 | Tap the heater row so it expands | "Tap any row and it explains itself: no heating arrangement and severe cold nights, so one room gets heated while the rest stays closed. The little tags are the exact answers that produced it." |
| 1:10-1:22 | Point at the cost figure and the red badge | "Costs are ranges, not quotes: about eight thousand eight hundred to seventeen thousand six hundred. The red badge is the honest part: five thousand covers the essentials, the full plan is about three thousand eight hundred short." |
| 1:22-1:34 | Open **If money is tight**, then **Keep in mind** | "If money is short it says what to drop and what to ask locally, without ever claiming anyone is eligible for a scheme. And it adds safety notes for the setup it was told about." |
| 1:34-1:52 | Open `?demo=2` (three adults, one temperature, nothing else) | "Here is the part I care about most. Same tool, but I only tell it three adults and a six degree night. It does not invent the rest: it lists the heating, the power supply and the budget as answers it did not guess, and says what each one would change. No heater advice without knowing the heating, no affordability claim without a budget." |
| 1:52-2:04 | AWS console: S3 bucket, Properties, Static website hosting, open the endpoint | "The site is four static files on Amazon S3, served from the bucket's website endpoint. That is the URL you are looking at." |
| 2:04-2:22 | API Gateway: the API, Routes page showing `GET /health` and `POST /plan`, then Integrations | "The form calls this HTTP API. Two routes, health and plan, both proxied straight to the Lambda. CORS is configured here, which is why the S3 page can call a different domain." |
| 2:22-2:40 | Lambda: function page, code tree showing `handler.py` and `planner/`, Configuration (runtime Python 3.12, 10s timeout), then a Test run returning the plan, then CloudWatch log stream | "This is the whole engine: a Python Lambda, standard library only, no database and no LLM in the decision path. Same input, same plan, every time. That is why the twenty-two unit tests can pin the behaviour, including the missing-information cases. CloudWatch shows the invocation, and the request body is never logged." |
| 2:40-2:52 | Back to the site, results visible | "Deterministic rules, honest gaps, AWS doing the work: S3 for the site, API Gateway for the API, Lambda for the engine. Thanks for watching." |

## Checklist before uploading

* Video is under 3:00 (aim 2:45 so trimming does not push you over).
* The AWS console screens visible: S3 website hosting, API Gateway routes, Lambda code + configuration, CloudWatch log.
* Browser zoom at 110-125% so text is readable on a phone.
* Upload to YouTube as **Unlisted** (or Public), title "Winter Readiness Kit Planner - AWS Winter Hacks demo", and put the link in the submission form.
* Do one dry run with a timer first; the console section is where people overrun.

## If something breaks on camera

* If the API fails, do not debug live: say "the API is not responding, here is the same plan from a local run", switch to the local server tab, and continue. Judges care that the logic is real.
* If the AWS console is slow, start the recording on the site and open the console tabs beforehand.
