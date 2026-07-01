# PayPal integration (Phase 1 scaffold)

This repo now has the first building blocks for PayPal:
- store PayPal credentials + webhook id per org
- receive PayPal webhooks
- verify webhook signatures via PayPal API
- persist webhook events for debugging

It does **not** yet create PayPal plans/subscriptions or auto-grant Discord roles from PayPal events (that’s the next slice).

Update: there is now a basic “checkout session” flow that creates a PayPal subscription and uses PayPal `custom_id` to link the paying Discord user back to Relay, so webhooks can grant/revoke roles automatically.

## 1) Create a PayPal app (Sandbox)

In PayPal Developer Dashboard:
1. Create a **Sandbox** REST app
2. Copy:
   - Client ID
   - Secret

## 2) Configure a webhook in PayPal

Create a webhook pointing to your backend:
- URL: `http://127.0.0.1:8000/orgs/{org_id}/webhooks/paypal`

Select events relevant to subscriptions (suggested to start):
- `BILLING.SUBSCRIPTION.ACTIVATED`
- `BILLING.SUBSCRIPTION.CANCELLED`
- `BILLING.SUBSCRIPTION.SUSPENDED`
- `PAYMENT.SALE.COMPLETED` (optional)

Copy the **Webhook ID** (not the URL).

## 3) Apply DB migration

```bash
py -m alembic -c backend\alembic.ini upgrade head
```

## 4) Set PayPal config for an org

In Swagger UI (`/docs`):

1. Login (Discord OAuth)
2. Create an org (or use an existing org id)
3. Call:
   - `PUT /orgs/{org_id}/providers/paypal`

Example body:

```json
{
  "environment": "sandbox",
  "client_id": "YOUR_CLIENT_ID",
  "client_secret": "YOUR_SECRET",
  "webhook_id": "YOUR_WEBHOOK_ID"
}
```

Notes:
- You can call the same endpoint again to update settings (upsert).
- When updating an existing config, you may omit `client_id` and/or `client_secret` to keep the current values.

## 5) Trigger a webhook + inspect stored events

Once PayPal sends events to your webhook URL, you can inspect what Relay received:
- `GET /orgs/{org_id}/paypal/webhook-events`

Each row includes whether signature verification succeeded (`verified=true`) and the `verification_status`.

## 6) Checkout session flow (custom_id → entitlement)

This is the “buy link includes Relay member_id” approach:

1. Set the Relay product’s `external_ref` to your PayPal **plan_id**
2. Ensure you have a Discord role mapping for the org + guild + product
3. In the frontend, go to `Products` and use **PayPal Checkout (for me)**, or call:
   - `POST /paypal/checkout/start`

Relay will:
- create a `paypal_checkout_sessions` row (session UUID)
- create a PayPal subscription with `custom_id = session_id`
- redirect you to PayPal approval

When PayPal later sends `BILLING.SUBSCRIPTION.ACTIVATED` (verified), Relay will:
- look up the session by `custom_id`
- enqueue a Discord role grant job for that guild/product/user
