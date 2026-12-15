"""
Yui Headless Background Service (Phương án 3 - Nâng cao)
-------------------------------------------------------
- Chạy ngầm trong máy tính khi Papa không bật widget.
- Bắn Windows Toast Notification kèm phát giọng đọc tiếng Nhật.
- [MỚI] Khi Papa CLICK VÀO THÔNG BÁO: Tự động khởi động Desktop Widget (yui_widget.py) lên màn hình!
"""

import sys
import subprocess
import time
import logging
from pathlib import Path
from datetime import datetime
from backend.chat_services import handle_chat, TRIGGER_PREFIX

# Chặn log phụ để terminal sạch sẽ
logging.basicConfig(level=logging.WARNING)
for log_name in ["httpx", "httpx2", "google_genai", "httpcore"]:
    logging.getLogger(log_name).setLevel(logging.WARNING)

from win11toast import toast

from backend.voice.tts import speak_japanese_async
from backend.router import AIRouter
from backend import memory, scheduler

ai_router = AIRouter()

# Đường dẫn file widget
ROOT_DIR = Path(__file__).resolve().parent
WIDGET_PATH = ROOT_DIR / "yui_widget.py"

last_reply_text = ""

def open_desktop_widget(args=None):
    """Callback kích hoạt khi Papa click vào thông báo Toast: Mở widget desktop kèm nội dung vừa thông báo."""
    try:
        print("[Hành động]: Papa đã nhấp vào thông báo -> Đang mở Yui Desktop Widget...")
        # Truyền nội dung last_reply_text làm argument dòng lệnh cho yui_widget.py
        cmd = [sys.executable, str(WIDGET_PATH)]
        if last_reply_text:
            cmd.append(last_reply_text)
            
        subprocess.Popen(cmd, cwd=str(ROOT_DIR))
    except Exception as e:
        print(f"[Lỗi mở Widget]: {e}")


def show_toast_notification(title: str, message: str):
    """Bắn thông báo Windows 10/11 có gắn callback on_click."""
    try:
        toast(
            title=title,
            body=message,
            duration="short",
            on_click=open_desktop_widget  # Gắn sự kiện: click vào là mở widget
        )
    except Exception as e:
        print(f"[Lỗi Toast Notification]: {e}")


def execute_service_event(context_desc: str, title: str = "Yui nhắc Papa nè ♪"):
    global last_reply_text
    print(f"\n[{datetime.now().strftime('%H:%M:%S')}] Kích hoạt Headless Trigger: {context_desc}")
    result = handle_chat(ai_router, f"{TRIGGER_PREFIX}: {context_desc}", is_trigger=True)
    if result.get("is_fallback"):
        return
    cog_data = result["cognitive_data"]
    reply_formatted = result["reply"]

    # Cập nhật câu nói mới nhất vào biến toàn cục
    last_reply_text = reply_formatted

    jp_text = cog_data.get("japanese", "")
    vi_text = cog_data.get("vietnamese", "")
    if not vi_text:
        vi_text = reply_formatted

    toast_title = f"Yui: {jp_text}" if jp_text else title
    show_toast_notification(title=toast_title, message=vi_text)

    # Phát giọng nói tiếng Nhật qua loa
    speak_japanese_async(jp_text, mood=cog_data.get("mood", "happy"))

def run():
    print("=" * 60)
    print("  YUI HEADLESS BACKGROUND SERVICE (CLICK-TO-WIDGET ENABLED)")
    print("  - Nhấn vào thông báo để mở Yui Desktop Widget")
    print("  - Nhấn Ctrl + C để dừng")
    print("=" * 60)

    memory.init_db()

    while True:
        trigger = scheduler.get_due_trigger()
        if trigger:
            execute_service_event(trigger["desc"], title=trigger["title"])
        time.sleep(scheduler.CHECK_INTERVAL_SEC)

if __name__ == "__main__":
    run()