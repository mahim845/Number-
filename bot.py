import os
import re
import html
import time
import sqlite3
import threading
from datetime import datetime
from zoneinfo import ZoneInfo

import requests
import telebot
from telebot import types
from flask import Flask, jsonify

# =====================================================
# BLACK MATRIX TRIBUNAL - CONFIGURATION
# =====================================================
BOT_TOKEN = os.environ.get("BOT_TOKEN", "9066168112:AAFXQOmka1lhaqbC9HtvzZyXNUnyzumuuY8")
ADMIN_ID = 7276206449

API_URL = "https://gajarbotol.site/apis/unknown.php"
API_TIMEOUT = 15

DEFAULT_CHANNEL = "@bmt_coder_team"
DEFAULT_CHANNEL_LINK = "https://t.me/bmt_coder_team"
SUPPORT_ADMIN = "@Unkonwn_BMT"

DATABASE = os.environ.get("DATABASE_PATH", "bmt_database.db")
TIMEZONE = ZoneInfo("Asia/Dhaka")
DEFAULT_DAILY_LIMIT = 50

# =====================================================
# BOT & HTTP SESSION SETUP
# =====================================================
bot = telebot.TeleBot(
    BOT_TOKEN,
    threaded=True,
    num_threads=8,
    parse_mode="HTML"
)

db_lock = threading.RLock()
session = requests.Session()
session.headers.update({
    "User-Agent": "Mozilla/5.0 (BMT-Tribunal-System/4.5)"
})

# =====================================================
# NATIVE COLORED BUTTON HELPER (TELEGRAM BOT API 7.11+)
# =====================================================
# Supported Styles: "primary" (Blue), "success" (Green), "danger" (Red)

def make_inline_btn(text, callback_data=None, url=None, style=None):
    """Creates an InlineKeyboardButton with native Telegram color styling."""
    kwargs = {}
    if callback_data:
        kwargs["callback_data"] = callback_data
    if url:
        kwargs["url"] = url

    try:
        if style:
            return types.InlineKeyboardButton(text=text, style=style, **kwargs)
        return types.InlineKeyboardButton(text=text, **kwargs)
    except TypeError:
        btn = types.InlineKeyboardButton(text=text, **kwargs)
        if style:
            setattr(btn, "style", style)
        return btn


def make_reply_btn(text, style=None):
    """Creates a ReplyKeyboardButton with native Telegram color styling."""
    try:
        if style:
            return types.KeyboardButton(text=text, style=style)
        return types.KeyboardButton(text=text)
    except TypeError:
        btn = types.KeyboardButton(text=text)
        if style:
            setattr(btn, "style", style)
        return btn


# =====================================================
# ULTRA-PREMIUM CYBER UI & STYLING ENGINE
# =====================================================
class Theme:
    TOP = "╔═════════════════════════════╗"
    MID = "╠═════════════════════════════╣"
    BOT = "╚═════════════════════════════╝"
    LINE = "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    DOT = "◈ ▰▱▰▱▰▱▰▱▰▱▰▱▰▱▰ ◈"
    BRAND = "𝐁𝐋𝐀𝐂𝐊 𝐌𝐀𝐓𝐑𝐈𝐗 𝐓𝐑𝐈𝐁𝐔𝐍𝐀𝐋"
    FOOTER = (
        f"\n{DOT}\n"
        "⚡ <b>𝐏𝐎𝐖𝐄𝐑𝐄𝐃 𝐁𝐘 𝐁𝐌𝐓 𝐈𝐍𝐓𝐄𝐋𝐋𝐈𝐆𝐄𝐍𝐂𝐄</b> 🦅"
    )

    @staticmethod
    def header(title):
        return (
            f"{Theme.TOP}\n"
            f"║ 💠 <b>{title}</b> 💠\n"
            f"{Theme.BOT}\n"
        )

    @staticmethod
    def box(title, lines):
        body = "\n".join(lines)
        return (
            f"{Theme.TOP}\n"
            f"║ 💠 <b>{title}</b>\n"
            f"{Theme.MID}\n"
            f"{body}\n"
            f"{Theme.BOT}"
        )


def now():
    return datetime.now(TIMEZONE)


def timestamp():
    return now().strftime("%Y-%m-%d %H:%M:%S")


def safe(value):
    return html.escape(str(value))


# =====================================================
# ZERO-DATA-LOSS DATABASE & AUTO-MIGRATION
# =====================================================
def connect_db():
    conn = sqlite3.connect(DATABASE, timeout=20, check_same_thread=False)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=NORMAL")
    conn.execute("PRAGMA busy_timeout=20000")
    return conn


def init_db():
    """
    Safely initializes and migrates existing SQLite tables
    without deleting or losing any existing user records.
    """
    with db_lock:
        conn = connect_db()
        c = conn.cursor()

        c.execute("""
            CREATE TABLE IF NOT EXISTS users(
                user_id INTEGER PRIMARY KEY,
                first_name TEXT,
                username TEXT,
                join_date TEXT,
                is_banned INTEGER DEFAULT 0
            )
        """)

        c.execute("""
            CREATE TABLE IF NOT EXISTS admins(
                user_id INTEGER PRIMARY KEY
            )
        """)

        c.execute("""
            CREATE TABLE IF NOT EXISTS search_history(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                number TEXT,
                timestamp TEXT
            )
        """)

        c.execute("""
            CREATE TABLE IF NOT EXISTS usage(
                user_id INTEGER,
                search_date TEXT,
                total INTEGER DEFAULT 0,
                PRIMARY KEY(user_id, search_date)
            )
        """)

        c.execute("""
            CREATE TABLE IF NOT EXISTS settings(
                key TEXT PRIMARY KEY,
                value TEXT
            )
        """)

        c.execute("""
            CREATE TABLE IF NOT EXISTS force_channels(
                chat_id TEXT PRIMARY KEY,
                title TEXT,
                invite_link TEXT,
                added_date TEXT
            )
        """)

        # Non-destructive column upgrades
        existing_user_cols = [
            row[1] for row in c.execute("PRAGMA table_info(users)").fetchall()
        ]
        if "is_vip" not in existing_user_cols:
            c.execute("ALTER TABLE users ADD COLUMN is_vip INTEGER DEFAULT 0")
        if "last_active" not in existing_user_cols:
            c.execute("ALTER TABLE users ADD COLUMN last_active TEXT")
        if "bonus_credits" not in existing_user_cols:
            c.execute("ALTER TABLE users ADD COLUMN bonus_credits INTEGER DEFAULT 0")

        existing_hist_cols = [
            row[1] for row in c.execute("PRAGMA table_info(search_history)").fetchall()
        ]
        if "carrier" not in existing_hist_cols:
            c.execute("ALTER TABLE search_history ADD COLUMN carrier TEXT DEFAULT 'N/A'")

        c.execute("INSERT OR IGNORE INTO admins(user_id) VALUES(?)", (ADMIN_ID,))
        c.execute(
            "INSERT OR IGNORE INTO settings(key, value) VALUES('daily_limit', ?)",
            (str(DEFAULT_DAILY_LIMIT),)
        )
        c.execute(
            "INSERT OR IGNORE INTO settings(key, value) VALUES('maintenance', '0')"
        )
        c.execute(
            "INSERT OR IGNORE INTO settings(key, value) VALUES('force_join_enabled', '1')"
        )

        # Seed default channel only once if never seeded before
        seeded = c.execute("SELECT value FROM settings WHERE key='channels_seeded'").fetchone()
        if not seeded and DEFAULT_CHANNEL:
            c.execute("""
                INSERT OR IGNORE INTO force_channels(chat_id, title, invite_link, added_date)
                VALUES(?,?,?,?)
            """, (DEFAULT_CHANNEL, "BMT OFFICIAL CHANNEL", DEFAULT_CHANNEL_LINK, timestamp()))
            c.execute("INSERT OR REPLACE INTO settings(key, value) VALUES('channels_seeded', '1')")

        conn.commit()
        conn.close()


init_db()

# =====================================================
# FLASK KEEP-ALIVE SERVER
# =====================================================
app = Flask(__name__)


@app.route("/")
def home():
    return jsonify({
        "status": "online",
        "project": "BLACK MATRIX TRIBUNAL",
        "version": "4.5-FIXED-PREMIUM",
        "maintenance": is_maintenance(),
        "message": "BMT Cyber Server Online"
    })


@app.route("/health")
def health():
    return jsonify({
        "status": "healthy",
        "timestamp": timestamp()
    })


def run_flask():
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port, debug=False, use_reloader=False)


# =====================================================
# DATABASE & SETTINGS HELPERS
# =====================================================
def get_setting(key, default=""):
    with db_lock:
        conn = connect_db()
        row = conn.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
        conn.close()
        return str(row[0]).strip() if (row and row[0] is not None) else str(default)


