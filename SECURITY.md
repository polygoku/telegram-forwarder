# Security Notes

## Sensitive files
Do not commit any of these:
- `.env`
- `sessions/`
- `*.session`
- `state.json`

## Sensitive credentials
Treat these as secrets:
- `TG_API_HASH`
- Telethon session files
- any phone/login artifacts tied to the Telegram account

## User-session risk
This project logs in as a real Telegram user, not a bot.
That means session theft is account-risking.

## Deployment advice
- run under a dedicated environment you control
- restrict filesystem access to the service user
- avoid sharing the host with untrusted workloads
