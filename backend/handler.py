"""AWS Lambda entry point for the Winter Readiness Kit Planner.

Runs behind API Gateway (HTTP API, payload format 2.0, or REST API 1.0).
Two routes:

    GET  /health   -> small readiness check
    POST /plan     -> the planning engine

The function is stateless: nothing is written to disk or to a database, and the
request body is never logged.
"""

import base64
import json
import os

from planner.engine import build_plan

ALLOWED_ORIGIN = os.environ.get("ALLOWED_ORIGIN", "*")
MAX_BODY_BYTES = 16 * 1024
API_VERSION = "1.0.0"


def _method(event):
    if event.get("requestContext", {}).get("http"):
        return event["requestContext"]["http"].get("method", "")
    return event.get("httpMethod", "")


def _path(event):
    if "rawPath" in event:
        return event["rawPath"]
    return event.get("path", "")


def _headers():
    return {
        "Content-Type": "application/json; charset=utf-8",
        "Access-Control-Allow-Origin": ALLOWED_ORIGIN,
        "Access-Control-Allow-Methods": "GET,POST,OPTIONS",
        "Access-Control-Allow-Headers": "Content-Type",
        "Access-Control-Max-Age": "600",
        "Cache-Control": "no-store",
    }


def _response(status_code, body):
    return {
        "statusCode": status_code,
        "headers": _headers(),
        "body": json.dumps(body, ensure_ascii=False),
    }


def lambda_handler(event, context=None):
    method = _method(event)
    path = _path(event) or "/"

    if method == "OPTIONS":
        return {"statusCode": 204, "headers": _headers(), "body": ""}

    if method == "GET" and path.rstrip("/").endswith("/health"):
        return _response(200, {"status": "ok", "service": "winter-readiness-kit-planner", "version": API_VERSION})

    if method == "POST" and path.rstrip("/").endswith("/plan"):
        raw = event.get("body")
        if event.get("isBase64Encoded") and raw:
            try:
                raw = base64.b64decode(raw).decode("utf-8")
            except Exception:
                return _response(400, _bad_body("Request body was not valid base64 text."))
        if not raw:
            return _response(400, _bad_body("Request body is empty."))
        if len(raw.encode("utf-8")) > MAX_BODY_BYTES:
            return _response(413, _bad_body("Request body is larger than 16 KB."))
        try:
            payload = json.loads(raw)
        except ValueError:
            return _response(400, _bad_body("Request body is not valid JSON."))
        result = build_plan(payload)
        status_code = 400 if result.get("status") == "invalid_input" else 200
        return _response(status_code, result)

    return _response(404, {"status": "not_found", "message": "Use GET /health or POST /plan."})


def _bad_body(message):
    return {
        "status": "invalid_input",
        "errors": [{"field": "body", "message": message}],
        "plan": [],
        "missing_information": [],
        "assumptions": [],
        "safety_notes": [],
        "disclaimer": "This is a planning aid, not a quote and not medical advice.",
    }
