from __future__ import annotations

import os

import discord


def _required_env(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Missing required env var: {name}")
    return value


DISCORD_BOT_TOKEN = _required_env("DISCORD_BOT_TOKEN")

intents = discord.Intents.none()
intents.guilds = True
intents.members = True  # enable "Server Members Intent" in the portal for best results

client = discord.Client(intents=intents)


@client.event
async def on_ready() -> None:
    user = client.user
    print(f"Logged in as {user} (id={user.id if user else 'unknown'})")
    print("Tip: set TEST_GUILD_ID/TEST_USER_ID/TEST_ROLE_ID to run a one-shot role grant.")

    test_guild_id = os.getenv("TEST_GUILD_ID")
    test_user_id = os.getenv("TEST_USER_ID")
    test_role_id = os.getenv("TEST_ROLE_ID")
    if not (test_guild_id and test_user_id and test_role_id):
        return

    guild = client.get_guild(int(test_guild_id)) or await client.fetch_guild(int(test_guild_id))
    member = await guild.fetch_member(int(test_user_id))
    role = guild.get_role(int(test_role_id))
    if role is None:
        raise RuntimeError("Role not found in guild. Check TEST_ROLE_ID.")

    await member.add_roles(role, reason="Relay dev test")
    print(f"Granted role '{role.name}' to '{member}' in '{guild.name}'.")

    await client.close()


if __name__ == "__main__":
    client.run(DISCORD_BOT_TOKEN)

