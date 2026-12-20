import sys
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
RESET_TOKEN_MODE = "--reset-token" in sys.argv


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


def prompt_token():
    while True:
        val = input(f"{YELLOW}Enter your Discord User Token: {RESET}").strip().strip('"').strip("'")
        if val:
            return val
        print(f"{YELLOW}[!] Token empty nahi ho sakta, dobara daalo.{RESET}")


def handle_invalid_token(reason="Token invalid ya expire ho gaya hai!"):
    print(f"\n{YELLOW}[!] {reason} Naya token daalo:{RESET}")
    try:
        if os.path.exists(CONFIG_FILE):
            os.remove(CONFIG_FILE)
    except Exception:
        pass
    new_token = prompt_token()
    save_config(new_token)
    print(f"{GREEN}[✔] New token saved! Restarting RPC...{RESET}\n")
    cleanup_pid()
    os.execv(sys.executable, [sys.executable, os.path.abspath(__file__)])


config = load_config()

if not RESET_TOKEN_MODE and config.get("TOKEN"):
    TOKEN = config["TOKEN"]
    CLIENT_ID = DEFAULT_CLIENT_ID
    if config.get("CLIENT_ID") != DEFAULT_CLIENT_ID:
        save_config(TOKEN)
    print(f"{GREEN}[✔] Token & Permanent App ID loaded automatically! 🚀{RESET}\n")
else:
    if RESET_TOKEN_MODE:
        print(f"{CYAN}[↻] Token Change Mode (rpct) — Naya token daalo:{RESET}")
    TOKEN = prompt_token()
    CLIENT_ID = DEFAULT_CLIENT_ID
    save_config(TOKEN)
    print(f"{GREEN}[✔] Token saved successfully! App ID locked permanently.{RESET}\n")

client = discord.Client()

SESSION_START_TIME = int(time.time() * 1000)

rpc_config = {
    "active": True,
    "type": 0,
    "platform": "ps5",
    "use_official_game": True,
    "custom_app_id": None,
    "stream_url": "https://www.twitch.tv/rockstargames",
    "status": "online",
    "line1": "Grand Theft Auto VI",
    "line2": "",
    "line3": "",
    "chapter_auto": True,
    "chapter": "",
    "mission": "",
    "chapter_index": 0,
    "party_enabled": False,
    "party_current": 1,
    "party_max": 4,
    "large_image": "1572926057034678312",
    "large_text": "Grand Theft Auto VI",
    "small_image_enabled": False,
    "small_image": "online_badge",
    "small_text": "Active",
    "buttons_enabled": False,
    "buttons": [],
}

