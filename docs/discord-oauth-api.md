# Discord OAuth (API-first)

This adds “Sign in with Discord” without building UI yet. You’ll:
- hit a backend login URL in your browser
- Discord redirects back to your backend callback
- backend stores the user + OAuth token in Postgres
- you can call `/me` and `/me/guilds` from Swagger `/docs`

## 1) Discord Developer Portal settings

In the Discord Developer Portal → your application:
- OAuth2 → **Redirects**: add your backend callback URL, e.g.
  - `http://127.0.0.1:8000/auth/discord/callback`

## 2) Backend `.env`

Set these in your repo root `.env`:

```env
DISCORD_OAUTH_CLIENT_ID=...
DISCORD_OAUTH_CLIENT_SECRET=...
DISCORD_OAUTH_REDIRECT_URI=http://127.0.0.1:8000/auth/discord/callback
AUTH_SESSION_SECRET=change-me
```

## 3) Apply migrations

```bash
py -m alembic -c backend\alembic.ini upgrade head
```

## 4) Run backend

```bash
uvicorn backend.main:app --reload
```

## 5) Login

Open in your browser:
- `http://127.0.0.1:8000/auth/discord/login`

After accepting, you should see a JSON response like `{ "status": "ok", "user_id": "..." }`.

## 6) Use `/docs`

Open:
- `http://127.0.0.1:8000/docs`

Try:
- `GET /me`
- `GET /me/guilds`

## 7) Connect a guild without pasting random IDs

Call:
- `POST /orgs/{org_id}/discord/guilds/from-oauth`

This checks the guild is in your `/me/guilds` list and that you’re the owner or have **Manage Server** permission, then performs the normal bot validation + saves the guild connection.

## Access control (org scoping)

Org endpoints now require authentication:
- `POST /orgs` requires you to be logged in and will add you as `owner` in `organisation_members`.
- `GET /orgs` returns only orgs you are a member of.
- All `POST /orgs/{org_id}/...` endpoints require you to be a member of that org.

## Optional: Minimal frontend

There is a minimal Next.js UI in `frontend/` that uses these endpoints.
See `frontend/README.md`.
