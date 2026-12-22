"""
Memory - Quản lý Ký ức và Ngữ cảnh Động cho Yui.
"""

import sqlite3
import re
from pathlib import Path
from datetime import datetime
from typing import List, Optional
from contextlib import contextmanager

from .providers.base import ChatMessage

DB_PATH = Path(__file__).resolve().parent.parent / "yui.db"
IGNORED_WORDS = {"papa", "yui", "đang", "của", "với", "rất", "cho", "khi", "này", "những", "một", "được", "không", "vẫn", "sẽ", "thích"}

@contextmanager
def _db():
    conn = sqlite3.connect(DB_PATH)
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()

def init_db():
    with _db() as conn:
        conn.execute("PRAGMA journal_mode = WAL")
        conn.execute("""
            CREATE TABLE IF NOT EXISTS conversation_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS user_facts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                content TEXT NOT NULL UNIQUE,
                created_at TEXT NOT NULL
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS trigger_log (
                key TEXT PRIMARY KEY,
                created_at TEXT NOT NULL
            )
        """)


        conn.execute("""
            CREATE TABLE IF NOT EXISTS emotional_state (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                current_mood TEXT NOT NULL,
                inertia_level INTEGER NOT NULL,
                last_reason TEXT,
                updated_at TEXT NOT NULL
            )
        """)

        conn.execute("""
            INSERT OR IGNORE INTO emotional_state (id, current_mood, inertia_level, last_reason, updated_at)
            VALUES (1, 'happy', 0, 'Khởi tạo hệ thống', datetime('now'))
        """)


def log_message(role: str, content: str):
    with _db() as conn:
        conn.execute(
            "INSERT INTO conversation_log (timestamp, role, content) VALUES (?, ?, ?)",
            (datetime.now().isoformat(), role, content),
        )

