#!/usr/bin/env python3
import argparse
import asyncio
import datetime
import os
import sys
from telethon import TelegramClient, events

API_ID = int(os.environ.get("TG_API_ID", "39822679"))
API_HASH = os.environ.get("TG_API_HASH", "d92c74ba6d628eb6ef0346859cbd9035")
SESSION_PATH = os.environ.get("TG_SESSION", "/mnt/backup-1tb/telegram_monitor/hyvoai")
OUT_MD = os.environ.get("TG_OUT_MD", "/mnt/backup-1tb/palacio-da-memoria/motog20/Telegram-Feed.md")
GROUP_FILTER = os.environ.get("TG_GROUP_FILTER", "moto g20,java,motog20").lower().split(",")


def append_md(chat_title: str, sender_name: str, text: str) -> None:
    os.makedirs(os.path.dirname(OUT_MD), exist_ok=True)
    if not os.path.exists(OUT_MD):
        with open(OUT_MD, "w", encoding="utf-8") as f:
            f.write("# Telegram Feed — Moto G20 (java)\n\n")
    ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    clean = text.strip().replace("\r\n", "\n")
    entry = f"### [{ts}] {chat_title} — {sender_name}\n{clean}\n\n---\n\n"
    with open(OUT_MD, "a", encoding="utf-8") as f:
        f.write(entry)


async def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--list", action="store_true", help="List dialogs and IDs")
    parser.add_argument("--chat-ids", default="", help="Comma-separated chat IDs to monitor")
    args = parser.parse_args()

    client = TelegramClient(SESSION_PATH, API_ID, API_HASH)
    await client.start()

    if args.list:
        async for d in client.iter_dialogs():
            if d.is_group or d.is_channel:
                print(f"{d.id} | {d.name}")
        await client.disconnect()
        return

    target_ids = set()
    if args.chat_ids.strip():
        for x in args.chat_ids.split(","):
            if x.strip():
                target_ids.add(int(x.strip()))
    else:
        async for d in client.iter_dialogs():
            if (d.is_group or d.is_channel) and any(k.strip() in d.name.lower() for k in GROUP_FILTER if k.strip()):
                target_ids.add(d.id)
                print(f"[MONITORANDO] {d.id} | {d.name}", flush=True)

    if not target_ids:
        print("Nenhum grupo encontrado com o filtro. Rode com --list para ver os IDs.", file=sys.stderr)
        await client.disconnect()
        return

    @client.on(events.NewMessage(chats=list(target_ids)))
    async def handler(event):
        if not event.raw_text:
            return
        chat = await event.get_chat()
        sender = await event.get_sender()
        chat_title = getattr(chat, "title", str(event.chat_id))
        sender_name = (
            getattr(sender, "username", None)
            or " ".join(filter(None, [getattr(sender, "first_name", ""), getattr(sender, "last_name", "")]))
            or "unknown"
        )
        append_md(chat_title, sender_name, event.raw_text)
        print(f"[SAVED] {chat_title} / {sender_name}: {event.raw_text[:80]}", flush=True)

    print(f"Escutando {len(target_ids)} grupo(s) -> {OUT_MD}", flush=True)
    await client.run_until_disconnected()


if __name__ == "__main__":
    asyncio.run(main())
