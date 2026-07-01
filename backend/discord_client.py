from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

import httpx


class DiscordApiError(RuntimeError):
    def __init__(self, message: str, *, status_code: Optional[int] = None) -> None:
        super().__init__(message)
        self.status_code = status_code


@dataclass(frozen=True)
class DiscordClient:
    bot_token: str
    base_url: str = "https://discord.com/api/v10"

    def _headers(self) -> dict[str, str]:
        return {"Authorization": f"Bot {self.bot_token}"}

    def _client(self) -> httpx.AsyncClient:
        timeout = httpx.Timeout(20.0, connect=5.0)
        return httpx.AsyncClient(
            base_url=self.base_url,
            headers=self._headers(),
            timeout=timeout,
            trust_env=False,
        )

    async def get_current_user(self) -> dict:
        async with self._client() as client:
            resp = await client.get("/users/@me")
            if resp.status_code >= 400:
                raise DiscordApiError(f"Discord /users/@me failed ({resp.status_code}): {resp.text}", status_code=resp.status_code)
            return resp.json()

    async def get_guild(self, guild_id: int) -> dict:
        async with self._client() as client:
            resp = await client.get(f"/guilds/{guild_id}")
            if resp.status_code >= 400:
                raise DiscordApiError(
                    f"Discord GET /guilds/{guild_id} failed ({resp.status_code}): {resp.text}",
                    status_code=resp.status_code,
                )
            return resp.json()

    async def add_member_role(self, *, guild_id: int, user_id: int, role_id: int) -> None:
        async with self._client() as client:
            resp = await client.put(f"/guilds/{guild_id}/members/{user_id}/roles/{role_id}")
            if resp.status_code not in (204, 201, 200):
                raise DiscordApiError(
                    f"Discord PUT member role failed ({resp.status_code}): {resp.text}",
                    status_code=resp.status_code,
                )

    async def remove_member_role(self, *, guild_id: int, user_id: int, role_id: int) -> None:
        async with self._client() as client:
            resp = await client.delete(f"/guilds/{guild_id}/members/{user_id}/roles/{role_id}")
            if resp.status_code not in (204, 200):
                raise DiscordApiError(
                    f"Discord DELETE member role failed ({resp.status_code}): {resp.text}",
                    status_code=resp.status_code,
                )

    async def get_guild_roles(self, *, guild_id: int) -> list[dict]:
        async with self._client() as client:
            resp = await client.get(f"/guilds/{guild_id}/roles")
            if resp.status_code >= 400:
                raise DiscordApiError(
                    f"Discord GET /guilds/{guild_id}/roles failed ({resp.status_code}): {resp.text}",
                    status_code=resp.status_code,
                )
            return resp.json()
