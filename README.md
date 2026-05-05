# telegram-forwarder

A small Telethon-based forwarder that watches a Telegram source chat with your **user account session** and forwards matching messages to another Telegram destination.

This is useful when a normal Telegram bot cannot see or access the source chat, but your logged-in user account can.

## What it does
- logs in through Telegram's user API using Telethon
- watches one source chat
- matches incoming messages against a regex pattern
- optionally requires the message to be forwarded from a GodEye source
- forwards matching messages to a destination chat
- stores a simple `last_forwarded_id` cursor to avoid replaying old messages on restart

## What it requires to operate

### 1) Telegram API credentials
You need Telegram user API credentials from:
- https://my.telegram.org

Specifically:
- `TG_API_ID`
- `TG_API_HASH`

These are **not** bot tokens. They are Telegram API credentials for a user-session client.

### 2) A Telegram user account session
This program signs in as a real Telegram user through Telethon.

On first run it will prompt for:
- phone number
- Telegram login code
- 2FA password, if enabled

After login, Telethon saves a persistent session file under:
- `./sessions/`

That session file is sensitive. Treat it like a credential.

### 3) A source chat the user account can actually access
The logged-in Telegram user must already be able to read the source group/channel.

`SOURCE_CHAT` can be:
- a numeric peer id, for example `-1003810227074`
- an exact chat title
- an `@username` if the source has one

Numeric peer id is the safest option because titles and usernames can change.

### 4) A destination chat the user account can resolve
`DEST_CHAT` can be:
- an `@username`
- a numeric peer id
- another resolvable Telegram entity

The logged-in user session must be able to resolve and message that destination.

## Install
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Then fill in `.env`.

## Environment variables

### Required
- `TG_API_ID`
- `TG_API_HASH`
- `SOURCE_CHAT`
- `DEST_CHAT`

### Optional
- `SESSION_NAME` — default: `kai_forwarder`
- `MATCH_CASE_INSENSITIVE` — default: `1`
- `FORWARD_ONLY_IF_GODEYE` — default: `0`
- `SIGNAL_PATTERN` — default: `\bCONSENSUS SIGNAL\b`

## Example `.env`
```env
TG_API_ID=12345678
TG_API_HASH=your_api_hash_here
SOURCE_CHAT=-1003810227074
DEST_CHAT=@your_destination
SESSION_NAME=my_forwarder
MATCH_CASE_INSENSITIVE=1
FORWARD_ONLY_IF_GODEYE=0
SIGNAL_PATTERN=\bCONSENSUS SIGNAL\b
```

## How it works
1. Starts a Telethon user client
2. Resolves the source chat from your config
3. Initializes a cursor to the latest source message on first run
4. Listens for new incoming messages
5. Checks whether the source chat matches `SOURCE_CHAT`
6. Checks whether message text matches `SIGNAL_PATTERN`
7. Optionally requires a GodEye-style forwarded origin
8. Forwards the original message to `DEST_CHAT`
9. Saves `last_forwarded_id` in `state.json`

## Run
```bash
set -a
source .env
set +a
python forward_signals.py
```

Or with the virtualenv python:
```bash
./venv/bin/python forward_signals.py
```

## systemd
An example unit file is included:
- `telegram-signal-forwarder.service`

Before enabling it, review:
- repo path
- `.env` path
- python path
- service user

This file is an operational example, not a universal drop-in.

## Operational notes
- This is a **user-session forwarder**, not a bot-based forwarder
- Session files under `sessions/` must never be committed
- `state.json` is runtime state and should not be committed either
- Using a numeric `SOURCE_CHAT` is more reliable than a title match
- The destination must be resolvable from the logged-in user session
- A private group/channel that your user cannot access will never forward, no matter how good the code is

## Security
- Never commit `.env`
- Never commit `sessions/`
- Never commit Telegram session artifacts or login data
- Treat `TG_API_HASH` and saved session files as credentials

## Files
- `forward_signals.py` — the forwarder
- `.env.example` — config template
- `requirements.txt` — Python dependency list
- `telegram-signal-forwarder.service` — example systemd unit

## License
MIT
