# Winter Readiness Kit Planner - submission write-up

**One line:** A rules-based planner that turns a household's winter situation into a priority-ordered shopping list with reasons, cost ranges, and an honest list of what it still does not know.

## The problem

Winter help usually arrives as one generic list: blankets, warm clothes, a heater. For a family with a small budget that list is not usable. It does not say what to buy first, it does not account for an infant or an elderly parent who lose heat faster, it does not notice that two blankets already exist, and it cannot tell you whether Rs 5,000 is enough.

## What I built

The user answers four short steps: how many adults, children, elderly people and infants live there; the coldest night temperature (or the kind of region); the heating arrangement and whether power is reliable; how many blankets, quilts and warm layers already exist; whether anyone has a respiratory condition; and the amount they can spend.

The planner returns:

* **A priority-ordered list.** Each item is Essential, Important or Optional, with the quantity, a cost range, and the reasons it is there. The reasons quote the input facts, for example "1 elderly person: an extra layer each is added for cold nights".
* **A budget verdict.** The budget is allocated cheapest-essential-first, so the list shows what fits now, what is partly covered, and how much short the full plan is.
* **A missing-information panel.** Anything not answered is listed with what it would change, and the affected advice is withheld rather than guessed. No night temperature means no heater recommendation. No budget means no affordability claim. No count of existing blankets means the plan says out loud that it assumed none.
* **Safety notes tied to the actual setup.** A fuel heater indoors with an infant or an elderly person produces a carbon monoxide alarm recommendation and a ventilation note; an electric heater with frequent power cuts produces backup warmth instead.

The engine is deterministic Python with no LLM in the decision path: the same input always produces the same plan. That is what makes the output testable, and there are 22 unit tests covering the full household, a thin household, a tight budget, unknown severity, invalid input and determinism.

## Where AWS does the work

* **AWS Lambda** runs the entire engine on every request. It is stateless, stdlib-only, reads nothing from disk and stores nothing.
* **Amazon API Gateway (HTTP API)** exposes `GET /health` and `POST /plan`, handles CORS, and proxies to the function.
* **Amazon S3** static website hosting serves the frontend, including the `config.js` that holds the API URL.
* **CloudWatch Logs** captures invocation errors for debugging, without logging the personal inputs themselves.

## What I deliberately did not do

No invented data: prices are default bands labelled as estimates, not shop quotes, and the UI tells the user to replace them. No weather API, so the tool never claims to know the forecast. No claims about government scheme or relief-kit eligibility, even in the "budget is short" fallbacks, which suggest asking locally instead of asserting entitlement.

## What is next

Per-item price overrides, a printable checklist, a Hindi/Odia interface, and a version a local NGO could run with its own price list.