def set_setting(key, value):
    with db_lock:
        conn = connect_db()
        conn.execute(
            "INSERT OR REPLACE INTO settings(key, value) VALUES(?,?)",
            (str(key), str(value).strip())
        )
        conn.commit()
        conn.close()


def get_daily_limit():
    try:
        return int(get_setting("daily_limit", DEFAULT_DAILY_LIMIT))
    except ValueError:
        return DEFAULT_DAILY_LIMIT


def is_maintenance():
    return get_setting("maintenance", "0") == "1"


def is_force_join_enabled():
    return get_setting("force_join_enabled", "1") == "1"


def get_force_channels():
    with db_lock:
        conn = connect_db()
        rows = conn.execute(
            "SELECT chat_id, title, invite_link FROM force_channels"
        ).fetchall()
        conn.close()
        return rows


def add_force_channel(chat_id, title, invite_link):
    with db_lock:
        conn = connect_db()
        conn.execute("""
            INSERT OR REPLACE INTO force_channels(chat_id, title, invite_link, added_date)
            VALUES(?,?,?,?)
        """, (str(chat_id), title, invite_link, timestamp()))
        conn.commit()
        conn.close()


def remove_force_channel(chat_id):
    with db_lock:
        conn = connect_db()
        cur = conn.execute("DELETE FROM force_channels WHERE chat_id=?", (str(chat_id),))
        deleted = cur.rowcount
        conn.commit()
        conn.close()
        return deleted > 0


def add_user(user):
    with db_lock:
        conn = connect_db()
        now_str = timestamp()
        conn.execute("""
            INSERT OR IGNORE INTO users (user_id, first_name, username, join_date, last_active)
            VALUES(?,?,?,?,?)
        """, (
            user.id,
            user.first_name or "User",
            user.username or "N/A",
            now_str,
            now_str
        ))
        conn.execute("""
            UPDATE users
            SET first_name=?, username=?, last_active=?
            WHERE user_id=?
        """, (
            user.first_name or "User",
            user.username or "N/A",
            now_str,
            user.id
        ))
        conn.commit()
        conn.close()


def is_admin(uid):
    if uid == ADMIN_ID:
        return True
    with db_lock:
        conn = connect_db()
        row = conn.execute("SELECT 1 FROM admins WHERE user_id=?", (uid,)).fetchone()
        conn.close()
        return row is not None


def is_vip(uid):
    with db_lock:
        conn = connect_db()
        row = conn.execute("SELECT is_vip FROM users WHERE user_id=?", (uid,)).fetchone()
        conn.close()
        return bool(row and row[0] == 1)


def is_banned(uid):
    if is_admin(uid):
        return False
    with db_lock:
        conn = connect_db()
        row = conn.execute("SELECT is_banned FROM users WHERE user_id=?", (uid,)).fetchone()
        conn.close()
        return bool(row and row[0] == 1)


def get_bonus_credits(uid):
    with db_lock:
        conn = connect_db()
        row = conn.execute("SELECT bonus_credits FROM users WHERE user_id=?", (uid,)).fetchone()
        conn.close()
        return row[0] if (row and row[0]) else 0


def modify_bonus_credits(uid, delta):
    with db_lock:
        conn = connect_db()
        conn.execute(
            "UPDATE users SET bonus_credits = MAX(0, COALESCE(bonus_credits, 0) + ?) WHERE user_id=?",
            (delta, uid)
        )
        conn.commit()
        conn.close()


def save_history(uid, number, carrier="N/A"):
    masked = mask_number(number)
    with db_lock:
        conn = connect_db()
        conn.execute("""
            INSERT INTO search_history (user_id, number, timestamp, carrier)
            VALUES(?,?,?,?)
        """, (uid, masked, timestamp(), carrier))
        conn.commit()
        conn.close()


def increase_usage(uid):
    today = now().strftime("%Y-%m-%d")
    with db_lock:
        conn = connect_db()
        conn.execute("""
            INSERT INTO usage (user_id, search_date, total)
            VALUES(?,?,1)
            ON CONFLICT(user_id, search_date) DO UPDATE SET total=total+1
        """, (uid, today))
        conn.commit()
        conn.close()


def get_usage(uid):
    today = now().strftime("%Y-%m-%d")
    with db_lock:
        conn = connect_db()
        row = conn.execute("""
            SELECT total FROM usage WHERE user_id=? AND search_date=?
        """, (uid, today)).fetchone()
        conn.close()
        return row[0] if row else 0


def get_stats():
    today = now().strftime("%Y-%m-%d")
    with db_lock:
        conn = connect_db()
        c = conn.cursor()
        total_users = c.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        total_searches = c.execute("SELECT COUNT(*) FROM search_history").fetchone()[0]
        banned = c.execute("SELECT COUNT(*) FROM users WHERE is_banned=1").fetchone()[0]
        admins = c.execute("SELECT COUNT(*) FROM admins").fetchone()[0]
        vips = c.execute("SELECT COUNT(*) FROM users WHERE is_vip=1").fetchone()[0]
        channels = c.execute("SELECT COUNT(*) FROM force_channels").fetchone()[0]
        today_users = c.execute(
            "SELECT COUNT(*) FROM users WHERE substr(join_date,1,10)=?", (today,)
        ).fetchone()[0]
        today_searches = c.execute(
            "SELECT COUNT(*) FROM search_history WHERE substr(timestamp,1,10)=?", (today,)
        ).fetchone()[0]
        conn.close()
        return (
            total_users, total_searches, banned, admins,
            today_users, today_searches, vips, channels
        )


# =====================================================
# NUMBER & API HELPERS
# =====================================================
def normalize_number(value):
    value = re.sub(r"[\s()+.-]", "", str(value))
    if not value.isdigit():
        return None
    if not 7 <= len(value) <= 15:
        return None
    if len(value) == 11 and value.startswith("01"):
        value = "88" + value
    elif len(value) == 10 and value.startswith("1"):
        value = "880" + value
    return value


def mask_number(number):
    if len(number) < 7:
        return "*" * len(number)
    return number[:4] + "*" * (len(number) - 7) + number[-3:]


def clean_api_text(value):
    if not value:
        return "Unknown"
    value = str(value)
    value = re.sub(r"\s*\[?@num_1nfo_bd_bot\]?", "", value, flags=re.IGNORECASE)
    return value.strip()


def fetch_api(number):
    try:
        response = session.get(
            API_URL,
            params={"number": number},
            timeout=API_TIMEOUT
        )
        response.raise_for_status()
        data = response.json()
        if not isinstance(data, dict):
            return None
        if data.get("success") is not True:
            return None
        return data
    except Exception as e:
        print("API Error:", type(e).__name__)
        return None


def format_response(data):
    if not data:
        return "❌ <b>No intelligence records found.</b>"

    fields = [
        ("name", "👤 𝐍𝐀𝐌𝐄"),
        ("number", "📞 𝐍𝐔𝐌𝐁𝐄𝐑"),
        ("international_format", "🌐 𝐈𝐍𝐓𝐋"),
        ("country", "🌍 𝐂𝐎𝐔𝐍𝐓𝐑𝐘"),
        ("carrier", "📡 𝐂𝐀𝐑𝐑𝐈𝐄𝐑"),
        ("type", "📱 𝐓𝐘𝐏𝐄"),
        ("timestamp", "🕐 𝐒𝐂𝐀𝐍 𝐓𝐈𝐌𝐄")
    ]

    lines = []
    for key, label in fields:
        value = data.get(key)
        if value is None or value == "":
            continue
        if key == "carrier":
            value = clean_api_text(value)
        value = safe(value)
        lines.append(f"┃ {label} : <code>{value}</code>")

    if not lines:
        return "❌ <b>No valid intelligence found.</b>"

    return Theme.box("🎯 𝐓𝐀𝐑𝐆𝐄𝐓 𝐈𝐍𝐓𝐄𝐋𝐋𝐈𝐆𝐄𝐍𝐂𝐄", lines) + Theme.FOOTER


# =====================================================
# ALL-COLORED PREMIUM KEYBOARDS
# =====================================================
def main_menu(uid):
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    markup.row(
        make_reply_btn("🔍 𝐒𝐄𝐀𝐑𝐂𝐇 𝐍𝐔𝐌𝐁𝐄𝐑", style="primary"),
        make_reply_btn("📊 𝐌𝐘 𝐒𝐓𝐀𝐓𝐒", style="success")
    )
    markup.row(
        make_reply_btn("📜 𝐇𝐈𝐒𝐓𝐎𝐑𝐘", style="primary"),
        make_reply_btn("ℹ️ 𝐇𝐄𝐋𝐏", style="success")
    )
    if is_admin(uid):
        markup.row(
            make_reply_btn("👑 𝐁𝐌𝐓 𝐀𝐃𝐌𝐈𝐍 𝐏𝐀𝐍𝐄𝐋", style="danger")
        )
    return markup


