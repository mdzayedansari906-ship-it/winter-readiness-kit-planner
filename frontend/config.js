// API location.
//
// Local development: leave API_BASE empty. `python3 backend/local_server.py`
// serves this page and the API from the same origin at /api/plan.
//
// Deployed: replace "" with the API Gateway base URL printed by the console
// (for example "https://abc123xyz.execute-api.ap-south-1.amazonaws.com").
// No trailing slash. See deploy/CONSOLE_STEPS.md.
window.APP_CONFIG = {
  API_BASE: ""
};
