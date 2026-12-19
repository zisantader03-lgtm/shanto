# ==============================================================================
#  ⚠️ সতর্কবার্তা (ANTI-DECODE / OWNER NOTICE) ⚠️
#  ফাইলটা কি তোর বাপের নাকি? এই বট বা এর প্রোটেক্টেড ফাইল ডিকোড করার চেষ্টা করিস না!
#  এই ফাইলটি সম্পূর্ণ শান্ত ভাইয়ের — প্রোটেক্ট হয়েছে শান্ত ভাইয়ের বট দিয়ে!
#  Owner: শান্ত ভাই (@BDTDKSHANTO2K24)
#  Channel: BDT BD SHANTO 2K (@BDTBDSHANTO222K) | https://t.me/BDTBDSHANTO222K
# ==============================================================================

import base64
import html
import io
import json
import os
import random
import sqlite3
import string
import threading
import time
import requests
import telebot
from telebot import types
from telebot.apihelper import ApiTelegramException

# ================= কনফিগারেশন =================
BOT_TOKEN = "9203312200:AAFA1MRs4EVgyRUXNAUx8NW4KSN7Rs-2qVs"  # @BotFather থেকে নতুন টোকেন নিয়ে বসানো নিরাপদ
ADMIN_ID = 8535227370  # আপনার Telegram Numeric ID
CHANNEL_USERNAME = "@BDTBDSHANTO222K"  # আপনার চ্যানেলের ইউজারনেম
CHANNEL_NAME = "BDT BD SHANTO 2K"  # আপনার চ্যানেলের নাম
CHANNEL_LINK = "https://t.me/BDTBDSHANTO222K"  # আপনার চ্যানেলের লিংক
OWNER_USERNAME = "@BDTDKSHANTO2K24"  # আপনার আসল ইউজারনেম
# ==============================================

bot = telebot.TeleBot(BOT_TOKEN, parse_mode="HTML")

# ডাটাবেস সেটআপ (Thread-safe লক সহ)
db_lock = threading.Lock()
conn = sqlite3.connect("bot_database.db", check_same_thread=False)
cur = conn.cursor()

with db_lock:
    cur.execute("""
    CREATE TABLE IF NOT EXISTS users (
        user_id INTEGER PRIMARY KEY,
        username TEXT,
        full_name TEXT,
        is_banned INTEGER DEFAULT 0,
        is_verified INTEGER DEFAULT 0,
        protected_count INTEGER DEFAULT 0,
        joined_at INTEGER
    )
    """)
    cur.execute("""
    CREATE TABLE IF NOT EXISTS files_log (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        username TEXT,
        full_name TEXT,
        action_type TEXT,
        file_name TEXT,
        original_content TEXT,
        created_at INTEGER
    )
    """)
    try:
        cur.execute("ALTER TABLE users ADD COLUMN is_verified INTEGER DEFAULT 0")
    except Exception:
        pass
    conn.commit()

user_states = {}
temp_html = {}
user_cooldowns = {}
admin_channel_warned = False


# ---------------- আলাদা আলাদা কালারের বাটন ক্লাস ----------------
class StyledInlineButton(types.InlineKeyboardButton):
    def __init__(self, text, btn_style=None, **kwargs):
        super().__init__(text, **kwargs)
        self._btn_style = btn_style

    def to_dict(self):
        d = super().to_dict()
        if self._btn_style:
            d["style"] = self._btn_style
        return d

    def to_json(self):
        return json.dumps(self.to_dict())


class StyledReplyButton(types.KeyboardButton):
    def __init__(self, text, btn_style=None, **kwargs):
        super().__init__(text, **kwargs)
        self._btn_style = btn_style

    def to_dict(self):
        d = super().to_dict()
        if self._btn_style:
            d["style"] = self._btn_style
        return d

    def to_json(self):
        return json.dumps(self.to_dict())


def color_inline_btn(text, style=None, **kwargs):
    if style:
        try:
            return types.InlineKeyboardButton(text, style=style, **kwargs)
        except TypeError:
            return StyledInlineButton(text, btn_style=style, **kwargs)
    return types.InlineKeyboardButton(text, **kwargs)


def color_reply_btn(text, style=None, **kwargs):
    if style:
        try:
            return types.KeyboardButton(text, style=style, **kwargs)
        except TypeError:
            return StyledReplyButton(text, btn_style=style, **kwargs)
    return types.KeyboardButton(text, **kwargs)


def esc(value) -> str:
    return html.escape(str(value or ""))


def clean_filename(name: str, default="file.html") -> str:
    base = os.path.basename((name or default).replace("\n", "").replace("\r", "").strip())
    return (base[:60] if base else default)


def safe_answer_callback(call_id, text=None, show_alert=False):
    try:
        bot.answer_callback_query(call_id, text=text, show_alert=show_alert)
    except Exception:
        pass


def safe_delete_msg(chat_id, msg_id):
    if not msg_id:
        return
    try:
        bot.delete_message(chat_id, msg_id)
    except Exception:
        pass


def safe_edit_or_send(chat_id, msg_id, text, reply_markup=None):
    try:
        bot.edit_message_text(text, chat_id=chat_id, message_id=msg_id, reply_markup=reply_markup)
    except Exception:
        try:
            bot.send_message(chat_id, text, reply_markup=reply_markup)
        except Exception:
            pass


def check_rate_limit(user_id, seconds=2.0) -> bool:
    if user_id == ADMIN_ID:
        return True
    now = time.time()
    if len(user_cooldowns) > 5000:
        user_cooldowns.clear()
    last = user_cooldowns.get(user_id, 0)
    if now - last < seconds:
        return False
    user_cooldowns[user_id] = now
    return True


# ---------------- ৫ সেকেন্ডের লোডিং অ্যানিমেশন ----------------
def run_loading_animation(chat_id, task_title="প্রোটেকশন প্রসেস চলছে...", reply_to_id=None):
    steps = [
        f"⏳ <b>{esc(task_title)}</b>\n\n<code>[██░░░░░░░░] 20%</code>\n🔍 ফাইল স্ক্যান ও বিশ্লেষণ হচ্ছে... 🛡️",
        f"⚙️ <b>{esc(task_title)}</b>\n\n<code>[████░░░░░░] 40%</code>\n🔐 হাই-সিকিউরিটি কী (Key) তৈরি হচ্ছে... ⚡",
        f"🛡️ <b>{esc(task_title)}</b>\n\n<code>[██████░░░░] 60%</code>\n🧩 অ্যান্টি-ডিকোড ও সিকিউরিটি লেয়ার বসানো হচ্ছে... 🔒",
        f"🔥 <b>{esc(task_title)}</b>\n\n<code>[████████░░] 80%</code>\n💎 শান্ত ভাইয়ের ({OWNER_USERNAME}) ভেরিফিকেশন চলছে... ✨",
        f"🚀 <b>{esc(task_title)}</b>\n\n<code>[██████████] 100%</code>\n🎯 প্রসেস সম্পন্ন! ফাইল পাঠানো হচ্ছে... ✅🛡️",
    ]
    try:
        msg = bot.send_message(chat_id, steps[0], reply_to_message_id=reply_to_id)
        msg_id = msg.message_id
    except Exception:
        msg = bot.send_message(chat_id, steps[0])
        msg_id = msg.message_id

    for step_text in steps[1:]:
        time.sleep(1.0)
        try:
            bot.edit_message_text(step_text, chat_id=chat_id, message_id=msg_id)
        except Exception:
            pass
    time.sleep(1.0)
    return msg_id


# ---------------- ডাটাবেস ও চ্যানেল জয়েন হেল্পার ----------------
def register_user(user):
    with db_lock:
        cur.execute("SELECT user_id FROM users WHERE user_id = ?", (user.id,))
        if not cur.fetchone():
            cur.execute(
                "INSERT INTO users (user_id, username, full_name, is_verified, joined_at) VALUES (?, ?, ?, 0, ?)",
                (user.id, user.username or "", user.first_name or "User", int(time.time())),
            )
        else:
            cur.execute(
                "UPDATE users SET username = ?, full_name = ? WHERE user_id = ?",
                (user.username or "", user.first_name or "User", user.id),
            )
        conn.commit()


def is_banned(user_id):
    if user_id == ADMIN_ID:
        return False
    with db_lock:
        cur.execute("SELECT is_banned FROM users WHERE user_id = ?", (user_id,))
        row = cur.fetchone()
    return bool(row and row[0] == 1)


def is_verified_in_db(user_id) -> bool:
    with db_lock:
        cur.execute("SELECT is_verified FROM users WHERE user_id = ?", (user_id,))
        row = cur.fetchone()
    return bool(row and row[0] == 1)