def join_keyboard(missing_channels):
    markup = types.InlineKeyboardMarkup(row_width=1)
    for idx, (_, title, link) in enumerate(missing_channels, 1):
        btn_label = f"📢 𝐉𝐎𝐈𝐍 {title.upper()}" if title else f"📢 𝐉𝐎𝐈𝐍 𝐂𝐇𝐀𝐍𝐍𝐄𝐋 #{idx}"
        markup.add(
            make_inline_btn(btn_label, url=link, style="primary")
        )
    markup.add(
        make_inline_btn("✅ 𝐕𝐄𝐑𝐈𝐅𝐘 & 𝐔𝐍𝐋𝐎𝐂𝐊", callback_data="bmt_verify", style="success")
    )
    return markup


def result_keyboard(raw_number):
    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.add(
        make_inline_btn("🔄 𝐑𝐄-𝐒𝐂𝐀𝐍", callback_data=f"rescan_{raw_number}", style="primary"),
        make_inline_btn("🗑️ 𝐂𝐋𝐎𝐒𝐄", callback_data="close_msg", style="danger")
    )
    return markup


def admin_keyboard():
    maint = is_maintenance()
    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.row(
        make_inline_btn("📊 𝐋𝐈𝐕𝐄 𝐒𝐓𝐀𝐓𝐒", callback_data="adm_stats", style="primary"),
        make_inline_btn("📢 𝐁𝐑𝐎𝐀𝐃𝐂𝐀𝐒𝐓", callback_data="adm_broadcast", style="success")
    )
    markup.row(
        make_inline_btn("📢 𝐅𝐎𝐑𝐂𝐄 𝐉𝐎𝐈𝐍", callback_data="adm_fjoin", style="primary"),
        make_inline_btn("🔎 𝐅𝐈𝐍𝐃 𝐔𝐒𝐄𝐑", callback_data="adm_finduser", style="success")
    )
    markup.row(
        make_inline_btn("👥 𝐔𝐒𝐄𝐑𝐒", callback_data="adm_users", style="primary"),
        make_inline_btn("📜 𝐒𝐂𝐀𝐍 𝐋𝐎𝐆𝐒", callback_data="adm_history", style="primary")
    )
    markup.row(
        make_inline_btn("👑 𝐀𝐃𝐌𝐈𝐍𝐒 & 𝐕𝐈𝐏", callback_data="adm_admins", style="success"),
        make_inline_btn("🚫 𝐁𝐀𝐍𝐍𝐄𝐃", callback_data="adm_banned", style="danger")
    )
    markup.row(
        make_inline_btn("💾 𝐁𝐀𝐂𝐊𝐔𝐏 𝐃𝐁", callback_data="adm_backup", style="success"),
        make_inline_btn("⚙️ 𝐒𝐄𝐓𝐓𝐈𝐍𝐆𝐒", callback_data="adm_config", style="primary")
    )
    markup.row(
        make_inline_btn(
            "🟢 𝐌𝐀𝐈𝐍𝐓: 𝐎𝐍 (𝐓𝐔𝐑𝐍 𝐎𝐅𝐅)" if maint else "🔴 𝐌𝐀𝐈𝐍𝐓: 𝐎𝐅𝐅 (𝐓𝐔𝐑𝐍 𝐎𝐍)",
            callback_data="adm_quick_maint",
            style="danger" if maint else "success"
        )
    )
    markup.row(
        make_inline_btn("❌ 𝐂𝐋𝐎𝐒𝐄 𝐏𝐀𝐍𝐄𝐋", callback_data="close_msg", style="danger")
    )
    return markup


# =====================================================
# DYNAMIC MULTI-CHANNEL FORCE JOIN & ACCESS CONTROL
# =====================================================
def get_missing_channels(uid):
    if is_admin(uid) or not is_force_join_enabled():
        return []

    channels = get_force_channels()
    if not channels:
        return []

    missing = []
    for chat_id, title, link in channels:
        try:
            member = bot.get_chat_member(chat_id, uid)
            if member.status not in ("member", "administrator", "creator"):
                missing.append((chat_id, title, link))
        except Exception:
            missing.append((chat_id, title, link))
    return missing


def check_access(message):
    uid = message.from_user.id
    add_user(message.from_user)

    if is_banned(uid):
        bot.send_message(
            message.chat.id,
            "🚫 <b>𝐀𝐂𝐂𝐄𝐒𝐒 𝐃𝐄𝐍𝐈𝐄𝐃</b>\n"
            "🔒 Your account has been suspended from <b>BLACK MATRIX TRIBUNAL</b>."
        )
        return False

    if is_maintenance() and not is_admin(uid):
        bot.send_message(
            message.chat.id,
            "🛠️ <b>𝐒𝐘𝐒𝐓𝐄𝐌 𝐔𝐏𝐆𝐑𝐀𝐃𝐄 𝐈𝐍 𝐏𝐑𝐎𝐆𝐑𝐄𝐒𝐒</b>\n"
            "⚡ BMT servers are currently undergoing maintenance. Please return shortly!"
        )
        return False

    missing = get_missing_channels(uid)
    if missing:
        bot.send_message(
            message.chat.id,
            Theme.header("🔒 𝐒𝐄𝐂𝐔𝐑𝐈𝐓𝐘 𝐆𝐀𝐓𝐄𝐖𝐀𝐘") +
            f"\n🛡️ Access পেতে নিচের <b>{len(missing)}টি Channel</b>-এ Join করুন এবং <b>Verify & Unlock</b> বাটনে ক্লিক করুন।",
            reply_markup=join_keyboard(missing)
        )
        return False

    return True


# =====================================================
# USER COMMANDS & ANIMATED HANDLERS
# =====================================================
@bot.message_handler(commands=["start"])
def start(message):
    if not check_access(message):
        return

    uid = message.from_user.id
    first_name = safe(message.from_user.first_name or "Agent")
    role = "👑 SUPREME ADMIN" if is_admin(uid) else ("💎 VIP ELITE" if is_vip(uid) else "⚡ VERIFIED AGENT")

    boot_msg = bot.send_message(
        message.chat.id,
        "⚡ <b>Initializing BMT Cyber Matrix...</b> <code>[▒▒▒▒▒▒▒▒▒▒] 0%</code>"
    )
    time.sleep(0.32)
    try:
        bot.edit_message_text(
            "🛡️ <b>Bypassing Firewall & Loading Nodes...</b> <code>[█████▒▒▒▒▒] 50%</code>",
            message.chat.id,
            boot_msg.message_id
        )
        time.sleep(0.32)
        bot.edit_message_text(
            "✅ <b>System Online! Access Granted...</b> <code>[██████████] 100%</code>",
            message.chat.id,
            boot_msg.message_id
        )
        time.sleep(0.28)
        bot.delete_message(message.chat.id, boot_msg.message_id)
    except Exception:
        pass

    text = (
        f"✨ <b>𝐖𝐄𝐋𝐂𝐎𝐌𝐄, {first_name.upper()}</b> ✨\n\n"
        f"{Theme.TOP}\n"
        f"║ 🦅 <b>{Theme.BRAND}</b>\n"
        f"{Theme.MID}\n"
        f"┃ ⚡ Next-Gen OSINT & Number Lookup\n"
        f"┃ 🛡️ End-to-End Encrypted Queries\n"
        f"┃ 🚀 Ultra-Fast Satellite Response\n"
        f"┃ 🎖️ Clearance : <code>{role}</code>\n"
        f"{Theme.BOT}\n\n"
        f"{Theme.DOT}\n"
        f"👇 <i>Tap a colored button below or send any phone number directly!</i>"
    )
    bot.send_message(
        message.chat.id,
        text,
        reply_markup=main_menu(uid)
    )


@bot.callback_query_handler(func=lambda c: c.data == "bmt_verify")
def verify(call):
    uid = call.from_user.id
    missing = get_missing_channels(uid)
    if not missing:
        bot.answer_callback_query(call.id, "✅ Identity Verified! Welcome to BMT.")
        add_user(call.from_user)
        try:
            bot.delete_message(call.message.chat.id, call.message.message_id)
        except Exception:
            pass
        bot.send_message(
            call.message.chat.id,
            "🎉 <b>𝐕𝐄𝐑𝐈𝐅𝐈𝐂𝐀𝐓𝐈𝐎𝐍 𝐂𝐎𝐌𝐏𝐋𝐄𝐓𝐄!</b>\n⚡ Welcome to <b>BLACK MATRIX TRIBUNAL</b>.",
            reply_markup=main_menu(uid)
        )
    else:
        bot.answer_callback_query(
            call.id,
            f"❌ এখনো {len(missing)}টি Channel Join করা বাকি আছে! আগে Join করুন।",
            show_alert=True
        )
        try:
            bot.edit_message_reply_markup(
                call.message.chat.id,
                call.message.message_id,
                reply_markup=join_keyboard(missing)
            )
        except Exception:
            pass