GAME_CHAPTERS = [
    (
        ("grand theft auto vi", "gta vi", "gta 6"),
        [
            ("Chapter 1: Leonida", "Mission: Welcome to Vice City"),
            ("Chapter 2: Vice Beach", "Mission: Bonnie & Clyde"),
            ("Chapter 3: Grassrivers", "Mission: High Stakes Heist"),
            ("Chapter 4: Downtown Vice", "Mission: The Big Score"),
        ],
    ),
    (
        ("grand theft auto v", "gta v", "gta 5"),
        [
            ("Chapter 1: Los Santos", "Mission: Franklin and Lamar"),
            ("Chapter 2: Blaine County", "Mission: The Jewel Store Job"),
            ("Chapter 3: Paleto Bay", "Mission: The Paleto Score"),
            ("Chapter 4: Finale", "Mission: The Third Way"),
        ],
    ),
    (
        ("red dead redemption 2", "rdr2"),
        [
            ("Chapter 1: Colter", "Mission: Outlaws from the West"),
            ("Chapter 2: Horseshoe Overlook", "Mission: Polite Society, Valentine Style"),
            ("Chapter 3: Clemens Point", "Mission: Blood Feuds, Ancient and Modern"),
            ("Chapter 4: Saint Denis", "Mission: Banking, The Old American Art"),
        ],
    ),
    (
        ("minecraft",),
        [
            ("Chapter 1: Overworld", "Mission: Surviving First Night"),
            ("Chapter 2: The Nether", "Mission: Raid the Nether Fortress"),
            ("Chapter 3: Stronghold", "Mission: Enter The End"),
            ("Chapter 4: End Dimension", "Mission: Defeat the Ender Dragon"),
        ],
    ),
    (
        ("valorant",),
        [
            ("Episode 9: Act 3", "Mission: Competitive Ranked Match"),
            ("Episode 9: Act 3", "Mission: Clutching 1v4 on Ascent"),
            ("Episode 9: Act 3", "Mission: Unrated Lobby"),
        ],
    ),
    (
        ("god of war",),
        [
            ("Chapter 1: Fimbulwinter", "Mission: Surviving Fimbulwinter"),
            ("Chapter 2: Svartalfheim", "Mission: The Quest for Tyr"),
            ("Chapter 3: Asgard", "Mission: The Realms at War"),
        ],
    ),
    (
        ("spider-man", "spiderman"),
        [
            ("Chapter 1: New York City", "Mission: Surface Tension"),
            ("Chapter 2: Queens", "Mission: Hunt to Live, Live to Hunt"),
            ("Chapter 3: Symbiote Surge", "Mission: Together"),
        ],
    ),
    (
        ("cyberpunk",),
        [
            ("Act 1: Watson", "Mission: The Heist"),
            ("Act 2: Night City", "Mission: Playing for Time"),
            ("Act 3: Dogtown", "Mission: Phantom Liberty"),
        ],
    ),
    (
        ("elden ring",),
        [
            ("Chapter 1: Limgrave", "Mission: Stormveil Castle"),
            ("Chapter 2: Liurnia", "Mission: Raya Lucaria Academy"),
            ("Chapter 3: Leyndell", "Mission: Erdtree Capital"),
        ],
    ),
    (
        ("wukong",),
        [
            ("Chapter 1: Black Cloud, Red Fire", "Mission: Black Wind Mountain"),
            ("Chapter 2: Yellow Sand, Desolate Dusk", "Mission: Yellow Wind Ridge"),
            ("Chapter 3: White Snow, Ice Cold", "Mission: The New West"),
        ],
    ),
    (
        ("call of duty", "warzone", "modern warfare", "black ops"),
        [
            ("Campaign: Act 1", "Mission: Task Force 141 Ops"),
            ("Multiplayer: Ranked", "Mission: Search & Destroy"),
            ("Battle Royale: Urzikstan", "Mission: Squad Drop"),
        ],
    ),
    (
        ("fortnite",),
        [
            ("Chapter 6: Season 1", "Mission: Battle Royale Squads"),
            ("Chapter 6: Season 1", "Mission: Victory Royale Push"),
        ],
    ),
    (
        ("bgmi", "pubg", "battlegrounds"),
        [
            ("Classic: Erangel", "Mission: Chicken Dinner Push"),
            ("Classic: Livik", "Mission: Hot Drop Pochinki"),
        ],
    ),
    (
        ("free fire",),
        [
            ("Bermuda Ranked", "Mission: Booyah Push"),
            ("Clash Squad", "Mission: Heroic Rank Push"),
        ],
    ),
    (
        ("solo leveling",),
        [
            ("Chapter 1: Double Dungeon", "Mission: Arise - Shadow Monarch"),
            ("Chapter 2: Jeju Island", "Mission: S-Rank Gate Raid"),
        ],
    ),
    (
        ("the last of us", "tlou"),
        [
            ("Chapter 1: Quarantine Zone", "Mission: Outskirts"),
            ("Chapter 2: Seattle Day 1", "Mission: Downtown Patrol"),
        ],
    ),
    (
        ("assassin's creed", "assassins creed"),
        [
            ("Sequence 1: Initiation", "Mission: Leap of Faith"),
            ("Sequence 2: Brotherhood", "Mission: Synchronizing Viewpoints"),
        ],
    ),
    (
        ("resident evil",),
        [
            ("Chapter 1: The Village", "Mission: Survive the Ambush"),
            ("Chapter 2: The Castle", "Mission: Escape the Maze"),
        ],
    ),
    (
        ("ghost of tsushima", "ghost of yotei"),
        [
            ("Act 1: Izuhara", "Mission: The Tale of Sensei Ishikawa"),
            ("Act 2: Toyotama", "Mission: The Ghost of Yarikawa"),
        ],
    ),
    (
        ("forza",),
        [
            ("Horizon Festival", "Mission: Street Scene Championship"),
            ("Free Roam", "Mission: Midnight Drift Run"),
        ],
    ),
    (
        ("fc 25", "fc 26", "fifa"),
        [
            ("Career Mode", "Mission: Champions League Final"),
            ("Ultimate Team", "Mission: Division Rivals"),
        ],
    ),
]


