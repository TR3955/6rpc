import time
import os
import json
import re
import signal
import atexit
import asyncio
from collections import deque
import discord
from discord.http import Route

CYAN = "\033[96m"
GREEN = "\033[92m"
YELLOW = "\033[93m"
MAGENTA = "\033[95m"
RESET = "\033[0m"

print(f"{MAGENTA}========================================")
print(f"     ⚡ TOKIR ANSARI DEV RPC ⚡         ")
print(f"     Fully Working Master Script       ")
print(f"========================================{RESET}\n")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_FILE = os.path.join(BASE_DIR, "config.json")
PID_FILE = os.path.join(BASE_DIR, "tokirdevrpc.pid")
DEFAULT_CLIENT_ID = "1567920183257862214"
ALLOWED_MASTER_ID = 1351845223642300487


def ensure_single_instance():
    if os.path.exists(PID_FILE):
        try:
            with open(PID_FILE, "r") as f:
                old_pid = int(f.read().strip())
            if old_pid != os.getpid():
                os.kill(old_pid, signal.SIGTERM)
                time.sleep(0.5)
        except Exception:
            pass
    try:
        with open(PID_FILE, "w") as f:
            f.write(str(os.getpid()))
    except Exception:
        pass


def cleanup_pid():
    try:
        if os.path.exists(PID_FILE):
            with open(PID_FILE, "r") as f:
                if f.read().strip() == str(os.getpid()):
                    os.remove(PID_FILE)
    except Exception:
        pass


ensure_single_instance()
atexit.register(cleanup_pid)


def load_config():
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}


def save_config(token):
    config = {"TOKEN": token, "CLIENT_ID": DEFAULT_CLIENT_ID}
    with open(CONFIG_FILE, "w") as f:
        json.dump(config, f, indent=4)


config = load_config()

if config.get("TOKEN"):
    TOKEN = config["TOKEN"]
    CLIENT_ID = DEFAULT_CLIENT_ID
    if config.get("CLIENT_ID") != DEFAULT_CLIENT_ID:
        save_config(TOKEN)
    print(f"{GREEN}[✔] Token & Permanent App ID loaded automatically! 🚀{RESET}\n")
else:
    TOKEN = input(f"{YELLOW}Enter your Discord User Token: {RESET}").strip()
    CLIENT_ID = DEFAULT_CLIENT_ID
    save_config(TOKEN)
    print(f"{GREEN}[✔] Token saved successfully! App ID locked permanently.{RESET}\n")

client = discord.Client()

# Gateway timestamp MILLISECONDS mein hota hai
SESSION_START_TIME = int(time.time() * 1000)

rpc_config = {
    "active": True,
    "type": 0,
    "platform": "ps5",
    "stream_url": "https://www.twitch.tv/rockstargames",
    "status": "online",
    "line1": "Grand Theft Auto VI",
    "line2": "",
    "line3": "",
    "large_image": "1572926057034678312",
    "large_text": "Grand Theft Auto VI",
    "small_image_enabled": False,
    "small_image": "online_badge",
    "small_text": "Active",
    "buttons_enabled": False,
    "buttons": [],
}

TYPE_MAP = {
    "playing": 0,
    "streaming": 1,
    "listening": 2,
    "watching": 3,
    "competing": 5,
}
TYPE_NAMES = {v: k.capitalize() for k, v in TYPE_MAP.items()}

VALID_STATUSES = {"online", "idle", "dnd", "invisible"}
VALID_PLATFORMS = {"ps5", "ps4", "xbox", "desktop"}

