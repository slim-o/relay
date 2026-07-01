# Relay Frontend (dev)

## Setup

1. Create `frontend/.env.local`:

```env
NEXT_PUBLIC_BACKEND_URL=http://127.0.0.1:8000
```

2. Install deps:

```bash
cd frontend
npm install
```

3. Run:

```bash
npm run dev
```

Open `http://127.0.0.1:3000`.

## Notes

- Login uses the backend endpoint `GET /auth/discord/login` (cookie-based session).
- Backend must have CORS enabled for `http://127.0.0.1:3000` (already added via `CORS_ALLOWED_ORIGINS`).
- Use the same host for backend + frontend (prefer `127.0.0.1` everywhere) so cookies work reliably.
- PayPal config UI is at `Org → PayPal` and calls `PUT /orgs/{org_id}/providers/paypal`.