def get_recent_history(limit: int = 20) -> List[ChatMessage]:
    with _db() as conn:
        rows = conn.execute(
            "SELECT role, content FROM conversation_log ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
    rows.reverse()
    return [ChatMessage(role=r, content=c) for r, c in rows]


def add_fact(content: str) -> bool:
    content = content.strip()
    if not content:
        return False
    with _db() as conn:
        cursor = conn.execute(
            "INSERT OR IGNORE INTO user_facts (content, created_at) VALUES (?, ?)",
            (content, datetime.now().isoformat()),
        )
        return cursor.rowcount > 0


def get_all_facts() -> List[str]:
    with _db() as conn:
        rows = conn.execute("SELECT content FROM user_facts ORDER BY id ASC").fetchall()
    return [r[0] for r in rows]

def _keywords(text: str) -> set:
    words = re.findall(r'\w+', text.lower())
    return set(w for w in words if len(w) > 2 and w not in IGNORED_WORDS)

def get_relevant_facts(query_text: Optional[str] = None, max_facts: int = 5) -> List[str]:
    """
    Lọc ký ức thông minh: Ưu tiên các facts có từ khóa liên quan đến câu chat hiện tại.
    Nếu không có query hoặc ít liên quan, lấy các facts mới nhất để tránh làm loãng prompt.
    """
    all_facts = get_all_facts()
    if not all_facts:
        return []
    
    if not query_text:
        return all_facts[-max_facts:]

    q_words = _keywords(query_text)
    relevant = []
    others = []

    for fact in all_facts:
        if _keywords(fact) & q_words:
            relevant.append(fact)
        else:
            others.append(fact)

    # Fact liên quan lên trước (mới nhất đứng đầu); thiếu thì bù bằng fact mới nhất còn lại
    selected = relevant[::-1] + others[::-1]
    return selected[:max_facts]

def build_system_prompt_with_facts(base_persona: str, current_query: Optional[str] = None) -> str:
    now_str = datetime.now().strftime("%A, %d/%m/%Y %H:%M")
    time_block = f"[THÔNG TIN THỜI GIAN THỰC]: {now_str}"

    # Lấy trạng thái tâm trạng có quán tính
    mood_state = get_current_mood_state()
    mood_block = (
        f"[TRẠNG THÁI TÂM LÝ NỘI TÂM CỦA YUI]:\n"
        f"- Tâm trạng hiện tại: {mood_state['mood'].upper()}\n"
        f"- Mức độ quán tính cảm xúc: còn {mood_state['inertia']} lượt đối thoại giữ tâm trạng này."
    )


    facts = get_relevant_facts(current_query)
    facts_block = ""
    if facts:
        facts_list = "\n".join(f"- {f}" for f in facts)
        facts_block = f"\n\n[KÝ ỨC CỦA YUI VỀ PAPA (CHỌN LỌC ĐỘNG)]:\n{facts_list}"

    return f"{base_persona}\n\n{time_block}\n\n{mood_block}{facts_block}"


def get_last_interaction_time() -> datetime | None:
    with _db() as conn:
        row = conn.execute("SELECT timestamp FROM conversation_log ORDER BY id DESC LIMIT 1").fetchone()
    if row and row[0]:
        try:
            return datetime.fromisoformat(row[0])
        except Exception:
            return None
    return None

def claim_trigger(key: str) -> bool:
    """Đánh dấu trigger này đã bắn. True nếu mình là bên đầu tiên, False nếu process khác đã bắn rồi."""
    with _db() as conn:
        cur = conn.execute(
            "INSERT OR IGNORE INTO trigger_log (key, created_at) VALUES (?, ?)",
            (key, datetime.now().isoformat()),
        )
        return cur.rowcount == 1

def get_current_mood_state() -> dict:
    """Lấy tâm trạng hiện tại và số lượt còn duy trì quán tính cảm xúc."""
    with _db() as conn:
        row = conn.execute(
            "SELECT current_mood, inertia_level, last_reason FROM emotional_state WHERE id = 1"
        ).fetchone()
    if row:
        return {"mood": row[0], "inertia": row[1], "reason": row[2]}
    return {"mood": "happy", "inertia": 0, "reason": ""}

def update_emotional_state(new_mood: str, reason: str):
    """
    Cập nhật tâm trạng mới. Nếu rơi vào trạng thái dỗi (pouting) hoặc lo lắng (worried),
    duy trì quán tính trong ít nhất 2 lượt trò chuyện tiếp theo.
    """
    state = get_current_mood_state()
    current_mood = state["mood"]
    inertia = state["inertia"]

    # Nếu đang trong trạng thái dỗi/lo lắng và còn quán tính (> 0)
    # mà câu mới chưa có tác động mạnh, tiếp tục duy trì trạng thái cũ

    if inertia > 0 and new_mood == "happy" and current_mood in ("pouting", "worried"):
        inertia -= 1
        final_mood = current_mood  # Giữ nguyên tâm trạng cũ
    else:
        # Nếu vừa chuyển sang dỗi/lo lắng, thiết lập quán tính 2 lượt chat
        if new_mood in ("pouting","worried"):
            inertia = 2  # Duy trì quán tính trong 2 lượt tiếp theo
        else:
            inertia = 0  # Reset quán tính nếu tâm trạng bình thường
        final_mood = new_mood

    with _db() as conn:
        conn.execute("""
            UPDATE emotional_state 
            SET current_mood = ?, inertia_level = ?, last_reason = ?, updated_at = ?
            WHERE id = 1
        """, (final_mood, inertia, reason, datetime.now().isoformat()))
    return final_mood

def get_last_session_context() -> str | None:
    """
    Lay tin nhan cuoi cung cua phien truoc (neu da cach hien tai tren 6 tieng)
    de tao su lien ket mach hoi thoai tu nhien khi bat dau ngay moi.
    """
    with _db() as conn:
        # Lay tin nhan gan nhat cua user
        row = conn.execute(
            "SELECT timestamp, content FROM conversation_log WHERE role = 'user' ORDER BY id DESC LIMIT 1"
        ).fetchone()

    if not row or not row[0]:
        return None

    try:
        last_time = datetime.fromisoformat(row[0])
        now = datetime.now()
        # Neu cuoc tro chuyen cu cach hien tai it nhat 6 tieng (vi du: tu toi hom truoc toi sang nay)
        if (now - last_time).total_seconds() >= 6 * 3600:
            return row[1].strip()
    except Exception:
        return None

    return None