PRESETS = {
    "gaming": {
        "type": 0,
        "platform": None,
        "line1": "Grand Theft Auto VI",
        "line2": "Driving",
        "line3": "Leonida",
        "large_image": "1572926057034678312",
        "large_text": "TOKIR DEV",
        "buttons_enabled": True,
        "buttons": [{"label": "Play GTA VI", "url": "https://rockstargames.com"}],
    },
    "ps5": {
        "type": 0,
        "platform": "ps5",
        "line1": "Grand Theft Auto VI",
        "line2": "",
        "line3": "",
        "large_image": "1572926057034678312",
        "large_text": "Grand Theft Auto VI",
        "small_image_enabled": False,
        "buttons_enabled": False,
        "buttons": [],
    },
    "dev": {
        "type": 0,
        "platform": None,
        "line1": "Visual Studio Code",
        "line2": "Coding Python & Node.js",
        "line3": "Building Bots",
        "large_image": "1572926057034678312",
        "large_text": "TOKIR DEV MODE",
        "buttons_enabled": True,
        "buttons": [{"label": "GitHub", "url": "https://github.com"}],
    },
    "chill": {
        "type": 2,
        "platform": None,
        "line1": "Spotify",
        "line2": "Late Night Vibes",
        "line3": "Chilling",
        "large_image": "1572926057034678312",
        "large_text": "Chill Mode",
        "buttons_enabled": False,
        "buttons": [],
    },
    "stream": {
        "type": 1,
        "platform": None,
        "stream_url": "https://www.twitch.tv/rockstargames",
        "line1": "TOKIR LIVE",
        "line2": "Streaming Now",
        "line3": "Join the Stream",
        "large_image": "1572926057034678312",
        "large_text": "LIVE ON TWITCH",
        "buttons_enabled": True,
        "buttons": [{"label": "Watch Live", "url": "https://www.twitch.tv/rockstargames"}],
    },
}

rotate_config = {
    "enabled": False,
    "interval": 15,
    "index": 0,
    "frames": [
        {"line2": "Driving", "line3": "Leonida", "large_image": None},
        {"line2": "Exploring Vice City", "line3": "Free Roam", "large_image": None},
        {"line2": "Heist Setup", "line3": "With Squad", "large_image": None},
    ],
}
rotate_task = None

PROCESSED_MSG_IDS = deque(maxlen=100)
APP_ASSETS_LOADED = False
APP_ASSET_IDS = set()
APP_ASSET_NAME_TO_ID = {}
APP_FIRST_ASSET_ID = None
EXTERNAL_IMAGE_CACHE = {}


async def load_app_assets():
    global APP_ASSETS_LOADED, APP_FIRST_ASSET_ID
    if APP_ASSETS_LOADED:
        return
    APP_ASSETS_LOADED = True
    try:
        data = await client.http.request(
            Route("GET", "/oauth2/applications/{app_id}/assets", app_id=str(CLIENT_ID))
        )
        if isinstance(data, list):
            for item in data:
                asset_id = str(item.get("id", "")).strip()
                asset_name = str(item.get("name", "")).strip().lower()
                if asset_id:
                    APP_ASSET_IDS.add(asset_id)
                    if APP_FIRST_ASSET_ID is None:
                        APP_FIRST_ASSET_ID = asset_id
                    if asset_name:
                        APP_ASSET_NAME_TO_ID[asset_name] = asset_id
                    print(f"{CYAN}  - Asset: {asset_name} -> {asset_id}{RESET}")
            print(f"{GREEN}[✔] App Assets Loaded: {len(APP_ASSET_IDS)} asset(s) found.{RESET}")
    except Exception as e:
        print(f"{YELLOW}[!] App Assets Fetch Warning: {e}{RESET}")


async def resolve_external_url(url):
    if url in EXTERNAL_IMAGE_CACHE:
        return EXTERNAL_IMAGE_CACHE[url]

    if "cdn.discordapp.com/attachments/" in url or "media.discordapp.net/attachments/" in url:
        try:
            path = url.split("/attachments/", 1)[1].split("?", 1)[0]
            resolved = f"mp:attachments/{path}"
            EXTERNAL_IMAGE_CACHE[url] = resolved
            return resolved
        except Exception:
            pass

    try:
        data = await client.http.request(
            Route("POST", "/applications/{app_id}/external-assets", app_id=str(CLIENT_ID)),
            json={"urls": [url]},
        )
        if isinstance(data, list) and data:
            ext_path = data[0].get("external_asset_path")
            if ext_path:
                resolved = ext_path if ext_path.startswith("mp:") else f"mp:{ext_path}"
                EXTERNAL_IMAGE_CACHE[url] = resolved
                return resolved
    except Exception as e:
        print(f"{YELLOW}[!] External Image Resolve Error: {e}{RESET}")
    return None


async def resolve_image(raw_key, allow_fallback=False):
    if not raw_key:
        return None
    key = str(raw_key).strip()
    if key.startswith("mp:"):
        return key
    if key.startswith("http://") or key.startswith("https://"):
        return await resolve_external_url(key)

    await load_app_assets()

    if key in APP_ASSET_IDS:
        return key

    if key.lower() in APP_ASSET_NAME_TO_ID:
        return APP_ASSET_NAME_TO_ID[key.lower()]

    if key.isdigit():
        return key

    return None


