# Deploy from the AWS console (no CLI)

Total time: about 20-25 minutes. Do it in this order: Lambda -> API Gateway -> S3 -> connect the two.

You need: the AWS account, the browser, and this project folder. Keep the region the same everywhere (the steps below use **Asia Pacific (Mumbai) ap-south-1**; any region works if it is the same in all three services).

---

## 0. Build the Lambda zip

From the project root:

```bash
bash tools/make_lambda_zip.sh
```

That produces `winter-planner-lambda.zip` with `handler.py` and the `planner/` package **at the root of the zip**. This matters: if the zip contains a folder and `handler.py` sits inside it, Lambda will not find the handler.

If you compress with Finder instead: select `handler.py` and the `planner` folder together, right-click, Compress. Do not compress the `backend` folder itself.

---

## 1. Lambda

1. Console -> **Lambda** -> **Create function** -> **Author from scratch**.
2. Function name: `winter-planner-api`. Runtime: **Python 3.12**. Architecture: **x86_64**. Permissions: **Create a new role with basic Lambda permissions**. -> **Create function**.
3. On the function page: **Code** tab -> **Upload from** -> **.zip file** -> upload `winter-planner-lambda.zip` -> **Save**.
4. Check the file tree on the left of the code editor. You should see `handler.py` and a `planner` folder at the top level. If you see one folder wrapping them, the zip is wrong: rebuild it with the script.
5. **Runtime settings** -> **Edit**: Handler `handler.lambda_handler`, Timeout **10 sec**, Memory **256 MB** -> **Save**.
6. **Configuration** -> **Environment variables** -> **Edit** -> add `ALLOWED_ORIGIN` = `*` for now (you will replace it with the S3 website URL in step 3). -> **Save**.
7. **Test** tab -> **Create new event** -> name `HealthCheck` -> replace the JSON with:

   ```json
   {"requestContext": {"http": {"method": "GET"}}, "rawPath": "/health"}
   ```

   -> **Save** -> **Test**. Expected: `statusCode: 200` and a body of `{"status": "ok", ...}`.

8. Create a second test event `PlanCheck` with:

   ```json
   {"requestContext":{"http":{"method":"POST"}},"rawPath":"/plan","headers":{"content-type":"application/json"},"body":"{\"household\":{\"adults\":2,\"children\":1,\"elderly\":1},\"climate\":{\"night_temp_c\":4},\"heating\":{\"primary\":\"none\"},\"budget_inr\":5000}"}
   ```

   -> **Test**. Expected: `statusCode: 200` and a body containing `"status": "ok"` and a `plan` array. If this works, the engine is fine and anything that breaks later is wiring.

---

## 2. API Gateway (HTTP API)

1. Console -> **API Gateway** -> **Create API** -> **HTTP API** -> **Build**.
2. API name: `winter-planner-api`.
3. **Add integration**: integration type **Lambda**, select `winter-planner-api`, payload format **2.0**.
4. **Configure routes**:
   * Method **POST**, resource path `/plan`.
   * **Add route**: method **GET**, resource path `/health`.
5. **Configure stages**: stage `$default`, **Auto-deploy** on.
6. **Create**.
7. Select the API -> **CORS** -> **Configure**:
   * Access-Control-Allow-Origin: `*` (replace with your S3 URL later if you want it locked down)
   * Access-Control-Allow-Methods: `GET,POST,OPTIONS`
   * Access-Control-Allow-Headers: `content-type`
   * Max age: `600`
   -> **Save**.
8. Copy the **Invoke URL** shown at the top of the API page. It looks like:

   ```
   https://abc123def4.execute-api.ap-south-1.amazonaws.com
   ```

   Because the stage is `$default`, there is **no** `/default` on the end.
9. Check it: open `<invoke-url>/health` in the browser. You should see `{"status": "ok", ...}`.

---

## 3. S3 static website