@bot.callback_query_handler(func=lambda c: c.data == "close_msg")
def close_msg(call):
    bot.answer_callback_query(call.id, "🗑️ Closed")
    try:
        bot.delete_message(call.message.chat.id, call.message.message_id)
    except Exception:
        pass


@bot.message_handler(func=lambda m: m.text == "🔍 𝐒𝐄𝐀𝐑𝐂𝐇 𝐍𝐔𝐌𝐁𝐄𝐑")
def search_button(message):
    if not check_access(message):
        return

    markup = types.InlineKeyboardMarkup()
    markup.add(make_inline_btn("❌ 𝐂𝐀𝐍𝐂𝐄𝐋", callback_data="close_msg", style="danger"))

    bot.send_message(
        message.chat.id,
        Theme.header("🔍 𝐓𝐀𝐑𝐆𝐄𝐓 𝐒𝐂𝐀𝐍𝐍𝐄𝐑") +
        "\n📲 Send any valid mobile number to trace intelligence.\n"
        "💡 <b>Formats:</b> <code>018XXXXXXXX</code> or <code>+88017XXXXXXXX</code>",
        reply_markup=markup
    )


MENU_ITEMS = {
    "🔍 𝐒𝐄𝐀𝐑𝐂𝐇 𝐍𝐔𝐌𝐁𝐄𝐑",
    "📊 𝐌𝐘 𝐒𝐓𝐀𝐓𝐒",
    "📜 𝐇𝐈𝐒𝐓𝐎𝐑𝐘",
    "ℹ️ 𝐇𝐄𝐋𝐏",
    "👑 𝐁𝐌𝐓 𝐀𝐃𝐌𝐈𝐍 𝐏𝐀𝐍𝐄𝐋"
}


def run_cyber_scan_animation(chat_id, msg_id, masked_num):
    frames = [
        f"📡 <b>Connecting to BMT Satellites...</b>\n🎯 Target: <code>{masked_num}</code>\n<code>[███▒▒▒▒▒▒▒] 30%</code>",
        f"🛰️ <b>Extracting Telecom Metadata...</b>\n🎯 Target: <code>{masked_num}</code>\n<code>[███████▒▒▒] 70%</code>",
        f"🔓 <b>Decrypting Identity Payload...</b>\n🎯 Target: <code>{masked_num}</code>\n<code>[██████████] 100%</code>"
    ]
    for frame in frames:
        try:
            bot.edit_message_text(frame, chat_id, msg_id)
            time.sleep(0.32)
        except Exception:
            break


def process_number_lookup(chat_id, uid, raw_text, reply_to_id=None, edit_msg_id=None):
    number = normalize_number(raw_text)
    if not number:
        bot.send_message(
            chat_id,
            "❌ <b>𝐈𝐍𝐕𝐀𝐋𝐈𝐃 𝐍𝐔𝐌𝐁𝐄𝐑 𝐅𝐎𝐑𝐌𝐀𝐓!</b>\n"
            "📌 Please enter a valid 11-digit number (e.g. <code>01812345678</code>).",
            reply_to_message_id=reply_to_id
        )
        return

    daily_limit = get_daily_limit()
    used_today = get_usage(uid)
    bonus = get_bonus_credits(uid)
    using_bonus = False

    if not (is_admin(uid) or is_vip(uid)):
        if used_today >= daily_limit:
            if bonus > 0:
                using_bonus = True
            else:
                markup = types.InlineKeyboardMarkup()
                markup.add(
                    make_inline_btn("💎 𝐔𝐏𝐆𝐑𝐀𝐃𝐄 𝐓𝐎 𝐕𝐈𝐏", url=f"https://t.me/{SUPPORT_ADMIN.lstrip('@')}", style="success")
                )
                bot.send_message(
                    chat_id,
                    f"⚠️ <b>𝐃𝐀𝐈𝐋𝐘 𝐋𝐈𝐌𝐈𝐓 𝐑𝐄𝐀𝐂𝐇𝐄𝐃!</b> ({daily_limit}/{daily_limit})\n"
                    f"💎 Contact {SUPPORT_ADMIN} to unlock <b>Unlimited VIP Scans</b>.",
                    reply_to_message_id=reply_to_id,
                    reply_markup=markup
                )
                return

    masked = mask_number(number)
    if edit_msg_id:
        loading_id = edit_msg_id
        bot.edit_message_text(
            f"🔄 <b>Re-Initializing BMT Scanner...</b>\n🎯 Target: <code>{masked}</code>\n<code>[█▒▒▒▒▒▒▒▒▒] 10%</code>",
            chat_id,
            loading_id
        )
    else:
        loading = bot.send_message(
            chat_id,
            f"⚡ <b>Initializing BMT Scanner...</b>\n🎯 Target: <code>{masked}</code>\n<code>[█▒▒▒▒▒▒▒▒▒] 10%</code>",
            reply_to_message_id=reply_to_id
        )
        loading_id = loading.message_id

    run_cyber_scan_animation(chat_id, loading_id, masked)

    data = fetch_api(number)
    if data:
        carrier = clean_api_text(data.get("carrier", "N/A"))
        result = format_response(data)
        save_history(uid, number, carrier)
        if using_bonus:
            modify_bonus_credits(uid, -1)
        else:
            increase_usage(uid)

        bot.edit_message_text(
            result,
            chat_id,
            loading_id,
            reply_markup=result_keyboard(number)
        )
    else:
        markup = types.InlineKeyboardMarkup()
        markup.add(
            make_inline_btn("🔄 𝐓𝐑𝐘 𝐀𝐆𝐀𝐈𝐍", callback_data=f"rescan_{number}", style="primary"),
            make_inline_btn("🗑️ 𝐂𝐋𝐎𝐒𝐄", callback_data="close_msg", style="danger")
        )
        bot.edit_message_text(
            "❌ <b>𝐍𝐎 𝐈𝐍𝐓𝐄𝐋𝐋𝐈𝐆𝐄𝐍𝐂𝐄 𝐅𝐎𝐔𝐍𝐃</b>\n"
            "🔍 The server returned empty data or the API is temporarily busy.",
            chat_id,
            loading_id,
            reply_markup=markup
        )


@bot.callback_query_handler(func=lambda c: c.data.startswith("rescan_"))
def rescan_callback(call):
    uid = call.from_user.id
    if is_banned(uid):
        bot.answer_callback_query(call.id, "🚫 Access Denied!", show_alert=True)
        return
    if get_missing_channels(uid):
        bot.answer_callback_query(call.id, "🔒 Join required channels first!", show_alert=True)
        return

    bot.answer_callback_query(call.id, "🔄 Re-Scanning Target...")
    raw_number = call.data.split("_", 1)[1]
    process_number_lookup(
        call.message.chat.id,
        uid,
        raw_number,
        edit_msg_id=call.message.message_id
    )


@bot.message_handler(
    func=lambda m: bool(m.text)
    and not m.text.startswith("/")
    and m.text not in MENU_ITEMS
)
def number_search(message):
    if not check_access(message):
        return
    process_number_lookup(
        message.chat.id,
        message.from_user.id,
        message.text,
        reply_to_id=message.message_id
    )


@bot.message_handler(func=lambda m: m.text == "📜 𝐇𝐈𝐒𝐓𝐎𝐑𝐘")
def history(message):
    if not check_access(message):
        return

    uid = message.from_user.id
    with db_lock:
        conn = connect_db()
        rows = conn.execute("""
            SELECT number, timestamp, carrier
            FROM search_history
            WHERE user_id=?
            ORDER BY id DESC LIMIT 10
        """, (uid,)).fetchall()
        conn.close()

    if not rows:
        bot.send_message(message.chat.id, "📭 <b>No Scan History Found Yet.</b>\n🔍 Start searching numbers to build your log!")
        return

    text = Theme.header("📜 𝐑𝐄𝐂𝐄𝐍𝐓 𝐒𝐂𝐀𝐍 𝐇𝐈𝐒𝐓𝐎𝐑𝐘")
    for i, row in enumerate(rows, 1):
        carrier_info = f" • 📡 <i>{safe(row[2])}</i>" if row[2] and row[2] != "N/A" else ""
        text += (
            f"\n<b>{i}.</b> 📞 <code>{safe(row[0])}</code>{carrier_info}\n"
            f"    🕐 <code>{safe(row[1])}</code>\n"
        )

    markup = types.InlineKeyboardMarkup()
    markup.add(make_inline_btn("🗑️ 𝐂𝐋𝐎𝐒𝐄 𝐋𝐎𝐆", callback_data="close_msg", style="danger"))
    bot.send_message(message.chat.id, text, reply_markup=markup)