def detect_game_chapter(game_name, index=0):
    name_clean = str(game_name or "").strip()
    lower_name = name_clean.lower()
    for keywords, entries in GAME_CHAPTERS:
        if any(k in lower_name for k in keywords):
            return entries[index % len(entries)]
    generic_entries = [
        ("Chapter 1: Main Story", f"Mission: {name_clean} Campaign" if name_clean else "Mission: Main Story"),
        ("Chapter 2: Exploration", "Mission: Open World Free Roam"),
        ("Chapter 3: Boss Fight", "Mission: Final Showdown"),
    ]
    return generic_entries[index % len(generic_entries)]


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
        "use_official_game": False,
        "custom_app_id": None,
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
        "use_official_game": True,
        "custom_app_id": None,
        "line1": "Grand Theft Auto VI",
        "line2": "",
        "line3": "",
        "chapter_auto": True,
        "chapter": "",
        "mission": "",
        "chapter_index": 0,
        "large_image": "1572926057034678312",
        "large_text": "Grand Theft Auto VI",
        "small_image_enabled": False,
        "buttons_enabled": False,
        "buttons": [],
    },
    "dev": {
        "type": 0,
        "platform": None,
        "use_official_game": False,
        "custom_app_id": None,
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
        "use_official_game": False,
        "custom_app_id": None,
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
        "use_official_game": False,
        "custom_app_id": None,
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

DETECTABLE_LOADED = False
DETECTABLE_BY_NAME = {}
DETECTABLE_BY_ALIAS = {}
CURRENT_ACTIVE_APP_ID = DEFAULT_CLIENT_ID
CURRENT_USING_OFFICIAL = False


async def load_detectable_games():
    global DETECTABLE_LOADED
    if DETECTABLE_LOADED:
        return
    DETECTABLE_LOADED = True
    for path in ("/applications/detectable", "/games/detectable"):
        try:
            data = await client.http.request(Route("GET", path))
            if isinstance(data, list) and data:
                for item in data:
                    gid = str(item.get("id", "")).strip()
                    gname = str(item.get("name", "")).strip().lower()
                    if gid and gname:
                        DETECTABLE_BY_NAME[gname] = gid
                        for alias in item.get("aliases") or []:
                            aname = str(alias).strip().lower()
                            if aname and aname not in DETECTABLE_BY_ALIAS:
                                DETECTABLE_BY_ALIAS[aname] = gid
                print(f"{GREEN}[✔] Official Discord Games Loaded: {len(DETECTABLE_BY_NAME)} games.{RESET}")
                return
        except Exception as e:
            print(f"{YELLOW}[!] Official Games Fetch Warning ({path}): {e}{RESET}")


async def find_official_game_id(game_name):
    if not game_name:
        return None
    await load_detectable_games()
    key = str(game_name).strip().lower()
    if key in DETECTABLE_BY_NAME:
        return DETECTABLE_BY_NAME[key]
    if key in DETECTABLE_BY_ALIAS:
        return DETECTABLE_BY_ALIAS[key]
    return None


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


def get_active_chapter_mission():
    if rpc_config.get("chapter_auto") and rpc_config["type"] == 0:
        auto_ch, auto_ms = detect_game_chapter(
            rpc_config["line1"], rpc_config.get("chapter_index", 0)
        )
        ch = rpc_config.get("chapter") or auto_ch
        ms = rpc_config.get("mission") or auto_ms
        return ch, ms
    return rpc_config.get("chapter", ""), rpc_config.get("mission", "")


async def update_presence():
    global CURRENT_ACTIVE_APP_ID, CURRENT_USING_OFFICIAL

    if not rpc_config["active"]:
        status_obj = getattr(discord.Status, rpc_config["status"], discord.Status.online)
        await client.change_presence(activity=None, status=status_obj)
        return

    active_app_id = str(CLIENT_ID)
    using_official = False

    if rpc_config.get("custom_app_id"):
        active_app_id = str(rpc_config["custom_app_id"])
        using_official = active_app_id != str(CLIENT_ID)
    elif rpc_config.get("use_official_game") and rpc_config["type"] == 0:
        official_id = await find_official_game_id(rpc_config["line1"])
        if official_id:
            active_app_id = official_id
            using_official = True

    CURRENT_ACTIVE_APP_ID = active_app_id
    CURRENT_USING_OFFICIAL = using_official

    assets = {}
    if using_official:
        raw_large = str(rpc_config.get("large_image") or "").strip()
        if raw_large.startswith(("http://", "https://", "mp:")):
            resolved_large = await resolve_image(raw_large, allow_fallback=False)
            if resolved_large:
                assets["large_image"] = resolved_large
                if rpc_config["large_text"]:
                    assets["large_text"] = rpc_config["large_text"]
        if rpc_config["small_image_enabled"] and rpc_config["small_image"]:
            raw_small = str(rpc_config["small_image"]).strip()
            if raw_small.startswith(("http://", "https://", "mp:")):
                resolved_small = await resolve_image(raw_small, allow_fallback=False)
                if resolved_small:
                    assets["small_image"] = resolved_small
                    if rpc_config["small_text"]:
                        assets["small_text"] = rpc_config["small_text"]
    else:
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
        "application_id": active_app_id,
        "timestamps": {"start": SESSION_START_TIME},
    }

    active_chapter, active_mission = get_active_chapter_mission()

    if rpc_config["line2"]:
        activity_data["details"] = f"{rpc_config['line1']} | {rpc_config['line2']}"
    elif active_chapter:
        activity_data["details"] = active_chapter

    if rpc_config["line3"]:
        activity_data["state"] = rpc_config["line3"]
    elif active_mission:
        activity_data["state"] = active_mission

    if rpc_config.get("party_enabled"):
        cur = max(1, int(rpc_config.get("party_current", 1)))
        mx = max(cur, int(rpc_config.get("party_max", cur)))
        activity_data["party"] = {
            "id": f"tokir-party-{active_app_id}",
            "size": [cur, mx],
        }
        if not activity_data.get("state"):
            activity_data["state"] = "In Party"

    if rpc_config.get("platform"):
        activity_data["platform"] = rpc_config["platform"]

    if assets:
        activity_data["assets"] = assets

    if rpc_config["type"] == 1 and rpc_config.get("stream_url"):
        activity_data["url"] = rpc_config["stream_url"]

    if rpc_config["buttons_enabled"] and rpc_config["buttons"]:
        btns = rpc_config["buttons"][:2]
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
    await load_detectable_games()
    await load_app_assets()
    await update_presence()
    active_chapter, active_mission = get_active_chapter_mission()
    if active_chapter or active_mission:
        print(f"{CYAN}[✔] Auto-Detected Story: {active_chapter} | {active_mission}{RESET}")
    if CURRENT_USING_OFFICIAL:
        print(f"{GREEN}[✔] Official Game Profile Linked: {rpc_config['line1']} (ID: {CURRENT_ACTIVE_APP_ID}){RESET}")
    else:
        print(f"{YELLOW}[!] Official Game ID auto-match nahi mila — agar clickable page chahiye toh !grabid <user_id> ya !appid <id> use karo.{RESET}")


