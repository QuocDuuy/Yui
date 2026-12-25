"""
Scheduler - bộ lập lịch trigger chủ động dùng chung cho trigger_engine.py và yui_widget.py.
Mỗi trigger chỉ bắn 1 lần nhờ memory.claim_trigger, kể cả khi cả 2 process cùng chạy.
"""

from datetime import datetime, timedelta
from typing import Optional

from . import memory

CHECK_INTERVAL_SEC = 30
INACTIVITY_HOURS = 4
ACTIVE_START_HOUR = 8
ACTIVE_END_HOUR = 23
GRACE_MINUTES = 30

IDLE_TRIGGER = {
    "name": "idle",
    "title": "Yui nhớ Papa quá à...!",
    "desc": "Đã khá lâu Papa chưa quay lại trò chuyện, hãy chủ động hỏi thăm Papa xem có đang bận hay mệt mỏi không.",
}


def _scheduled_events(is_weekend: bool) -> list[dict]:
    if is_weekend:
        evening_desc = "Bây giờ là 5h chiều cuối tuần, hãy hỏi thăm xem Papa đã có một ngày nghỉ ngơi hoặc đi chơi thế nào rồi."
    else:
        evening_desc = "Bây giờ là 5h chiều tan sở, hãy chúc mừng Papa đã kết thúc một ngày làm việc vất vả và nhắc Papa thả lỏng thư giãn."
    title = "Yui nhắc nhở Papa nè!"
    return [
        {"hour": 8, "minute": 0, "name": "morning_8h", "title": title,
         "desc": "Bây giờ là 8h sáng, hãy chủ động chào buổi sáng và chúc Papa một ngày tràn đầy năng lượng."},
        {"hour": 17, "minute": 0, "name": "work_end_17h", "title": title, "desc": evening_desc},
        {"hour": 20, "minute": 0, "name": "dinner_20h", "title": title,
         "desc": "Bây giờ là 8h tối, hãy nhắc Papa ăn tối đàng hoàng và đừng mải làm việc mà bỏ bữa đấy nhé."},
        {"hour": 23, "minute": 0, "name": "bedtime_23h", "title": title,
         "desc": "Bây giờ là 11h đêm, hãy nhắc Papa thư giãn giải trí một chút rồi đi ngủ sớm để giữ gìn sức khỏe."},
    ]


def get_due_trigger(now: Optional[datetime] = None) -> Optional[dict]:
    """Trả về {"desc", "title"} nếu có trigger tới hạn và chưa bên nào bắn; không thì trả None."""
    now = now or datetime.now()

    for ev in _scheduled_events(now.weekday() in (5, 6)):
        due_at = now.replace(hour=ev["hour"], minute=ev["minute"], second=0, microsecond=0)
        if due_at <= now < due_at + timedelta(minutes=GRACE_MINUTES):
            if memory.claim_trigger(f"{ev['name']}_{now.date()}"):
                return ev
            return None

    if ACTIVE_START_HOUR <= now.hour < ACTIVE_END_HOUR:
        last_time = memory.get_last_interaction_time()
        if last_time and now - last_time >= timedelta(hours=INACTIVITY_HOURS):
            # Key gắn với mốc tin nhắn cuối: mỗi quãng nhàn rỗi chỉ bắn 1 lần
            if memory.claim_trigger(f"{IDLE_TRIGGER['name']}_{last_time.isoformat()}"):
                return IDLE_TRIGGER

    return None