@bot.message_handler(func=lambda m: m.text == "📊 𝐌𝐘 𝐒𝐓𝐀𝐓𝐒")
def my_stats(message):
    if not check_access(message):
        return

    uid = message.from_user.id
    with db_lock:
        conn = connect_db()
        searches = conn.execute(
            "SELECT COUNT(*) FROM search_history WHERE user_id=?", (uid,)
        ).fetchone()[0]
        user_row = conn.execute(
            "SELECT join_date, is_vip, bonus_credits FROM users WHERE user_id=?", (uid,)
        ).fetchone()
        conn.close()

    joined_date = user_row[0] if user_row else "N/A"
    vip_status = bool(user_row and user_row[1] == 1)
    bonus = user_row[2] if (user_row and user_row[2]) else 0

    if is_admin(uid):
        plan = "👑 SUPREME ADMIN (∞)"
        limit_str = "∞"
    elif vip_status:
        plan = "💎 VIP ELITE (∞)"
        limit_str = "∞"
    else:
        plan = "⚡ STANDARD AGENT"
        limit_str = str(get_daily_limit())

    lines = [
        f"┃ 🆔 Agent ID : <code>{uid}</code>",
        f"┃ 🎖️ Clearance : <b>{plan}</b>",
        f"┃ 🔍 Total Scans : <code>{searches}</code>",
        f"┃ 📅 Today Usage : <code>{get_usage(uid)} / {limit_str}</code>",
        f"┃ 🎁 Bonus Credits : <code>{bonus}</code>",
        f"┃ 🗓 Enlisted : <code>{safe(joined_date)}</code>"
    ]

    markup = types.InlineKeyboardMarkup()
    markup.add(make_inline_btn("🗑️ 𝐂𝐋𝐎𝐒𝐄", callback_data="close_msg", style="danger"))
    bot.send_message(
        message.chat.id,
        Theme.box("📊 𝐀𝐆𝐄𝐍𝐓 𝐏𝐑𝐎𝐅𝐈𝐋𝐄", lines),
        reply_markup=markup
    )


@bot.message_handler(func=lambda m: m.text == "ℹ️ 𝐇𝐄𝐋𝐏")
def help_message(message):
    if not check_access(message):
        return

    text = (
        f"{Theme.header('ℹ️ 𝐁𝐌𝐓 𝐂𝐎𝐌𝐌𝐀𝐍𝐃 𝐆𝐔𝐈𝐃𝐄')}\n"
        f"🚀 <b>HOW TO OPERATE:</b>\n"
        f"┃ 1️⃣ Tap <b>🔍 SEARCH NUMBER</b> or type any number\n"
        f"┃ 2️⃣ Send a valid 11-digit BD or Intl number\n"
        f"┃ 3️⃣ Watch live satellite scan & get full details\n\n"
        f"💎 <b>VIP & SUPPORT:</b>\n"
        f"🛡️ Need VIP access or help? Contact {SUPPORT_ADMIN}"
    )
    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.add(
        make_inline_btn("💬 𝐒𝐔𝐏𝐏𝐎𝐑𝐓", url=f"https://t.me/{SUPPORT_ADMIN.lstrip('@')}", style="primary"),
        make_inline_btn("🗑️ 𝐂𝐋𝐎𝐒𝐄", callback_data="close_msg", style="danger")
    )
    bot.send_message(message.chat.id, text, reply_markup=markup)


# =====================================================
# ADMIN PANEL, SETTINGS & DYNAMIC FORCE JOIN MANAGER
# =====================================================
def get_admin_dashboard_text():
    s = get_stats()
    maint = "🔴 ACTIVE (LOCKED)" if is_maintenance() else "🟢 ONLINE (OPEN)"
    fjoin = f"🟢 ON ({s[7]} CH)" if is_force_join_enabled() else "🔴 OFF"
    lines = [
        f"┃ 👥 Total Users : <code>{s[0]}</code>",
        f"┃ 🔍 Total Scans : <code>{s[1]}</code>",
        f"┃ 💎 VIP Agents : <code>{s[6]}</code>",
        f"┃ 🚫 Banned : <code>{s[2]}</code>",
        f"┃ 👑 Admins : <code>{s[3]}</code>",
        f"┃ 🆕 Today Users : <code>{s[4]}</code>",
        f"┃ 📅 Today Scans : <code>{s[5]}</code>",
        f"┃ 📢 Force Join : <b>{fjoin}</b>",
        f"┃ 🛠️ Maintenance : <b>{maint}</b>"
    ]
    return Theme.box("👑 𝐁𝐌𝐓 𝐀𝐃𝐌𝐈𝐍 𝐂𝐎𝐌𝐌𝐀𝐍𝐃", lines)


def build_settings_panel():
    maint = is_maintenance()
    fjoin = is_force_join_enabled()
    limit = get_daily_limit()

    lines = [
        f"┃ 🌐 API Server : <code>gajarbotol.site</code>",
        f"┃ 📊 Daily Limit : <code>{limit} scans/day</code>",
        f"┃ 📢 Force Join : <b>{'🟢 ENABLED' if fjoin else '🔴 DISABLED'}</b>",
        f"┃ 🛠️ Maintenance : <b>{'🔴 ACTIVE (Users Locked)' if maint else '🟢 OFF (Normal)'}</b>"
    ]
    text = Theme.box("⚙️ 𝐁𝐌𝐓 𝐒𝐘𝐒𝐓𝐄𝐌 𝐒𝐄𝐓𝐓𝐈𝐍𝐆𝐒", lines) + (
        "\n\n💡 <i>Tap any button below to toggle live settings instantly:</i>"
    )

    markup = types.InlineKeyboardMarkup(row_width=1)
    markup.add(
        make_inline_btn(
            "🟢 𝐓𝐔𝐑𝐍 𝐎𝐅𝐅 𝐌𝐀𝐈𝐍𝐓𝐄𝐍𝐀𝐍𝐂𝐄" if maint else "🔴 𝐓𝐔𝐑𝐍 𝐎𝐍 𝐌𝐀𝐈𝐍𝐓𝐄𝐍𝐀𝐍𝐂𝐄",
            callback_data="adm_toggle_maint",
            style="success" if maint else "danger"
        ),
        make_inline_btn(
            "🔴 𝐓𝐔𝐑𝐍 𝐎𝐅𝐅 𝐅𝐎𝐑𝐂𝐄 𝐉𝐎𝐈𝐍" if fjoin else "🟢 𝐓𝐔𝐑𝐍 𝐎𝐍 𝐅𝐎𝐑𝐂𝐄 𝐉𝐎𝐈𝐍",
            callback_data="adm_cfg_fj_toggle",
            style="danger" if fjoin else "success"
        ),
        make_inline_btn(
            "✏️ 𝐂𝐇𝐀𝐍𝐆𝐄 𝐃𝐀𝐈𝐋𝐘 𝐋𝐈𝐌𝐈𝐓",
            callback_data="adm_cfg_limit",
            style="primary"
        ),
        make_inline_btn(
            "🔙 𝐁𝐀𝐂𝐊 𝐓𝐎 𝐀𝐃𝐌𝐈𝐍",
            callback_data="adm_back",
            style="primary"
        )
    )
    return text, markup


def build_fjoin_panel():
    enabled = is_force_join_enabled()
    channels = get_force_channels()
    lines = [
        f"┃ 🔌 Gate Status : <b>{'🟢 ENABLED' if enabled else '🔴 DISABLED'}</b>",
        f"┃ 📡 Active Channels : <code>{len(channels)}</code>"
    ]
    text = Theme.box("📢 𝐅𝐎𝐑𝐂𝐄 𝐉𝐎𝐈𝐍 𝐌𝐀𝐍𝐀𝐆𝐄𝐑", lines) + "\n\n"

    if channels:
        for idx, (cid, title, link) in enumerate(channels, 1):
            text += f"<b>{idx}. {safe(title)}</b>\n   🆔 <code>{safe(cid)}</code>\n   🔗 {safe(link)}\n\n"
    else:
        text += "<i>No force-join channels configured yet.</i>\n\n"

    text += "⚠️ <i>Make sure the bot is an Admin in every added channel!</i>"

    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.row(
        make_inline_btn("➕ 𝐀𝐃𝐃 𝐂𝐇𝐀𝐍𝐍𝐄𝐋", callback_data="adm_fj_add", style="success"),
        make_inline_btn(
            "🔴 𝐓𝐔𝐑𝐍 𝐎𝐅𝐅" if enabled else "🟢 𝐓𝐔𝐑𝐍 𝐎𝐍",
            callback_data="adm_fj_toggle",
            style="danger" if enabled else "success"
        )
    )
    for cid, title, _ in channels:
        markup.row(
            make_inline_btn(f"🗑️ Remove {title[:18]}", callback_data=f"adm_fj_del_{cid}", style="danger")
        )
    markup.row(
        make_inline_btn("🔙 𝐁𝐀𝐂𝐊 𝐓𝐎 𝐀𝐃𝐌𝐈𝐍", callback_data="adm_back", style="primary")
    )
    return text, markup


