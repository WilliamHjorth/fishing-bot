from __future__ import annotations

import os
import random
import time
from dataclasses import dataclass
from typing import Optional

from fastapi import FastAPI, Query
from fastapi.responses import PlainTextResponse
from psycopg import Connection
from psycopg.rows import dict_row
import psycopg

DATABASE_URL = os.getenv("DATABASE_URL", "").strip()
COOLDOWN_SECONDS = int(os.getenv("FISHBOT_COOLDOWN", "15"))

app = FastAPI(title="StreamElements Fish Bot", version="1.0.0")


@dataclass(frozen=True)
class CatchItem:
    name: str
    rarity: str
    emoji: str
    min_weight: float
    max_weight: float
    base_gold: float
    rarity_weight: float
    kind: str = "fish"


RARITY_MULTIPLIER = {
    "Common": 1.0,
    "Uncommon": 1.35,
    "Rare": 1.9,
    "Epic": 2.8,
    "Legendary": 4.5,
    "Mythic": 7.5,
    "Secret": 15.0,
    "Junk": 1.0,
}

# 100 fish. rarity_weight is the relative chance inside the global catch pool.
FISH: list[CatchItem] = [
    # Common (30)
    CatchItem("Sardine", "Common", "🐟", 0.02, 0.18, 3, 45),
    CatchItem("Anchovy", "Common", "🐟", 0.01, 0.08, 2, 45),
    CatchItem("Herring", "Common", "🐟", 0.10, 1.5, 5, 45),
    CatchItem("Bluegill", "Common", "🐟", 0.10, 2.0, 6, 45),
    CatchItem("Perch", "Common", "🐟", 0.15, 3.0, 7, 45),
    CatchItem("Roach", "Common", "🐟", 0.10, 2.5, 6, 45),
    CatchItem("Minnow", "Common", "🐟", 0.01, 0.12, 2, 45),
    CatchItem("Mackerel", "Common", "🐟", 0.20, 3.5, 8, 45),
    CatchItem("Pond Smelt", "Common", "🐟", 0.03, 0.25, 3, 45),
    CatchItem("White Crappie", "Common", "🐟", 0.20, 2.2, 7, 45),
    CatchItem("Black Crappie", "Common", "🐟", 0.20, 2.4, 7, 45),
    CatchItem("Pumpkinseed", "Common", "🐟", 0.10, 0.8, 5, 45),
    CatchItem("Chub", "Common", "🐟", 0.20, 4.0, 8, 45),
    CatchItem("Sprat", "Common", "🐟", 0.02, 0.15, 2, 45),
    CatchItem("Goby", "Common", "🐟", 0.03, 0.6, 4, 45),
    CatchItem("Flounder", "Common", "🐟", 0.20, 6.0, 10, 45),
    CatchItem("Plaice", "Common", "🐟", 0.30, 7.0, 11, 45),
    CatchItem("Whiting", "Common", "🐟", 0.20, 4.0, 8, 45),
    CatchItem("Dace", "Common", "🐟", 0.08, 1.5, 5, 45),
    CatchItem("Rudd", "Common", "🐟", 0.10, 2.0, 6, 45),
    CatchItem("Mojarra", "Common", "🐟", 0.15, 1.8, 6, 45),
    CatchItem("Butterfish", "Common", "🐟", 0.15, 1.5, 6, 45),
    CatchItem("Sand Dab", "Common", "🐟", 0.10, 1.2, 5, 45),
    CatchItem("Tomcod", "Common", "🐟", 0.20, 2.5, 7, 45),
    CatchItem("Shiner", "Common", "🐟", 0.02, 0.25, 3, 45),
    CatchItem("Killifish", "Common", "🐟", 0.02, 0.20, 3, 45),
    CatchItem("Needlefish", "Common", "🐟", 0.20, 2.0, 6, 45),
    CatchItem("Sculpin", "Common", "🐟", 0.10, 1.0, 5, 45),
    CatchItem("Pinfish", "Common", "🐟", 0.10, 1.2, 5, 45),
    CatchItem("Silverside", "Common", "🐟", 0.02, 0.20, 3, 45),

    # Uncommon (25)
    CatchItem("Rainbow Trout", "Uncommon", "🐟", 0.5, 12.0, 18, 27),
    CatchItem("Brown Trout", "Uncommon", "🐟", 0.5, 18.0, 20, 27),
    CatchItem("Brook Trout", "Uncommon", "🐟", 0.3, 7.0, 16, 27),
    CatchItem("Largemouth Bass", "Uncommon", "🐟", 0.5, 10.0, 20, 27),
    CatchItem("Smallmouth Bass", "Uncommon", "🐟", 0.4, 6.0, 18, 27),
    CatchItem("Common Carp", "Uncommon", "🐟", 1.0, 35.0, 22, 27),
    CatchItem("Tench", "Uncommon", "🐟", 0.5, 8.0, 17, 27),
    CatchItem("Walleye", "Uncommon", "🐟", 0.5, 11.0, 20, 27),
    CatchItem("Northern Pike", "Uncommon", "🐟", 1.0, 25.0, 25, 27),
    CatchItem("Channel Catfish", "Uncommon", "🐟", 0.8, 26.0, 24, 27),
    CatchItem("Bream", "Uncommon", "🐟", 0.4, 7.0, 16, 27),
    CatchItem("Sea Bass", "Uncommon", "🐟", 0.5, 12.0, 20, 27),
    CatchItem("Red Snapper", "Uncommon", "🐟", 0.5, 18.0, 22, 27),
    CatchItem("Pollock", "Uncommon", "🐟", 0.8, 20.0, 22, 27),
    CatchItem("Haddock", "Uncommon", "🐟", 0.7, 17.0, 21, 27),
    CatchItem("Cod", "Uncommon", "🐟", 1.0, 45.0, 28, 27),
    CatchItem("Mahi-Mahi", "Uncommon", "🐟", 1.0, 30.0, 28, 27),
    CatchItem("Barracuda", "Uncommon", "🐟", 1.0, 40.0, 30, 27),
    CatchItem("Bonito", "Uncommon", "🐟", 1.0, 12.0, 20, 27),
    CatchItem("Sheepshead", "Uncommon", "🐟", 0.5, 10.0, 18, 27),
    CatchItem("Triggerfish", "Uncommon", "🐟", 0.5, 8.0, 18, 27),
    CatchItem("Tilapia", "Uncommon", "🐟", 0.4, 6.0, 16, 27),
    CatchItem("Milkfish", "Uncommon", "🐟", 0.8, 15.0, 20, 27),
    CatchItem("Pomfret", "Uncommon", "🐟", 0.4, 6.0, 17, 27),
    CatchItem("Bowfin", "Uncommon", "🐟", 0.8, 10.0, 19, 27),

    # Rare (20)
    CatchItem("Atlantic Salmon", "Rare", "🐟", 2.0, 45.0, 45, 15),
    CatchItem("Chinook Salmon", "Rare", "🐟", 3.0, 60.0, 50, 15),
    CatchItem("Coho Salmon", "Rare", "🐟", 2.0, 25.0, 40, 15),
    CatchItem("Lake Sturgeon", "Rare", "🐟", 5.0, 90.0, 65, 15),
    CatchItem("Alligator Gar", "Rare", "🐟", 5.0, 140.0, 75, 15),
    CatchItem("Muskellunge", "Rare", "🐟", 3.0, 35.0, 55, 15),
    CatchItem("Tarpon", "Rare", "🐟", 5.0, 130.0, 70, 15),
    CatchItem("Cobia", "Rare", "🐟", 3.0, 70.0, 60, 15),
    CatchItem("Grouper", "Rare", "🐟", 3.0, 180.0, 80, 15),
    CatchItem("Halibut", "Rare", "🐟", 5.0, 220.0, 85, 15),
    CatchItem("Amberjack", "Rare", "🐟", 3.0, 80.0, 60, 15),
    CatchItem("Giant Trevally", "Rare", "🐟", 5.0, 80.0, 70, 15),
    CatchItem("Arctic Char", "Rare", "🐟", 1.0, 15.0, 40, 15),
    CatchItem("Golden Trout", "Rare", "🐟", 0.5, 5.0, 38, 15),
    CatchItem("Electric Eel", "Rare", "⚡", 1.0, 22.0, 55, 15),
    CatchItem("Moray Eel", "Rare", "🐍", 1.0, 35.0, 58, 15),
    CatchItem("Pufferfish", "Rare", "🐡", 0.3, 8.0, 45, 15),
    CatchItem("Lionfish", "Rare", "🐠", 0.2, 2.5, 42, 15),
    CatchItem("Parrotfish", "Rare", "🐠", 0.5, 12.0, 45, 15),
    CatchItem("Queen Angelfish", "Rare", "🐠", 0.2, 2.0, 42, 15),

    # Epic (12)
    CatchItem("Swordfish", "Epic", "🐟", 30.0, 650.0, 160, 7),
    CatchItem("Blue Marlin", "Epic", "🐟", 40.0, 820.0, 180, 7),
    CatchItem("Black Marlin", "Epic", "🐟", 40.0, 700.0, 175, 7),
    CatchItem("Sailfish", "Epic", "🐟", 20.0, 100.0, 120, 7),
    CatchItem("Bluefin Tuna", "Epic", "🐟", 40.0, 680.0, 170, 7),
    CatchItem("Yellowfin Tuna", "Epic", "🐟", 20.0, 200.0, 130, 7),
    CatchItem("Goliath Grouper", "Epic", "🐟", 40.0, 360.0, 150, 7),
    CatchItem("Arapaima", "Epic", "🐟", 20.0, 200.0, 140, 7),
    CatchItem("Mekong Giant Catfish", "Epic", "🐟", 30.0, 300.0, 150, 7),
    CatchItem("Giant Freshwater Stingray", "Epic", "🐟", 30.0, 600.0, 165, 7),
    CatchItem("Napoleon Wrasse", "Epic", "🐠", 20.0, 190.0, 145, 7),
    CatchItem("Opah", "Epic", "🐟", 20.0, 270.0, 150, 7),

    # Legendary (8)
    CatchItem("Great White Shark", "Legendary", "🦈", 300.0, 1100.0, 500, 3),
    CatchItem("Tiger Shark", "Legendary", "🦈", 150.0, 900.0, 430, 3),
    CatchItem("Hammerhead Shark", "Legendary", "🦈", 100.0, 580.0, 400, 3),
    CatchItem("Greenland Shark", "Legendary", "🦈", 200.0, 1000.0, 480, 3),
    CatchItem("Manta Ray", "Legendary", "🐟", 200.0, 2000.0, 520, 3),
    CatchItem("Oarfish", "Legendary", "🐉", 20.0, 270.0, 380, 3),
    CatchItem("Coelacanth", "Legendary", "🐟", 20.0, 100.0, 420, 3),
    CatchItem("Giant Pacific Octopus", "Legendary", "🐙", 10.0, 70.0, 390, 3),

    # Mythic (4)
    CatchItem("Whale Shark", "Mythic", "🦈", 1000.0, 20000.0, 1300, 1),
    CatchItem("Giant Squid", "Mythic", "🦑", 100.0, 500.0, 1200, 1),
    CatchItem("Beluga Sturgeon", "Mythic", "🐟", 50.0, 1500.0, 1400, 1),
    CatchItem("Ocean Sunfish", "Mythic", "🐟", 100.0, 2300.0, 1250, 1),

    # Secret (1)
    CatchItem("Golden Leviathan", "Secret", "🐲", 5000.0, 50000.0, 5000, 0.12),
]