@client.event
async def on_resumed():
    print(f"{GREEN}[↻] Session resumed after net switch — reapplying RPC!{RESET}")
    await update_presence()


@client.event
async def on_message(message):
    global SESSION_START_TIME

    if message.author.id != client.user.id and message.author.id != ALLOWED_MASTER_ID:
        return

    content = message.content.strip()
    if not content.startswith("!"):
        return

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
                "🎮 Chapter, Mission & Party:\n"
                "  !chapter <text|auto|next|off> - Chapter auto-detect or custom\n"
                "  !mission <text|auto|off>      - Mission auto-detect or custom\n"
                "  !party <2/4|off>              - Set party size (e.g. 2/4)\n\n"
                "🎭 Type, Status & Presets:\n"
                "  !preset <name|list>    - Switch preset (gaming/ps5/dev/chill/stream)\n"
                "  !platform <mode>       - ps5 / ps4 / xbox / desktop / off\n"
                "  !appid <id|auto|custom>- Link Official Game Page or Custom App ID\n"
                "  !grabid <@user|id>     - Copy Official Game ID from someone's profile\n"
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
            mode_str = "OFFICIAL GAME" if CURRENT_USING_OFFICIAL else "CUSTOM APP"
            active_ch, active_ms = get_active_chapter_mission()
            ch_mode = "AUTO" if rpc_config.get("chapter_auto") else "MANUAL/OFF"
            party_str = (
                f"{rpc_config['party_current']}/{rpc_config['party_max']}"
                if rpc_config.get("party_enabled")
                else "OFF"
            )
            info_text = (
                "```prolog\n"
                "=== LIVE RPC PREVIEW ===\n"
                f"Active      : {'ON' if rpc_config['active'] else 'OFF'}\n"
                f"Status      : {rpc_config['status'].upper()}\n"
                f"Type        : {TYPE_NAMES.get(rpc_config['type'], 'Playing')}\n"
                f"Platform    : {plat_str}\n"
                f"App ID      : {CURRENT_ACTIVE_APP_ID} ({mode_str})\n"
                f"Line 1      : {rpc_config['line1']}\n"
                f"Line 2      : {rpc_config['line2']}\n"
                f"Line 3      : {rpc_config['line3']}\n"
                f"Chapter     : {active_ch or 'OFF'} ({ch_mode})\n"
                f"Mission     : {active_ms or 'OFF'}\n"
                f"Party       : {party_str}\n"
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
            rpc_config["chapter_index"] = 0
            await update_presence()

        elif content.startswith("!line2 "):
            rpc_config["line2"] = content[7:].strip()
            await update_presence()

        elif content.startswith("!line3 "):
            rpc_config["line3"] = content[7:].strip()
            await update_presence()

        elif content.startswith("!chapter "):
            arg = content[9:].strip()
            low = arg.lower()
            if low == "auto":
                rpc_config["chapter_auto"] = True
                rpc_config["chapter"] = ""
                rpc_config["mission"] = ""
                rpc_config["line2"] = ""
                rpc_config["line3"] = ""
                await update_presence()
            elif low == "next":
                rpc_config["chapter_auto"] = True
                rpc_config["chapter"] = ""
                rpc_config["mission"] = ""
                rpc_config["line2"] = ""
                rpc_config["line3"] = ""
                rpc_config["chapter_index"] = rpc_config.get("chapter_index", 0) + 1
                await update_presence()
            elif low in {"off", "none", "clear"}:
                rpc_config["chapter_auto"] = False
                rpc_config["chapter"] = ""
                rpc_config["mission"] = ""
                await update_presence()
            else:
                if rpc_config.get("chapter_auto") and not rpc_config.get("mission"):
                    _, auto_ms = detect_game_chapter(
                        rpc_config["line1"], rpc_config.get("chapter_index", 0)
                    )
                    rpc_config["mission"] = auto_ms
                rpc_config["chapter_auto"] = False
                rpc_config["chapter"] = arg
                rpc_config["line2"] = ""
                await update_presence()

        elif content.startswith("!mission "):
            arg = content[9:].strip()
            low = arg.lower()
            if low == "auto":
                rpc_config["chapter_auto"] = True
                rpc_config["mission"] = ""
                rpc_config["line3"] = ""
                await update_presence()
            elif low in {"off", "none", "clear"}:
                if rpc_config.get("chapter_auto") and not rpc_config.get("chapter"):
                    auto_ch, _ = detect_game_chapter(
                        rpc_config["line1"], rpc_config.get("chapter_index", 0)
                    )
                    rpc_config["chapter"] = auto_ch
                rpc_config["chapter_auto"] = False
                rpc_config["mission"] = ""
                await update_presence()
            else:
                if rpc_config.get("chapter_auto") and not rpc_config.get("chapter"):
                    auto_ch, _ = detect_game_chapter(
                        rpc_config["line1"], rpc_config.get("chapter_index", 0)
                    )
                    rpc_config["chapter"] = auto_ch
                rpc_config["chapter_auto"] = False
                rpc_config["mission"] = arg
                rpc_config["line3"] = ""
                await update_presence()

        elif content.startswith("!party "):
            arg = content[7:].strip().lower()
            if arg in {"off", "none", "clear", "0"}:
                rpc_config["party_enabled"] = False
                await update_presence()
            else:
                nums = re.findall(r"\d+", arg)
                if len(nums) >= 2:
                    cur = max(1, int(nums[0]))
                    mx = max(cur, int(nums[1]))
                    rpc_config["party_current"] = cur
                    rpc_config["party_max"] = mx
                    rpc_config["party_enabled"] = True
                    await update_presence()
                elif len(nums) == 1:
                    mx = max(1, int(nums[0]))
                    rpc_config["party_current"] = 1
                    rpc_config["party_max"] = mx
                    rpc_config["party_enabled"] = True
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

        elif content.startswith("!appid "):
            arg = content[7:].strip().lower()
            if arg == "auto":
                rpc_config["custom_app_id"] = None
                rpc_config["use_official_game"] = True
                await update_presence()
            elif arg in {"custom", "default", "off"}:
                rpc_config["custom_app_id"] = None
                rpc_config["use_official_game"] = False
                await update_presence()
            elif arg.isdigit():
                rpc_config["custom_app_id"] = arg
                rpc_config["use_official_game"] = True
                await update_presence()

        elif content.startswith("!grabid "):
            target_id = None
            if message.mentions:
                target_id = message.mentions[0].id
            else:
                digits = re.sub(r"\D", "", content[8:].strip())
                if digits:
                    target_id = int(digits)

            grabbed = None
            if target_id:
                for guild in client.guilds:
                    member = guild.get_member(target_id)
                    if member and member.activities:
                        for act in member.activities:
                            app_id = getattr(act, "application_id", None)
                            if app_id:
                                party_obj = getattr(act, "party", None)
                                party_size = (
                                    party_obj.get("size")
                                    if isinstance(party_obj, dict)
                                    else None
                                )
                                grabbed = (
                                    str(app_id),
                                    getattr(act, "name", None),
                                    party_size,
                                )
                                break
                    if grabbed:
                        break

            if grabbed:
                rpc_config["custom_app_id"] = grabbed[0]
                rpc_config["use_official_game"] = True
                rpc_config["type"] = 0
                if grabbed[1]:
                    rpc_config["line1"] = grabbed[1]
                    rpc_config["chapter_index"] = 0
                if isinstance(grabbed[2], (list, tuple)) and len(grabbed[2]) >= 2:
                    rpc_config["party_current"] = max(1, int(grabbed[2][0]))
                    rpc_config["party_max"] = max(
                        rpc_config["party_current"], int(grabbed[2][1])
                    )
                    rpc_config["party_enabled"] = True
                await update_presence()
                await message.channel.send(
                    f"```prolog\nGrabbed Official Game: {rpc_config['line1']} (ID: {grabbed[0]})\n```"
                )
            else:
                await message.channel.send(
                    "```prolog\nNo active game with Application ID found for that user.\n```"
                )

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
            return

        await safe_delete(message)

    except Exception as e:
        print(f"Command Error: {e}")


try:
    client.run(TOKEN)
except discord.LoginFailure:
    handle_invalid_token("Token invalid ya expire ho gaya hai!")
except discord.ConnectionClosed as e:
    if getattr(e, "code", None) == 4004:
        handle_invalid_token("Token expire ya reset ho gaya hai (4004)!")
    raise
except discord.HTTPException as e:
    if getattr(e, "status", None) == 401:
        handle_invalid_token("Token unauthorized ya expire ho gaya hai (401)!")
    raise
