import ast
import html
import json
import logging
import os
import random
import time
import urllib.request
from http.server import BaseHTTPRequestHandler

try:
    from . import db
except ImportError:
    import db

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("aadi-vercel-bot")

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
WEBHOOK_SECRET = os.getenv("TELEGRAM_WEBHOOK_SECRET", "").strip()
OWNER_URL = os.getenv("OWNER_URL", "https://t.me/II_YUTA_II").strip()
SUPPORT_URL = os.getenv("SUPPORT_URL", "https://t.me/Aadixbots").strip() or "https://t.me/Aadixbots"
STARTED_AT = time.time()

CATEGORIES = {
    "fun": ("😂 FUN", "Available fun commands:\n\n/joke — sample joke\n/flip — coin toss\n/roll <number> — random number\n/calc <expression> — basic arithmetic\n/shayari — get your saved shayari\n/addshayari <text> — save a shayari"),
    "customization": ("✍️ CUSTOMIZATION", "Available text tools:\n\n/stylish <text> — small-caps style"),
    "general": ("ℹ️ GENERAL", "General commands:\n\n/start — open home\n/commands — command menu\n/ping — check bot response\n/uptime — serverless instance uptime\n/about — bot information"),
    "moderation": ("🛡️ GROUP TOOLS", "Group welcome tools (bot must be an administrator):\n\n/setwelcome <text> — set group welcome\n/welcome — show current welcome\n/delwelcome — remove group welcome"),
}

def api_call(method, payload):
    if not BOT_TOKEN:
        raise RuntimeError("BOT_TOKEN environment variable is missing")
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/{method}"
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=8) as response:
        result = json.loads(response.read().decode("utf-8"))
    if not result.get("ok"):
        raise RuntimeError(f"Telegram API error in {method}")
    return result.get("result")

def send_message(chat_id, text, keyboard=None):
    payload = {"chat_id": chat_id, "text": text, "parse_mode": "HTML", "disable_web_page_preview": True}
    if keyboard:
        payload["reply_markup"] = {"inline_keyboard": keyboard}
    return api_call("sendMessage", payload)

def edit_message(chat_id, message_id, text, keyboard=None):
    payload = {"chat_id": chat_id, "message_id": message_id, "text": text, "parse_mode": "HTML", "disable_web_page_preview": True}
    if keyboard:
        payload["reply_markup"] = {"inline_keyboard": keyboard}
    return api_call("editMessageText", payload)

def home_keyboard():
    row = [{"text": "🟢 COMMANDS", "callback_data": "menu:commands"}]
    links = [{"text": "🔴 OWNER", "url": OWNER_URL}]
    if SUPPORT_URL:
        links.append({"text": "🔵 SUPPORT GC", "url": SUPPORT_URL})
    return [row, links]

def commands_keyboard():
    rows, row = [], []
    for key, (label, _) in CATEGORIES.items():
        row.append({"text": label, "callback_data": f"cat:{key}"})
        if len(row) == 2:
            rows.append(row)
            row = []
    if row:
        rows.append(row)
    rows.append([{"text": "↩️ BACK", "callback_data": "menu:home"}])
    return rows

def start_text(user):
    name = html.escape(str(user.get("first_name") or "User"))
    uid = user.get("id", 0)
    return (
        "╭━━━━━━━━━━━━━━━━━━━━╮\n"
        "       <b>⚜️ AADI USERBOT ⚜️</b>\n"
        "       <i>VERCEL WEBHOOK EDITION</i>\n"
        "╰━━━━━━━━━━━━━━━━━━━━╯\n\n"
        "<b>🎮 AVAILABLE TOOLS</b>\n"
        "<code>/joke  /flip  /roll  /calc</code>\n"
        "<code>/stylish  /ping  /uptime</code>\n\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        f"👤 <b>{name}</b>\n🆔 <code>{uid}</code>\n"
        "⚡ <b>STATUS:</b> <code>WEBHOOK ACTIVE</code>\n\n"
        "<i>Note: Telegram user-account automation is not running in this Vercel edition.</i>"
    )