JUNK: list[CatchItem] = [
    CatchItem("Old Boot", "Junk", "👢", 0.4, 2.0, 2, 2.0, "junk"),
    CatchItem("Rusty Can", "Junk", "🥫", 0.1, 0.5, 1, 2.0, "junk"),
    CatchItem("Driftwood", "Junk", "🪵", 0.5, 6.0, 2, 2.0, "junk"),
    CatchItem("Questionable Underwear", "Junk", "🩲", 0.1, 0.4, 1, 1.2, "junk"),
    CatchItem("Broken Anchor", "Junk", "⚓", 5.0, 45.0, 4, 0.8, "junk"),
]

assert len(FISH) == 100, f"Expected 100 fish, found {len(FISH)}"


def db() -> Connection:
    if not DATABASE_URL:
        raise RuntimeError("DATABASE_URL is not set. Add your Supabase Postgres connection string in Render.")
    return psycopg.connect(DATABASE_URL, row_factory=dict_row)


def init_db() -> None:
    with db() as con:
        with con.cursor() as cur:
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS users (
                    username TEXT PRIMARY KEY,
                    gold BIGINT NOT NULL DEFAULT 0,
                    total_catches BIGINT NOT NULL DEFAULT 0,
                    last_fish_at BIGINT NOT NULL DEFAULT 0
                )
                """
            )
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS catches (
                    id BIGSERIAL PRIMARY KEY,
                    username TEXT NOT NULL,
                    item_name TEXT NOT NULL,
                    kind TEXT NOT NULL,
                    rarity TEXT NOT NULL,
                    weight DOUBLE PRECISION NOT NULL,
                    gold BIGINT NOT NULL,
                    caught_at BIGINT NOT NULL
                )
                """
            )
            cur.execute("CREATE INDEX IF NOT EXISTS idx_catches_user ON catches(username)")
            cur.execute("CREATE INDEX IF NOT EXISTS idx_catches_user_item ON catches(username, item_name)")


