#!/usr/bin/env python3
"""Watch a Telegram group for GodEye consensus alerts and forward matching messages.

Uses a Telegram user session via Telethon so it can read groups your account is already in.
Forwarding preserves inline links/buttons better than rebuilding the text manually.
"""
from __future__ import annotations

import json
import os
import re
from pathlib import Path

from telethon import TelegramClient, events, utils

SESSION_DIR = Path(__file__).resolve().parent / "sessions"
SESSION_DIR.mkdir(parents=True, exist_ok=True)
SESSION_PATH = SESSION_DIR / os.getenv("SESSION_NAME", "kai_forwarder")
STATE_PATH = Path(__file__).resolve().parent / "state.json"

API_ID = int(os.environ["TG_API_ID"])
API_HASH = os.environ["TG_API_HASH"]
SOURCE_CHAT = os.environ["SOURCE_CHAT"]
DEST_CHAT = os.environ["DEST_CHAT"]
MATCH_CASE_INSENSITIVE = os.getenv("MATCH_CASE_INSENSITIVE", "1") != "0"
FORWARD_ONLY_IF_GODEYE = os.getenv("FORWARD_ONLY_IF_GODEYE", "0") == "1"
SIGNAL_PATTERN = os.getenv("SIGNAL_PATTERN", r"\bCONSENSUS SIGNAL\b")

flags = re.IGNORECASE if MATCH_CASE_INSENSITIVE else 0
SIGNAL_RE = re.compile(SIGNAL_PATTERN, flags)

client = TelegramClient(str(SESSION_PATH), API_ID, API_HASH)


def load_state() -> dict:
    if not STATE_PATH.exists():
        return {}
    try:
        return json.loads(STATE_PATH.read_text())
    except Exception:
        return {}


def save_state(state: dict) -> None:
    STATE_PATH.write_text(json.dumps(state, indent=2, sort_keys=True))


def get_last_forwarded_id() -> int:
    state = load_state()
    try:
        return int(state.get("last_forwarded_id", 0))
    except Exception:
        return 0


def set_last_forwarded_id(message_id: int) -> None:
    state = load_state()
    state["last_forwarded_id"] = int(message_id)
    save_state(state)


def _peer_matches(event_chat, configured: str) -> bool:
    configured = configured.strip()
    if not configured:
        return False
    if configured.startswith("@"):
        username = getattr(event_chat, "username", None)
        return bool(username and f"@{username}".lower() == configured.lower())
    title = getattr(event_chat, "title", None)
    if title and title.lower() == configured.lower():
        return True
    try:
        configured_id = int(configured)
    except ValueError:
        configured_id = None
    if configured_id is None:
        return False
    candidates = {
        getattr(event_chat, "id", None),
        getattr(event_chat, "chat_id", None),
    }
    try:
        candidates.add(utils.get_peer_id(event_chat))
    except Exception:
        pass
    return any(candidate is not None and int(candidate) == configured_id for candidate in candidates)


def _is_godeye_sender(event) -> bool:
    sender = getattr(event.message, "fwd_from", None)
    if sender is None:
        return False
    name = getattr(sender, "from_name", None) or ""
    return "godeye" in name.lower()


def _should_forward_text(text: str) -> bool:
    return bool(text and SIGNAL_RE.search(text))


async def _forward_message(message, source_label: str) -> None:
    last_forwarded_id = get_last_forwarded_id()
    if int(message.id) <= last_forwarded_id:
        return
    dest = await client.get_entity(DEST_CHAT)
    await client.forward_messages(dest, message)
    set_last_forwarded_id(int(message.id))
    print(f"Forwarded signal message {message.id} from {source_label}")


@client.on(events.NewMessage(incoming=True))
async def handler(event):
    chat = await event.get_chat()
    if not _peer_matches(chat, SOURCE_CHAT):
        return

    text = event.raw_text or ""
    if not _should_forward_text(text):
        return

    if FORWARD_ONLY_IF_GODEYE and not _is_godeye_sender(event):
        return

    await _forward_message(event.message, getattr(chat, 'title', getattr(chat, 'id', 'unknown')))


async def initialize_cursor() -> None:
    dialogs = await client.get_dialogs(limit=300)
    source = None
    for dialog in dialogs:
        try:
            if _peer_matches(dialog.entity, SOURCE_CHAT):
                source = dialog.entity
                break
        except Exception:
            continue
    if source is None:
        return

    last_forwarded_id = get_last_forwarded_id()
    if last_forwarded_id > 0:
        return

    latest = await client.get_messages(source, limit=1)
    if latest and latest[0] is not None:
        set_last_forwarded_id(int(latest[0].id))
        print(f"Initialized cursor at source message {latest[0].id}")


async def main():
    await client.start()
    me = await client.get_me()
    print(f"Listening as {getattr(me, 'username', None) or me.id}")
    print(f"Source chat: {SOURCE_CHAT}")
    print(f"Destination: {DEST_CHAT}")
    print(f"Pattern: {SIGNAL_RE.pattern}")
    await initialize_cursor()
    await client.run_until_disconnected()


if __name__ == "__main__":
    with client:
        client.loop.run_until_complete(main())
