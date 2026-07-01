# Backend + Postgres workflow (pgAdmin + API)

This is the recommended workflow for iterating on your database schema using **Alembic migrations**, inspecting data/tables in **pgAdmin**, and exercising everything through the **FastAPI** docs.

## 1) Start Postgres

### Option A: Docker (recommended for dev)

From repo root:

```bash
docker compose up -d
```

This starts Postgres on `localhost:5432` with:
- DB: `relay`
- User: `relay`
- Password: `relay`

### Option B: Local Postgres install

Create a database/user in your local Postgres that matches your `DATABASE_URL`.

## 2) Create a local `.env`

Create a file named `.env` in repo root (do not commit it):

```env
DATABASE_URL=postgresql+psycopg://relay:relay@localhost:5432/relay
```

Optional (only for quick experiments; migrations are preferred):

```env
AUTO_CREATE_DB=true
```

## 3) Install backend dependencies

```bash
py -m venv .venv
.venv\\Scripts\\activate
pip install -r backend\\requirements.txt
```

## 4) Create/update schema (Alembic migrations)

Apply migrations to your dev DB:

```bash
alembic -c backend\\alembic.ini upgrade head
```

When you change models in `backend/models.py`, create a new migration (autogenerate):

```bash
alembic -c backend\\alembic.ini revision --autogenerate -m "add xyz"
alembic -c backend\\alembic.ini upgrade head
```

## 5) Run the API + use Swagger UI

```bash
uvicorn backend.main:app --reload
```

Open:
- Swagger UI: `http://127.0.0.1:8000/docs`
- OpenAPI JSON: `http://127.0.0.1:8000/openapi.json`

Useful endpoints to sanity-check:
- `GET /db/ping`
- `POST /orgs`
- `GET /orgs`
- `POST /orgs/{org_id}/products`
- `POST /orgs/{org_id}/discord/role-mappings`
- `POST /orgs/{org_id}/entitlements`

## 6) Connect pgAdmin to your dev DB

In pgAdmin:

1. **Register → Server**
2. **Name**: `relay-local`
3. **Connection** tab:
   - Host: `localhost`
   - Port: `5432`
   - Maintenance DB: `relay`
   - Username: `relay`
   - Password: `relay`

Once connected, browse:
`Servers → relay-local → Databases → relay → Schemas → public → Tables`

You should see tables like `organisations` (created by migrations).

## 7) Typical development loop

1. Update models in `backend/models.py`
2. Create migration: `alembic -c backend\\alembic.ini revision --autogenerate -m "..."`
3. Apply: `alembic -c backend\\alembic.ini upgrade head`
4. Use `/docs` to hit the endpoints
5. Use pgAdmin to inspect rows, constraints, indexes, and troubleshoot

## 8) New “grant by product” flow

1. Create an org: `POST /orgs`
2. Connect a guild: `POST /orgs/{org_id}/discord/guilds`
3. Create a product: `POST /orgs/{org_id}/products`
4. Map product → Discord role (per guild): `POST /orgs/{org_id}/discord/role-mappings`
5. Grant/revoke by product (backend resolves role and enqueues a job): `POST /orgs/{org_id}/entitlements`