@bot.message_handler(commands=["admin"])
@bot.message_handler(func=lambda m: m.text == "👑 𝐁𝐌𝐓 𝐀𝐃𝐌𝐈𝐍 𝐏𝐀𝐍𝐄𝐋")
def admin_panel(message):
    if not is_admin(message.from_user.id):
        return
    bot.send_message(
        message.chat.id,
        get_admin_dashboard_text(),
        reply_markup=admin_keyboard()
    )


@bot.callback_query_handler(func=lambda c: c.data.startswith("adm_"))
def admin_callback(call):
    if not is_admin(call.from_user.id):
        bot.answer_callback_query(call.id, "🚫 Access Denied!", show_alert=True)
        return

    action = call.data[4:]

    # 1. Dashboard Refresh / Back
    if action in ("stats", "back"):
        bot.answer_callback_query(call.id, "🔄 Dashboard Refreshed")
        try:
            bot.edit_message_text(
                get_admin_dashboard_text(),
                call.message.chat.id,
                call.message.message_id,
                reply_markup=admin_keyboard()
            )
        except Exception:
            pass

    # 2. Quick Maintenance Toggle directly from Admin Main Panel
    elif action == "quick_maint":
        new_state = "0" if is_maintenance() else "1"
        set_setting("maintenance", new_state)
        bot.answer_callback_query(
            call.id,
            "🔴 Maintenance Mode ON!" if new_state == "1" else "🟢 Maintenance Mode OFF!"
        )
        try:
            bot.edit_message_text(
                get_admin_dashboard_text(),
                call.message.chat.id,
                call.message.message_id,
                reply_markup=admin_keyboard()
            )
        except Exception:
            pass

    # 3. Settings Panel & Toggles
    elif action == "config":
        bot.answer_callback_query(call.id)
        text, markup = build_settings_panel()
        try:
            bot.edit_message_text(
                text,
                call.message.chat.id,
                call.message.message_id,
                reply_markup=markup
            )
        except Exception:
            pass

    elif action == "toggle_maint":
        new_state = "0" if is_maintenance() else "1"
        set_setting("maintenance", new_state)
        bot.answer_callback_query(
            call.id,
            "🔴 Maintenance Mode ON!" if new_state == "1" else "🟢 Maintenance Mode OFF!"
        )
        text, markup = build_settings_panel()
        try:
            bot.edit_message_text(
                text,
                call.message.chat.id,
                call.message.message_id,
                reply_markup=markup
            )
        except Exception:
            pass

    elif action == "cfg_fj_toggle":
        new_val = "0" if is_force_join_enabled() else "1"
        set_setting("force_join_enabled", new_val)
        bot.answer_callback_query(
            call.id,
            "🟢 Force Join Enabled!" if new_val == "1" else "🔴 Force Join Disabled!"
        )
        text, markup = build_settings_panel()
        try:
            bot.edit_message_text(
                text,
                call.message.chat.id,
                call.message.message_id,
                reply_markup=markup
            )
        except Exception:
            pass

    elif action == "cfg_limit":
        bot.answer_callback_query(call.id)
        msg = bot.send_message(
            call.message.chat.id,
            f"📊 <b>𝐂𝐇𝐀𝐍𝐆𝐄 𝐃𝐀𝐈𝐋𝐘 𝐋𝐈𝐌𝐈𝐓</b>\n"
            f"Current limit: <code>{get_daily_limit()}</code>\n\n"
            f"Send the new daily scan limit number (e.g. <code>50</code>):\n"
            f"❌ Send /cancel to abort."
        )
        bot.register_next_step_handler(msg, process_set_limit)

    # 4. Force Join Manager
    elif action == "fjoin":
        bot.answer_callback_query(call.id)
        text, markup = build_fjoin_panel()
        try:
            bot.edit_message_text(
                text,
                call.message.chat.id,
                call.message.message_id,
                reply_markup=markup,
                disable_web_page_preview=True
            )
        except Exception:
            pass

    elif action == "fj_toggle":
        new_val = "0" if is_force_join_enabled() else "1"
        set_setting("force_join_enabled", new_val)
        bot.answer_callback_query(
            call.id,
            "🟢 Force Join ON!" if new_val == "1" else "🔴 Force Join OFF!"
        )
        text, markup = build_fjoin_panel()
        try:
            bot.edit_message_text(
                text,
                call.message.chat.id,
                call.message.message_id,
                reply_markup=markup,
                disable_web_page_preview=True
            )
        except Exception:
            pass

    elif action == "fj_add":
        bot.answer_callback_query(call.id)
        msg = bot.send_message(
            call.message.chat.id,
            "➕ <b>𝐀𝐃𝐃 𝐅𝐎𝐑𝐂𝐄-𝐉𝐎𝐈𝐍 𝐂𝐇𝐀𝐍𝐍𝐄𝐋</b>\n\n"
            "Send channel details in this format:\n"
            "<code>@channel_username | Button Name</code>\n"
            "<i>OR for private channels:</i>\n"
            "<code>-1001234567890 | Button Name | https://t.me/+InviteLink</code>\n\n"
            "⚠️ <b>Note:</b> Add this bot as an Admin in the channel first!\n"
            "❌ Send /cancel to abort."
        )
        bot.register_next_step_handler(msg, process_add_fjoin_channel)

    elif action.startswith("fj_del_"):
        target_cid = action[len("fj_del_"):]
        remove_force_channel(target_cid)
        bot.answer_callback_query(call.id, "🗑️ Channel Removed!")
        text, markup = build_fjoin_panel()
        try:
            bot.edit_message_text(
                text,
                call.message.chat.id,
                call.message.message_id,
                reply_markup=markup,
                disable_web_page_preview=True
            )
        except Exception:
            pass

    # 5. User Inspector & Inline Controls
    elif action == "finduser":
        bot.answer_callback_query(call.id)
        msg = bot.send_message(
            call.message.chat.id,
            "🔎 <b>𝐈𝐍𝐒𝐏𝐄𝐂𝐓 𝐀𝐆𝐄𝐍𝐓</b>\n"
            "Send the <b>User ID</b> or <b>@username</b> to inspect their profile & manage access.\n\n"
            "❌ Send /cancel to abort."
        )
        bot.register_next_step_handler(msg, process_find_user)

    elif action.startswith("u_"):
        bot.answer_callback_query(call.id, "✅ Updated!")
        parts = action.split("_")
        if len(parts) == 3:
            op, target_uid_str = parts[1], parts[2]
            try:
                target_uid = int(target_uid_str)
                if op == "ban" and not is_admin(target_uid):
                    with db_lock:
                        conn = connect_db()
                        conn.execute("UPDATE users SET is_banned=1 WHERE user_id=?", (target_uid,))
                        conn.commit()
                        conn.close()
                elif op == "unban":
                    with db_lock:
                        conn = connect_db()
                        conn.execute("UPDATE users SET is_banned=0 WHERE user_id=?", (target_uid,))
                        conn.commit()
                        conn.close()
                elif op == "vip":
                    with db_lock:
                        conn = connect_db()
                        conn.execute("UPDATE users SET is_vip=1 WHERE user_id=?", (target_uid,))
                        conn.commit()
                        conn.close()
                elif op == "unvip":
                    with db_lock:
                        conn = connect_db()
                        conn.execute("UPDATE users SET is_vip=0 WHERE user_id=?", (target_uid,))
                        conn.commit()
                        conn.close()
                elif op == "bonus":
                    modify_bonus_credits(target_uid, 20)

                send_user_inspector(call.message.chat.id, target_uid, edit_msg_id=call.message.message_id)
            except Exception:
                pass

    # 6. Broadcast, Lists & Backup
    elif action == "broadcast":
        bot.answer_callback_query(call.id)
        msg = bot.send_message(
            call.message.chat.id,
            "📢 <b>𝐆𝐋𝐎𝐁𝐀𝐋 𝐁𝐑𝐎𝐀𝐃𝐂𝐀𝐒𝐓</b>\n"
            "Send any message, photo, or media to broadcast to all users.\n\n"
            "❌ Send /cancel to abort."
        )
        bot.register_next_step_handler(msg, do_broadcast)

    elif action == "users":
        bot.answer_callback_query(call.id)
        with db_lock:
            conn = connect_db()
            rows = conn.execute("""
                SELECT user_id, first_name, username, is_banned, is_vip
                FROM users ORDER BY join_date DESC LIMIT 20
            """).fetchall()
            conn.close()

        text = "👥 <b>𝐑𝐄𝐂𝐄𝐍𝐓 𝟐𝟎 𝐔𝐒𝐄𝐑𝐒</b>\n\n"
        for r in rows:
            badge = "🚫" if r[3] else ("💎" if r[4] else "✅")
            text += f"{badge} <code>{r[0]}</code> | {safe(r[1])} (@{safe(r[2])})\n"

        markup = types.InlineKeyboardMarkup()
        markup.add(make_inline_btn("🗑️ 𝐂𝐋𝐎𝐒𝐄", callback_data="close_msg", style="danger"))
        bot.send_message(call.message.chat.id, text, reply_markup=markup)

    elif action == "history":
        bot.answer_callback_query(call.id)
        with db_lock:
            conn = connect_db()
            rows = conn.execute("""
                SELECT user_id, number, timestamp FROM search_history
                ORDER BY id DESC LIMIT 20
            """).fetchall()
            conn.close()

        text = "📜 <b>𝐑𝐄𝐂𝐄𝐍𝐓 𝟐𝟎 𝐒𝐂𝐀𝐍𝐒</b>\n\n"
        for r in rows:
            text += f"👤 <code>{r[0]}</code> → 📞 <code>{safe(r[1])}</code>\n   🕐 <i>{safe(r[2])}</i>\n"

        markup = types.InlineKeyboardMarkup()
        markup.add(make_inline_btn("🗑️ 𝐂𝐋𝐎𝐒𝐄", callback_data="close_msg", style="danger"))
        bot.send_message(call.message.chat.id, text, reply_markup=markup)

    elif action == "admins":
        bot.answer_callback_query(call.id)
        with db_lock:
            conn = connect_db()
            rows = conn.execute("SELECT user_id FROM admins").fetchall()
            conn.close()

        text = "👑 <b>𝐀𝐃𝐌𝐈𝐍 & 𝐕𝐈𝐏 𝐂𝐎𝐍𝐓𝐑𝐎𝐋𝐒</b>\n\n<b>Active Admins:</b>\n"
        for r in rows:
            text += f"• <code>{r[0]}</code>\n"
        text += (
            "\n<b>Management Commands:</b>\n"
            "<code>/addadmin USER_ID</code>\n"
            "<code>/deladmin USER_ID</code>\n"
            "<code>/addvip USER_ID</code>\n"
            "<code>/delvip USER_ID</code>\n"
            "<code>/addbonus USER_ID AMOUNT</code>\n"
            "<code>/ban USER_ID</code>\n"
            "<code>/unban USER_ID</code>\n"
            "<code>/maint on</code> or <code>/maint off</code>"
        )
        markup = types.InlineKeyboardMarkup()
        markup.add(make_inline_btn("🗑️ 𝐂𝐋𝐎𝐒𝐄", callback_data="close_msg", style="danger"))
        bot.send_message(call.message.chat.id, text, reply_markup=markup)

    elif action == "banned":
        bot.answer_callback_query(call.id)
        with db_lock:
            conn = connect_db()
            rows = conn.execute(
                "SELECT user_id, first_name FROM users WHERE is_banned=1"
            ).fetchall()
            conn.close()

        text = "🚫 <b>𝐁𝐀𝐍𝐍𝐄𝐃 𝐔𝐒𝐄𝐑𝐒</b>\n\n"
        if not rows:
            text += "<i>No banned users found.</i>"
        else:
            for r in rows:
                text += f"• <code>{r[0]}</code> ({safe(r[1])})\n"

        markup = types.InlineKeyboardMarkup()
        markup.add(make_inline_btn("🗑️ 𝐂𝐋𝐎𝐒𝐄", callback_data="close_msg", style="danger"))
        bot.send_message(call.message.chat.id, text, reply_markup=markup)

    elif action == "backup":
        bot.answer_callback_query(call.id, "📦 Preparing Database Backup...")
        try:
            with db_lock:
                with open(DATABASE, "rb") as db_file:
                    bot.send_document(
                        call.message.chat.id,
                        db_file,
                        caption=f"💾 <b>BMT Database Backup</b>\n🕐 {timestamp()}"
                    )
        except Exception as e:
            bot.send_message(call.message.chat.id, f"❌ Backup Failed: {safe(e)}")


