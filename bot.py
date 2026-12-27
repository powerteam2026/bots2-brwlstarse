import json
import os
import re
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta
from email.utils import parsedate_to_datetime

WEBHOOK = "https://discord.com/api/webhooks/1586816462331322389/PwM2QvawXvP5iTo8rYDjhtxbAywoXeRiIbeSapDmB10rJcOGQ4Fa0rCmvHXe9oifDH0Q"

STATE_FILE = "seen.json"
MAX_PER_RUN = 3
MAX_SEEN = 2000
HOURS_WINDOW = 48

YT_CHANNEL_ID = "UCooVYzDxdwTtGYAkcPmOgOw"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
}

# ამ სეზონის ტოპ ბრაულერები — სრული მონაცემებით (API-ს გარეშე, 100% მუშაობს)
TOP_BRAWLERS = [
    {
        "id": 16000051,
        "name": "Chester",
        "rarity": "Legendary",
        "class": "Assassin",
        "damage": "High",
        "desc": "Chester attacks with random bells that have different effects (stun, poison, slow, heal).",
        "sp": "• **Bellomania** — Every bell attack is random\n• **Sneak Peek** — See enemy's next bell",
        "gd": "• **Candy Beans!** — Next attack gives random buff\n• **Pop Rocks** — Explosive attack",
        "hc": "• **Helter-Skelter** — Faster movement and stronger bells",
    },
    {
        "id": 16000034,
        "name": "Gale",
        "rarity": "Epic",
        "class": "Controller",
        "damage": "Medium",
        "desc": "Gale shoots a blast of wind that pushes enemies back and stuns them with his Super.",
        "sp": "• **Blizzard** — Super freezes enemies longer\n• **Second Wind** — Heals when using Gadget",
        "gd": "• **Spring Ejector** — Launches teammates/enemies over walls\n• **Twister** — Creates a spinning tornado",
        "hc": "• **Gale Force** — Super pushes further and boosts speed",
    },
    {
        "id": 16000038,
        "name": "Lou",
        "rarity": "Epic",
        "class": "Controller",
        "damage": "Medium",
        "desc": "Lou throws ice cream cones that slow enemies and can freeze them completely.",
        "sp": "• **Super Cool** — Super slows enemies longer\n• **Hypothermia** — Gadget freezes enemies longer",
        "gd": "• **Drop the Ice** — Drops an ice block to block enemies\n• **Cryo Syrup** — Sticky syrup slows enemies",
        "hc": "• **Ice Cold** — Super freezes enemies instantly",
    },
    {
        "id": 16000043,
        "name": "Amber",
        "rarity": "Legendary",
        "class": "Damage Dealer",
        "damage": "High",
        "desc": "Amber sprays fire with her torch and leaves burning puddles on the ground.",
        "sp": "• **Wild Flames** — Super leaves fire on ground\n• **Firestarter** — Faster reload near fire",
        "gd": "• **Fire Feathers** — Flaming feathers damage enemies\n• **Dancing Flames** — Faster reload and speed",
        "hc": "• **Inferno** — Bigger fire puddles and faster reload",
    },
    {
        "id": 16000030,
        "name": "Emz",
        "rarity": "Epic",
        "class": "Controller",
        "damage": "Medium-High",
        "desc": "Emz sprays hairspray in a wide cone that damages and slows enemies over time.",
        "sp": "• **Hype** — Super heals for each enemy hit\n• **Bad Karma** — Normal attack slows enemies",
        "gd": "• **Acid Spray** — Sprays acid around her\n• **Friendzoner** — Pushes enemies away and slows",
        "hc": "• **Hair Spray** — Stronger slow and faster reload",
    },
    {
        "id": 16000052,
        "name": "Mandy",
        "rarity": "Legendary",
        "class": "Marksman",
        "damage": "Very High",
        "desc": "Mandy shoots candy from long range; her Super deals massive damage across the map.",
        "sp": "• **In My Sights** — Focus bar fills faster while shooting\n• **Hard Candy** — Super shields her",
        "gd": "• **Cookie Crumbs** — Creates a shield\n• **Caramelize** — Super slows enemies and breaks walls",
        "hc": "• **Sugar Rush** — Faster focus and longer Super",
    },
    {
        "id": 16000011,
        "name": "Mortis",
        "rarity": "Mythic",
        "class": "Assassin",
        "damage": "High",
        "desc": "Mortis dashes with his shovel, dealing damage and healing himself.",
        "sp": "• **Creepy Harvest** — Heals on enemy kill\n• **Coiled Snake** — Longer dash range",
        "gd": "• **Combo Spinner** — Spins and damages around\n• **Survival Shovel** — Heals when hitting enemies",
        "hc": "• **Mortal Dash** — Reduces dash cooldown and lifesteal",
    },
    {
        "id": 16000050,
        "name": "Surge",
        "rarity": "Legendary",
        "class": "Damage Dealer",
        "damage": "High",
        "desc": "Surge upgrades himself in battle, gaining speed and damage with each level.",
        "sp": "• **To the Max!** — Faster upgrade and more damage\n• **Serve Ice Cold** — Starts upgraded / keeps level",
        "gd": "• **Power Shield** — Shield when upgrading\n• **Power Surge** — Teleports forward",
        "hc": "• **Maximum Overdrive** — Instant upgrade and speed boost",
    },
    {
        "id": 16000005,
        "name": "Spike",
        "rarity": "Legendary",
        "class": "Damage Dealer",
        "damage": "High",
        "desc": "Spike throws cactus projectiles that explode and deal splash damage.",
        "sp": "• **Fertilize** — Heals in own Super cactus field\n• **Curveball** — Cactus spikes curve around walls",
        "gd": "• **Popping Prickly Pear** — Shield on Super cactus\n• **Life Plant** — Heals when cactus is destroyed",
        "hc": "• **Spike Storm** — Super slows and damages more",
    },
    {
        "id": 16000004,
        "name": "Rico",
        "rarity": "Super Rare",
        "class": "Damage Dealer",
        "damage": "High",
        "desc": "Rico shoots bouncing bullets that ricochet off walls, dealing massive damage in tight areas.",
        "sp": "• **Super Bouncy** — Bullets bounce more and deal more damage\n• **Robo Retreat** — Speed boost when low on health",
        "gd": "• **Multiball Launcher** — Shoots more bouncing bullets\n• **Bouncy Castle** — Heals when bullets bounce",
        "hc": "• **Ricochet Rush** — Faster reload and longer bounce range",
    },
]