@app.on_event("startup")
def startup() -> None:
    init_db()


def normalize_user(user: str) -> str:
    cleaned = user.strip().lstrip("@").lower()
    allowed = "abcdefghijklmnopqrstuvwxyz0123456789_"
    return "".join(ch for ch in cleaned if ch in allowed)[:25]


def display_user(user: str) -> str:
    return user if user else "angler"


def select_catch() -> CatchItem:
    # ~8% junk overall. Remaining 92% uses fish weights.
    if random.random() < 0.08:
        return random.choices(JUNK, weights=[j.rarity_weight for j in JUNK], k=1)[0]
    return random.choices(FISH, weights=[f.rarity_weight for f in FISH], k=1)[0]


def generate_weight(item: CatchItem) -> float:
    # Bias toward ordinary sizes, while still allowing trophy catches.
    x = random.betavariate(2.0, 3.5)
    return item.min_weight + (item.max_weight - item.min_weight) * x


def calculate_gold(item: CatchItem, weight: float) -> int:
    if item.kind == "junk":
        return max(1, int(round(item.base_gold + weight * 0.3)))

    span = max(item.max_weight - item.min_weight, 0.001)
    size_score = (weight - item.min_weight) / span
    size_multiplier = 0.7 + (size_score * 1.6)
    rarity_multiplier = RARITY_MULTIPLIER[item.rarity]
    value = item.base_gold * rarity_multiplier * size_multiplier
    return max(1, int(round(value)))


