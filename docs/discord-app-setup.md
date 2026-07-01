# Discord App + Bot setup (Relay)

This doc walks you through creating the Discord **Application** + **Bot** in the Discord Developer Portal, and generating an **invite URL** suitable for a single multi-tenant bot.

## 1) Create the Application

1. Go to the **Discord Developer Portal** → **Applications** → **New Application**
2. **Name**: `Relay` (or `Relay (Dev)` for your test instance)
3. Open the application and fill in:
   - **Description**: “Payment-provider-agnostic entitlement orchestration for communities (Discord roles based on subscription state).”
   - **App Icon**: optional (you can add later)

## 2) Create the Bot user

1. Left sidebar → **Bot** → **Add Bot**
2. Under **Bot** settings:
   - **Public Bot**: OFF (recommended until you’re ready to onboard others)
   - **Require OAuth2 Code Grant**: OFF (typical for bot invites)
   - **Reset Token** → copy the token once (store as `DISCORD_BOT_TOKEN`)

### Privileged Gateway Intents

For Phase 1 role assignment/revocation:
- **Server Members Intent**: ON (recommended for member lookup/caching consistency)
- **Message Content Intent**: OFF (not needed)
- **Presence Intent**: OFF (not needed)

## 3) OAuth2 settings (two separate things)

### A) Bot invite (to join guilds)

1. Left sidebar → **OAuth2** → **URL Generator**
2. **Scopes**:
   - `bot`
   - `applications.commands` (optional, but recommended if you plan to use slash commands)
3. **Bot Permissions** (minimum viable):
   - `Manage Roles`

Notes:
- The bot can only manage roles **below the bot’s highest role** in the guild role hierarchy.
- Avoid requesting `Administrator` unless you truly need it.

Copy the generated URL and use it to invite the bot to your test server.

### B) User login for the dashboard (Discord OAuth)

If you’re building the admin dashboard with Discord login:

1. Left sidebar → **OAuth2** → **General**
2. Add **Redirects** for your frontend, e.g.
   - `http://localhost:3000/api/auth/callback/discord` (if you use NextAuth)
   - or whatever your chosen auth library requires
3. You’ll use OAuth scopes like:
   - `identify`
   - `guilds` (to list guilds the user can manage during “connect server”)

## 4) Basic verification checklist (dev guild)

In your test Discord server:
1. Create a role like `Relay Premium`
2. Ensure your bot’s role is **above** `Relay Premium`
3. Invite the bot using the URL from step 3A

At this point you’re ready to run a tiny bot locally to prove it can add/remove roles.

## 5) Secrets you’ll need

- `DISCORD_BOT_TOKEN` (Bot token)
- `DISCORD_CLIENT_ID` (Application → General Information → Application ID)
- `DISCORD_CLIENT_SECRET` (OAuth2 → General → Client Secret, if using user OAuth)
- `DISCORD_REDIRECT_URI` (for user OAuth; varies by frontend/auth library)