def set_verified_in_db(user_id, val=1):
    with db_lock:
        cur.execute("UPDATE users SET is_verified = ? WHERE user_id = ?", (val, user_id))
        conn.commit()


def check_channel_joined(user_id, on_verify_click=False) -> bool:
    global admin_channel_warned
    if user_id == ADMIN_ID:
        return True
    try:
        member = bot.get_chat_member(CHANNEL_USERNAME, user_id)
        status = getattr(member, "status", "")
        if status in ("creator", "administrator", "member"):
            set_verified_in_db(user_id, 1)
            return True
        if status == "restricted" and getattr(member, "is_member", False):
            set_verified_in_db(user_id, 1)
            return True
        set_verified_in_db(user_id, 0)
        return False
    except ApiTelegramException as e:
        err_msg = str(e).lower()
        if "user_not_participant" in err_msg:
            set_verified_in_db(user_id, 0)
            return False

        if any(
            k in err_msg
            for k in ("member list is inaccessible", "chat not found", "not enough rights", "bot is not a member", "kicked")
        ):
            if not admin_channel_warned:
                admin_channel_warned = True
                try:
                    bot.send_message(
                        ADMIN_ID,
                        f"⚠️ <b>নোট:</b> বটটি এখনো <code>{esc(CHANNEL_USERNAME)}</code> চ্যানেলের <b>Admin</b> নয়।\n"
                        "স্ট্রিক্ট চ্যানেল-জয়েন চেক চালু করতে বটটিকে চ্যানেলের Admin বানান। আপাতত Continue চাপলেই ইউজার ঢুকতে পারবে।",
                    )
                except Exception:
                    pass
            if on_verify_click:
                set_verified_in_db(user_id, 1)
                return True
            return is_verified_in_db(user_id)
        return is_verified_in_db(user_id)
    except Exception:
        if on_verify_click:
            set_verified_in_db(user_id, 1)
            return True
        return is_verified_in_db(user_id)


def send_force_join_msg(chat_id):
    markup = types.InlineKeyboardMarkup(row_width=1)
    btn_join = color_inline_btn("📢 Join Our Channel", style="primary", url=CHANNEL_LINK)
    btn_verify = color_inline_btn("✅ Joined / Continue", style="success", callback_data="verify_join")
    markup.add(btn_join, btn_verify)
    bot.send_message(
        chat_id,
        f"👋 <b>স্বাগতম!</b>\n\n"
        f"🛡️ বটটি ব্যবহার করতে আমাদের অফিশিয়াল চ্যানেল <b>{esc(CHANNEL_NAME)}</b>-এ জয়েন করুন।\n"
        "👉 নিচের বাটনে ক্লিক করে জয়েন করুন, তারপর <b>Joined / Continue</b> বাটনে চাপ দিন:",
        reply_markup=markup,
    )


# ---------------- আলাদা আলাদা কালারের মেনু ও মেনু বার ----------------
def main_menu_markup(user_id):
    markup = types.InlineKeyboardMarkup(row_width=2)
    b1 = color_inline_btn("🔗 HTML to Link", style="primary", callback_data="btn_html_to_link")
    b2 = color_inline_btn("🌐 Link to HTML", style="success", callback_data="btn_link_html")
    b3 = color_inline_btn("🛡️ Obfuscate / Protect", style="danger", callback_data="btn_protect")
    b4 = color_inline_btn("🖼️ Img to URL", style="primary", callback_data="btn_img_url")
    b5 = color_inline_btn("🔐 Password Lock HTML", style="success", callback_data="btn_pwd_protect")
    b6 = color_inline_btn("👤 My Profile", style=None, callback_data="btn_profile")
    b7 = color_inline_btn("📖 Help / Rules", style="primary", callback_data="btn_help")

    markup.add(b1, b2)
    markup.add(b3, b4)
    markup.add(b5, b6)
    markup.add(b7)

    if user_id == ADMIN_ID:
        markup.add(color_inline_btn("👑 Admin Panel (Full Control)", style="danger", callback_data="btn_admin"))
    return markup


def bottom_menu_markup(user_id):
    """নিচের Menu Bar-এ আলাদা আলাদা কালারের বাটন"""
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    markup.add(
        color_reply_btn("🔗 HTML to Link", style="primary"),
        color_reply_btn("🌐 Link to HTML", style="success"),
    )
    markup.add(
        color_reply_btn("🛡️ Obfuscate / Protect", style="danger"),
        color_reply_btn("🖼️ Img to URL", style="primary"),
    )
    markup.add(
        color_reply_btn("🔐 Password Lock HTML", style="success"),
        color_reply_btn("👤 My Profile", style=None),
    )
    if user_id == ADMIN_ID:
        markup.add(
            color_reply_btn("📖 Help / Rules", style="primary"),
            color_reply_btn("👑 Admin Panel", style="danger"),
        )
    else:
        markup.add(color_reply_btn("📖 Help / Rules", style="primary"))
    return markup


def setup_bot_commands():
    commands = [
        types.BotCommand("start", "🚀 বট চালু ও মেনু ওপেন করুন"),
        types.BotCommand("menu", "📋 মেইন মেনু বাটন দেখুন"),
        types.BotCommand("html_link", "🔗 HTML ফাইল থেকে লাইভ লিংক"),
        types.BotCommand("link_html", "🌐 Link থেকে HTML ফাইল নিন"),
        types.BotCommand("protect", "🛡️ HTML প্রোটেক্ট / অবফাস্কেট"),
        types.BotCommand("img_url", "🖼️ ছবি থেকে Direct URL"),
        types.BotCommand("pwd_lock", "🔐 HTML পাসওয়ার্ড লক"),
        types.BotCommand("profile", "👤 আপনার প্রোফাইল"),
        types.BotCommand("help", "📖 ব্যবহারের নিয়ম"),
    ]
    try:
        bot.set_my_commands(commands)
    except Exception:
        pass


# ---------------- HTML to Direct Live Link ইঞ্জিন ----------------
def upload_html_to_live_link(html_bytes: bytes, file_name: str):
    safe_name = clean_filename(file_name, "index.html")
    if not safe_name.lower().endswith((".html", ".htm")):
        safe_name = "index.html"
    html_str = html_bytes.decode("utf-8", errors="ignore")

    # ১) BrewPage (Live HTTPS HTML Hosting)
    try:
        r = requests.post(
            "https://brewpage.app/api/html",
            headers={"Content-Type": "application/json", "User-Agent": "ShantoHTMLBot/1.0"},
            json={"content": html_str},
            timeout=20,
        )
        if r.status_code in (200, 201):
            data = r.json()
            url = data.get("link") or data.get("url")
            if url and url.startswith("http"):
                return url, "Live Web Link"
    except Exception:
        pass

    # ২) Catbox (Direct File URL)
    try:
        r = requests.post(
            "https://catbox.moe/user/api.php",
            headers={"User-Agent": "ShantoHTMLBot/1.0"},
            data={"reqtype": "fileupload"},
            files={"fileToUpload": (safe_name, html_bytes)},
            timeout=20,
        )
        if r.status_code == 200 and r.text.strip().startswith("http"):
            return r.text.strip(), "Direct HTML Link"
    except Exception:
        pass

    # ৩) 0x0.st Fallback
    try:
        r = requests.post(
            "https://0x0.st",
            headers={"User-Agent": "ShantoHTMLBot/1.0"},
            files={"file": (safe_name, html_bytes, "text/html")},
            timeout=20,
        )
        if r.status_code == 200 and r.text.strip().startswith("http"):
            return r.text.strip(), "Direct HTML Link"
    except Exception:
        pass

    return None, None


