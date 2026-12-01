# Aadi Userbot — Vercel Webhook Edition

This repository contains a serverless Telegram **bot** webhook edition. It is separate from the original Userbot repository.

## Included
- Telegram webhook endpoint at `/api/webhook`
- `/start`, `/help`, `/commands`, `/about`, `/ping`, `/uptime`
- `/flip`, `/roll`, `/calc`, `/stylish`
- Inline command-category menu

## Important limitations
Vercel Functions are request-based and may stop between requests. This project does not keep a persistent Telethon connection and does not run Telegram user-account automation 24/7. OTP/2FA account login is intentionally not handled by this webhook. Persistent storage/admin pool management also needs an external database before it can be enabled.

## Vercel environment variables
- `BOT_TOKEN` — Telegram bot token
- `TELEGRAM_WEBHOOK_SECRET` — random secret, 32+ characters recommended
- `OWNER_URL` — optional, defaults to `https://t.me/II_YUTA_II`
- `SUPPORT_URL` — optional support group URL

## Deploy
1. Import this repository into Vercel.
2. Add the environment variables above.
3. Deploy the project.
4. Set the Telegram webhook to `https://YOUR-VERCEL-DOMAIN/api/webhook` and pass the same secret as Telegram's `secret_token`.

Example (run locally in a terminal after replacing values):
```bash
curl -X POST "https://api.telegram.org/bot$BOT_TOKEN/setWebhook" \
  -d "url=https://YOUR-VERCEL-DOMAIN/api/webhook" \
  -d "secret_token=$TELEGRAM_WEBHOOK_SECRET"
```