1. Console -> **S3** -> **Create bucket**.
2. Bucket name: something unique and lowercase, for example `winter-readiness-planner-yourname-2026`. Region: same as above (`ap-south-1`).
3. **Uncheck** "Block all public access" and tick the acknowledgement. (This bucket only serves public static files; it holds no personal data.)
4. **Create bucket**.
5. **Properties** -> **Static website hosting** -> **Edit** -> **Enable** -> Index document `index.html` -> **Save**. Copy the **Bucket website endpoint** it shows. (If your region does not offer static website hosting, create the bucket in `us-east-1` instead; the steps are identical.)
6. **Permissions** -> **Bucket policy** -> **Edit** -> paste this, replacing `YOUR-BUCKET-NAME`:

   ```json
   {
     "Version": "2012-10-17",
     "Statement": [
       {
         "Sid": "PublicReadForWebsite",
         "Effect": "Allow",
         "Principal": "*",
         "Action": "s3:GetObject",
         "Resource": "arn:aws:s3:::YOUR-BUCKET-NAME/*"
       }
     ]
   }
   ```

   -> **Save**.
7. **Objects** -> **Upload** -> add these four files from `frontend/`: `index.html`, `app.js`, `styles.css`, `config.js`. -> **Upload**.
8. Edit `frontend/config.js` on your laptop so it reads:

   ```js
   window.APP_CONFIG = {
     API_BASE: "https://abc123def4.execute-api.ap-south-1.amazonaws.com"
   };
   ```

   (your invoke URL from step 2.8, no trailing slash, no `/plan`). Upload `config.js` again, overwriting the old one.
9. Open the **bucket website endpoint** from step 3.5. The form should load.

---

## 4. Connect and lock down

1. In Lambda -> Configuration -> Environment variables, set `ALLOWED_ORIGIN` to the S3 website URL (for example `http://winter-readiness-planner-yourname-2026.s3-website.ap-south-1.amazonaws.com`). Save. Lambda picks it up on the next invocation, no redeploy needed.
2. Optionally set the API Gateway CORS origin to the same URL.
3. Open the site, answer the four steps, and press **See my plan** (or open `<site-url>/?demo=1` to jump straight to a sample plan). The plan should render.
4. CloudWatch -> **Log groups** -> `/aws/lambda/winter-planner-api` -> newest log stream. You should see `START`, `END` and `REPORT` lines for each request, and no `ERROR`. The request body is never logged.

---

## 5. If something fails

| Symptom | Cause | Fix |
| --- | --- | --- |
| Lambda test: `Runtime.HandlerNotFound` | Handler path wrong, or the zip has a wrapper folder | Handler must be `handler.lambda_handler`; rebuild the zip with `tools/make_lambda_zip.sh` |
| API returns 500 for `/plan` | Lambda error | Open the CloudWatch stream; the stack trace names the line |
| Browser console: CORS error / "Failed to fetch" | API Gateway CORS not configured, or `config.js` still has an empty `API_BASE` | Redo step 2.7 and 3.8 |
| S3 URL shows `AccessDenied` | Bucket policy missing or bucket name wrong in the policy | Redo step 3.6 |
| S3 URL shows `NoSuchWebsiteConfiguration` | Static website hosting not enabled | Redo step 3.5 |
| Page loads but stays on "Waiting for input" | `config.js` was not re-uploaded | Upload it again and hard-refresh (Cmd+Shift+R) |

Notes:

* The S3 website endpoint is **HTTP only**. That is fine for the demo; the API is HTTPS. If you want HTTPS on the site itself, put a CloudFront distribution in front of the bucket (optional, not needed for submission).
* Cost: Lambda's free tier covers 1 million requests a month and API Gateway HTTP APIs have a free tier, so the demo costs effectively nothing. After the hackathon you can delete the API, the function and the bucket in one pass if you do not want it live.

---

## 6. Submission checklist

* [ ] Public GitHub repo with this project (README first).
* [ ] Live S3 website URL opening without errors.
* [ ] Write-up from `submission/WRITEUP.md` pasted into the form.
* [ ] Demo video under 3 minutes, following `submission/VIDEO_SCRIPT.md`, uploaded to YouTube (Unlisted is fine).
* [ ] Submission form submitted before **20 Dec 2026, 12:00 AM IST**.
