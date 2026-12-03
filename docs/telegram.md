# Telegram integration (development and webhook modes)

UnifiedDesk uses the Telegram Bot HTTP API through a channel adapter. The bot token is read from environment settings and must never be committed.

## 1. Create and configure a bot

1. In Telegram, open @BotFather and create a bot with /newbot.
2. Copy the bot token.
3. Add these values to the repository-root .env file (not .env.example):

```dotenv
TELEGRAM_BOT_TOKEN=your-bot-token
TELEGRAM_WEBHOOK_SECRET=replace-with-a-long-random-secret
```

4. Restart the API after changing .env.
5. Send /start and then a text message to the bot from your Telegram account. A bot cannot initiate a private conversation before the user contacts it.

## 2. Local development with long polling

Long polling is the simplest way to test from a local machine because it does not require a public HTTPS URL.

1. Ensure the API is running on http://127.0.0.1:8000.
2. Remove any webhook previously configured for this bot. Telegram does not allow getUpdates while a webhook is active. Use the Bot API deleteWebhook method.
3. In a second terminal, from the backend directory, activate the virtual environment and run:

```powershell
python -m scripts.telegram_poll
```

4. Send a Telegram message to your bot. It should create or reopen a Telegram conversation and appear in the UnifiedDesk inbox over WebSocket.
5. Reply from the UnifiedDesk composer. The reply is sent through Telegram's sendMessage API.

The polling runner forwards updates to the API's secret-validated webhook handler. This keeps database writes and WebSocket broadcasts inside the API process.

## 3. Webhook mode (public HTTPS deployment)

For deployment, expose the API through HTTPS and configure Telegram's webhook URL:

```text
https://YOUR_PUBLIC_HOST/api/v1/webhooks/telegram
```

Call Telegram's setWebhook method with that URL and set secret_token to the exact value of TELEGRAM_WEBHOOK_SECRET. Telegram will send that value in the X-Telegram-Bot-Api-Secret-Token header. The API rejects webhook requests when the token is missing or does not match.

Do not run long polling and webhook delivery at the same time. To switch back to local polling, call Telegram's deleteWebhook method first.

## Supported behavior and current limits

- Inbound text messages and captions are supported.
- Telegram chat IDs are stored in the customer's channel_identities JSON field; provider message IDs are stored for inbound/outbound deduplication and traceability.
- A customer has one active Telegram conversation at a time. A new message reuses an open/pending conversation or creates a new one after the previous conversation was resolved.
- Duplicate Telegram updates are ignored using the provider message ID.
- Media download, edits, reactions, groups, delivery receipts, and retry/outbox processing are not implemented in this milestone.