def parse_timer_offset(text):
    matches = re.findall(r"(\d+)\s*([dhms])", text.lower())
    if not matches:
        return None
    units = {"d": 86400, "h": 3600, "m": 60, "s": 1}
    return sum(int(val) * units[unit] for val, unit in matches)


def format_elapsed(start_ms):
    elapsed = max(0, int(time.time() - (start_ms / 1000)))
    days, rem = divmod(elapsed, 86400)
    hours, rem = divmod(rem, 3600)
    mins, secs = divmod(rem, 60)
    if days > 0:
        return f"{days}d {hours:02d}:{mins:02d}:{secs:02d}"
    return f"{hours:02d}:{mins:02d}:{secs:02d}"


async def update_presence():
    if not rpc_config["active"]:
        status_obj = getattr(discord.Status, rpc_config["status"], discord.Status.online)
        await client.change_presence(activity=None, status=status_obj)
        return

    assets = {}
    resolved_large = await resolve_image(rpc_config["large_image"], allow_fallback=True)
    if resolved_large:
        assets["large_image"] = resolved_large
        if rpc_config["large_text"]:
            assets["large_text"] = rpc_config["large_text"]

    if rpc_config["small_image_enabled"] and rpc_config["small_image"]:
        resolved_small = await resolve_image(rpc_config["small_image"], allow_fallback=False)
        if resolved_small:
            assets["small_image"] = resolved_small
            if rpc_config["small_text"]:
                assets["small_text"] = rpc_config["small_text"]

    activity_data = {
        "name": rpc_config["line1"],
        "type": rpc_config["type"],
        "application_id": str(CLIENT_ID),
        "timestamps": {"start": SESSION_START_TIME},
    }

    if rpc_config["line2"]:
        activity_data["details"] = f"{rpc_config['line1']} | {rpc_config['line2']}"

    if rpc_config["line3"]:
        activity_data["state"] = rpc_config["line3"]

    if rpc_config.get("platform"):
        activity_data["platform"] = rpc_config["platform"]

    if assets:
        activity_data["assets"] = assets

    if rpc_config["type"] == 1 and rpc_config.get("stream_url"):
        activity_data["url"] = rpc_config["stream_url"]

    if rpc_config["buttons_enabled"] and rpc_config["buttons"]:
        btns = rpc_config["buttons"][:2]  # max 2 buttons
        activity_data["buttons"] = [b["label"] for b in btns]
        activity_data["metadata"] = {"button_urls": [b["url"] for b in btns]}

    try:
        await client.ws.send_as_json({
            "op": 3,
            "d": {
                "since": 0,
                "activities": [activity_data],
                "status": rpc_config["status"],
                "afk": False,
            },
        })
    except Exception as e:
        print(f"Presence Update Error: {e}")


async def rotate_loop():
    try:
        while rotate_config["enabled"]:
            frames = rotate_config["frames"]
            if frames and rpc_config["active"]:
                frame = frames[rotate_config["index"] % len(frames)]
                rpc_config["line2"] = frame["line2"]
                rpc_config["line3"] = frame["line3"]
                if frame.get("large_image"):
                    rpc_config["large_image"] = frame["large_image"]
                rotate_config["index"] = (rotate_config["index"] + 1) % len(frames)
                await update_presence()
            await asyncio.sleep(rotate_config["interval"])
    except asyncio.CancelledError:
        pass


def start_rotation():
    global rotate_task
    stop_rotation()
    rotate_config["enabled"] = True
    rotate_task = asyncio.create_task(rotate_loop())


def stop_rotation():
    global rotate_task
    rotate_config["enabled"] = False
    if rotate_task and not rotate_task.done():
        rotate_task.cancel()
    rotate_task = None


async def safe_delete(message):
    try:
        await message.delete()
    except Exception:
        pass


@client.event
async def on_ready():
    print(f"\n{CYAN}[SUCCESS] TOKIR ANSARI DEV RPC Logged in as: {client.user} 🔥{RESET}")
    print(f"{YELLOW}Timer running continuously & Security Lock Active! ⏱️🛡️{RESET}")
    await load_app_assets()
    await update_presence()


@client.event
async def on_resumed():
    print(f"{GREEN}[↻] Session resumed after net switch — reapplying RPC!{RESET}")
    await update_presence()


