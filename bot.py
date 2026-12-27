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
DEFAULT_IMG = "https://cdn.brawlify.com/brawlers/borderless/16000000.png"

# ამ სეზონის ტოპ ბრაულერები (Noff.gg Dec 2026 S-Tier + InGame Nov 2026 6-Sterne)
TOP_BRAWLER_NAMES = [
    "Chester", "Gale", "Lou", "Amber", "Emz", "Thunder Frogs",
    "Mandy", "Mortis", "Surge", "Rey"
]

# დაზიანების დონეები
DAMAGE_LEVEL = {
    "Chester": "High",
    "Gale": "Medium",
    "Lou": "Medium",
    "Amber": "High",
    "Emz": "Medium-High",
    "Thunder Frogs": "High",
    "Mandy": "Very High",
    "Mortis": "High",
    "Surge": "High",
    "Rey": "Medium",
}

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
}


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
            img = f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg" if vid else DEFAULT_IMG
            embed = {
                "title": f"🎬 Brawl Talk: {title}",
                "description": "New Brawl Talk is live on YouTube! 🎬",
                "color": 0x9B59B6,
                "image": {"url": img},
                "footer": {"text": "Official Brawl Stars YouTube"},
            }
            items.append({"key": key, "payload": {"username": "Brawl Meta & Talk", "embeds": [embed]}})
    except Exception as e:
        print(f"YT error: {e}")
    return items


def fetch_top_brawlers(seen_set):
    items = []
    try:
        raw = fetch("https://api.brawlify.com/v1/brawlers", timeout=15)
        data = json.loads(raw.decode("utf-8", "ignore"))
        brawlers = {b.get("name"): b for b in data.get("list", [])}
        for name in TOP_BRAWLER_NAMES:
            b = brawlers.get(name)
            if not b:
                continue
            bid = str(b.get("id"))
            key = f"top:{bid}"
            if key in seen_set:
                continue
            seen_set.add(key)

            rarity = (b.get("rarity") or {}).get("name", "Unknown")
            bclass = (b.get("class") or {}).get("name", "Unknown")
            desc = clean_text(b.get("description") or "", 300)
            img = b.get("imageUrl") or DEFAULT_IMG
            sps = b.get("starPowers") or []
            gds = b.get("gadgets") or []
            hcs = b.get("hypercharges") or []

            sp_text = "\n".join(
                f"• **{sp.get('name','')}** — {clean_text(sp.get('description',''), 120)}"
                for sp in sps[:2]
            ) or "—"
            gd_text = "\n".join(
                f"• **{gd.get('name','')}** — {clean_text(gd.get('description',''), 120)}"
                for gd in gds[:2]
            ) or "—"
            hc_text = "\n".join(
                f"• **{hc.get('name','')}** — {clean_text(hc.get('description',''), 120)}"
                for hc in hcs[:2]
            ) or "—"

            damage = DAMAGE_LEVEL.get(name, "Unknown")

            embed = {
                "title": f"🏆 Top Brawler: {name}",
                "description": desc or f"**{name}** — one of the strongest brawlers this season!",
                "color": 0xF1C40F,
                "fields": [
                    {"name": "Damage", "value": damage, "inline": True},
                    {"name": "Class", "value": bclass, "inline": True},
                    {"name": "Rarity", "value": rarity, "inline": True},
                    {"name": "Star Powers", "value": sp_text[:1024], "inline": False},
                    {"name": "Gadgets", "value": gd_text[:1024], "inline": False},
                    {"name": "Hypercharge", "value": hc_text[:1024], "inline": False},
                ],
                "image": {"url": img},
                "footer": {"text": "Brawl Stars Season Guide • Top Meta Picks"},
            }
            items.append({"key": key, "payload": {"username": "Brawl Meta & Talk", "embeds": [embed]}})
            if len(items) >= MAX_PER_RUN:
                break
    except Exception as e:
        print(f"Brawlify error: {e}")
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
    queue.extend(fetch_top_brawlers(seen_set))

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
