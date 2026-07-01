# Relay (dev setup)

This repo is a FastAPI backend + Next.js frontend.

## Prereqs

- Python (recommended: 3.12)
- Node.js + npm
- Postgres (native) + pgAdmin (optional)
- `cloudflared` (for PayPal webhook tunneling)

## 1) Backend (FastAPI)

From repo root:

```powershell
py -m venv .venv
.\.venv\Scripts\activate
pip install -r backend\requirements.txt
```

Create `.env` in repo root (copy from `.env.example` and fill in values):

```powershell
copy .env.example .env
```

Run DB migrations:

```powershell
.\.venv\Scripts\python.exe -m alembic -c backend\alembic.ini upgrade head
```

If `py -m alembic ...` loads the wrong Python (e.g. Anaconda) and fails, always use the explicit venv path above.

Start the API:

```powershell
uvicorn backend.main:app --reload
```

Open:
- `http://127.0.0.1:8000/docs`
- `http://127.0.0.1:8000/auth/discord/login`

## 2) Frontend (Next.js)

Create `frontend\.env.local` (copy example):

```powershell
copy frontend\.env.local.example frontend\.env.local
```

Install + run:

```powershell
cd frontend
npm install
npm run dev
```

Open:
- `http://127.0.0.1:3000`

## 3) Cloudflare tunnel (PayPal webhooks)

PayPal cannot call `127.0.0.1`, so tunnel your backend:

```powershell
cloudflared tunnel --url http://127.0.0.1:8000
```

Cloudflared prints a public URL like:

`https://<random>.trycloudflare.com`

Use that as the PayPal webhook URL:

`https://<random>.trycloudflare.com/orgs/<ORG_UUID>/webhooks/paypal`

Notes:
- The `trycloudflare.com` URL changes when you restart cloudflared.
- If you see DNS errors, re-run cloudflared and copy the new URL.

## 4) Discord OAuth quick notes

- `DISCORD_OAUTH_REDIRECT_URI` must be the backend callback:
  - `http://127.0.0.1:8000/auth/discord/callback`
- Default post-login redirect:
  - `POST_LOGIN_REDIRECT_URL=http://127.0.0.1:3000/orgs`

## 5) Useful links / docs in this repo

- Discord OAuth (API-first): `docs/discord-oauth-api.md`
- Backend + Postgres + pgAdmin workflow: `docs/backend-db-pgadmin.md`
- PayPal integration notes: `docs/paypal-integration.md`
