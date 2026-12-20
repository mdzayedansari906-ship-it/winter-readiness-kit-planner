# Winter Readiness Kit Planner - submission write-up

**One line:** A rules-based planner that turns a household's winter situation into a priority-ordered shopping list with reasons, cost ranges, and an honest list of what it still does not know. The engine is a Python Lambda function; the whole backend is defined in one AWS SAM template.

## The problem

Winter help usually arrives as one generic list: blankets, warm clothes, a heater. For a family with a small budget that list is not usable. It does not say what to buy first, it does not account for an infant or an elderly parent who lose heat faster, it does not notice that two blankets already exist, and it cannot tell you whether Rs 5,000 is enough.

## What I built

The user answers four short steps: how many adults, children, elderly people and infants live there; the coldest night temperature (or the kind of region); the heating arrangement, power reliability and hot water; how many blankets, quilts and warm layers already exist, whether anyone has a respiratory condition, and what they can spend.

The planner returns:

* **A priority-ordered list.** Each item is Essential, Important or Optional, with quantity, a cost range, and the reasons it is there, quoting the input facts ("1 elderly person: an extra layer each is added for cold nights").
* **A budget verdict.** The budget is allocated cheapest-essential-first, so the plan shows what fits now, what is partly covered, and how much short the full plan is.
* **A missing-information panel.** Anything unanswered is listed with what it would change, and the affected advice is withheld rather than guessed. No night temperature means no heater recommendation. No budget means no affordability claim.
* **Safety notes tied to the actual setup.** A fuel heater indoors with an infant or an elderly person produces a carbon monoxide alarm recommendation and a ventilation note; an electric heater with frequent power cuts produces backup warmth instead.

The engine is deterministic Python with no LLM in the decision path, and 22 unit tests cover the full household, a thin household, a tight budget, unknown severity, invalid input and determinism.

## How AWS is used

* **AWS Lambda** runs the engine. `backend/handler.py` is a plain Lambda handler: two routes, CORS headers, a body size limit, no state, nothing written to disk.
* **Amazon API Gateway (HTTP API)** exposes `GET /health` and `POST /plan`, with CORS for the static site.
* **Amazon S3** static website hosting serves the frontend.
* **AWS SAM** defines all of it in `template.yaml`: one `AWS::Serverless::Function`, one `AWS::Serverless::HttpApi` with the two routes, and the S3 bucket plus its public-read policy. SAM validates the template and builds the exact Lambda package (`sam validate --lint`, `sam build`); `sam deploy --guided` ships it in one command.
* **CloudWatch Logs** receives the invocation logs; request bodies are never logged.

The project runs today through the same handler locally (`backend/local_server.py`), and the SAM build output is the artifact Lambda receives. I did not deploy it to a live AWS account before the deadline, so the deployed link is left blank; the template and the console steps in `deploy/` are the deploy path, and nothing in the code needs changing for it.

## What I deliberately did not do

No invented data: prices are default bands labelled as estimates, not quotes, and the UI tells the user to replace them. No weather API, so the tool never claims to know the forecast. No claims about government scheme or relief-kit eligibility, even in the "budget is short" fallbacks, which suggest asking locally instead of asserting entitlement.

## AI tools used

Instinct, the assistant I work with, for planning, code, tests and documentation; every rule, number and test was reviewed and run by hand.

## What is next

Per-item price overrides, a printable checklist, a Hindi/Odia interface, and a version a local NGO could run with its own price list.
