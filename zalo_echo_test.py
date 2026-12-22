"""Zalo bot echo test. Standalone, does not touch Yui's source.

Setup: pip install requests python-dotenv
.env:  ZALO_BOT_TOKEN=your_token
Run:   python zalo_echo_test.py
"""
import json
import os
import time

import requests
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("ZALO_BOT_TOKEN")
# If nothing ever arrives, try https://bot-api.zaloplatforms.com instead
API_HOST = os.getenv("ZALO_API_HOST", "https://bot-api.zapps.me")
POLL_TIMEOUT = 30


def call_api(method, payload=None):
    url = f"{API_HOST}/bot{BOT_TOKEN}/{method}"
    response = requests.post(url, json=payload or {}, timeout=POLL_TIMEOUT + 10)
    return response.json()


def handle_update(update):
    # Print the raw data so we can see exactly what Zalo sends
    print(json.dumps(update, ensure_ascii=False, indent=2))

    message = update.get("message") or {}
    chat = message.get("chat") or {}
    sender = message.get("from") or {}
    text = message.get("text")
    if not text or not chat.get("id") or sender.get("is_bot"):
        return

    reply = (
        f"Nhận được từ {sender.get('display_name')}\n"
        f"Loại chat: {chat.get('chat_type')}\n"
        f"Nội dung: {text}"
    )
    result = call_api("sendMessage", {"chat_id": chat["id"], "text": reply[:2000]})
    print("sendMessage:", result)


def main():
    if not BOT_TOKEN:
        raise SystemExit("Thiếu ZALO_BOT_TOKEN trong file .env")

    print("getMe:", call_api("getMe"))
    print("Đang chờ tin nhắn... (Ctrl+C để dừng)")

    while True:
        try:
            data = call_api("getUpdates", {"timeout": str(POLL_TIMEOUT)})
            if not data.get("ok"):
                # 408 only means no new message during the polling window
                if data.get("error_code") != 408:
                    print("Lỗi API:", data)
                    time.sleep(3)
                continue

            result = data.get("result") or []
            updates = result if isinstance(result, list) else [result]
            for update in updates:
                handle_update(update)
        except (requests.RequestException, ValueError) as error:
            # Print the type only: the full message may contain the token
            print("Lỗi kết nối:", type(error).__name__)
            time.sleep(3)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nĐã dừng.")
