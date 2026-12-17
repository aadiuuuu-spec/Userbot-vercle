# Aadi Userbot — Vercel Webhook Edition

This repository is separate from the original Userbot repository.

## Included
- Telegram webhook endpoint at `/api/webhook`
- `/start`, `/help`, `/commands`, `/about`, `/ping`, `/uptime`
- `/flip`, `/roll`, `/calc`, `/stylish`
- MongoDB persistence for user activity, group welcome settings, and personal shayari
- `/setwelcome <text>`, `/welcome`, `/delwelcome` (group admins; bot must be an administrator)
- `/addshayari <text>`, `/shayari` (saved per Telegram user)
- Inline command-category menu

## MongoDB setup
Use the MongoDB connection string you already have from the earlier ZeboraX project as the value of `MONGO_URL`. Do not paste the connection string into chat or commit it to GitHub.

Optional:
- `MONGO_DB_NAME` — database name; defaults to `aadi_userbot`. This keeps this app's collections separate inside the same MongoDB cluster.

The app creates these collections and indexes automatically:
- `users`
- `welcome_settings`
- `shayari`

## Vercel environment variables
- `BOT_TOKEN` — Telegram bot token
- `TELEGRAM_WEBHOOK_SECRET` — random secret, 32+ characters recommended
- `MONGO_URL` — existing MongoDB connection string
- `MONGO_DB_NAME` — optional database name (default: `aadi_userbot`)
- `OWNER_URL` — optional, defaults to `https://t.me/Chocopie_paglu`
- `SUPPORT_URL` — support group URL (defaults to [Aadi X Bots](https://t.me/Aadixbots))

## Deploy
1. Import this repository into Vercel.
2. Add the environment variables above in Vercel Project Settings → Environment Variables.
3. Deploy the project.
4. Set the Telegram webhook to `https://YOUR-VERCEL-DOMAIN/api/webhook` and pass the same secret as Telegram's `secret_token`.

Example (run locally in a terminal after replacing values):
```bash
curl -X POST "https://api.telegram.org/bot$BOT_TOKEN/setWebhook" \
  -d "url=https://YOUR-VERCEL-DOMAIN/api/webhook" \
  -d "secret_token=$TELEGRAM_WEBHOOK_SECRET"
```

## Important limitations
Vercel Functions are request-based and may stop between requests. This project does not keep a persistent Telethon connection and does not run Telegram user-account automation 24/7. OTP/2FA account login is not handled. This is a Telegram bot webhook, not a persistent personal-account userbot. Group welcome requires the bot to be added as an administrator. Database availability depends on a valid, network-accessible MongoDB connection string.


## Owner

[@Chocopie_paglu](https://t.me/Chocopie_paglu)
