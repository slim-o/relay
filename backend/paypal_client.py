from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional

import httpx


class PayPalApiError(RuntimeError):
    pass


def _base_url(environment: str) -> str:
    env = (environment or "").lower()
    if env == "live":
        return "https://api-m.paypal.com"
    return "https://api-m.sandbox.paypal.com"


@dataclass(frozen=True)
class PayPalClient:
    environment: str
    client_id: str
    client_secret: str

    def _client(self, *, access_token: Optional[str] = None) -> httpx.AsyncClient:
        headers = {"Accept": "application/json"}
        if access_token:
            headers["Authorization"] = f"Bearer {access_token}"
        timeout = httpx.Timeout(20.0, connect=5.0)
        return httpx.AsyncClient(base_url=_base_url(self.environment), headers=headers, timeout=timeout, trust_env=False)

    async def get_access_token(self) -> str:
        async with self._client() as client:
            resp = await client.post(
                "/v1/oauth2/token",
                data={"grant_type": "client_credentials"},
                auth=(self.client_id, self.client_secret),
                headers={"Accept": "application/json", "Accept-Language": "en_US"},
            )
            if resp.status_code >= 400:
                raise PayPalApiError(f"PayPal token failed ({resp.status_code}): {resp.text}")
            payload = resp.json()
            token = payload.get("access_token")
            if not token:
                raise PayPalApiError("PayPal token response missing access_token")
            return token

    async def verify_webhook_signature(
        self,
        *,
        webhook_id: str,
        headers: dict[str, str],
        body: dict[str, Any],
    ) -> str:
        token = await self.get_access_token()
        verification = {
            "auth_algo": headers.get("paypal-auth-algo") or headers.get("PAYPAL-AUTH-ALGO"),
            "cert_url": headers.get("paypal-cert-url") or headers.get("PAYPAL-CERT-URL"),
            "transmission_id": headers.get("paypal-transmission-id") or headers.get("PAYPAL-TRANSMISSION-ID"),
            "transmission_sig": headers.get("paypal-transmission-sig") or headers.get("PAYPAL-TRANSMISSION-SIG"),
            "transmission_time": headers.get("paypal-transmission-time") or headers.get("PAYPAL-TRANSMISSION-TIME"),
            "webhook_id": webhook_id,
            "webhook_event": body,
        }

        async with self._client(access_token=token) as client:
            resp = await client.post("/v1/notifications/verify-webhook-signature", json=verification)
            if resp.status_code >= 400:
                raise PayPalApiError(f"PayPal verify signature failed ({resp.status_code}): {resp.text}")
            payload = resp.json()
            return payload.get("verification_status") or "UNKNOWN"

    async def create_subscription(
        self,
        *,
        plan_id: str,
        custom_id: str,
        return_url: str,
        cancel_url: str,
    ) -> tuple[str, str]:
        """
        Returns: (subscription_id, approve_url)
        """
        token = await self.get_access_token()
        body = {
            "plan_id": plan_id,
            "custom_id": custom_id,
            "application_context": {
                "brand_name": "Relay",
                "locale": "en-GB",
                "shipping_preference": "NO_SHIPPING",
                "user_action": "SUBSCRIBE_NOW",
                "return_url": return_url,
                "cancel_url": cancel_url,
            },
        }

        async with self._client(access_token=token) as client:
            resp = await client.post("/v1/billing/subscriptions", json=body)
            if resp.status_code >= 400:
                raise PayPalApiError(f"PayPal create subscription failed ({resp.status_code}): {resp.text}")
            payload = resp.json()

            sub_id = payload.get("id")
            if not sub_id:
                raise PayPalApiError("PayPal create subscription response missing id")

            approve_url = None
            for link in payload.get("links") or []:
                if link.get("rel") == "approve":
                    approve_url = link.get("href")
                    break

            if not approve_url:
                raise PayPalApiError("PayPal create subscription response missing approve link")

            return str(sub_id), str(approve_url)

    async def cancel_subscription(self, *, subscription_id: str, reason: str = "Cancelled by subscriber") -> None:
        token = await self.get_access_token()
        body = {"reason": reason}
        async with self._client(access_token=token) as client:
            resp = await client.post(f"/v1/billing/subscriptions/{subscription_id}/cancel", json=body)
            if resp.status_code not in (204, 200):
                raise PayPalApiError(f"PayPal cancel subscription failed ({resp.status_code}): {resp.text}")