def clean_text(text, max_len=200):
    if not text:
        return ""
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"https?://\S+", "", text)
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) > max_len:
        text = text[:max_len].rsplit(" ", 1)[0] + "…"
    return text


def fetch(url, timeout=20):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def send_embed(payload):
    payload_bytes = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        WEBHOOK,
        data=payload_bytes,
        headers={"Content-Type": "application/json", "User-Agent": "Mozilla/5.0"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        return resp.status


def parse_date(text):
    if not text:
        return None
    text = text.strip()
    try:
        dt = parsedate_to_datetime(text)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt
    except Exception:
        pass
    try:
        dt = datetime.fromisoformat(text.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt
    except Exception:
        return None


def is_recent(dt):
    if dt is None:
        return False
    now = datetime.now(timezone.utc)
    if dt > now + timedelta(hours=3):
        return False
    return (now - dt) <= timedelta(hours=HOURS_WINDOW)


def check_brawl_talk(seen_set):
    items = []
    try:
        raw = fetch(f"https://www.youtube.com/feeds/videos.xml?channel_id={YT_CHANNEL_ID}")
        root = ET.fromstring(raw)
        ns = {"a": "http://www.w3.org/2005/Atom"}
        for entry in root.findall(".//a:entry", ns):
            title = clean_text(entry.findtext("a:title", default="", namespaces=ns) or "", 140)
            link_el = entry.find("a:link", ns)
            link = (link_el.attrib.get("href", "") if link_el is not None else "").strip()
            guid = (entry.findtext("a:id", default=link, namespaces=ns) or link).strip()
            pub = parse_date(entry.findtext("a:published", default="", namespaces=ns))
            if not title or not link:
                continue
            if "brawl talk" not in title.lower():
                continue
            key = f"yt:{guid}"
            if key in seen_set or not is_recent(pub):
                continue
            seen_set.add(key)
            vid = ""
            m = re.search(r"v=([A-Za-z0-9_-]+)", link)
            if m:
                vid = m.group(1)
            img = f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg" if vid else ""
            embed = {
                "title": f"🎬 Brawl Talk: {title}",
                "description": "New Brawl Talk is live on YouTube! 🎬",
                "color": 0x9B59B6,
            }
            if img:
                embed["image"] = {"url": img}
            items.append({"key": key, "payload": {"username": "Brawl Meta & Talk", "embeds": [embed]}})
    except Exception as e:
        print(f"YT error: {e}")
    return items


def send_top_brawlers(seen_set):
    items = []
    for b in TOP_BRAWLERS:
        key = f"top:{b['id']}"
        if key in seen_set:
            continue
        seen_set.add(key)
        img = f"https://cdn.brawlify.com/brawlers/borderless/{b['id']}.png"
        embed = {
            "title": f"🏆 Top Brawler This Season: {b['name']}",
            "description": b["desc"],
            "color": 0xF1C40F,
            "fields": [
                {"name": "Damage", "value": b["damage"], "inline": True},
                {"name": "Class", "value": b["class"], "inline": True},
                {"name": "Rarity", "value": b["rarity"], "inline": True},
                {"name": "Star Powers", "value": b["sp"][:1024], "inline": False},
                {"name": "Gadgets", "value": b["gd"][:1024], "inline": False},
                {"name": "Hypercharge", "value": b["hc"][:1024], "inline": False},
            ],
            "image": {"url": img},
            "footer": {"text": "Brawl Stars Season Guide • Top Meta Picks"},
        }
        items.append({"key": key, "payload": {"username": "Brawl Meta & Talk", "embeds": [embed]}})
    return items


def load_seen():
    if os.path.exists(STATE_FILE):
        try:
            with open(STATE_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, dict):
                    return set(str(x) for x in data.get("seen", []))
                if isinstance(data, list):
                    return set(str(x) for x in data)
        except Exception:
            pass
    return set()


def save_seen(seen_set):
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump({"seen": list(seen_set)[-MAX_SEEN:]}, f, ensure_ascii=False, indent=2)


def main():
    if not WEBHOOK or "/api/webhooks/" not in WEBHOOK:
        raise RuntimeError("ვებჰუკის ლინკი არასწორია")

    seen_set = load_seen()
    queue = []
    queue.extend(check_brawl_talk(seen_set))
    queue.extend(send_top_brawlers(seen_set))

    sent = 0
    for item in queue:
        if sent >= MAX_PER_RUN:
            break
        try:
            send_embed(item["payload"])
            print(f"Sent: {item['payload']['embeds'][0]['title']}")
            sent += 1
            time.sleep(2.0)
        except Exception as e:
            print(f"Discord error: {e}")

    save_seen(seen_set)
    print(f"Done. Sent={sent}, Queue={len(queue)}")


if __name__ == "__main__":
    main()