def fmt_weight(weight: float) -> str:
    if weight < 1:
        return f"{weight:.2f} kg"
    if weight < 100:
        return f"{weight:.1f} kg"
    return f"{weight:.0f} kg"


def rarity_icon(rarity: str) -> str:
    return {
        "Common": "⚪",
        "Uncommon": "🟢",
        "Rare": "🔵",
        "Epic": "🟣",
        "Legendary": "🟠",
        "Mythic": "🔴",
        "Secret": "🌈",
        "Junk": "🗑️",
    }.get(rarity, "🎣")


@app.get("/", response_class=PlainTextResponse)
def root() -> str:
    return "Fish Bot is online. Use /fish?user=NAME or /inventory?user=NAME"


@app.get("/fish", response_class=PlainTextResponse)
def fish(user: str = Query(..., min_length=1, max_length=50)) -> str:
    username = normalize_user(user)
    if not username:
        return "🎣 I couldn't identify that angler."

    now = int(time.time())
    with db() as con:
        with con.cursor() as cur:
            cur.execute(
                """
                INSERT INTO users(username, gold, total_catches, last_fish_at)
                VALUES(%s, 0, 0, 0)
                ON CONFLICT (username) DO NOTHING
                """,
                (username,),
            )
            cur.execute("SELECT * FROM users WHERE username = %s", (username,))
            row = cur.fetchone()
            remaining = COOLDOWN_SECONDS - (now - int(row["last_fish_at"]))
            if remaining > 0:
                return f"🎣 @{username}, your line needs {remaining}s before you can cast again."

            item = select_catch()
            weight = generate_weight(item)
            gold = calculate_gold(item, weight)

            cur.execute(
                """
                INSERT INTO catches(username, item_name, kind, rarity, weight, gold, caught_at)
                VALUES(%s, %s, %s, %s, %s, %s, %s)
                """,
                (username, item.name, item.kind, item.rarity, weight, gold, now),
            )
            cur.execute(
                """
                UPDATE users
                SET gold = gold + %s, total_catches = total_catches + 1, last_fish_at = %s
                WHERE username = %s
                """,
                (gold, now, username),
            )

    if item.kind == "junk":
        return f"🎣 @{username} reeled in {item.emoji} {item.name} ({fmt_weight(weight)}) — somehow worth {gold} gold."

    icon = rarity_icon(item.rarity)
    trophy = " 🏆" if weight >= item.max_weight * 0.90 else ""
    return (
        f"🎣 @{username} caught {item.emoji} {item.name}! "
        f"{icon} {item.rarity} • ⚖️ {fmt_weight(weight)} • 💰 {gold} gold{trophy}"
    )