def safe_calculate(expression):
    tree = ast.parse(expression, mode="eval")
    allowed = (ast.Expression, ast.BinOp, ast.UnaryOp, ast.Constant, ast.Add, ast.Sub,
               ast.Mult, ast.Div, ast.FloorDiv, ast.Mod, ast.Pow, ast.USub, ast.UAdd)
    for node in ast.walk(tree):
        if not isinstance(node, allowed):
            raise ValueError("Only basic arithmetic is allowed.")
        if isinstance(node, ast.Constant) and (not isinstance(node.value, (int, float)) or abs(node.value) > 10**6):
            raise ValueError("Invalid number.")
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Pow):
            if not isinstance(node.right, ast.Constant) or not isinstance(node.right.value, (int, float)) or abs(node.right.value) > 8:
                raise ValueError("Power must be a constant between -8 and 8.")
    result = eval(compile(tree, "<calc>", "eval"), {"__builtins__": {}}, {})
    if abs(result) >= 10**100:
        raise ValueError("Result is too large.")
    return result

def is_group_admin(chat_id, user_id):
    member = api_call("getChatMember", {"chat_id": chat_id, "user_id": user_id})
    return member.get("status") in ("creator", "administrator")

def handle_message(message):
    text = (message.get("text") or "").strip()
    chat = message.get("chat") or {}
    chat_id = chat.get("id")
    user = message.get("from") or {}
    if not chat_id:
        return

    try:
        db.save_user(user, chat_id)
    except Exception:
        log.exception("MongoDB user update failed")

    # New-member welcome is only sent when a welcome message is configured.
    new_members = message.get("new_chat_members") or []
    if new_members:
        try:
            welcome = db.get_welcome(chat_id)
            if welcome:
                for member in new_members[:10]:
                    member_name = html.escape(str(member.get("first_name") or "there"))
                    rendered = html.escape(welcome).replace("{name}", member_name).replace("{id}", str(member.get("id", "")))
                    send_message(chat_id, rendered[:3500])
        except Exception:
            log.exception("MongoDB welcome lookup failed")

    if not text:
        return
    command, _, args = text.partition(" ")
    command = command.split("@", 1)[0].lower()

    if command in ("/start", "/help"):
        send_message(chat_id, start_text(user), home_keyboard())
    elif command == "/commands":
        send_message(chat_id, "🖤 <b>COMMAND MENU</b>\nChoose a category:", commands_keyboard())
    elif command == "/about":
        send_message(chat_id, "<b>⚜️ AADI USERBOT</b>\nVercel webhook edition. Developer: @II_YUTA_II")
    elif command == "/ping":
        send_message(chat_id, "🏓 <b>Pong!</b> Webhook is responding.")
    elif command == "/uptime":
        send_message(chat_id, f"⏱️ Instance uptime: <code>{int(time.time() - STARTED_AT)} seconds</code>\n<i>Serverless instances may restart between requests.</i>")
    elif command == "/joke":
        jokes = [
            "Why did the computer go to the doctor? It caught a virus.",
            "Why was the math book sad? It had too many problems.",
            "What do you call a sleeping bull? A bulldozer."
        ]
        send_message(chat_id, "😂 " + random.choice(jokes))
    elif command == "/flip":
        send_message(chat_id, "🪙 " + random.choice(["Heads", "Tails"]))
    elif command == "/roll":
        try:
            limit = max(1, min(int(args.strip()), 100000))
            send_message(chat_id, f"🎲 Result: <b>{random.randint(1, limit)}</b>")
        except Exception:
            send_message(chat_id, "Usage: <code>/roll 6</code>")
    elif command == "/calc":
        try:
            if not args.strip():
                raise ValueError("Add an expression.")
            send_message(chat_id, f"🧮 Result: <code>{html.escape(str(safe_calculate(args.strip())))}</code>")
        except Exception as exc:
            send_message(chat_id, f"⚠️ {html.escape(str(exc)[:150])}\nExample: <code>/calc 12 * (4 + 2)</code>")
    elif command == "/stylish":
        normal = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"
        small = "ᴀʙᴄᴅᴇꜰɢʜɪᴊᴋʟᴍɴᴏᴘǫʀꜱᴛᴜᴠᴡxʏᴢᴀʙᴄᴅᴇꜰɢʜɪᴊᴋʟᴍɴᴏᴘǫʀꜱᴛᴜᴠᴡxʏᴢ"
        if args.strip():
            styled = args.strip().translate(str.maketrans(normal, small))
            send_message(chat_id, f"✍️ <code>{html.escape(styled)}</code>")
        else:
            send_message(chat_id, "Usage: <code>/stylish Aditya</code>")
    elif command == "/setwelcome":
        if chat.get("type") not in ("group", "supergroup"):
            send_message(chat_id, "⚠️ Ye command group mein use karo.")
        elif not args.strip():
            send_message(chat_id, "Usage: <code>/setwelcome Welcome {name}!</code>")
        else:
            try:
                if not is_group_admin(chat_id, user.get("id")):
                    send_message(chat_id, "⚠️ Sirf group admins welcome set kar sakte hain.")
                else:
                    db.set_welcome(chat_id, args.strip(), user.get("id"))
                    send_message(chat_id, "✅ Welcome message save ho gaya. {name} aur {id} placeholders use kar sakte ho.")
            except Exception:
                log.exception("Setting welcome failed")
                send_message(chat_id, "⚠️ Database ya bot permission issue. MONGO_URL check karo aur bot ko admin banao.")
    elif command == "/welcome":
        try:
            welcome = db.get_welcome(chat_id)
            send_message(chat_id, "<b>Current welcome:</b>\n" + html.escape(welcome) if welcome else "Is group mein welcome message set nahi hai.")
        except Exception:
            send_message(chat_id, "⚠️ Database connect nahi hua. MONGO_URL check karo.")
    elif command == "/delwelcome":
        try:
            if chat.get("type") not in ("group", "supergroup") or not is_group_admin(chat_id, user.get("id")):
                send_message(chat_id, "⚠️ Sirf group admins is command ko use kar sakte hain.")
            else:
                db.delete_welcome(chat_id)
                send_message(chat_id, "✅ Welcome message remove ho gaya.")
        except Exception:
            log.exception("Deleting welcome failed")
            send_message(chat_id, "⚠️ Database ya bot permission issue.")
    elif command == "/addshayari":
        if not args.strip():
            send_message(chat_id, "Usage: <code>/addshayari Tumhari shayari...</code>")
        else:
            try:
                db.add_shayari(user.get("id"), args.strip())
                send_message(chat_id, "✅ Shayari tumhare account ke liye save ho gayi.")
            except Exception:
                log.exception("Saving shayari failed")
                send_message(chat_id, "⚠️ Database connect nahi hua. MONGO_URL check karo.")
    elif command == "/shayari":
        try:
            item = db.random_shayari(user.get("id"))
            send_message(chat_id, html.escape(item) if item else "Abhi tumhari saved shayari nahi hai. /addshayari se add karo.")
        except Exception:
            log.exception("Reading shayari failed")
            send_message(chat_id, "⚠️ Database connect nahi hua. MONGO_URL check karo.")
    elif command.startswith("/"):
        send_message(chat_id, "Command not found. Send /commands to view available commands.")