def process_set_limit(message):
    if not is_admin(message.from_user.id):
        return
    if not message.text or message.text.strip() == "/cancel":
        bot.reply_to(message, "❌ <b>Limit update cancelled.</b>")
        return
    val = message.text.strip()
    if not val.isdigit() or int(val) < 1:
        bot.reply_to(message, "❌ <b>Invalid number.</b> Send a positive number like <code>50</code>.")
        return
    set_setting("daily_limit", int(val))
    bot.reply_to(message, f"✅ <b>Daily Scan Limit updated to</b> <code>{val}</code>!")


def process_add_fjoin_channel(message):
    if not is_admin(message.from_user.id):
        return
    if not message.text or message.text.strip() == "/cancel":
        bot.reply_to(message, "❌ <b>Cancelled adding channel.</b>")
        return

    raw = message.text.strip()
    parts = [p.strip() for p in raw.split("|")]

    chat_input = parts[0]
    custom_title = parts[1] if len(parts) >= 2 and parts[1] else None
    custom_link = parts[2] if len(parts) >= 3 and parts[2] else None

    if chat_input.startswith("https://t.me/") and not chat_input.startswith("https://t.me/+"):
        username_part = chat_input.replace("https://t.me/", "").strip("/")
        chat_input = f"@{username_part}"

    try:
        chat_info = bot.get_chat(chat_input)
        resolved_id = str(chat_info.id) if not chat_info.username else f"@{chat_info.username}"
        title = custom_title or chat_info.title or "BMT CHANNEL"

        if custom_link:
            invite_link = custom_link
        elif chat_info.username:
            invite_link = f"https://t.me/{chat_info.username}"
        elif chat_info.invite_link:
            invite_link = chat_info.invite_link
        else:
            invite_link = bot.export_chat_invite_link(chat_info.id)

        add_force_channel(resolved_id, title, invite_link)
        bot.reply_to(
            message,
            f"✅ <b>𝐅𝐎𝐑𝐂𝐄-𝐉𝐎𝐈𝐍 𝐂𝐇𝐀𝐍𝐍𝐄𝐋 𝐀𝐃𝐃𝐄𝐃!</b>\n\n"
            f"📢 Name: <b>{safe(title)}</b>\n"
            f"🆔 ID: <code>{safe(resolved_id)}</code>\n"
            f"🔗 Link: {safe(invite_link)}",
            disable_web_page_preview=True
        )
    except Exception as e:
        bot.reply_to(
            message,
            f"❌ <b>Failed to Add Channel!</b>\n"
            f"Make sure the bot is an <b>Administrator</b> inside that channel.\n"
            f"<i>Error: {safe(e)}</i>"
        )


def send_user_inspector(chat_id, target_uid, edit_msg_id=None):
    with db_lock:
        conn = connect_db()
        u = conn.execute("""
            SELECT user_id, first_name, username, join_date, is_banned, is_vip, bonus_credits, last_active
            FROM users WHERE user_id=?
        """, (target_uid,)).fetchone()
        scans = conn.execute(
            "SELECT COUNT(*) FROM search_history WHERE user_id=?", (target_uid,)
        ).fetchone()[0]
        conn.close()

    if not u:
        bot.send_message(chat_id, "❌ <b>User not found in database.</b>")
        return

    banned = bool(u[4] == 1)
    vip = bool(u[5] == 1)
    bonus = u[6] or 0

    lines = [
        f"┃ 🆔 User ID : <code>{u[0]}</code>",
        f"┃ 👤 Name : <b>{safe(u[1])}</b>",
        f"┃ 🏷️ Username : @{safe(u[2])}",
        f"┃ 🎖️ VIP Status : <b>{'💎 VIP' if vip else '⚡ Standard'}</b>",
        f"┃ 🚦 Account : <b>{'🚫 BANNED' if banned else '✅ ACTIVE'}</b>",
        f"┃ 🔍 Total Scans : <code>{scans}</code>",
        f"┃ 📅 Today Used : <code>{get_usage(u[0])}</code>",
        f"┃ 🎁 Bonus Credits : <code>{bonus}</code>",
        f"┃ 🗓 Joined : <code>{safe(u[3])}</code>"
    ]
    text = Theme.box("🔎 𝐀𝐆𝐄𝐍𝐓 𝐈𝐍𝐒𝐏𝐄𝐂𝐓𝐎𝐑", lines)

    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.row(
        make_inline_btn(
            "❌ Remove VIP" if vip else "💎 Make VIP",
            callback_data=f"adm_u_{'unvip' if vip else 'vip'}_{u[0]}",
            style="danger" if vip else "success"
        ),
        make_inline_btn(
            "✅ Unban User" if banned else "🚫 Ban User",
            callback_data=f"adm_u_{'unban' if banned else 'ban'}_{u[0]}",
            style="success" if banned else "danger"
        )
    )
    markup.row(
        make_inline_btn("🎁 +20 Bonus Scans", callback_data=f"adm_u_bonus_{u[0]}", style="primary"),
        make_inline_btn("🗑️ Close", callback_data="close_msg", style="danger")
    )

    if edit_msg_id:
        bot.edit_message_text(text, chat_id, edit_msg_id, reply_markup=markup)
    else:
        bot.send_message(chat_id, text, reply_markup=markup)