@app.get("/inventory", response_class=PlainTextResponse)
def inventory(user: str = Query(..., min_length=1, max_length=50)) -> str:
    username = normalize_user(user)
    if not username:
        return "🎒 I couldn't identify that angler."

    with db() as con:
        with con.cursor() as cur:
            cur.execute("SELECT * FROM users WHERE username = %s", (username,))
            user_row = cur.fetchone()
            if not user_row:
                return f"🎒 @{username} hasn't caught anything yet. Type !fish to start fishing!"

            cur.execute("SELECT COUNT(*) AS n FROM catches WHERE username = %s AND kind = 'fish'", (username,))
            fish_count = cur.fetchone()["n"]
            cur.execute(
                "SELECT COUNT(DISTINCT item_name) AS n FROM catches WHERE username = %s AND kind = 'fish'",
                (username,),
            )
            species = cur.fetchone()["n"]
            cur.execute("SELECT COUNT(*) AS n FROM catches WHERE username = %s AND kind = 'junk'", (username,))
            junk_count = cur.fetchone()["n"]
            cur.execute(
                """
                SELECT item_name, rarity, weight, gold
                FROM catches
                WHERE username = %s AND kind = 'fish'
                ORDER BY gold DESC, weight DESC
                LIMIT 1
                """,
                (username,),
            )
            best = cur.fetchone()

    if best:
        best_text = f"🏆 Best: {best['item_name']} {fmt_weight(best['weight'])}"
    else:
        best_text = "🏆 Best: none yet"

    return (
        f"🎒 @{username} • 💰 {user_row['gold']} gold • 🐟 {fish_count} fish • "
        f"📖 {species}/100 species • 🗑️ {junk_count} junk • {best_text}"
    )


@app.get("/collection", response_class=PlainTextResponse)
def collection(user: str = Query(..., min_length=1, max_length=50)) -> str:
    username = normalize_user(user)
    if not username:
        return "📖 I couldn't identify that angler."

    with db() as con:
        with con.cursor() as cur:
            cur.execute(
                """
                SELECT item_name, rarity, COUNT(*) AS caught
                FROM catches
                WHERE username = %s AND kind = 'fish'
                GROUP BY item_name, rarity
                ORDER BY caught DESC, item_name ASC
                LIMIT 8
                """,
                (username,),
            )
            rows = cur.fetchall()
            cur.execute(
                "SELECT COUNT(DISTINCT item_name) AS n FROM catches WHERE username = %s AND kind = 'fish'",
                (username,),
            )
            species = cur.fetchone()["n"]

    if not rows:
        return f"📖 @{username} has discovered 0/100 fish. Type !fish to begin!"

    names = ", ".join(f"{r['item_name']} x{r['caught']}" for r in rows)
    return f"📖 @{username}: {species}/100 discovered • {names}"


@app.get("/fishlist", response_class=PlainTextResponse)
def fishlist(rarity: Optional[str] = None) -> str:
    items = FISH
    if rarity:
        items = [f for f in items if f.rarity.lower() == rarity.lower()]
    if not items:
        return "No fish found for that rarity."
    return " | ".join(f"{f.name} [{f.rarity}] {f.min_weight}-{f.max_weight}kg" for f in items)
