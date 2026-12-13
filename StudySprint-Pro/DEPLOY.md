# Deploying StudySprint Pro

The project is one FastAPI app that also serves the frontend, plus a PostgreSQL
database. So a deployment is: **1 free Postgres database + 1 free web service.**

Recommended stack (all free, no card needed):
- **Neon** - hosted PostgreSQL (https://neon.tech)
- **Render** - runs the FastAPI app (https://render.com)

---

## Step 1 - Put the project on GitHub

Render deploys from a GitHub repo, and this folder is not a git repo yet.
Run these from the `StudySprint-Pro` folder:

```
git init
git add .
git commit -m "StudySprint Pro"
```

Then create an empty repo on https://github.com/new (name it `studysprint-pro`,
do **not** add a README) and push:

```
git remote add origin https://github.com/YOUR_USERNAME/studysprint-pro.git
git branch -M main
git push -u origin main
```

`.gitignore` is already set up, so `backend/.env` (your database password and
`AI_API_KEY`) will **not** be uploaded. Keep it that way - those values go into
the hosting dashboard in Step 4.

## Step 2 - Create the database (Neon)

1. Sign up at https://neon.tech, create a project (region: Singapore is closest to you).
2. On the dashboard copy the **connection string**. It looks like:
   `postgresql://user:pass@ep-xxxx.ap-southeast-1.aws.neon.tech/neondb?sslmode=require`
3. Keep it somewhere safe - this is your `DATABASE_URL`.

Tables are created automatically on first start (`Base.metadata.create_all`),
so there is nothing to migrate by hand.

## Step 3 - Create the web service (Render)

1. Sign up at https://render.com with GitHub.
2. **New > Blueprint**, pick your repo. Render reads `render.yaml` in this
   folder and fills everything in - just click **Apply**.
   (Manual alternative: **New > Web Service**, root directory `backend`,
   build `pip install -r requirements.txt`,
   start `uvicorn main:app --host 0.0.0.0 --port $PORT`.)

## Step 4 - Add the secrets

In Render, open the service > **Environment** and set:

| Key            | Value                                        |
| -------------- | -------------------------------------------- |
| `DATABASE_URL` | the Neon connection string from Step 2       |
| `AI_API_KEY`   | your AI key (leave empty to run in Demo mode) |

`AI_BASE_URL`, `AI_MODEL` and `FRONTEND_ORIGIN` are already in `render.yaml`.

## Step 5 - Check it

Render builds and gives you a URL like `https://studysprint-pro.onrender.com`.
Open it - the app should load, and:

- `https://YOUR-APP.onrender.com/api/health` should say
  `{"success":true,"database":"connected"}`
- `https://YOUR-APP.onrender.com/docs` shows the API docs

If `/api/health` says the database is not connected, `DATABASE_URL` is wrong.

---

## Notes

- **Free tier sleeps.** After ~15 minutes with no visitors Render stops the
  service; the next visit takes ~50 seconds to wake up. That is normal.
- **One URL, no CORS.** The frontend is served by the same app, so `app.js`
  calls `/api/...` on whatever host it was loaded from. Locally it still falls
  back to `http://127.0.0.1:8001`.
- **Changing code** = `git add . && git commit -m "..." && git push`. Render
  redeploys automatically.
- **Frontend on its own** (Netlify/Vercel) also works: deploy the `frontend`
  folder there and set `window.STUDYSPRINT_API_BASE = "https://your-api.onrender.com"`
  in a `<script>` tag in `index.html` before `app.js` loads.

## Running locally

```
cd backend
python -m pip install -r requirements.txt
python -m uvicorn main:app --reload --port 8001
```

Then open http://127.0.0.1:8001 - the site and the API are both there.