def process_find_user(message):
    if not is_admin(message.from_user.id):
        return
    if not message.text or message.text.strip() == "/cancel":
        bot.reply_to(message, "❌ <b>User search cancelled.</b>")
        return

    query = message.text.strip().lstrip("@")
    with db_lock:
        conn = connect_db()
        if query.isdigit():
            row = conn.execute("SELECT user_id FROM users WHERE user_id=?", (int(query),)).fetchone()
        else:
            row = conn.execute("SELECT user_id FROM users WHERE LOWER(username)=LOWER(?)", (query,)).fetchone()
        conn.close()

    if not row:
        bot.reply_to(message, "❌ <b>No matching user found in database.</b>")
        return

    send_user_inspector(message.chat.id, row[0])


def do_broadcast(message):
    if not is_admin(message.from_user.id):
        return
    if message.text and message.text.strip() == "/cancel":
        bot.reply_to(message, "❌ <b>Broadcast Cancelled.</b>")
        return

    with db_lock:
        conn = connect_db()
        users = conn.execute(
            "SELECT user_id FROM users WHERE is_banned=0"
        ).fetchall()
        conn.close()

    status = bot.reply_to(message, f"📤 <b>Transmitting to {len(users)} users...</b>")
    sent = 0
    failed = 0

    for user in users:
        try:
            bot.copy_message(user[0], message.chat.id, message.message_id)
            sent += 1
        except Exception:
            failed += 1
        time.sleep(0.05)

    bot.edit_message_text(
        f"✅ <b>𝐁𝐑𝐎𝐀𝐃𝐂𝐀𝐒𝐓 𝐂𝐎𝐌𝐏𝐋𝐄𝐓𝐄𝐃</b>\n\n"
        f"┃ 📨 Delivered : <code>{sent}</code>\n"
        f"┃ ❌ Failed : <code>{failed}</code>\n"
        f"┃ 👥 Total : <code>{len(users)}</code>",
        message.chat.id,
        status.message_id
    )


# =====================================================
# ADMIN SLASH COMMANDS
# =====================================================
@bot.message_handler(commands=["maint"])
def maint_cmd(message):
    if not is_admin(message.from_user.id):
        return
    parts = message.text.split()
    if len(parts) == 2 and parts[1].lower() in ("on", "off", "1", "0"):
        new_val = "1" if parts[1].lower() in ("on", "1") else "0"
    else:
        new_val = "0" if is_maintenance() else "1"
    set_setting("maintenance", new_val)
    state_str = "🔴 ACTIVE (Users Locked)" if new_val == "1" else "🟢 OFF (Normal Mode)"
    bot.reply_to(message, f"🛠️ <b>Maintenance Mode is now:</b> {state_str}")


@bot.message_handler(commands=["setlimit"])
def set_limit_cmd(message):
    if not is_admin(message.from_user.id):
        return
    parts = message.text.split()
    if len(parts) != 2 or not parts[1].isdigit():
        bot.reply_to(message, "Usage: <code>/setlimit 50</code>")
        return
    set_setting("daily_limit", int(parts[1]))
    bot.reply_to(message, f"✅ Daily limit updated to <code>{parts[1]}</code>.")


@bot.message_handler(commands=["addbonus"])
def add_bonus_cmd(message):
    if not is_admin(message.from_user.id):
        return
    parts = message.text.split()
    if len(parts) != 3 or not parts[1].isdigit() or not parts[2].isdigit():
        bot.reply_to(message, "Usage: <code>/addbonus USER_ID AMOUNT</code>")
        return
    uid = int(parts[1])
    amount = int(parts[2])
    modify_bonus_credits(uid, amount)
    bot.reply_to(message, f"🎁 Added <code>{amount}</code> bonus credits to <code>{uid}</code>.")


@bot.message_handler(commands=["addvip"])
def add_vip_cmd(message):
    if not is_admin(message.from_user.id):
        return
    parts = message.text.split()
    if len(parts) != 2:
        bot.reply_to(message, "Usage: <code>/addvip USER_ID</code>")
        return
    try:
        uid = int(parts[1])
        with db_lock:
            conn = connect_db()
            conn.execute("UPDATE users SET is_vip=1 WHERE user_id=?", (uid,))
            conn.commit()
            conn.close()
        bot.reply_to(message, f"💎 VIP Granted to: <code>{uid}</code>")
    except ValueError:
        bot.reply_to(message, "❌ Invalid User ID.")


@bot.message_handler(commands=["delvip"])
def del_vip_cmd(message):
    if not is_admin(message.from_user.id):
        return
    parts = message.text.split()
    if len(parts) != 2:
        bot.reply_to(message, "Usage: <code>/delvip USER_ID</code>")
        return
    try:
        uid = int(parts[1])
        with db_lock:
            conn = connect_db()
            conn.execute("UPDATE users SET is_vip=0 WHERE user_id=?", (uid,))
            conn.commit()
            conn.close()
        bot.reply_to(message, f"✅ VIP Removed from: <code>{uid}</code>")
    except ValueError:
        bot.reply_to(message, "❌ Invalid User ID.")


@bot.message_handler(commands=["addadmin"])
def add_admin(message):
    if not is_admin(message.from_user.id):
        return
    parts = message.text.split()
    if len(parts) != 2:
        bot.reply_to(message, "Usage: <code>/addadmin USER_ID</code>")
        return
    try:
        uid = int(parts[1])
        with db_lock:
            conn = connect_db()
            conn.execute("INSERT INTO admins(user_id) VALUES(?)", (uid,))
            conn.commit()
            conn.close()
        bot.reply_to(message, f"✅ Admin Added: <code>{uid}</code>")
    except sqlite3.IntegrityError:
        bot.reply_to(message, "⚠️ Already an Admin.")
    except ValueError:
        bot.reply_to(message, "❌ Invalid User ID.")


@bot.message_handler(commands=["deladmin"])
def del_admin(message):
    if not is_admin(message.from_user.id):
        return
    parts = message.text.split()
    if len(parts) != 2:
        bot.reply_to(message, "Usage: <code>/deladmin USER_ID</code>")
        return
    try:
        uid = int(parts[1])
        if uid == ADMIN_ID:
            bot.reply_to(message, "❌ Main Admin cannot be removed.")
            return
        with db_lock:
            conn = connect_db()
            conn.execute("DELETE FROM admins WHERE user_id=?", (uid,))
            conn.commit()
            conn.close()
        bot.reply_to(message, f"✅ Admin Removed: <code>{uid}</code>")
    except ValueError:
        bot.reply_to(message, "❌ Invalid User ID.")


@bot.message_handler(commands=["ban"])
def ban_user(message):
    if not is_admin(message.from_user.id):
        return
    parts = message.text.split()
    if len(parts) != 2:
        bot.reply_to(message, "Usage: <code>/ban USER_ID</code>")
        return
    try:
        uid = int(parts[1])
        if is_admin(uid):
            bot.reply_to(message, "❌ Cannot ban an Admin.")
            return
        with db_lock:
            conn = connect_db()
            conn.execute("UPDATE users SET is_banned=1 WHERE user_id=?", (uid,))
            conn.commit()
            conn.close()
        bot.reply_to(message, f"🚫 User Banned: <code>{uid}</code>")
    except ValueError:
        bot.reply_to(message, "❌ Invalid User ID.")


@bot.message_handler(commands=["unban"])
def unban_user(message):
    if not is_admin(message.from_user.id):
        return
    parts = message.text.split()
    if len(parts) != 2:
        bot.reply_to(message, "Usage: <code>/unban USER_ID</code>")
        return
    try:
        uid = int(parts[1])
        with db_lock:
            conn = connect_db()
            conn.execute("UPDATE users SET is_banned=0 WHERE user_id=?", (uid,))
            conn.commit()
            conn.close()
        bot.reply_to(message, f"✅ User Unbanned: <code>{uid}</code>")
    except ValueError:
        bot.reply_to(message, "❌ Invalid User ID.")


@bot.message_handler(commands=["cancel"])
def cancel(message):
    bot.reply_to(
        message,
        "❌ <b>Operation Cancelled.</b>",
        reply_markup=main_menu(message.from_user.id)
    )


@bot.message_handler(content_types=["text"], func=lambda m: True)
def unknown(message):
    if not check_access(message):
        return
    bot.send_message(
        message.chat.id,
        "❓ <b>Unknown Input.</b>\n👇 Please use the colored menu buttons below or send a valid number.",
        reply_markup=main_menu(message.from_user.id)
    )


# =====================================================
# RUN BOT & SERVER
# =====================================================
if __name__ == "__main__":
    threading.Thread(target=run_flask, daemon=True).start()
    print("BMT FLASK SERVER STARTED")
    print("BMT TELEGRAM BOT STARTED")

    while True:
        try:
            bot.infinity_polling(
                skip_pending=True,
                timeout=30,
                long_polling_timeout=30
            )
        except KeyboardInterrupt:
            break
        except Exception as error:
            print("Polling Error:", error)
            time.sleep(5)