@client.event
async def on_message(message):
    global SESSION_START_TIME

    # Security: sirf logged-in user ya Master ID
    if message.author.id != client.user.id and message.author.id != ALLOWED_MASTER_ID:
        return

    content = message.content.strip()
    if not content.startswith("!"):
        return

    # Duplicate command guard
    if message.id in PROCESSED_MSG_IDS:
        return
    PROCESSED_MSG_IDS.append(message.id)

    try:
        if content == "!help":
            help_text = (
                "```prolog\n"
                "=== TOKIR ANSARI DEV RPC (SELF) ===\n\n"
                "📝 Text Lines:\n"
                "  !line1 <text>          - Set 1st line (Title)\n"
                "  !line2 <text>          - Set 2nd line (Details)\n"
                "  !line3 <text>          - Set 3rd line (State)\n\n"
                "🎭 Type, Status & Presets:\n"
                "  !preset <name|list>    - Switch preset (gaming/ps5/dev/chill/stream)\n"
                "  !platform <mode>       - ps5 / ps4 / xbox / desktop / off\n"
                "  !type <mode> [url]     - playing/streaming/listening/watching/competing\n"
                "  !status <mode>         - online / idle / dnd / invisible\n\n"
                "⏱️ Timer Controls:\n"
                "  !resettimer            - Reset timer back to 0\n"
                "  !timer <2h|30m|1d>     - Set custom elapsed time\n\n"
                "🖼️ Images & Hover Text:\n"
                "  !limage <key|url>      - Set Large Image Key or URL\n"
                "  !ltext <text>          - Set Large Image Hover Text\n"
                "  !simage <key|url>      - Set Small Image Key or URL\n"
                "  !stext <text>          - Set Small Image Hover Text\n"
                "  !simageon / !simageoff - Enable / Disable Small Image\n\n"
                "🔄 Auto-Rotate RPC:\n"
                "  !rotateon [sec]        - Start auto-rotate (default 15s)\n"
                "  !rotateoff             - Stop auto-rotate\n"
                "  !rotateadd L2|L3|[img] - Add slide frame\n"
                "  !rotateclear           - Clear all slide frames\n\n"
                "🔗 Buttons:\n"
                "  !button L1:U1|L2:U2    - Set up to 2 buttons\n"
                "  !btnenable / !btndisable\n\n"
                "⚙️ System Controls:\n"
                "  !info                  - Show live RPC config preview\n"
                "  !rpcenable / !rpcdisable\n"
                "  !stop                  - Stop and exit script\n"
                "  !help                  - Show this help menu\n"
                "```"
            )
            await message.channel.send(help_text)

        elif content == "!info":
            btns_str = (
                ", ".join(f"{b['label']} ({b['url']})" for b in rpc_config["buttons"])
                if rpc_config["buttons"]
                else "None"
            )
            plat_str = rpc_config["platform"].upper() if rpc_config.get("platform") else "NONE"
            info_text = (
                "```prolog\n"
                "=== LIVE RPC PREVIEW ===\n"
                f"Active      : {'ON' if rpc_config['active'] else 'OFF'}\n"
                f"Status      : {rpc_config['status'].upper()}\n"
                f"Type        : {TYPE_NAMES.get(rpc_config['type'], 'Playing')}\n"
                f"Platform    : {plat_str}\n"
                f"Line 1      : {rpc_config['line1']}\n"
                f"Line 2      : {rpc_config['line2']}\n"
                f"Line 3      : {rpc_config['line3']}\n"
                f"Timer       : {format_elapsed(SESSION_START_TIME)} elapsed\n"
                f"Large Image : {rpc_config['large_image']} ({rpc_config['large_text']})\n"
                f"Small Image : {'ON' if rpc_config['small_image_enabled'] else 'OFF'} | "
                f"{rpc_config['small_image']} ({rpc_config['small_text']})\n"
                f"Buttons     : {'ON' if rpc_config['buttons_enabled'] else 'OFF'} | {btns_str}\n"
                f"Auto-Rotate : {'ON' if rotate_config['enabled'] else 'OFF'} "
                f"({rotate_config['interval']}s, {len(rotate_config['frames'])} frames)\n"
                "```"
            )
            await message.channel.send(info_text)

        elif content.startswith("!line1 "):
            rpc_config["line1"] = content[7:].strip()
            await update_presence()

        elif content.startswith("!line2 "):
            rpc_config["line2"] = content[7:].strip()
            await update_presence()

        elif content.startswith("!line3 "):
            rpc_config["line3"] = content[7:].strip()
            await update_presence()

        elif content.startswith("!limage "):
            rpc_config["large_image"] = content[8:].strip()
            await update_presence()

        elif content.startswith("!ltext "):
            rpc_config["large_text"] = content[7:].strip()
            await update_presence()

        elif content.startswith("!simage "):
            rpc_config["small_image"] = content[8:].strip()
            rpc_config["small_image_enabled"] = True
            await update_presence()

        elif content.startswith("!stext "):
            rpc_config["small_text"] = content[7:].strip()
            await update_presence()

        elif content == "!simageon":
            rpc_config["small_image_enabled"] = True
            await update_presence()

        elif content == "!simageoff":
            rpc_config["small_image_enabled"] = False
            await update_presence()

        elif content.startswith("!preset "):
            name = content[8:].strip().lower()
            if name == "list":
                await message.channel.send(
                    f"```prolog\nAvailable Presets: {', '.join(PRESETS.keys())}\n```"
                )
            elif name in PRESETS:
                stop_rotation()
                preset = PRESETS[name]
                for key, val in preset.items():
                    rpc_config[key] = list(val) if isinstance(val, list) else val
                rpc_config["active"] = True
                await update_presence()

        elif content.startswith("!platform "):
            plat = content[10:].strip().lower()
            if plat in {"off", "none", "clear"}:
                rpc_config["platform"] = None
                await update_presence()
            elif plat in VALID_PLATFORMS:
                rpc_config["platform"] = plat
                rpc_config["type"] = 0
                await update_presence()

        elif content.startswith("!type "):
            parts = content[6:].strip().split(None, 1)
            mode = parts[0].lower()
            if mode in TYPE_MAP:
                rpc_config["type"] = TYPE_MAP[mode]
                if mode == "streaming" and len(parts) > 1:
                    rpc_config["stream_url"] = parts[1].strip()
                await update_presence()

        elif content.startswith("!status "):
            mode = content[8:].strip().lower()
            if mode in VALID_STATUSES:
                rpc_config["status"] = mode
                await update_presence()

        elif content.startswith("!timer "):
            arg = content[7:].strip().lower()
            if arg == "0":
                SESSION_START_TIME = int(time.time() * 1000)
                await update_presence()
            else:
                offset = parse_timer_offset(arg)
                if offset is not None:
                    SESSION_START_TIME = int((time.time() - offset) * 1000)
                    await update_presence()

        elif content == "!rotateon" or content.startswith("!rotateon "):
            parts = content.split(None, 1)
            if len(parts) > 1 and parts[1].strip().isdigit():
                rotate_config["interval"] = max(10, int(parts[1].strip()))
            start_rotation()

        elif content == "!rotateoff":
            stop_rotation()

        elif content.startswith("!rotateadd "):
            parts = [p.strip() for p in content[11:].strip().split("|")]
            if len(parts) >= 2:
                frame = {
                    "line2": parts[0],
                    "line3": parts[1],
                    "large_image": parts[2] if len(parts) >= 3 and parts[2] else None,
                }
                rotate_config["frames"].append(frame)

        elif content == "!rotateclear":
            stop_rotation()
            rotate_config["frames"].clear()
            rotate_config["index"] = 0

        elif content.startswith("!button "):
            args = content[8:].strip()
            new_buttons = []
            for part in [p.strip() for p in args.split("|")]:
                if ":" in part:
                    label, url = part.split(":", 1)
                    new_buttons.append({"label": label.strip(), "url": url.strip()})
            if new_buttons:
                rpc_config["buttons"] = new_buttons[:2]
                rpc_config["buttons_enabled"] = True
                await update_presence()

        elif content == "!btndisable":
            rpc_config["buttons_enabled"] = False
            await update_presence()

        elif content == "!btnenable":
            rpc_config["buttons_enabled"] = True
            await update_presence()

        elif content == "!rpcdisable":
            rpc_config["active"] = False
            await update_presence()

        elif content == "!rpcenable":
            rpc_config["active"] = True
            await update_presence()

        elif content == "!resettimer":
            SESSION_START_TIME = int(time.time() * 1000)
            await update_presence()

        elif content == "!stop":
            await safe_delete(message)
            stop_rotation()
            print(f"\n{YELLOW}[STOP] Script stopped via !stop command.{RESET}")
            await client.change_presence(activity=None)
            cleanup_pid()
            await client.close()
            return

        else:
            return  # unknown command, kuch delete mat karo

        await safe_delete(message)

    except Exception as e:
        print(f"Command Error: {e}")


client.run(TOKEN)