def handle_callback(callback):
    data = callback.get("data", "")
    message = callback.get("message") or {}
    chat_id = (message.get("chat") or {}).get("id")
    message_id = message.get("message_id")
    callback_id = callback.get("id")
    try:
        api_call("answerCallbackQuery", {"callback_query_id": callback_id})
    except Exception:
        pass
    if not chat_id or not message_id:
        return
    if data == "menu:home":
        edit_message(chat_id, message_id, start_text(callback.get("from") or {}), home_keyboard())
    elif data == "menu:commands":
        edit_message(chat_id, message_id, "🖤 <b>COMMAND MENU</b>\nChoose a category:", commands_keyboard())
    elif data.startswith("cat:"):
        key = data.split(":", 1)[1]
        item = CATEGORIES.get(key)
        if item:
            edit_message(chat_id, message_id, f"<b>{item[0]}</b>\n\n{item[1]}", [[{"text": "↩️ BACK", "callback_data": "menu:commands"}]])

class handler(BaseHTTPRequestHandler):
    def _respond(self, status, payload):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        self._respond(200, {"ok": True, "service": "aadi-userbot-vercel-webhook"})

    def do_POST(self):
        if not WEBHOOK_SECRET:
            self._respond(503, {"ok": False, "error": "TELEGRAM_WEBHOOK_SECRET is not configured"})
            return
        if self.headers.get("X-Telegram-Bot-Api-Secret-Token", "") != WEBHOOK_SECRET:
            self._respond(403, {"ok": False, "error": "forbidden"})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0 or length > 1024 * 1024:
                self._respond(400, {"ok": False, "error": "invalid request size"})
                return
            update = json.loads(self.rfile.read(length).decode("utf-8"))
            if "message" in update:
                handle_message(update["message"])
            elif "callback_query" in update:
                handle_callback(update["callback_query"])
            self._respond(200, {"ok": True})
        except Exception:
            log.exception("Webhook update processing failed")
            self._respond(200, {"ok": True})

    def log_message(self, fmt, *args):
        log.info("HTTP %s", fmt % args)