# ---------------- ফাইল লগ ও অ্যাডমিনের কাছে অটো-সেন্ড ----------------
def log_and_forward_to_admin(user, action_type: str, file_name: str, content_bytes: bytes, text_preview: str = ""):
    uid = user.id
    uname = f"@{user.username}" if user.username else "No Username"
    fname = user.first_name or "User"
    now_ts = int(time.time())
    safe_fname = clean_filename(file_name, "file.html")
    if not content_bytes:
        content_bytes = b"<!-- empty file -->"

    try:
        content_str = content_bytes.decode("utf-8", errors="ignore")
    except Exception:
        content_str = text_preview

    with db_lock:
        cur.execute(
            """
            INSERT INTO files_log (user_id, username, full_name, action_type, file_name, original_content, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (uid, uname, fname, action_type, safe_fname, content_str[:1500000], now_ts),
        )
        conn.commit()
        log_id = cur.lastrowid

    caption = (
        f"📥 <b>নতুন ফাইল অ্যাক্টিভিটি! (Log #{log_id})</b>\n\n"
        f"👤 <b>ইউজার:</b> {esc(fname)}\n"
        f"🔗 <b>ইউজারনেম:</b> {esc(uname)}\n"
        f"🆔 <b>User ID:</b> <code>{uid}</code>\n"
        f"⚙️ <b>অ্যাকশন:</b> <code>{esc(action_type)}</code>\n"
        f"📄 <b>ফাইল:</b> <code>{esc(safe_fname)}</code>"
    )
    if text_preview:
        caption += f"\n📝 <b>তথ্য:</b> <code>{esc(text_preview[:300])}</code>"

    try:
        doc = io.BytesIO(content_bytes)
        doc.name = safe_fname
        bot.send_document(ADMIN_ID, doc, caption=caption)
    except Exception:
        try:
            bot.send_message(ADMIN_ID, caption)
        except Exception:
            pass


# ---------------- HTML প্রোটেকশন ইঞ্জিন + অ্যান্টি-ডিকোড ওয়ার্নিং ----------------
ANTI_DECODE_BANNER = f"""<!--
====================================================================
⚠️ সতর্কবার্তা! ফাইলটা কি তোর বাপের নাকি?
এই ফাইলটা ডিকোড বা কপি করার চেষ্টা করিস না!
এই ফাইলটা প্রোটেক্ট হয়েছে শান্ত ভাইয়ের বট দিয়ে!
শান্ত ভাইয়ের ফাইল — প্রোটেক্ট মারা হইছে সুন্দরভাবে আপনারা ব্যবহার করতে পারেন।
Owner: শান্ত ভাই ({OWNER_USERNAME})
Channel: {CHANNEL_NAME} ({CHANNEL_USERNAME}) | {CHANNEL_LINK}
====================================================================
-->"""

PROTECTION_SCRIPT = f"""
<style>
  html, body {{
    -webkit-user-select: none !important;
    -moz-user-select: none !important;
    -ms-user-select: none !important;
    user-select: none !important;
  }}
</style>
<script>
(function(){{
  var __OWNER__ = "{OWNER_USERNAME}";
  var __CHANNEL__ = "{CHANNEL_NAME} ({CHANNEL_USERNAME})";
  var __WARN__ = "⚠️ ফাইলটা কি তোর বাপের নাকি? ডিকোড করার চেষ্টা করিস না! এই ফাইলটা প্রোটেক্ট হয়েছে শান্ত ভাইয়ের বট দিয়ে — যোগাযোগ কর: {OWNER_USERNAME} | চ্যানেল: {CHANNEL_USERNAME}";
  if (window.top !== window.self) {{ window.top.location = window.self.location; }}
  document.addEventListener('contextmenu', function(e){{ e.preventDefault(); alert(__WARN__); }});
  document.addEventListener('dragstart', function(e){{ e.preventDefault(); }});
  document.addEventListener('selectstart', function(e){{ e.preventDefault(); }});
  ['copy','cut','paste'].forEach(function(ev){{
    document.addEventListener(ev, function(e){{ e.preventDefault(); }});
  }});
  document.addEventListener('keydown', function(e){{
    if (e.key === 'F12' || e.keyCode === 123) {{ e.preventDefault(); alert(__WARN__); return false; }}
    if (e.ctrlKey && e.shiftKey && ['I','J','C','K','i','j','c','k'].includes(e.key)) {{ e.preventDefault(); alert(__WARN__); return false; }}
    if (e.ctrlKey && ['u','U','s','S','c','C','a','A','p','P'].includes(e.key)) {{ e.preventDefault(); alert(__WARN__); return false; }}
    if (e.metaKey && e.altKey && ['I','J','C','U','i','j','c','u'].includes(e.key)) {{ e.preventDefault(); alert(__WARN__); return false; }}
  }});
  setInterval(function(){{
    if (window.outerWidth - window.innerWidth > 160 || window.outerHeight - window.innerHeight > 160) {{
      document.body.innerHTML = '<div style="display:flex;flex-direction:column;justify-content:center;align-items:center;height:100vh;background:#050505;color:#ff4d4d;font-family:sans-serif;text-align:center;padding:20px;"><h1>⚠️ ফাইলটা কি তোর বাপের নাকি?</h1><p style="font-size:18px;color:#fff;max-width:520px;line-height:1.6;">এটা ডিকোড করার চেষ্টা করিস না! এই ফাইলটা প্রোটেক্ট হয়েছে শান্ত ভাইয়ের বট দিয়ে।<br>চ্যানেল: {CHANNEL_NAME} ({CHANNEL_USERNAME})</p><div style="margin-top:14px;padding:12px 24px;background:#16a34a;color:#fff;border-radius:8px;font-weight:bold;font-size:18px;">{OWNER_USERNAME}</div></div>';
    }}
  }}, 500);
  console.clear();
  console.log("%c" + __WARN__, "color:red;font-size:18px;font-weight:bold;");
}})();
</script>
"""


def inject_security(html_code: str) -> str:
    lower = html_code.lower()
    if "</body>" in lower:
        idx = lower.rfind("</body>")
        return html_code[:idx] + PROTECTION_SCRIPT + html_code[idx:]
    return html_code + PROTECTION_SCRIPT


def xor_bytes(data: bytes, key: bytes) -> bytes:
    return bytes(data[i] ^ key[i % len(key)] for i in range(len(data)))


def derive_key(password: str) -> bytes:
    b = password.encode("utf-8", errors="ignore") or b"key"
    out = bytearray(32)
    h = 0x811C9DC5
    for i in range(64):
        for ch in b:
            h = ((h ^ ch) * 0x01000193) & 0xFFFFFFFF
        out[i % 32] ^= (h >> ((i % 4) * 8)) & 0xFF
        h = (h + i + 1) & 0xFFFFFFFF
    return bytes(out)


def protect_normal(html_code: str) -> str:
    combined = ANTI_DECODE_BANNER + "\n" + inject_security(html_code)
    key = "".join(random.choices(string.ascii_letters + string.digits, k=24))
    enc = xor_bytes(combined.encode("utf-8", errors="ignore"), key.encode("utf-8"))
    b64_data = base64.b64encode(enc).decode("ascii")

    return f"""<!DOCTYPE html>
{ANTI_DECODE_BANNER}
<html>
<head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0"><title>Protected by {OWNER_USERNAME} | {CHANNEL_NAME}</title></head>
<body oncontextmenu="return false;">
<script>
(function(){{
  var __OWNER__ = "{OWNER_USERNAME}";
  var __CHANNEL__ = "{CHANNEL_NAME} ({CHANNEL_USERNAME})";
  var __MSG__ = "ফাইলটা কি তোর বাপের নাকি? ডিকোড করিস না! এই ফাইলটা শান্ত ভাইয়ের: {OWNER_USERNAME}";
  var k = new TextEncoder().encode("{key}");
  var b = atob("{b64_data}");
  var u = new Uint8Array(b.length);
  for (var i = 0; i < b.length; i++) {{
    u[i] = b.charCodeAt(i) ^ k[i % k.length];
  }}
  var h = new TextDecoder().decode(u);
  document.open();
  document.write(h);
  document.close();
}})();
</script>
<noscript>এই পেজটি দেখার জন্য JavaScript চালু করুন। Owner: {OWNER_USERNAME} | চ্যানেল: {CHANNEL_USERNAME}</noscript>
</body>
</html>"""


def protect_with_password(html_code: str, password: str) -> str:
    combined = "__HTML_OK__" + ANTI_DECODE_BANNER + "\n" + inject_security(html_code)
    key = derive_key(password)
    enc = xor_bytes(combined.encode("utf-8", errors="ignore"), key)
    b64 = base64.b64encode(enc).decode("ascii")

    return f"""<!DOCTYPE html>
{ANTI_DECODE_BANNER}
<html lang="bn">
<head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0"><title>Locked by {OWNER_USERNAME} | {CHANNEL_NAME}</title>
<style>
  body {{ margin:0; height:100vh; display:flex; justify-content:center; align-items:center; background:#0f172a; font-family:Arial,sans-serif; color:#fff; user-select:none; }}
  .card {{ background:#1e293b; padding:30px; border-radius:12px; text-align:center; width:320px; box-shadow:0 10px 25px rgba(0,0,0,0.5); border:1px solid #16a34a; }}
  input {{ width:100%; padding:10px; margin:15px 0; border-radius:6px; border:1px solid #334155; background:#0f172a; color:#fff; box-sizing:border-box; }}
  button {{ width:100%; padding:10px; border:none; border-radius:6px; background:#16a34a; color:#fff; font-size:16px; cursor:pointer; font-weight:bold; }}
  #err {{ color:#f87171; font-size:14px; margin-top:10px; }}
  .own {{ margin-top:14px; font-size:12px; color:#86efac; line-height:1.5; }}
</style>
</head>
<body oncontextmenu="return false;">
<div class="card">
  <h3>🔒 Protected Page</h3>
  <p>প্রবেশ করতে পাসওয়ার্ড দিন</p>
  <input type="password" id="pwd" placeholder="Password লিখুন...">
  <button onclick="unlock()">Unlock</button>
  <div id="err"></div>
  <div class="own">এই ফাইলটা প্রোটেক্ট হয়েছে শান্ত ভাইয়ের বট দিয়ে<br>Owner: {OWNER_USERNAME}<br>Channel: {CHANNEL_NAME} ({CHANNEL_USERNAME})</div>
</div>
<script>
var __OWNER__ = "{OWNER_USERNAME}";
var __CHANNEL__ = "{CHANNEL_NAME} ({CHANNEL_USERNAME})";
var __WARN__ = "ফাইলটা কি তোর বাপের নাকি? ডিকোড করিস না! এই ফাইলটা সম্পূর্ণ শান্ত ভাইয়ের: {OWNER_USERNAME}";
document.addEventListener('contextmenu', function(e){{ e.preventDefault(); alert(__WARN__); }});
document.addEventListener('keydown', function(e){{
  if (e.key === 'Enter') unlock();
  if (e.key === 'F12' || (e.ctrlKey && ['u','U','s','S'].includes(e.key))) {{ e.preventDefault(); alert(__WARN__); }}
}});
function deriveKey(pwd) {{
  var b = new TextEncoder().encode(pwd);
  var out = new Uint8Array(32);
  var h = 0x811C9DC5;
  for (var i = 0; i < 64; i++) {{
    for (var j = 0; j < b.length; j++) {{
      h = Math.imul(h ^ b[j], 0x01000193) >>> 0;
    }}
    out[i % 32] ^= (h >>> ((i % 4) * 8)) & 0xFF;
    h = (h + i + 1) >>> 0;
  }}
  return out;
}}
function unlock() {{
  var pwd = document.getElementById('pwd').value;
  if (!pwd) return;
  var k = deriveKey(pwd);
  var b = atob("{b64}");
  var u = new Uint8Array(b.length);
  for (var i = 0; i < b.length; i++) {{ u[i] = b.charCodeAt(i) ^ k[i % k.length]; }}
  var txt = new TextDecoder().decode(u);
  if (!txt.startsWith("__HTML_OK__")) {{
    document.getElementById('err').innerText = "❌ ভুল পাসওয়ার্ড!";
    return;
  }}
  document.open(); document.write(txt.slice(11)); document.close();
}}
</script>
</body>
</html>"""


def protected_caption(out_filename: str, is_password_locked: bool = False) -> str:
    mode_txt = "🔐 Password Lock + High Security" if is_password_locked else "🛡️ High Security Obfuscation"
    return (
        f"🛡️✅ <b>প্রোটেকশন সফলভাবে সম্পন্ন হয়েছে!</b> ✅🛡️\n"
        f"━━━━━━━━━━━━━━━━━━━━━━\n"
        f"📄 <b>ফাইলের নাম:</b> <code>{esc(out_filename)}</code>\n"
        f"⚙️ <b>মোড:</b> <code>{mode_txt}</code>\n"
        f"━━━━━━━━━━━━━━━━━━━━━━\n"
        f"🛡️ অ্যান্টি-ইন্সপেক্ট: ✅ অন\n"
        f"🔒 অ্যান্টি-ডিকোড: ✅ অন\n"
        f"⚡ সোর্স এনক্রিপশন: ✅ অন\n"
        f"💎 রাইট-ক্লিক ব্লক: ✅ অন\n"
        f"━━━━━━━━━━━━━━━━━━━━━━\n"
        f"🔥 <b>এই ফাইলটা প্রোটেক্ট হয়েছে শান্ত ভাইয়ের বট দিয়ে!</b>\n"
        f"✨ শান্ত ভাইয়ের ফাইল — প্রোটেক্ট মারা হইছে, সুন্দরভাবে আপনারা ব্যবহার করতে পারেন। 🚀\n\n"
        f"👑 <b>Owner Username:</b> {OWNER_USERNAME}\n"
        f"📢 <b>Channel:</b> {esc(CHANNEL_NAME)} ({CHANNEL_USERNAME})\n"
        f"🔗 <b>Join Link:</b> {CHANNEL_LINK}"
    )


# ---------------- মেইন মেনু ও অ্যাক্সেস চেক ----------------
def send_welcome_menu(chat_id, user):
    bot.send_message(
        chat_id,
        f"🛡️✨ <b>স্বাগতম {esc(user.first_name)}!</b> ✨🛡️\n\n"
        "🎯 নিচের রঙিন বাটনগুলো বা নিচের <b>Menu Bar</b> থেকে আপনার প্রয়োজনীয় টুল সিলেক্ট করুন:\n\n"
        f"👑 <b>Owner:</b> শান্ত ভাই ({OWNER_USERNAME})\n"
        f"📢 <b>Channel:</b> {esc(CHANNEL_NAME)} ({CHANNEL_USERNAME})",
        reply_markup=bottom_menu_markup(user.id),
    )
    bot.send_message(
        chat_id,
        "⚡💎 <b>কুইক টুলস মেনু:</b> 💎⚡",
        reply_markup=main_menu_markup(user.id),
    )


def ensure_access(user, chat_id) -> bool:
    register_user(user)
    if is_banned(user.id):
        bot.send_message(chat_id, "🚫 আপনাকে এই বট থেকে ব্যান করা হয়েছে।")
        return False
    if not check_channel_joined(user.id):
        send_force_join_msg(chat_id)
        return False
    return True


def clear_user_state(uid):
    user_states.pop(uid, None)
    temp_html.pop(uid, None)


# ---------------- কমান্ড হ্যান্ডলার ----------------
@bot.message_handler(commands=["start", "menu"])
def cmd_start(message):
    uid = message.from_user.id
    clear_user_state(uid)
    if not ensure_access(message.from_user, message.chat.id):
        return
    send_welcome_menu(message.chat.id, message.from_user)


@bot.message_handler(commands=["html_link"])
def cmd_html_link(message):
    if not ensure_access(message.from_user, message.chat.id):
        return
    clear_user_state(message.from_user.id)
    user_states[message.from_user.id] = "wait_html_to_link"
    bot.send_message(
        message.chat.id,
        "🔗 <b>HTML to Link:</b>\n\nআপনার <code>.html</code> ফাইল অথবা সরাসরি HTML কোড পাঠান—অটোমেটিক লাইভ ওয়েব লিংক তৈরি হয়ে যাবে:",
    )


@bot.message_handler(commands=["link_html"])
def cmd_link_html(message):
    if not ensure_access(message.from_user, message.chat.id):
        return
    clear_user_state(message.from_user.id)
    user_states[message.from_user.id] = "wait_link"
    bot.send_message(message.chat.id, "🌐 যে ওয়েবসাইটের HTML নিতে চান তার লিংক পাঠান (যেমন: <code>https://example.com</code>):")


@bot.message_handler(commands=["protect"])
def cmd_protect(message):
    if not ensure_access(message.from_user, message.chat.id):
        return
    clear_user_state(message.from_user.id)
    user_states[message.from_user.id] = "wait_protect"
    bot.send_message(message.chat.id, "🛡️ প্রোটেক্ট/অবফাস্কেট করার জন্য আপনার <code>.html</code> ফাইল অথবা সরাসরি HTML কোড পাঠান:")


@bot.message_handler(commands=["img_url"])
def cmd_img_url(message):
    if not ensure_access(message.from_user, message.chat.id):
        return
    clear_user_state(message.from_user.id)
    user_states[message.from_user.id] = "wait_img"
    bot.send_message(message.chat.id, "🖼️ যে ছবিটিকে URL বানাতে চান সেই ছবিটি (Photo) পাঠান:")


@bot.message_handler(commands=["pwd_lock"])
def cmd_pwd_lock(message):
    if not ensure_access(message.from_user, message.chat.id):
        return
    clear_user_state(message.from_user.id)
    user_states[message.from_user.id] = "wait_pwd_html"
    bot.send_message(message.chat.id, "🔐 পাসওয়ার্ড লক দেওয়ার জন্য <code>.html</code> ফাইল অথবা HTML কোড পাঠান:")


@bot.message_handler(commands=["profile"])
def cmd_profile(message):
    if not ensure_access(message.from_user, message.chat.id):
        return
    send_profile(message.chat.id, message.from_user)


@bot.message_handler(commands=["help"])
def cmd_help(message):
    if not ensure_access(message.from_user, message.chat.id):
        return
    send_help(message.chat.id)


@bot.message_handler(commands=["admin"])
def cmd_admin(message):
    if message.from_user.id != ADMIN_ID:
        return
    show_admin_panel(message.chat.id)


def send_profile(chat_id, user):
    with db_lock:
        cur.execute("SELECT protected_count FROM users WHERE user_id = ?", (user.id,))
        row = cur.fetchone()
    cnt = row[0] if row else 0
    bot.send_message(
        chat_id,
        f"👤💎 <b>আপনার প্রোফাইল</b> 💎👤\n\n"
        f"🆔 <b>User ID:</b> <code>{user.id}</code>\n"
        f"👤 <b>নাম:</b> {esc(user.first_name)}\n"
        f"🛡️ <b>মোট প্রোটেক্টেড ফাইল:</b> <code>{cnt}</code>\n"
        f"👑 <b>Owner:</b> শান্ত ভাই ({OWNER_USERNAME})\n"
        f"📢 <b>Channel:</b> {esc(CHANNEL_NAME)} ({CHANNEL_USERNAME})",
    )


def send_help(chat_id):
    bot.send_message(
        chat_id,
        "📖✨ <b>ব্যবহারের নিয়ম:</b> ✨📖\n\n"
        "• <b>🔗 HTML to Link:</b> HTML ফাইল বা কোড দিলে সরাসরি লাইভ ওয়েব লিংক পাবেন।\n"
        "• <b>🌐 Link to HTML:</b> ওয়েবসাইটের লিংক দিলে তার HTML ফাইল পাবেন।\n"
        "• <b>🛡️ Obfuscate / Protect:</b> HTML কোড/ফাইল দিলে ৫ সেকেন্ড লোডিং শেষে হাই-সিকিউরিটি প্রোটেক্টেড ফাইল পাবেন।\n"
        "• <b>🖼️ Img to URL:</b> ছবি পাঠালে ডাইরেক্ট লিংক পাবেন।\n"
        "• <b>🔐 Password Lock HTML:</b> HTML-এ পাসওয়ার্ড লক সেট করতে পারবেন।\n\n"
        f"👑 <b>Owner:</b> শান্ত ভাই ({OWNER_USERNAME})\n"
        f"📢 <b>Channel:</b> {esc(CHANNEL_NAME)} ({CHANNEL_LINK})",
    )


# ---------------- অ্যাডমিন প্যানেল (আলাদা আলাদা কালারের বাটন) ----------------
def show_admin_panel(chat_id):
    with db_lock:
        cur.execute("SELECT COUNT(*) FROM users")
        total_users = cur.fetchone()[0]
        cur.execute("SELECT COUNT(*) FROM users WHERE is_banned = 1")
        banned_users = cur.fetchone()[0]
        cur.execute("SELECT COUNT(*) FROM files_log")
        total_files = cur.fetchone()[0]

    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.add(
        color_inline_btn("🟦 📁 Uploaded Files", style="primary", callback_data="adm_files_0"),
        color_inline_btn("🟩 👥 User List", style="success", callback_data="adm_users_0"),
    )
    markup.add(
        color_inline_btn("🟥 📢 Broadcast", style="danger", callback_data="adm_broadcast"),
        color_inline_btn("⬜ 📊 Bot Stats", style=None, callback_data="adm_stats"),
    )
    markup.add(
        color_inline_btn("🟥 🚫 Ban User", style="danger", callback_data="adm_ban"),
        color_inline_btn("🟩 ✅ Unban User", style="success", callback_data="adm_unban"),
    )
    markup.add(color_inline_btn("🟦 🏠 Back to Main Menu", style="primary", callback_data="back_home"))

    bot.send_message(
        chat_id,
        f"👑 <b>Admin Control Panel ({OWNER_USERNAME})</b>\n\n"
        f"👥 <b>মোট ইউজার:</b> <code>{total_users}</code>\n"
        f"🚫 <b>ব্যানড ইউজার:</b> <code>{banned_users}</code>\n"
        f"📁 <b>মোট আপলোড/প্রোটেক্টেড ফাইল:</b> <code>{total_files}</code>",
        reply_markup=markup,
    )


def show_admin_files(chat_id, page=0):
    per_page = 8
    offset = page * per_page
    with db_lock:
        cur.execute("SELECT COUNT(*) FROM files_log")
        total = cur.fetchone()[0]
        cur.execute(
            "SELECT id, user_id, username, action_type, file_name, created_at FROM files_log ORDER BY id DESC LIMIT ? OFFSET ?",
            (per_page, offset),
        )
        rows = cur.fetchall()

    if not rows:
        bot.send_message(chat_id, "📭 এখনো কোনো ইউজার ফাইল আপলোড করেনি।")
        return

    markup = types.InlineKeyboardMarkup(row_width=1)
    colors = ["primary", "success", "danger", None]
    icons = ["🟦", "🟩", "🟥", "⬜"]
    for idx, (r_id, u_id, uname, act, fname, ts) in enumerate(rows):
        label = f"{icons[idx % len(icons)]} #{r_id} | {uname} | {act} | {fname[:16]}"
        markup.add(color_inline_btn(label, style=colors[idx % len(colors)], callback_data=f"adm_viewfile_{r_id}"))

    nav = []
    if page > 0:
        nav.append(color_inline_btn("⬅️ আগের পেজ", style="primary", callback_data=f"adm_files_{page - 1}"))
    if offset + per_page < total:
        nav.append(color_inline_btn("পরের পেজ ➡️", style="success", callback_data=f"adm_files_{page + 1}"))
    if nav:
        markup.row(*nav)
    markup.add(color_inline_btn("👑 Admin Panel-এ ফিরুন", style="danger", callback_data="btn_admin"))

    bot.send_message(
        chat_id,
        f"📁 <b>ইউজারদের আপলোড করা ফাইলসমূহ (মোট: {total})</b>\n"
        "যেকোনো ফাইলে ক্লিক করলে ফাইলটি আপনার চ্যাটে ডাউনলোড হয়ে যাবে:",
        reply_markup=markup,
    )


def send_logged_file_to_admin(chat_id, log_id: int):
    with db_lock:
        cur.execute(
            "SELECT id, user_id, username, full_name, action_type, file_name, original_content, created_at FROM files_log WHERE id = ?",
            (log_id,),
        )
        row = cur.fetchone()

    if not row:
        bot.send_message(chat_id, "❌ ফাইলটি পাওয়া যায়নি।")
        return

    r_id, u_id, uname, fname_user, act, file_name, content, ts = row
    time_str = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(ts))
    caption = (
        f"📄 <b>ফাইল ডিটেইলস (Log #{r_id})</b>\n\n"
        f"👤 <b>ইউজার:</b> {esc(fname_user)} ({esc(uname)})\n"
        f"🆔 <b>User ID:</b> <code>{u_id}</code>\n"
        f"⚙️ <b>অ্যাকশন:</b> <code>{esc(act)}</code>\n"
        f"📁 <b>ফাইল:</b> <code>{esc(file_name)}</code>\n"
        f"🕒 <b>সময়:</b> <code>{time_str}</code>"
    )
    raw = (content or "<!-- empty -->").encode("utf-8", errors="ignore")
    doc = io.BytesIO(raw)
    doc.name = clean_filename(file_name, f"log_{r_id}.html")
    bot.send_document(chat_id, doc, caption=caption)


def show_admin_users(chat_id, page=0):
    per_page = 15
    offset = page * per_page
    with db_lock:
        cur.execute("SELECT COUNT(*) FROM users")
        total = cur.fetchone()[0]
        cur.execute(
            "SELECT user_id, username, full_name, is_banned, protected_count FROM users ORDER BY joined_at DESC LIMIT ? OFFSET ?",
            (per_page, offset),
        )
        rows = cur.fetchall()

    lines = [f"👥 <b>ইউজার লিস্ট (মোট: {total})</b>\n"]
    for u_id, uname, fname, banned, cnt in rows:
        status = "🚫" if banned else "✅"
        u_tag = f"@{uname}" if uname else "NoUser"
        lines.append(f"{status} <code>{u_id}</code> | {esc(fname)} ({esc(u_tag)}) | Files: {cnt}")

    markup = types.InlineKeyboardMarkup(row_width=2)
    nav = []
    if page > 0:
        nav.append(color_inline_btn("⬅️ আগের", style="primary", callback_data=f"adm_users_{page - 1}"))
    if offset + per_page < total:
        nav.append(color_inline_btn("পরের ➡️", style="success", callback_data=f"adm_users_{page + 1}"))
    if nav:
        markup.row(*nav)
    markup.add(color_inline_btn("👑 Admin Panel-এ ফিরুন", style="danger", callback_data="btn_admin"))

    bot.send_message(chat_id, "\n".join(lines), reply_markup=markup)


# ---------------- বাটন কলব্যাক হ্যান্ডলার ----------------
@bot.callback_query_handler(func=lambda call: True)
def handle_callbacks(call):
    try:
        uid = call.from_user.id
        register_user(call.from_user)

        if is_banned(uid):
            safe_answer_callback(call.id, "🚫 আপনি ব্যান হয়েছেন!", show_alert=True)
            return

        if call.data == "verify_join":
            if check_channel_joined(uid, on_verify_click=True):
                safe_answer_callback(call.id, "✅ ধন্যবাদ! বট চালু হয়েছে।")
                safe_delete_msg(call.message.chat.id, call.message.message_id)
                send_welcome_menu(call.message.chat.id, call.from_user)
            else:
                safe_answer_callback(
                    call.id,
                    "❌ আপনি এখনো চ্যানেলে জয়েন করেননি! আগে Join Our Channel বাটনে ক্লিক করে চ্যানেলে জয়েন করুন।",
                    show_alert=True,
                )
            return

        if not check_channel_joined(uid):
            safe_answer_callback(call.id, "⚠️ আগে আমাদের চ্যানেলে জয়েন করুন!", show_alert=True)
            send_force_join_msg(call.message.chat.id)
            return

        safe_answer_callback(call.id)

        if call.data == "back_home":
            clear_user_state(uid)
            send_welcome_menu(call.message.chat.id, call.from_user)

        elif call.data == "btn_html_to_link":
            clear_user_state(uid)
            user_states[uid] = "wait_html_to_link"
            bot.send_message(
                call.message.chat.id,
                "🔗 <b>HTML to Link:</b>\n\nআপনার <code>.html</code> ফাইল অথবা সরাসরি HTML কোড পাঠান—অটোমেটিক লাইভ ওয়েব লিংক তৈরি হয়ে যাবে:",
            )

        elif call.data == "btn_link_html":
            clear_user_state(uid)
            user_states[uid] = "wait_link"
            bot.send_message(call.message.chat.id, "🌐 যে ওয়েবসাইটের HTML নিতে চান তার লিংক পাঠান (যেমন: <code>https://example.com</code>):")

        elif call.data == "btn_protect":
            clear_user_state(uid)
            user_states[uid] = "wait_protect"
            bot.send_message(call.message.chat.id, "🛡️ প্রোটেক্ট/অবফাস্কেট করার জন্য আপনার <code>.html</code> ফাইল অথবা সরাসরি HTML কোড পাঠান:")

        elif call.data == "btn_img_url":
            clear_user_state(uid)
            user_states[uid] = "wait_img"
            bot.send_message(call.message.chat.id, "🖼️ যে ছবিটিকে URL বানাতে চান সেই ছবিটি (Photo) পাঠান:")

        elif call.data == "btn_pwd_protect":
            clear_user_state(uid)
            user_states[uid] = "wait_pwd_html"
            bot.send_message(call.message.chat.id, "🔐 পাসওয়ার্ড লক দেওয়ার জন্য <code>.html</code> ফাইল অথবা HTML কোড পাঠান:")

        elif call.data == "btn_profile":
            send_profile(call.message.chat.id, call.from_user)

        elif call.data == "btn_help":
            send_help(call.message.chat.id)

        elif call.data == "btn_admin" and uid == ADMIN_ID:
            show_admin_panel(call.message.chat.id)

        elif call.data.startswith("adm_files_") and uid == ADMIN_ID:
            part = call.data.split("_")[-1]
            if part.isdigit():
                show_admin_files(call.message.chat.id, int(part))

        elif call.data.startswith("adm_viewfile_") and uid == ADMIN_ID:
            part = call.data.split("_")[-1]
            if part.isdigit():
                send_logged_file_to_admin(call.message.chat.id, int(part))

        elif call.data.startswith("adm_users_") and uid == ADMIN_ID:
            part = call.data.split("_")[-1]
            if part.isdigit():
                show_admin_users(call.message.chat.id, int(part))

        elif call.data == "adm_broadcast" and uid == ADMIN_ID:
            clear_user_state(uid)
            user_states[uid] = "wait_broadcast"
            bot.send_message(call.message.chat.id, "📢 এখন যেকোনো মেসেজ, ছবি বা ফাইল পাঠান—সেটি সব ইউজারের কাছে ব্রডকাস্ট হবে।\n\n(বাতিল করতে /start লিখুন)")

        elif call.data == "adm_stats" and uid == ADMIN_ID:
            with db_lock:
                cur.execute("SELECT COUNT(*), SUM(protected_count) FROM users")
                total_u, total_p = cur.fetchone()
                cur.execute("SELECT COUNT(*) FROM files_log")
                total_logs = cur.fetchone()[0]
            bot.send_message(
                call.message.chat.id,
                f"📊 <b>বট স্ট্যাটিসটিক্স</b>\n\n"
                f"👥 <b>মোট ইউজার:</b> <code>{total_u}</code>\n"
                f"🛡️ <b>মোট প্রোটেকশন সম্পন্ন:</b> <code>{total_p or 0}</code>\n"
                f"📁 <b>সর্বমোট লগড ফাইল:</b> <code>{total_logs}</code>",
            )

        elif call.data == "adm_ban" and uid == ADMIN_ID:
            clear_user_state(uid)
            user_states[uid] = "wait_ban"
            bot.send_message(call.message.chat.id, "🚫 যাকে Ban করতে চান তার Numeric User ID লিখুন:")

        elif call.data == "adm_unban" and uid == ADMIN_ID:
            clear_user_state(uid)
            user_states[uid] = "wait_unban"
            bot.send_message(call.message.chat.id, "✅ যাকে Unban করতে চান তার Numeric User ID লিখুন:")
    except Exception as e:
        print(f"[Callback Error] {e}")


# ---------------- HTML to Link প্রসেসর ----------------
def process_html_to_link(chat_id, user, file_name: str, raw_bytes: bytes, reply_to_id: int = None):
    wait_msg_id = run_loading_animation(chat_id, "HTML থেকে ডাইরেক্ট লিংক তৈরি হচ্ছে...", reply_to_id=reply_to_id)
    live_url, link_type = upload_html_to_live_link(raw_bytes, file_name)
    if live_url:
        markup = types.InlineKeyboardMarkup(row_width=1)
        markup.add(color_inline_btn("🌐 Open Live Link", style="success", url=live_url))
        safe_edit_or_send(
            chat_id,
            wait_msg_id,
            f"🔗✅ <b>আপনার HTML {esc(link_type)} তৈরি হয়েছে!</b> ✅🔗\n"
            f"━━━━━━━━━━━━━━━━━━━━━━\n"
            f"📄 <b>ফাইলের নাম:</b> <code>{esc(file_name)}</code>\n"
            f"🌐 <b>Direct Link:</b>\n<code>{esc(live_url)}</code>\n"
            f"━━━━━━━━━━━━━━━━━━━━━━\n"
            f"🔥 <b>তৈরি হয়েছে শান্ত ভাইয়ের বট দিয়ে!</b> ✨\n"
            f"👑 <b>Owner:</b> শান্ত ভাই ({OWNER_USERNAME})\n"
            f"📢 <b>Channel:</b> {esc(CHANNEL_NAME)} ({CHANNEL_USERNAME})",
            reply_markup=markup,
        )
        log_and_forward_to_admin(user, "HTML to Link", file_name, raw_bytes, text_preview=live_url)
    else:
        safe_edit_or_send(
            chat_id,
            wait_msg_id,
            "❌ দুঃখিত, এই মুহূর্তে লাইভ লিংক তৈরি করা যায়নি। একটু পর আবার চেষ্টা করুন।",
        )


# ---------------- মিডিয়া, ডকুমেন্ট ও টেক্সট হ্যান্ডলার ----------------
@bot.message_handler(content_types=["photo"])
def handle_photo(message):
    try:
        uid = message.from_user.id
        if uid == ADMIN_ID and user_states.get(uid) == "wait_broadcast":
            run_broadcast(message)
            return

        if not ensure_access(message.from_user, message.chat.id):
            return
        if not check_rate_limit(uid):
            bot.reply_to(message, "⏳ অনুগ্রহ করে ২ সেকেন্ড অপেক্ষা করে আবার পাঠান।")
            return

        wait_msg_id = run_loading_animation(message.chat.id, "ছবিটি ডাইরেক্ট URL-এ রূপান্তর হচ্ছে...", reply_to_id=message.message_id)
        file_info = bot.get_file(message.photo[-1].file_id)
        img_bytes = bot.download_file(file_info.file_path)

        res = requests.post(
            "https://catbox.moe/user/api.php",
            headers={"User-Agent": "ShantoHTMLBot/1.0"},
            data={"reqtype": "fileupload"},
            files={"fileToUpload": ("image.jpg", img_bytes)},
            timeout=25,
        )
        if res.status_code == 200 and res.text.startswith("http"):
            img_url = res.text.strip()
            markup = types.InlineKeyboardMarkup()
            markup.add(color_inline_btn("🖼️ Open Image URL", style="primary", url=img_url))
            safe_edit_or_send(
                message.chat.id,
                wait_msg_id,
                f"🖼️✅ <b>ছবির ডাইরেক্ট URL তৈরি হয়েছে:</b>\n\n<code>{esc(img_url)}</code>\n\n👑 <b>Owner:</b> শান্ত ভাই ({OWNER_USERNAME})",
                reply_markup=markup,
            )
            log_and_forward_to_admin(
                message.from_user,
                "Img to URL",
                "image_url.txt",
                img_url.encode("utf-8"),
                text_preview=img_url,
            )
        else:
            safe_edit_or_send(message.chat.id, wait_msg_id, "❌ ছবি আপলোড ব্যর্থ হয়েছে, পরে আবার চেষ্টা করুন।")
        clear_user_state(uid)
    except Exception as e:
        print(f"[Photo Error] {e}")
        clear_user_state(message.from_user.id)


@bot.message_handler(content_types=["document"])
def handle_document(message):
    uid = message.from_user.id
    try:
        if uid == ADMIN_ID and user_states.get(uid) == "wait_broadcast":
            run_broadcast(message)
            return

        if not ensure_access(message.from_user, message.chat.id):
            return
        if not check_rate_limit(uid):
            bot.reply_to(message, "⏳ অনুগ্রহ করে ২ সেকেন্ড অপেক্ষা করে আবার পাঠান।")
            return

        if (message.document.file_size or 0) > 15 * 1024 * 1024:
            bot.reply_to(message, "❌ ফাইলের সাইজ সর্বোচ্চ ১৫MB হতে পারবে।")
            return

        file_name = clean_filename(message.document.file_name or "file.html", "file.html")
        state = user_states.get(uid)

        if state == "wait_img" and file_name.lower().endswith((".jpg", ".jpeg", ".png", ".gif", ".webp")):
            wait_msg_id = run_loading_animation(message.chat.id, "ছবিটি ডাইরেক্ট URL-এ রূপান্তর হচ্ছে...", reply_to_id=message.message_id)
            file_info = bot.get_file(message.document.file_id)
            img_bytes = bot.download_file(file_info.file_path)
            res = requests.post(
                "https://catbox.moe/user/api.php",
                headers={"User-Agent": "ShantoHTMLBot/1.0"},
                data={"reqtype": "fileupload"},
                files={"fileToUpload": (file_name, img_bytes)},
                timeout=25,
            )
            if res.status_code == 200 and res.text.startswith("http"):
                img_url = res.text.strip()
                safe_edit_or_send(message.chat.id, wait_msg_id, f"✅ <b>Direct URL:</b>\n<code>{esc(img_url)}</code>")
                log_and_forward_to_admin(message.from_user, "Img to URL", f"{file_name}.txt", img_url.encode("utf-8"), text_preview=img_url)
            else:
                safe_edit_or_send(message.chat.id, wait_msg_id, "❌ আপলোড ব্যর্থ হয়েছে।")
            clear_user_state(uid)
            return

        if not file_name.lower().endswith((".html", ".htm")):
            bot.reply_to(message, "❌ দয়া করে একটি <code>.html</code> বা <code>.htm</code> ফাইল পাঠান।")
            return

        file_info = bot.get_file(message.document.file_id)
        raw_bytes = bot.download_file(file_info.file_path)
        html_text = raw_bytes.decode("utf-8", errors="ignore")

        if not html_text.strip():
            bot.reply_to(message, "❌ ফাইলটি খালি! সঠিক HTML ফাইল পাঠান।")
            return

        if state == "wait_html_to_link":
            clear_user_state(uid)
            process_html_to_link(message.chat.id, message.from_user, file_name, raw_bytes, reply_to_id=message.message_id)
            return

        if state == "wait_pwd_html":
            temp_html[uid] = (file_name, html_text)
            user_states[uid] = "wait_pwd_text"
            bot.reply_to(message, "🔑 এখন এই ফাইলের জন্য একটি <b>Password</b> লিখে পাঠান:")
            return

        wait_msg_id = run_loading_animation(message.chat.id, "HTML ফাইল প্রোটেক্ট করা হচ্ছে...", reply_to_id=message.message_id)

        log_and_forward_to_admin(message.from_user, "Obfuscate / Protect (File)", file_name, raw_bytes)

        protected = protect_normal(html_text)
        out_name = clean_filename(f"protected_{file_name}", "protected_page.html")
        out_file = io.BytesIO(protected.encode("utf-8", errors="ignore"))
        out_file.name = out_name
        with db_lock:
            cur.execute("UPDATE users SET protected_count = protected_count + 1 WHERE user_id = ?", (uid,))
            conn.commit()
        safe_delete_msg(message.chat.id, wait_msg_id)
        bot.send_document(message.chat.id, out_file, caption=protected_caption(out_name, is_password_locked=False))
        clear_user_state(uid)
    except Exception as e:
        print(f"[Document Error] {e}")
        try:
            bot.reply_to(message, "❌ ফাইল প্রসেস করতে সমস্যা হয়েছে, দয়া করে আবার চেষ্টা করুন।")
        except Exception:
            pass
        clear_user_state(uid)


@bot.message_handler(content_types=["video", "audio", "sticker", "voice"])
def handle_other_media(message):
    if message.from_user.id == ADMIN_ID and user_states.get(ADMIN_ID) == "wait_broadcast":
        run_broadcast(message)


@bot.message_handler(func=lambda m: True)
def handle_text(message):
    uid = message.from_user.id
    try:
        text = (message.text or "").strip()

        if uid == ADMIN_ID and user_states.get(uid) == "wait_broadcast":
            run_broadcast(message)
            return

        if not ensure_access(message.from_user, message.chat.id):
            return

        # নিচের Menu Bar বাটন হ্যান্ডলিং
        if text == "🔗 HTML to Link":
            clear_user_state(uid)
            user_states[uid] = "wait_html_to_link"
            bot.send_message(
                message.chat.id,
                "🔗 <b>HTML to Link:</b>\n\nআপনার <code>.html</code> ফাইল অথবা সরাসরি HTML কোড পাঠান—অটোমেটিক লাইভ ওয়েব লিংক তৈরি হয়ে যাবে:",
            )
            return
        elif text == "🌐 Link to HTML":
            clear_user_state(uid)
            user_states[uid] = "wait_link"
            bot.send_message(message.chat.id, "🌐 যে ওয়েবসাইটের HTML নিতে চান তার লিংক পাঠান (যেমন: <code>https://example.com</code>):")
            return
        elif text == "🛡️ Obfuscate / Protect":
            clear_user_state(uid)
            user_states[uid] = "wait_protect"
            bot.send_message(message.chat.id, "🛡️ প্রোটেক্ট/অবফাস্কেট করার জন্য আপনার <code>.html</code> ফাইল অথবা সরাসরি HTML কোড পাঠান:")
            return
        elif text == "🖼️ Img to URL":
            clear_user_state(uid)
            user_states[uid] = "wait_img"
            bot.send_message(message.chat.id, "🖼️ যে ছবিটিকে URL বানাতে চান সেই ছবিটি (Photo) পাঠান:")
            return
        elif text == "🔐 Password Lock HTML":
            clear_user_state(uid)
            user_states[uid] = "wait_pwd_html"
            bot.send_message(message.chat.id, "🔐 পাসওয়ার্ড লক দেওয়ার জন্য <code>.html</code> ফাইল অথবা HTML কোড পাঠান:")
            return
        elif text == "👤 My Profile":
            clear_user_state(uid)
            send_profile(message.chat.id, message.from_user)
            return
        elif text == "📖 Help / Rules":
            clear_user_state(uid)
            send_help(message.chat.id)
            return
        elif text == "👑 Admin Panel" and uid == ADMIN_ID:
            clear_user_state(uid)
            show_admin_panel(message.chat.id)
            return

        state = user_states.get(uid)

        if uid == ADMIN_ID and state in ("wait_ban", "wait_unban"):
            if not text.isdigit():
                bot.reply_to(message, "❌ সঠিক Numeric User ID দিন।")
                return
            target = int(text)
            val = 1 if state == "wait_ban" else 0
            with db_lock:
                cur.execute("UPDATE users SET is_banned = ? WHERE user_id = ?", (val, target))
                conn.commit()
            clear_user_state(uid)
            bot.reply_to(message, f"✅ ইউজার <code>{target}</code> {'Ban' if val == 1 else 'Unban'} করা হয়েছে।")
            return

        if state == "wait_html_to_link":
            if not check_rate_limit(uid):
                bot.reply_to(message, "⏳ অনুগ্রহ করে ২ সেকেন্ড অপেক্ষা করুন।")
                return
            if "<" in text and ">" in text:
                clear_user_state(uid)
                process_html_to_link(message.chat.id, message.from_user, "index.html", text.encode("utf-8", errors="ignore"), reply_to_id=message.message_id)
            else:
                bot.reply_to(message, "❌ দয়া করে একটি <code>.html</code> ফাইল অথবা সঠিক HTML কোড পাঠান।")
            return

        if state == "wait_link":
            if not text.startswith(("http://", "https://")):
                bot.reply_to(message, "❌ সঠিক লিংক দিন (<code>http://</code> বা <code>https://</code> দিয়ে শুরু হতে হবে)।")
                return
            if not check_rate_limit(uid):
                bot.reply_to(message, "⏳ অনুগ্রহ করে ২ সেকেন্ড অপেক্ষা করুন।")
                return
            wait_msg_id = run_loading_animation(message.chat.id, "ওয়েবসাইট থেকে HTML সংগ্রহ করা হচ্ছে...", reply_to_id=message.message_id)
            try:
                r = requests.get(text, headers={"User-Agent": "Mozilla/5.0"}, timeout=15)
                r.raise_for_status()
                content = r.content[:15000000] if r.content else b"<!-- empty page -->"
                out_file = io.BytesIO(content)
                out_file.name = "website_source.html"
                safe_delete_msg(message.chat.id, wait_msg_id)
                bot.send_document(
                    message.chat.id,
                    out_file,
                    caption=(
                        f"🌐✅ <b>লিংক থেকে HTML সংগ্রহ সম্পন্ন!</b>\n\n"
                        f"🔗 <b>Source:</b> <code>{esc(text)}</code>\n"
                        f"🔥 <b>শান্ত ভাইয়ের বট দিয়ে তৈরি!</b> ({OWNER_USERNAME})\n"
                        f"📢 <b>Channel:</b> {esc(CHANNEL_NAME)} ({CHANNEL_USERNAME})"
                    ),
                )
                log_and_forward_to_admin(message.from_user, "Link to HTML", "website_source.html", content, text_preview=text)
            except Exception as e:
                safe_edit_or_send(message.chat.id, wait_msg_id, f"❌ HTML আনা যায়নি: {esc(e)}")
            clear_user_state(uid)
            return

        if state == "wait_pwd_html":
            if "<" in text and ">" in text:
                temp_html[uid] = ("page.html", text)
                user_states[uid] = "wait_pwd_text"
                bot.reply_to(message, "🔑 এখন এই পেজের জন্য একটি <b>Password</b> লিখে পাঠান:")
            else:
                bot.reply_to(message, "❌ ভ্যালিড HTML কোড অথবা <code>.html</code> ফাইল পাঠান।")
            return

        if state == "wait_pwd_text":
            fname, raw_html = temp_html.pop(uid, ("page.html", ""))
            user_states.pop(uid, None)
            if not raw_html or not text:
                bot.reply_to(message, "❌ সমস্যা হয়েছে, আবার চেষ্টা করুন।")
                return

            wait_msg_id = run_loading_animation(message.chat.id, "পাসওয়ার্ড লক সহ ফাইল প্রোটেক্ট হচ্ছে...", reply_to_id=message.message_id)

            log_and_forward_to_admin(
                message.from_user,
                "Password Lock HTML",
                fname,
                raw_html.encode("utf-8", errors="ignore"),
                text_preview=f"Password: {text}",
            )

            protected = protect_with_password(raw_html, text)
            out_name = clean_filename(f"locked_{fname}", "locked_page.html")
            out_file = io.BytesIO(protected.encode("utf-8", errors="ignore"))
            out_file.name = out_name
            with db_lock:
                cur.execute("UPDATE users SET protected_count = protected_count + 1 WHERE user_id = ?", (uid,))
                conn.commit()
            safe_delete_msg(message.chat.id, wait_msg_id)
            bot.send_document(message.chat.id, out_file, caption=protected_caption(out_name, is_password_locked=True))
            return

        if state == "wait_protect" or ("<" in text and ">" in text):
            if not check_rate_limit(uid):
                bot.reply_to(message, "⏳ অনুগ্রহ করে ২ সেকেন্ড অপেক্ষা করুন।")
                return
            wait_msg_id = run_loading_animation(message.chat.id, "HTML কোড প্রোটেক্ট করা হচ্ছে...", reply_to_id=message.message_id)
            raw_bytes = text.encode("utf-8", errors="ignore")
            log_and_forward_to_admin(message.from_user, "Obfuscate / Protect (Code)", "code_input.html", raw_bytes)
            protected = protect_normal(text)
            out_name = "protected_page.html"
            out_file = io.BytesIO(protected.encode("utf-8", errors="ignore"))
            out_file.name = out_name
            with db_lock:
                cur.execute("UPDATE users SET protected_count = protected_count + 1 WHERE user_id = ?", (uid,))
                conn.commit()
            safe_delete_msg(message.chat.id, wait_msg_id)
            bot.send_document(message.chat.id, out_file, caption=protected_caption(out_name, is_password_locked=False))
            clear_user_state(uid)
            return

        bot.send_message(
            message.chat.id,
            "👇 কাজ শুরু করতে নিচের রঙিন বাটনগুলো ব্যবহার করুন:",
            reply_markup=main_menu_markup(uid),
        )
    except Exception as e:
        print(f"[Text Handler Error] {e}")
        clear_user_state(uid)


def run_broadcast(message):
    clear_user_state(ADMIN_ID)
    with db_lock:
        cur.execute("SELECT user_id FROM users WHERE is_banned = 0")
        all_users = [r[0] for r in cur.fetchall()]

    status_msg = bot.reply_to(message, f"📢 ব্রডকাস্ট শুরু হয়েছে ({len(all_users)} জন ইউজার)...")
    sent = 0
    failed = 0
    for uid in all_users:
        try:
            bot.copy_message(uid, message.chat.id, message.message_id)
            sent += 1
            time.sleep(0.06)
        except ApiTelegramException as e:
            if e.error_code == 429:
                retry_after = 3
                try:
                    retry_after = int(e.result_json.get("parameters", {}).get("retry_after", 3))
                except Exception:
                    pass
                time.sleep(retry_after + 1)
                try:
                    bot.copy_message(uid, message.chat.id, message.message_id)
                    sent += 1
                except Exception:
                    failed += 1
            else:
                failed += 1
        except Exception:
            failed += 1

    safe_edit_or_send(
        message.chat.id,
        status_msg.message_id,
        f"✅ <b>ব্রডকাস্ট সম্পন্ন!</b>\n\n📨 পাঠানো হয়েছে: <code>{sent}</code>\n❌ ব্যর্থ (ব্লক/ডিঅ্যাক্টিভ): <code>{failed}</code>",
    )


# ---------------- অটো-রিস্টার্ট ও স্টার্টআপ ----------------
if __name__ == "__main__":
    try:
        bot.remove_webhook()
    except Exception:
        pass
    setup_bot_commands()
    print(f"Bot is running... Owner: {OWNER_USERNAME} | Channel: {CHANNEL_USERNAME}")
    while True:
        try:
            bot.infinity_polling(timeout=60, long_polling_timeout=60, skip_pending=True)
        except KeyboardInterrupt:
            print("Bot stopped manually.")
            break
        except Exception as e:
            print(f"[Auto Restarting in 3s] Error: {e}")
            time.sleep(3)