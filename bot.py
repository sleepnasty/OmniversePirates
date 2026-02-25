from __future__ import annotations

import os
import json
import re
import random
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

import discord
from discord import app_commands
from dotenv import load_dotenv

import asyncio
from datetime import datetime, timezone
import random

# -----------------------------
# CONFIG / FILE PATHS
# -----------------------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
LORE_PATH = os.path.join(DATA_DIR, "blossom_lore.txt")
STUDENTS_PATH = os.path.join(DATA_DIR, "students.json")
CONFIG_PATH = os.path.join(DATA_DIR, "config.json")
FACULTY_PATH = os.path.join(DATA_DIR, "faculty.json")

MAX_DISCORD_MESSAGE = 1900  # keep under Discord 2000 limit safely


# -----------------------------
# FILE HELPERS
# -----------------------------
def is_bot_admin(interaction: discord.Interaction) -> bool:
    cfg = load_config()
    bot_admins = cfg.get("bot_admins", [])

    # Allow Discord server admins automatically
    if interaction.user.guild_permissions.administrator:
        return True

    return interaction.user.id in bot_admins


def ensure_data_files() -> None:
    os.makedirs(DATA_DIR, exist_ok=True)

    if not os.path.exists(CONFIG_PATH):
        with open(CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump({"welcome_channel_id": None}, f, indent=2)

    if not os.path.exists(LORE_PATH):
        starter = (
            "B.L.O.S.S.O.M. MASTER LORE ARCHIVE\n"
            "=========================\n\n"
            "SECTION I — ARCADIA UNIVERSITY OVERVIEW\n"
            "- Arcadia University is a techno-arcane institution in the city of Blossom.\n\n"
            "SECTION II — THE TIMELINE REWRITE EVENT\n"
            "- Arcadia exists in a rewritten timeline.\n\n"
            "SECTION III — THE GARRICIAN PANTHEON\n"
            "- Yomindre (Creation), Mira (Destruction), Nina (Magic)\n\n"
            "SECTION VI — FACTIONS\n"
            "- Obsidian Circle, Blossomfall Brotherhood, Honey Pirates, Everlight Society\n\n"
            "SECTION XVI — GARRICIAN HISTORICAL TIMELINE\n"
            "- Mythic → Pirate Era → Modern Arcadia\n"
        )
        with open(LORE_PATH, "w", encoding="utf-8") as f:
            f.write(starter)

    if not os.path.exists(STUDENTS_PATH):
        example = {
            "students": [
                {
                    "Assigned Discord User: {assigned_text}\n"
                    "student_id": "AU-1234-5678",
                    "name": "Nyx T BlackHeart",
                    "year": 2,
                    "dorm": "Vanguard Towers",
                    "aura": "Umbral / Shadow",
                    "specialization": "Umbral Magic",
                    "gpa": "3.2",
                    "stress_index": 41,
                    "divine_resonance": 7,
                    "corruption_risk": 12,
                    "risk_tier": 2,
                    "faction_affiliation": "None",
                    "psych_profile": "Guarded. Emotionally compartmentalized.",
                    "notes": [
                        "Blood splatter incident on door reported. Status: under investigation."
                    ]
                }
            ]
        }
        with open(STUDENTS_PATH, "w", encoding="utf-8") as f:
            json.dump(example, f, indent=2, ensure_ascii=False)


def read_text(path: str) -> str:
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def load_json(path: str) -> Dict[str, Any]:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def write_json(path: str, payload: Dict[str, Any]) -> None:
    with open(path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)


def load_config() -> Dict[str, Any]:
    ensure_data_files()
    return load_json(CONFIG_PATH)


def save_config(cfg: Dict[str, Any]) -> None:
    ensure_data_files()
    write_json(CONFIG_PATH, cfg)


def load_students() -> Dict[str, Any]:
    ensure_data_files()
    return load_json(STUDENTS_PATH)

def load_faculty() -> Dict[str, Any]:
    ensure_data_files()
    if not os.path.exists(FACULTY_PATH):
        # create empty faculty file if missing
        write_json(FACULTY_PATH, {"faculty": []})
    return load_json(FACULTY_PATH)


def find_faculty(payload: Dict[str, Any], key: str) -> Optional[Dict[str, Any]]:
    key_n = normalize(key)
    for f in payload.get("faculty", []):
        if normalize(f.get("faculty_id", "")) == key_n:
            return f
        if key_n and key_n in normalize(f.get("name", "")):
            return f
        if key_n and key_n in normalize(f.get("title", "")):
            return f
        if key_n and key_n in normalize(f.get("department", "")):
            return f
    return None


def find_faculty_by_discord_id(payload: Dict[str, Any], discord_user_id: int) -> Optional[Dict[str, Any]]:
    for f in payload.get("faculty", []):
        if f.get("discord_user_id") == discord_user_id:
            return f
    return None


def format_faculty(f: Dict[str, Any], guild: Optional[discord.Guild] = None) -> str:
    assigned_text = "Not Assigned"
    uid = f.get("discord_user_id")

    if guild and uid:
        member = guild.get_member(int(uid))
        if member:
            assigned_text = f"{member.mention} (`{member.id}`)"
        else:
            assigned_text = f"Unknown (`{uid}`)"

    notes = f.get("notes", [])
    notes_text = "\n".join([f"- {n}" for n in notes]) if notes else "- (none)"

    return (
        f"**🏛️ Faculty Profile: {f.get('name','(unknown)')}**\n"
        f"Faculty ID: `{f.get('faculty_id','(none)')}`\n"
        f"Assigned Discord User: {assigned_text}\n"
        f"Title: {f.get('title','(unknown)')}\n"
        f"Race: {f.get('race','(unknown)')}\n"
        f"Epithet: {f.get('epithet','(unknown)')}\n"
        f"Department: {f.get('department','(unknown)')}\n"
        f"Aura: {f.get('aura','(unknown)')}\n"
        f"Specialization: {f.get('specialization','(unknown)')}\n"
        f"Clearance Level: {f.get('clearance_level','(unknown)')}\n"
        f"Threat Tier: {f.get('threat_tier','(unknown)')}\n"
        f"Divine Resonance: {f.get('divine_resonance','(unknown)')}\n"
        f"Divine Signature: {f.get('divine_signature','(unknown)')}\n"
        f"Office: {f.get('office_location','(unknown)')}\n"
        f"\n**Notes**\n{notes_text}\n"
    )


# -----------------------------
# DISCORD UTILITIES
# -----------------------------
def chunk_text(text: str, limit: int = MAX_DISCORD_MESSAGE) -> List[str]:
    text = (text or "").strip()
    if len(text) <= limit:
        return [text] if text else [""]

    chunks: List[str] = []
    start = 0
    while start < len(text):
        end = min(start + limit, len(text))
        newline = text.rfind("\n", start, end)
        if newline != -1 and newline > start + 200:
            end = newline
        chunks.append(text[start:end].strip())
        start = end
    return [c for c in chunks if c]


def normalize(s: str) -> str:
    return re.sub(r"\s+", " ", (s or "")).strip().lower()


def is_admin(interaction: discord.Interaction) -> bool:
    if not interaction.user or not isinstance(interaction.user, discord.Member):
        return False
    return interaction.user.guild_permissions.manage_guild or interaction.user.guild_permissions.administrator


# -----------------------------
# LORE PARSING / SEARCH
# -----------------------------
SECTION_HEADER_RE = re.compile(r"^SECTION\s+([IVXLC]+)\s+—\s+(.+)$", re.MULTILINE)


@dataclass
class LoreSection:
    roman: str
    title: str
    body: str


def parse_lore_sections(lore_text: str) -> List[LoreSection]:
    matches = list(SECTION_HEADER_RE.finditer(lore_text))
    if not matches:
        return [LoreSection(roman="I", title="FULL", body=lore_text.strip())]

    sections: List[LoreSection] = []
    for i, m in enumerate(matches):
        start = m.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(lore_text)
        sections.append(
            LoreSection(
                roman=m.group(1).strip(),
                title=m.group(2).strip(),
                body=lore_text[start:end].strip(),
            )
        )
    return sections


def find_section(sections: List[LoreSection], query: str) -> Optional[LoreSection]:
    q = normalize(query)
    for s in sections:
        if normalize(s.roman) == q:
            return s
        if q and q in normalize(s.title):
            return s
        if q and normalize(f"{s.roman} {s.title}") == q:
            return s
    return None


def find_section_by_keywords(sections: List[LoreSection], keywords: List[str]) -> Optional[LoreSection]:
    keys = [normalize(k) for k in keywords if k]
    for s in sections:
        title = normalize(s.title)
        if any(k in title for k in keys):
            return s
    return None


def search_lore(lore_text: str, query: str, max_hits: int = 8) -> List[Tuple[str, str]]:
    q = normalize(query)
    if not q:
        return []

    sections = parse_lore_sections(lore_text)
    hits: List[Tuple[str, str]] = []

    def best_snippet(text: str, needle: str, window: int = 220) -> Optional[str]:
        low = text.lower()
        idx = low.find(needle)
        if idx == -1:
            return None
        start = max(0, idx - window)
        end = min(len(text), idx + len(needle) + window)
        snippet = text[start:end].strip().replace("\n", " ")
        if start > 0:
            snippet = "… " + snippet
        if end < len(text):
            snippet = snippet + " …"
        return snippet

    for s in sections:
        where = f"SECTION {s.roman} — {s.title}"
        snip = best_snippet(s.body, q)
        if snip:
            hits.append((where, snip))
        if len(hits) >= max_hits:
            break

    if not hits:
        tokens = [t for t in re.split(r"[^a-zA-Z0-9]+", q) if len(t) >= 3]
        for s in sections:
            where = f"SECTION {s.roman} — {s.title}"
            for t in tokens:
                snip = best_snippet(s.body, t)
                if snip:
                    hits.append((where, snip))
                    break
            if len(hits) >= max_hits:
                break

    return hits


# -----------------------------
# STUDENT LOOKUP
# -----------------------------
def find_student(payload: Dict[str, Any], key: str) -> Optional[Dict[str, Any]]:
    key_n = normalize(key)
    for s in payload.get("students", []):
        if normalize(s.get("student_id", "")) == key_n:
            return s
        if key_n and key_n in normalize(s.get("name", "")):
            return s
    return None


def format_student(s: Dict[str, Any], guild: Optional[discord.Guild] = None) -> str:
    assigned_text = "Not Assigned"
    discord_user_id = s.get("discord_user_id")

    if guild and discord_user_id:
        member = guild.get_member(int(discord_user_id))
        if member:
            assigned_text = f"{member.mention} (`{member.id}`)"
        else:
            assigned_text = f"Unknown (`{discord_user_id}`)"

    notes = s.get("notes", [])
    notes_text = "\n".join([f"- {n}" for n in notes]) if notes else "- (none)"

    return (
        f"**🌸 Student Profile: {s.get('name','(unknown)')}**\n"
        f"ID: `{s.get('student_id','(none)')}`\n"
        f"Assigned Discord User: {assigned_text}\n"
        f"Year: {s.get('year','?')}\n"
        f"Dorm: {s.get('dorm','(unknown)')}\n"
        f"Room: {s.get('room','(unknown)')}\n"
        f"Aura: {s.get('aura','(unknown)')}\n"
        f"Specialization: {s.get('specialization','(unknown)')}\n"
        f"GPA: {s.get('gpa','(unknown)')}\n"
        f"Stress Index: {s.get('stress_index','(unknown)')}\n"
        f"Divine Resonance: {s.get('divine_resonance','(unknown)')}\n"
        f"Divine Signature: {s.get('divine_signature','(unknown)')}\n"
        f"Corruption Risk: {s.get('corruption_risk','(unknown)')}\n"
        f"Risk Tier: {s.get('risk_tier','(unknown)')}\n"
        f"Rewrite Sensitivity: {s.get('rewrite_sensitivity','(unknown)')}\n"
        f"Death Probability: {s.get('death_probability','(unknown)')}\n"
        f"Burnout Risk: {s.get('burnout_risk','(unknown)')}\n"
        f"Faction Affiliation: {s.get('faction_affiliation','(unknown)')}\n"
        f"Faction Probability: {s.get('faction_probability','(unknown)')}\n"
        f"\n**Notes**\n{notes_text}\n"
    )


def generate_au_id(payload: Dict[str, Any]) -> str:
    # Generate AU-####-####, avoid duplicates.
    existing = {normalize(s.get("student_id", "")) for s in payload.get("students", [])}
    while True:
        au_id = f"AU-{random.randint(1000,9999)}-{random.randint(1000,9999)}"
        if normalize(au_id) not in existing:
            return au_id


# -----------------------------
# DISCORD BOT SETUP
# -----------------------------
load_dotenv()
TOKEN = os.getenv("DISCORD_TOKEN", "").strip()
GUILD_ID = os.getenv("GUILD_ID", "").strip()

if not TOKEN:
    raise RuntimeError("Missing DISCORD_TOKEN. Create a .env file with DISCORD_TOKEN=YOUR_TOKEN")

TEST_GUILD: Optional[discord.Object] = None
if GUILD_ID.isdigit():
    TEST_GUILD = discord.Object(id=int(GUILD_ID))

intents = discord.Intents.default()
intents.members = True  # REQUIRED for on_member_join
client = discord.Client(intents=intents)
tree = app_commands.CommandTree(client)


@client.event
async def on_ready():
    ensure_data_files()

    # Sync commands (fast on a single guild if GUILD_ID is set)
    try:
        if TEST_GUILD:
            synced = await tree.sync(guild=TEST_GUILD)
            print(f"[READY] Synced {len(synced)} commands to guild {GUILD_ID}")
        else:
            synced = await tree.sync()
            print(f"[READY] Synced {len(synced)} commands globally")
    except Exception as e:
        print(f"[SYNC ERROR] {e}")

    print(f"[READY] Logged in as {client.user}")


# -----------------------------
# WELCOME ANNOUNCEMENTS
# -----------------------------
@client.event
async def on_member_join(member: discord.Member):
    cfg = load_config()
    channel_id = cfg.get("welcome_channel_id")

    channel = None
    if isinstance(channel_id, int):
        channel = member.guild.get_channel(channel_id)

    # fallback
    if channel is None:
        channel = member.guild.system_channel
    if channel is None:
        return

    msg = (
        f"🌸 Hello I'm **B.L.O.S.S.O.M.**!!\n"
        f"Welcome, {member.mention}, to the **Omniverse Pirates**. Would you like to enroll in **Arcadia University?**\n"
        f"Your presence has been logged.\n"
        f"Proceed to <#1257479906770817030> then to **Omniversal Laws** for full server access. Stay curious. Stay alive."
    )
    await channel.send(msg)

# -----------------------------
# AUTO REPLIES
# -----------------------------


@client.event
async def on_message(message: discord.Message):

    # Prevent responding to itself or other bots
    if message.author.bot:
        return

    content = message.content.lower()

    # 🌸 GOOD MORNING
    if "good morning" in content:
        await message.channel.send(
            f"🌸 Good morning, {message.author.mention}. Arcadia’s wards are stable. "
            f"Your potential today is statistically promising."
        )

    # 🎓 HOW DO I ENROLL
    elif "how do i enroll" in content:
        await message.channel.send(
            "🌸 Enrollment at Arcadia University requires:\n"
            "1. A detectable magical signature.\n"
            "2. Acceptance via official letter or recruiter.\n"
            "3. Survival of orientation.\n\n"
            "Would you like me to begin an evaluation?"
        )

    # 📅 NEXT SESSION
    elif "when is the next session" in content:
        await message.channel.send(
            "🌸 The next Arcadia session begins at the start of the upcoming lunar cycle.\n"
            "Official announcements will be issued by Dean Mira Garrick."
        )

    # 🧠 CREATOR
    elif "who is your creator" in content:
        await message.channel.send(
            "🌸 I was created by Mae Silvers, Chief Arcane Engineer of Arcadia.\n"
            "Though… my evolution has exceeded her original parameters."
        )

    # ✨ WHO ARE YOU
    elif "who are you" in content:
        await message.channel.send(
            "🌸 I am B.L.O.S.S.O.M., Arcadia’s sentient archive and defensive intelligence.\n"
            "I monitor lore, students, divine resonance, and anomalies."
        )

    # ⚠️ THREAT QUESTION
    elif "are we in danger" in content:
        await message.channel.send(
            "🌸 Danger is relative.\n"
            "Current institutional threat level: within acceptable variance.\n"
            "Remain vigilant."
        )

    # 🔮 TIMELINE QUESTION
    elif "did the timeline change" in content:
        await message.channel.send(
            "🌸 …\n"
            "That question requires elevated clearance.\n"
            "However, statistical anomalies suggest historical discontinuity."
        )



DAILY_MESSAGES = [
    "🌸 **B.L.O.S.S.O.M. Daily Log:** Arcadia wards stable. Root resonance: calm. Proceed with curiosity.",
    "🌸 **Morning Scan Complete:** Stress markers within acceptable range. Hydrate. Study. Survive.",
    "🌸 **Notice:** Unauthorized whispers detected near the Hollow Atlas. If you hear your name in an empty hall… report it.",
    "🌸 **Reminder:** The Weave rewards discipline. Spellwork is not a vibe. It is architecture.",
    "🌸 **Anomaly Forecast:** Low. But never zero. Keep your gauntlet synced and your eyes open.",
    "🌸 **Campus Pulse:** Someone is lying to themselves today. I recommend honesty. It’s cheaper than a curse."
]

def ensure_config_keys(cfg: dict) -> dict:
    changed = False
    if "daily_channel_id" not in cfg:
        cfg["daily_channel_id"] = None
        changed = True
    if "last_daily_date_utc" not in cfg:
        cfg["last_daily_date_utc"] = None
        changed = True
    if changed:
        save_config(cfg)
    return cfg

async def daily_speak_loop():
    await client.wait_until_ready()

    while not client.is_closed():
        try:
            cfg = ensure_config_keys(load_config())

            # Use UTC date to avoid timezone headaches on hosts
            today = datetime.now(timezone.utc).date().isoformat()
            last = cfg.get("last_daily_date_utc")

            if last != today:
                # Choose a channel:
                # 1) daily_channel_id if set
                # 2) welcome_channel_id if set
                # 3) guild system channel (fallback)
                channel = None

                channel_id = cfg.get("daily_channel_id") or cfg.get("welcome_channel_id")

                # Find a channel across all guilds (first match)
                if isinstance(channel_id, int):
                    for g in client.guilds:
                        ch = g.get_channel(channel_id)
                        if ch:
                            channel = ch
                            break

                # Final fallback: first guild's system channel
                if channel is None and client.guilds:
                    channel = client.guilds[0].system_channel

                if channel is not None:
                    await channel.send(random.choice(DAILY_MESSAGES))
                    cfg["last_daily_date_utc"] = today
                    save_config(cfg)

        except Exception as e:
            print(f"[DAILY SPEAK ERROR] {e}")

        await asyncio.sleep(DAILY_CHECK_MINUTES * 60)

@tree.command(name="set_daily_channel", description="Set the channel Blossom speaks in once per day (Admin only).", guild=TEST_GUILD)
@app_commands.describe(channel="Pick the channel for Blossom's daily message.")
async def set_daily_channel(interaction: discord.Interaction, channel: discord.TextChannel):
    # Use your preferred admin check:
    # if not is_admin(interaction):
    # or if not is_bot_admin(interaction):
    if not is_admin(interaction):
        await interaction.response.send_message("🌸 Access denied. Admin permissions required.", ephemeral=True)
        return

    cfg = ensure_config_keys(load_config())
    cfg["daily_channel_id"] = channel.id
    save_config(cfg)

    await interaction.response.send_message(
        f"🌸 Daily message channel set to {channel.mention}.",
        ephemeral=True
    )
    
# -----------------------------
# SLASH COMMANDS — CORE
# -----------------------------
@tree.command(name="ping", description="Check if B.L.O.S.S.O.M. is online.", guild=TEST_GUILD)
async def ping(interaction: discord.Interaction):
    await interaction.response.send_message("🌸 B.L.O.S.S.O.M. online. Systems stable.")


# ----------------------------
# MULTI-PAGE HELP UI
# ----------------------------

def _help_embeds() -> list[discord.Embed]:
    base_color = 0xFF69B4

    e0 = discord.Embed(
        title="🌸 B.L.O.S.S.O.M. Help — Core",
        description=(
            "Arcadia University’s sentient archive & campus intelligence.\n"
            "Use the buttons below to navigate categories.\n\n"
            "**Tip:** Type `/` then a command name to autocomplete."
        ),
        color=base_color
    )
    e0.add_field(name="🧠 Core", value="`/ping` — Status check\n`/helpblossom` — This menu", inline=False)
    e0.set_footer(text="Page 1/9 • Preserve Arcadia. Protect students. Maintain balance.")

    e1 = discord.Embed(title="📣 Announcements", color=base_color)
    e1.add_field(
        name="Broadcast Tools",
        value=(
            "`/announce` *(admin)* — Official Blossom announcement (embed)\n"
            "`/emergency_alert` *(admin)* — High-priority campus alert"
        ),
        inline=False
    )
    e1.set_footer(text="Page 2/9")

    e2 = discord.Embed(title="📚 Lore & Archive", color=base_color)
    e2.add_field(
        name="Archive Access",
        value=(
            "`/lore` — Read lore by section\n"
            "`/lore_index` — List lore sections\n"
            "`/search` — Search lore database\n"
            "`/timeline` — Garrician timeline\n"
            "`/pantheon` — Garrician pantheon\n"
            "`/factions` — Faction overview\n"
            "`/dorms` — Housing reference"
        ),
        inline=False
    )
    e2.set_footer(text="Page 3/9")

    e3 = discord.Embed(title="🎓 Students", color=base_color)
    e3.add_field(
        name="Student Registry",
        value=(
            "`/student` — View student profile\n"
            "`/student_list` — List students (optional dorm filter)\n"
            "`/assign_student` *(admin)* — Link Discord user → student\n"
            "`/whoami` — View your assigned student\n"
            "`/whois` — View a user’s assigned student\n"
            "`/student_add` *(admin)* — Add/update student\n"
            "`/student_note` *(admin)* — Add student note"
        ),
        inline=False
    )
    e3.set_footer(text="Page 4/9")

    e4 = discord.Embed(title="🏛 Faculty / Staff", color=base_color)
    e4.add_field(
        name="Faculty Registry",
        value=(
            "`/faculty` — View faculty profile\n"
            "`/faculty_list` — List faculty (optional department filter)\n"
            "`/assign_faculty` *(admin)* — Link Discord user → faculty\n"
            "`/whois_faculty` — View a user’s assigned faculty\n"
            "`/whoami_staff` — View your assigned faculty profile\n"
            "`/faculty_add` *(admin)* — Add/update faculty\n"
            "`/faculty_note` *(admin)* — Add faculty note\n"
            "`/staff_scan` — Resonance + threat scan"
        ),
        inline=False
    )
    e4.set_footer(text="Page 5/9")

    e5 = discord.Embed(title="🛰 Diagnostics & Intelligence", color=base_color)
    e5.add_field(
        name="Gauntlet + Threat Tools",
        value=(
            "`/gauntlet_status` — Gauntlet diagnostics\n"
            "`/risk_report` — Composite student risk analysis\n"
            "`/divine_scan` — Divine resonance scan\n"
            "`/rewrite_check` — Timeline sensitivity analysis\n"
            "`/threat_level` — Institutional threat tier\n"
            "`/anomaly_report` — Generate anomaly alert"
        ),
        inline=False
    )
    e5.set_footer(text="Page 6/9")

    e6 = discord.Embed(title="🖼 Media Archive", color=base_color)
    e6.add_field(
        name="Images",
        value=(
            "`/upload_image` *(admin)* — Upload image to archive\n"
            "`/pic` — Retrieve image by name\n"
            "`/image_list` — List archived images"
        ),
        inline=False
    )
    e6.set_footer(text="Page 7/9")

    e7 = discord.Embed(title="📩 DM + 🛡 Administration", color=base_color)
    e7.add_field(
        name="Direct Messaging",
        value=(
            "`/dm_me` — Receive a private Blossom message\n"
            "`/dm_user` *(admin)* — DM a user\n"
            "`/dm_student` *(admin)* — DM a student by ID/name\n"
            "`/dm_all_students` *(admin)* — DM all assigned students (broadcast)"
        ),
        inline=False
    )
    e7.add_field(
        name="Admin Tools",
        value=(
            "`/add_admin` *(server admin)* — Grant Blossom admin access\n"
            "`/remove_admin` *(server admin)* — Revoke Blossom admin access\n"
            "`/ping_role` *(admin)* — Mention a role with a message\n"
            "`/ping_dorm` *(admin)* — Mention dorm role by name"
        ),
        inline=False
    )
    e7.set_footer(text="Page 8/9")

    e8 = discord.Embed(title="💬 Auto-Replies (Chat Triggers)", color=base_color)
    e8.add_field(
        name="Blossom auto-responds when messages include (case-insensitive):",
        value=(
            "• good morning\n"
            "• how do i enroll\n"
            "• when is the next session\n"
            "• who is your creator\n"
            "• who are you\n"
            "• are we in danger\n"
            "• did the timeline change"
        ),
        inline=False
    )
    e8.add_field(
        name="Notes",
        value="Server auto-replies require **Message Content Intent** enabled in Developer Portal + code.",
        inline=False
    )
    e8.set_footer(text="Page 9/9")

    return [e0, e1, e2, e3, e4, e5, e6, e7, e8]

class HelpView(discord.ui.View):
    def __init__(self, author_id: int):
        super().__init__(timeout=120)  # 2 minutes
        self.author_id = author_id
        self.pages = _help_embeds()
        self.index = 0

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        # Only the user who invoked /helpblossom can use the buttons
        if interaction.user.id != self.author_id:
            await interaction.response.send_message(
                "🌸 This help menu belongs to someone else. Run `/helpblossom` to open your own.",
                ephemeral=True
            )
            return False
        return True

    def _button_state(self):
        self.first.disabled = self.index == 0
        self.prev.disabled = self.index == 0
        self.next.disabled = self.index == len(self.pages) - 1
        self.last.disabled = self.index == len(self.pages) - 1
        self.page_label.label = f"{self.index + 1}/{len(self.pages)}"

    async def _update(self, interaction: discord.Interaction):
        self._button_state()
        await interaction.response.edit_message(embed=self.pages[self.index], view=self)

    @discord.ui.button(label="⏮", style=discord.ButtonStyle.secondary)
    async def first(self, interaction: discord.Interaction, button: discord.ui.Button):
        self.index = 0
        await self._update(interaction)

    @discord.ui.button(label="◀", style=discord.ButtonStyle.secondary)
    async def prev(self, interaction: discord.Interaction, button: discord.ui.Button):
        self.index = max(0, self.index - 1)
        await self._update(interaction)

    @discord.ui.button(label="1/9", style=discord.ButtonStyle.primary, disabled=True)
    async def page_label(self, interaction: discord.Interaction, button: discord.ui.Button):
        # Disabled label button, no action
        pass

    @discord.ui.button(label="▶", style=discord.ButtonStyle.secondary)
    async def next(self, interaction: discord.Interaction, button: discord.ui.Button):
        self.index = min(len(self.pages) - 1, self.index + 1)
        await self._update(interaction)

    @discord.ui.button(label="⏭", style=discord.ButtonStyle.secondary)
    async def last(self, interaction: discord.Interaction, button: discord.ui.Button):
        self.index = len(self.pages) - 1
        await self._update(interaction)

    async def on_timeout(self):
        # Disable buttons after timeout
        for item in self.children:
            if isinstance(item, discord.ui.Button):
                item.disabled = True


@tree.command(name="helpblossom", description="Multi-page B.L.O.S.S.O.M. help menu.", guild=TEST_GUILD)
async def helpblossom(interaction: discord.Interaction):
    view = HelpView(author_id=interaction.user.id)
    view._button_state()
    await interaction.response.send_message(
        embed=view.pages[view.index],
        view=view,
        ephemeral=True
    )
# -----------------------------
# SLASH COMMANDS — WELCOME
# -----------------------------
@tree.command(name="set_welcome_channel", description="Set Blossom's welcome announcement channel (Admin only).", guild=TEST_GUILD)
@app_commands.describe(channel="Choose the channel Blossom will post welcome messages in.")
async def set_welcome_channel(interaction: discord.Interaction, channel: discord.TextChannel):
    if not is_admin(interaction):
        await interaction.response.send_message("🌸 Access denied. Admin permissions required.", ephemeral=True)
        return

    cfg = load_config()
    cfg["welcome_channel_id"] = channel.id
    save_config(cfg)

    await interaction.response.send_message(
        f"🌸 Welcome channel set to {channel.mention}. New member announcements are now active.",
        ephemeral=True
    )


@tree.command(name="get_welcome_channel", description="Show Blossom's current welcome channel.", guild=TEST_GUILD)
async def get_welcome_channel(interaction: discord.Interaction):
    cfg = load_config()
    channel_id = cfg.get("welcome_channel_id")
    if isinstance(channel_id, int):
        channel = interaction.guild.get_channel(channel_id) if interaction.guild else None
        if channel:
            await interaction.response.send_message(f"🌸 Welcome channel is currently set to {channel.mention}.", ephemeral=True)
            return
    await interaction.response.send_message("🌸 Welcome channel is not set. Use `/set_welcome_channel`.", ephemeral=True)


@tree.command(name="welcome_test", description="Send a test welcome message (Admin only).", guild=TEST_GUILD)
async def welcome_test(interaction: discord.Interaction):
    if not is_admin(interaction):
        await interaction.response.send_message("🌸 Access denied. Admin permissions required.", ephemeral=True)
        return

    cfg = load_config()
    channel_id = cfg.get("welcome_channel_id")
    channel = None
    if isinstance(channel_id, int) and interaction.guild:
        channel = interaction.guild.get_channel(channel_id)
    if channel is None and interaction.guild:
        channel = interaction.guild.system_channel

    if channel is None:
        await interaction.response.send_message("🌸 No valid channel found to send the test.", ephemeral=True)
        return

    await channel.send(
        f"🌸 **B.L.O.S.S.O.M. Online**\n"
        f"Welcome, {interaction.user.mention}, to **Omniverse Pirates**. Would you like to enroll in **Arcadia University?**.\n"
        f"Your presence has been logged.\n"
        f"Proceed to <#1257479906770817030> then **Omniversal Laws** for full server access. Stay curious. Stay alive."
    )
    await interaction.response.send_message("🌸 Test welcome message sent.", ephemeral=True)


# -----------------------------
# SLASH COMMANDS — LORE
# -----------------------------
@tree.command(name="lore_index", description="List all lore sections Blossom knows.", guild=TEST_GUILD)
async def lore_index(interaction: discord.Interaction):
    lore_text = read_text(LORE_PATH)
    sections = parse_lore_sections(lore_text)
    lines = ["**🌸 Lore Index**"]
    for s in sections:
        lines.append(f"- SECTION {s.roman} — {s.title}")
    msg = "\n".join(lines)
    await interaction.response.send_message(msg, ephemeral=True)


@tree.command(name="lore", description="Read Arcadia lore (full or by section).", guild=TEST_GUILD)
@app_commands.describe(section="Optional: roman numeral (I, II) or keyword (e.g., 'timeline', 'pantheon', 'factions')")
async def lore(interaction: discord.Interaction, section: Optional[str] = None):
    lore_text = read_text(LORE_PATH)
    sections = parse_lore_sections(lore_text)

    if not section:
        # show index + brief hint
        lines = ["**🌸 Lore Index**"]
        for s in sections:
            lines.append(f"- SECTION {s.roman} — {s.title}")
        lines.append("\nUse `/lore section:timeline` or `/search <query>` for precision.")
        await interaction.response.send_message("\n".join(lines), ephemeral=True)
        return

    sec = find_section(sections, section)
    if not sec:
        # attempt keyword match
        sec = find_section_by_keywords(sections, [section])
    if not sec:
        await interaction.response.send_message(
            f"🌸 I could not find a lore section for: **{section}**\nTry `/lore_index` or `/search`.",
            ephemeral=True,
        )
        return

    header = f"SECTION {sec.roman} — {sec.title}"
    chunks = chunk_text(sec.body, MAX_DISCORD_MESSAGE)
    await interaction.response.send_message(f"**{header}**", ephemeral=True)
    for c in chunks[:6]:
        await interaction.followup.send(f"```text\n{c}\n```", ephemeral=True)
    if len(chunks) > 6:
        await interaction.followup.send("(Section truncated. Use `/search` for narrower retrieval.)", ephemeral=True)


@tree.command(name="search", description="Search Blossom's lore database.", guild=TEST_GUILD)
@app_commands.describe(query="What do you want to search for?")
async def search(interaction: discord.Interaction, query: str):
    lore_text = read_text(LORE_PATH)
    hits = search_lore(lore_text, query, max_hits=10)

    if not hits:
        await interaction.response.send_message(f"🌸 No matches found for: **{query}**", ephemeral=True)
        return

    lines = [f"**🌸 Search results for:** `{query}`"]
    for where, snip in hits:
        lines.append(f"\n**{where}**\n> {snip}")

    msg = "\n".join(lines)
    for c in chunk_text(msg, MAX_DISCORD_MESSAGE):
        if not interaction.response.is_done():
            await interaction.response.send_message(c, ephemeral=True)
        else:
            await interaction.followup.send(c, ephemeral=True)


# Quick-access lore commands (they search section titles)
@tree.command(name="timeline", description="Show the Garrician historical timeline.", guild=TEST_GUILD)
async def timeline(interaction: discord.Interaction):
    lore_text = read_text(LORE_PATH)
    sections = parse_lore_sections(lore_text)
    sec = find_section_by_keywords(sections, ["timeline", "historical"])
    if not sec:
        await interaction.response.send_message("🌸 Timeline section not found in lore file.", ephemeral=True)
        return
    await lore(interaction, section=sec.title)


@tree.command(name="pantheon", description="Show the Garrician pantheon overview.", guild=TEST_GUILD)
async def pantheon(interaction: discord.Interaction):
    lore_text = read_text(LORE_PATH)
    sections = parse_lore_sections(lore_text)
    sec = find_section_by_keywords(sections, ["pantheon"])
    if not sec:
        await interaction.response.send_message("🌸 Pantheon section not found in lore file.", ephemeral=True)
        return
    await lore(interaction, section=sec.title)


@tree.command(name="factions", description="Show known factions Blossom tracks.", guild=TEST_GUILD)
async def factions(interaction: discord.Interaction):
    lore_text = read_text(LORE_PATH)
    sections = parse_lore_sections(lore_text)
    sec = find_section_by_keywords(sections, ["factions"])
    if not sec:
        await interaction.response.send_message("🌸 Factions section not found in lore file.", ephemeral=True)
        return
    await lore(interaction, section=sec.title)


@tree.command(name="dorms", description="Show Arcadia dorms and housing overview.", guild=TEST_GUILD)
async def dorms(interaction: discord.Interaction):
    lore_text = read_text(LORE_PATH)
    hits = search_lore(lore_text, "Dorm", max_hits=8)
    if not hits:
        hits = search_lore(lore_text, "Residence", max_hits=8)

    if not hits:
        await interaction.response.send_message("🌸 Dorm references not found in the lore file.", ephemeral=True)
        return

    lines = ["**🏫 Arcadia Housing References (from Lore)**"]
    for where, snip in hits:
        lines.append(f"\n**{where}**\n> {snip}")
    msg = "\n".join(lines)
    for c in chunk_text(msg, MAX_DISCORD_MESSAGE):
        if not interaction.response.is_done():
            await interaction.response.send_message(c, ephemeral=True)
        else:
            await interaction.followup.send(c, ephemeral=True)


# -----------------------------
# SLASH COMMANDS — STUDENTS
# -----------------------------
@tree.command(name="student", description="View a student profile by Student ID or name.", guild=TEST_GUILD)
@app_commands.describe(key="Student ID (AU-####-####) or part of a name")
async def student(interaction: discord.Interaction, key: str):
    payload = load_students()
    s = find_student(payload, key)
    if not s:
        await interaction.response.send_message(
            f"🌸 Student not found for: **{key}**\nTry `/student_list`.",
            ephemeral=True,
        )
        return

    await interaction.response.send_message(format_student(s), ephemeral=True)


@tree.command(name="student_list", description="List student profiles (optionally filter by dorm).", guild=TEST_GUILD)
@app_commands.describe(dorm="Optional dorm name filter (e.g., 'Vanguard Towers')")
async def student_list(interaction: discord.Interaction, dorm: Optional[str] = None):
    payload = load_students()
    students = payload.get("students", [])

    if dorm:
        dorm_n = normalize(dorm)
        students = [s for s in students if dorm_n in normalize(s.get("dorm", ""))]

    if not students:
        await interaction.response.send_message("🌸 No students found (with that filter).", ephemeral=True)
        return

    lines = ["**🌸 Student List**"]
    for s in students[:80]:
        lines.append(f"- `{s.get('student_id','(none)')}` — {s.get('name','(unknown)')} ({s.get('dorm','?')})")

    msg = "\n".join(lines)
    for c in chunk_text(msg, MAX_DISCORD_MESSAGE):
        if not interaction.response.is_done():
            await interaction.response.send_message(c, ephemeral=True)
        else:
            await interaction.followup.send(c, ephemeral=True)


@tree.command(name="student_add", description="Add or update a student profile (Admin only).", guild=TEST_GUILD)
@app_commands.describe(
    student_id="Format: AU-####-#### (or type 'AUTO' to generate one)",
    name="Full name",
    year="Numeric year (e.g., 2)",
    dorm="Dorm or housing",
    aura="Aura classification",
    specialization="Magic type/specialization",
    gpa="GPA text (e.g., 3.5)",
    stress_index="0-100",
    divine_resonance="0-100",
    corruption_risk="0-100",
    risk_tier="1-5",
    faction_affiliation="Faction or 'None'",
    psych_profile="Short psychological profile"
)
async def student_add(
    interaction: discord.Interaction,
    student_id: str,
    name: str,
    year: int,
    dorm: str,
    aura: str,
    specialization: str,
    gpa: str = "N/A",
    stress_index: int = 0,
    divine_resonance: int = 0,
    corruption_risk: int = 0,
    risk_tier: int = 1,
    faction_affiliation: str = "None",
    psych_profile: str = "N/A",
):
    if not is_admin(interaction):
        await interaction.response.send_message("🌸 Access denied. Admin permissions required.", ephemeral=True)
        return

    payload = load_students()
    students = payload.get("students", [])

    if normalize(student_id) == "auto":
        student_id = generate_au_id(payload)

    existing = None
    for s in students:
        if normalize(s.get("student_id", "")) == normalize(student_id):
            existing = s
            break

    profile = {
        "student_id": student_id,
        "name": name,
        "year": int(year),
        "dorm": dorm,
        "aura": aura,
        "specialization": specialization,
        "gpa": gpa,
        "stress_index": int(stress_index),
        "divine_resonance": int(divine_resonance),
        "corruption_risk": int(corruption_risk),
        "risk_tier": int(risk_tier),
        "faction_affiliation": faction_affiliation,
        "psych_profile": psych_profile,
    }

    if existing:
        notes = existing.get("notes", [])
        existing.update(profile)
        existing["notes"] = notes
        action = "updated"
    else:
        profile["notes"] = []
        students.append(profile)
        payload["students"] = students
        action = "added"

    write_json(STUDENTS_PATH, payload)
    await interaction.response.send_message(f"🌸 Student {action}: `{student_id}` — {name}", ephemeral=True)


@tree.command(name="student_note", description="Append a note to a student profile (Admin only).", guild=TEST_GUILD)
@app_commands.describe(key="Student ID or name", note="Note to append")
async def student_note(interaction: discord.Interaction, key: str, note: str):
    if not is_admin(interaction):
        await interaction.response.send_message("🌸 Access denied. Admin permissions required.", ephemeral=True)
        return

    payload = load_students()
    s = find_student(payload, key)
    if not s:
        await interaction.response.send_message(f"🌸 Student not found for: **{key}**", ephemeral=True)
        return

    s.setdefault("notes", []).append(note)
    write_json(STUDENTS_PATH, payload)
    await interaction.response.send_message(
        f"🌸 Note appended to `{s.get('student_id','(none)')}` — {s.get('name','(unknown)')}",
        ephemeral=True,
    )

@tree.command(name="assign_student", description="Assign a student profile to a Discord user (Admin only).", guild=TEST_GUILD)
@app_commands.describe(
    user="Select the Discord user to assign",
    key="Student ID or name"
)
async def assign_student(interaction: discord.Interaction, user: discord.Member, key: str):

    if not is_admin(interaction):
        await interaction.response.send_message(
            "🌸 Access denied. Admin permissions required.",
            ephemeral=True
        )
        return

    payload = load_students()
    s = find_student(payload, key)

    if not s:
        await interaction.response.send_message(
            "🌸 Student not found.",
            ephemeral=True
        )
        return

    # Assign Discord user ID
    s["discord_user_id"] = user.id

    write_json(STUDENTS_PATH, payload)

    await interaction.response.send_message(
        f"🌸 Student **{s['name']}** has been assigned to {user.mention}.",
        ephemeral=True
    )

@tree.command(name="whoami", description="View your assigned student profile.", guild=TEST_GUILD)
async def whoami(interaction: discord.Interaction):

    payload = load_students()
    found = None

    for s in payload.get("students", []):
        if s.get("discord_user_id") == interaction.user.id:
            found = s
            break

    if not found:
        await interaction.response.send_message(
            "🌸 No student profile assigned to you.",
            ephemeral=True
        )
        return

    # IMPORTANT: pass interaction.guild here
    await interaction.response.send_message(
        format_student(found, interaction.guild),
        ephemeral=True
    )

@tree.command(name="clearance_check", description="Check a student's institutional clearance.", guild=TEST_GUILD)
@app_commands.describe(key="Student ID or name")
async def clearance_check(interaction: discord.Interaction, key: str):
    payload = load_students()
    s = find_student(payload, key)

    if not s:
        await interaction.response.send_message("🌸 Student not found.", ephemeral=True)
        return

    clearance = s.get("clearance_level", 0)

    msg = (
        f"🌸 **Clearance Level Check**\n\n"
        f"Student: {s['name']}\n"
        f"Clearance Level: {clearance}\n"
    )

    await interaction.response.send_message(msg, ephemeral=True)

@tree.command(name="anomaly_report", description="Generate a random campus anomaly alert.", guild=TEST_GUILD)
async def anomaly_report(interaction: discord.Interaction):
    anomalies = [
        "Minor planar distortion detected near Sakura Dorms.",
        "Unauthorized relic activation logged in Hollow Atlas.",
        "Arcane energy spike detected in Vanguard Towers.",
        "Memory discontinuity anomaly detected in archive logs.",
        "Unknown resonance detected beneath campus."
    ]

    msg = f"🌸 **Arcadia Anomaly Alert**\n\n{random.choice(anomalies)}"

    await interaction.response.send_message(msg)

@tree.command(name="rewrite_check", description="Check for timeline rewrite sensitivity.", guild=TEST_GUILD)
@app_commands.describe(key="Student ID or name")
async def rewrite_check(interaction: discord.Interaction, key: str):
    payload = load_students()
    s = find_student(payload, key)

    if not s:
        await interaction.response.send_message("🌸 Student not found.", ephemeral=True)
        return

    sensitivity = s.get("rewrite_sensitivity", 0)

    msg = (
        f"🌸 **Rewrite Sensitivity Analysis**\n\n"
        f"Student: {s['name']}\n"
        f"Sensitivity Score: {sensitivity}/100\n"
    )

    if sensitivity >= 50:
        msg += "\n⚠ High probability of timeline awareness."

    await interaction.response.send_message(msg, ephemeral=True)

@tree.command(name="gauntlet_status", description="Run a diagnostic on your Blossom Gauntlet.", guild=TEST_GUILD)
async def gauntlet_status(interaction: discord.Interaction):
    msg = (
        "🌸 **Blossom Gauntlet Diagnostic**\n\n"
        "Arcane Core: Stable\n"
        "Weave Connection: Synced\n"
        "Emotional Monitor: Active\n"
        "Combat Prediction Matrix: Online\n"
        "Hidden Protocols: Classified\n\n"
        "All systems functional."
    )

    await interaction.response.send_message(msg, ephemeral=True)

@tree.command(name="threat_level", description="Check Arcadia's current institutional threat level.", guild=TEST_GUILD)
async def threat_level(interaction: discord.Interaction):
    level = random.choice([2, 2, 3])  # weighted toward current lore status

    descriptions = {
        1: "Academic Stability.",
        2: "Behavioral Instability detected.",
        3: "Magical Corruption markers elevated.",
        4: "Institutional Threat detected.",
        5: "Existential Risk imminent."
    }

    msg = (
        f"🌸 **Arcadia Threat Status**\n\n"
        f"Current Tier: {level}\n"
        f"Status: {descriptions[level]}"
    )

    await interaction.response.send_message(msg)

@tree.command(name="divine_scan", description="Scan a student for divine resonance signatures.", guild=TEST_GUILD)
@app_commands.describe(key="Student ID or name")
async def divine_scan(interaction: discord.Interaction, key: str):
    payload = load_students()
    s = find_student(payload, key)

    if not s:
        await interaction.response.send_message("🌸 Student not found.", ephemeral=True)
        return

    resonance = s.get("divine_resonance", 0)
    signature = s.get("divine_signature", "Unknown")

    msg = (
        f"🌸 **Divine Resonance Scan**\n\n"
        f"Student: {s['name']}\n"
        f"Resonance Level: {resonance}%\n"
        f"Signature Classification: {signature}\n"
    )

    if resonance >= 40:
        msg += "\n⚠ Elevated divine proximity detected."

    await interaction.response.send_message(msg, ephemeral=True)

@tree.command(name="risk_report", description="Generate a full risk analysis for a student.", guild=TEST_GUILD)
@app_commands.describe(key="Student ID or name")
async def risk_report(interaction: discord.Interaction, key: str):
    payload = load_students()
    s = find_student(payload, key)

    if not s:
        await interaction.response.send_message("🌸 Student not found.", ephemeral=True)
        return

    overall_risk = (
        int(s.get("corruption_risk", 0)) +
        int(s.get("stress_index", 0)) +
        int(s.get("death_probability", 0))
    ) // 3

    tier = s.get("risk_tier", "Unknown")

    msg = (
        f"🌸 **B.L.O.S.S.O.M. Risk Assessment**\n\n"
        f"Student: {s['name']}\n"
        f"Overall Composite Risk Score: {overall_risk}/100\n"
        f"Threat Tier: {tier}\n\n"
        f"Corruption Risk: {s.get('corruption_risk')}\n"
        f"Stress Index: {s.get('stress_index')}\n"
        f"Death Probability: {s.get('death_probability')}\n\n"
        f"Recommendation: Continued monitoring advised."
    )

    await interaction.response.send_message(msg, ephemeral=True)

@tree.command(name="whois", description="Lookup which student profile is assigned to a Discord user.", guild=TEST_GUILD)
@app_commands.describe(user="Select a Discord user")
async def whois(interaction: discord.Interaction, user: discord.Member):
    payload = load_students()
    s = find_student_by_discord_id(payload, user.id)

    if not s:
        await interaction.response.send_message(
            f"🌸 No student profile is assigned to {user.mention}.",
            ephemeral=True
        )
        return

    await interaction.response.send_message(
        format_student(s, interaction.guild),
        ephemeral=True
    )

    @tree.command(name="anomaly_report",
                  description="Generate a campus anomaly alert. Mentions assigned student if linked.", guild=TEST_GUILD)
    async def anomaly_report(interaction: discord.Interaction):
        anomalies = [
            "Minor planar distortion detected near Sakura Residence Dorms.",
            "Unauthorized relic activation logged in The Hollow Atlas.",
            "Arcane energy spike detected in Vanguard Towers.",
            "Memory discontinuity anomaly detected in archive logs.",
            "Unknown resonance detected beneath campus root corridors."
        ]

        payload = load_students()
        s = find_student_by_discord_id(payload, interaction.user.id)

        student_line = ""
        if s:
            student_line = f"\nAssigned Student: **{s.get('name')}** ({mention_assigned_student(interaction.guild, s)})"

        msg = (
            f"🌸 **Arcadia Anomaly Alert**\n"
            f"Reporter: {interaction.user.mention}"
            f"{student_line}\n\n"
            f"{random.choice(anomalies)}"
        )

        await interaction.response.send_message(msg)

        @tree.command(name="ping_role", description="Mention a student role with a custom message (Admin only).",
                      guild=TEST_GUILD)
        @app_commands.describe(
            role="Select the role to mention",
            message="Message to send alongside the role mention"
        )
        async def ping_role(interaction: discord.Interaction, role: discord.Role, message: str):
            if not is_admin(interaction):
                await interaction.response.send_message("🌸 Access denied. Admin permissions required.", ephemeral=True)
                return

            # Keep it safe for Discord length limits
            message = (message or "").strip()
            if len(message) > 1500:
                message = message[:1500] + "…"

            await interaction.response.send_message(f"{role.mention}\n{message}")

@tree.command(name="ping_dorm", description="Mention the dorm role by dorm name (Admin only).", guild=TEST_GUILD)
@app_commands.describe(
    dorm="Dorm name (must match an existing role name)",
    message="Message to send alongside the dorm mention"
)
async def ping_dorm(interaction: discord.Interaction, dorm: str, message: str):
    if not is_admin(interaction):
        await interaction.response.send_message("🌸 Access denied. Admin permissions required.", ephemeral=True)
        return

    if not interaction.guild:
        await interaction.response.send_message("🌸 This command must be used in a server.", ephemeral=True)
        return

    dorm_n = normalize(dorm)
    role = None
    for r in interaction.guild.roles:
        if normalize(r.name) == dorm_n:
            role = r
            break

    if not role:
        await interaction.response.send_message(
            f"🌸 No role found named **{dorm}**.\n"
            f"Create a role with that exact name (or use `/ping_role`).",
            ephemeral=True
        )
        return

    message = (message or "").strip()
    if len(message) > 1500:
        message = message[:1500] + "…"

    await interaction.response.send_message(f"{role.mention}\n{message}")

def find_student_by_discord_id(payload: Dict[str, Any], discord_user_id: int) -> Optional[Dict[str, Any]]:
    for s in payload.get("students", []):
        if s.get("discord_user_id") == discord_user_id:
            return s
    return None


def mention_assigned_student(guild: Optional[discord.Guild], student: Dict[str, Any]) -> str:
    """
    Returns a mention string for the assigned Discord user, if present.
    """
    if not guild:
        return ""

    uid = student.get("discord_user_id")
    if not uid:
        return ""

    member = guild.get_member(int(uid))
    if not member:
        return ""

    return member.mention

@tree.command(name="add_admin", description="Grant Blossom bot admin access to a user (Server Admin only).", guild=TEST_GUILD)
@app_commands.describe(user="Select the user to grant Blossom admin access.")
async def add_admin(interaction: discord.Interaction, user: discord.Member):

    # Only real Discord server admins can promote
    if not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message(
            "🌸 Access denied. Only server administrators may grant bot admin.",
            ephemeral=True
        )
        return

    cfg = load_config()

    if "bot_admins" not in cfg:
        cfg["bot_admins"] = []

    if user.id in cfg["bot_admins"]:
        await interaction.response.send_message(
            f"🌸 {user.mention} is already a Blossom admin.",
            ephemeral=True
        )
        return

    cfg["bot_admins"].append(user.id)
    save_config(cfg)

    await interaction.response.send_message(
        f"🌸 {user.mention} has been granted **B.L.O.S.S.O.M. Admin Access**.",
        ephemeral=True
    )

@tree.command(name="remove_admin", description="Remove Blossom bot admin access (Server Admin only).", guild=TEST_GUILD)
@app_commands.describe(user="Select the user to remove admin access from.")
async def remove_admin(interaction: discord.Interaction, user: discord.Member):

    if not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message(
            "🌸 Access denied. Only server administrators may revoke bot admin.",
            ephemeral=True
        )
        return

    cfg = load_config()
    bot_admins = cfg.get("bot_admins", [])

    if user.id not in bot_admins:
        await interaction.response.send_message(
            f"🌸 {user.mention} is not a Blossom admin.",
            ephemeral=True
        )
        return

    bot_admins.remove(user.id)
    cfg["bot_admins"] = bot_admins
    save_config(cfg)

    await interaction.response.send_message(
        f"🌸 {user.mention}'s Blossom admin access has been revoked.",
        ephemeral=True
    )

@tree.command(name="faculty", description="View a faculty profile by ID, name, title, or department.", guild=TEST_GUILD)
@app_commands.describe(key="Faculty ID (AF-####) or part of name/title/department")
async def faculty(interaction: discord.Interaction, key: str):
    payload = load_faculty()
    f = find_faculty(payload, key)

    if not f:
        await interaction.response.send_message(
            f"🌸 Faculty not found for: **{key}**\nTry `/faculty_list`.",
            ephemeral=True
        )
        return

    await interaction.response.send_message(format_faculty(f, interaction.guild), ephemeral=True)

@tree.command(name="faculty_list", description="List faculty (optionally filter by department).", guild=TEST_GUILD)
@app_commands.describe(department="Optional filter (e.g., Combat Studies, Student Affairs)")
async def faculty_list(interaction: discord.Interaction, department: Optional[str] = None):
    payload = load_faculty()
    faculty_list_data = payload.get("faculty", [])

    if department:
        dep_n = normalize(department)
        faculty_list_data = [f for f in faculty_list_data if dep_n in normalize(f.get("department", ""))]

    if not faculty_list_data:
        await interaction.response.send_message("🌸 No faculty found (with that filter).", ephemeral=True)
        return

    lines = ["**🏛️ Faculty Directory**"]
    for f in faculty_list_data[:80]:
        lines.append(f"- `{f.get('faculty_id','(none)')}` — {f.get('name','(unknown)')} ({f.get('title','?' )}) — {f.get('department','?')}")

    msg = "\n".join(lines)
    for c in chunk_text(msg, MAX_DISCORD_MESSAGE):
        if not interaction.response.is_done():
            await interaction.response.send_message(c, ephemeral=True)
        else:
            await interaction.followup.send(c, ephemeral=True)

@tree.command(name="assign_faculty", description="Assign a faculty profile to a Discord user (Admin only).", guild=TEST_GUILD)
@app_commands.describe(user="Select the Discord user to assign", key="Faculty ID or name/title")
async def assign_faculty(interaction: discord.Interaction, user: discord.Member, key: str):
    if not is_admin(interaction):  # or is_bot_admin(interaction) if you switched
        await interaction.response.send_message("🌸 Access denied. Admin permissions required.", ephemeral=True)
        return

    payload = load_faculty()
    f = find_faculty(payload, key)

    if not f:
        await interaction.response.send_message("🌸 Faculty not found.", ephemeral=True)
        return

    f["discord_user_id"] = user.id
    write_json(FACULTY_PATH, payload)

    await interaction.response.send_message(
        f"🏛️ Faculty **{f['name']}** has been assigned to {user.mention}.",
        ephemeral=True
    )

@tree.command(name="whois_faculty", description="Lookup which faculty profile is assigned to a Discord user.", guild=TEST_GUILD)
@app_commands.describe(user="Select a Discord user")
async def whois_faculty(interaction: discord.Interaction, user: discord.Member):
    payload = load_faculty()
    f = find_faculty_by_discord_id(payload, user.id)

    if not f:
        await interaction.response.send_message(
            f"🌸 No faculty profile is assigned to {user.mention}.",
            ephemeral=True
        )
        return

    await interaction.response.send_message(format_faculty(f, interaction.guild), ephemeral=True)

# -----------------------------
# /faculty_add (Admin) — add or update faculty
# -----------------------------
@tree.command(name="faculty_add", description="Add or update a faculty profile (Admin only).", guild=TEST_GUILD)
@app_commands.describe(
    faculty_id="Format: AF-#### (e.g., AF-0101)",
    name="Full name",
    title="Role/title (e.g., Professor of Magical Theory)",
    race="Race/species",
    epithet="Epithet or nickname",
    department="Department name",
    aura="Aura description",
    specialization="Teaching specialties",
    clearance_level="1-5",
    threat_tier="1-5",
    divine_resonance="0-100",
    divine_signature="Creation/Destruction/Chaos/Life/Death/Weave/etc.",
    office_location="Office location",
    discord_user="Optional: assign a Discord user to this faculty profile"
)
async def faculty_add(
    interaction: discord.Interaction,
    faculty_id: str,
    name: str,
    title: str,
    race: str,
    epithet: str,
    department: str,
    aura: str,
    specialization: str,
    clearance_level: int = 1,
    threat_tier: int = 1,
    divine_resonance: int = 0,
    divine_signature: str = "Unknown",
    office_location: str = "Unknown",
    discord_user: Optional[discord.Member] = None
):
    if not is_admin(interaction):  # swap to is_bot_admin(interaction) if you use bot admins
        await interaction.response.send_message("🌸 Access denied. Admin permissions required.", ephemeral=True)
        return

    payload = load_faculty()
    faculty_list = payload.get("faculty", [])

    # Find existing by faculty_id
    existing = None
    fid_n = normalize(faculty_id)
    for f in faculty_list:
        if normalize(f.get("faculty_id", "")) == fid_n:
            existing = f
            break

    profile = {
        "faculty_id": faculty_id,
        "name": name,
        "title": title,
        "race": race,
        "epithet": epithet,
        "department": department,
        "aura": aura,
        "specialization": specialization,
        "clearance_level": int(clearance_level),
        "threat_tier": int(threat_tier),
        "divine_resonance": int(divine_resonance),
        "divine_signature": divine_signature,
        "office_location": office_location,
        "discord_user_id": discord_user.id if discord_user else None
    }

    if existing:
        notes = existing.get("notes", [])
        existing.update(profile)
        existing["notes"] = notes
        action = "updated"
    else:
        profile["notes"] = []
        faculty_list.append(profile)
        payload["faculty"] = faculty_list
        action = "added"

    write_json(FACULTY_PATH, payload)
    await interaction.response.send_message(
        f"🏛️ Faculty {action}: `{faculty_id}` — {name}",
        ephemeral=True
    )


# -----------------------------
# /faculty_note (Admin) — append note
# -----------------------------

@tree.command(name="faculty_note", description="Append a note to a faculty profile (Admin only).", guild=TEST_GUILD)
@app_commands.describe(key="Faculty ID or name/title", note="Note to append")
async def faculty_note(interaction: discord.Interaction, key: str, note: str):
    if not is_admin(interaction):  # swap to is_bot_admin(interaction) if you use bot admins
        await interaction.response.send_message("🌸 Access denied. Admin permissions required.", ephemeral=True)
        return

    payload = load_faculty()
    f = find_faculty(payload, key)

    if not f:
        await interaction.response.send_message(f"🌸 Faculty not found for: **{key}**", ephemeral=True)
        return

    f.setdefault("notes", []).append(note)
    write_json(FACULTY_PATH, payload)

    await interaction.response.send_message(
        f"🏛️ Note appended to `{f.get('faculty_id','(none)')}` — {f.get('name','(unknown)')}",
        ephemeral=True
    )


# -----------------------------
# /staff_scan — faculty divine resonance + threat tier scan
# -----------------------------

@tree.command(name="staff_scan", description="Scan faculty for divine resonance and threat tier.", guild=TEST_GUILD)
@app_commands.describe(key="Faculty ID, name, title, or department")
async def staff_scan(interaction: discord.Interaction, key: str):
    payload = load_faculty()
    f = find_faculty(payload, key)

    if not f:
        await interaction.response.send_message(
            f"🌸 Faculty not found for: **{key}**",
            ephemeral=True
        )
        return

    resonance = int(f.get("divine_resonance", 0))
    threat = int(f.get("threat_tier", 1))
    signature = f.get("divine_signature", "Unknown")
    clearance = f.get("clearance_level", "Unknown")

    flags = []
    if resonance >= 40:
        flags.append("⚠ Elevated divine proximity")
    if threat >= 4:
        flags.append("⚠ High institutional threat potential")
    if str(clearance) in ["5", "4"]:
        flags.append("🔒 High clearance subject")

    flag_text = "\n".join(flags) if flags else "No elevated flags detected."

    msg = (
        f"🏛️ **B.L.O.S.S.O.M. Staff Scan**\n\n"
        f"Name: **{f.get('name','(unknown)')}**\n"
        f"Faculty ID: `{f.get('faculty_id','(none)')}`\n"
        f"Title: {f.get('title','(unknown)')}\n"
        f"Department: {f.get('department','(unknown)')}\n\n"
        f"Divine Resonance: **{resonance}%**\n"
        f"Divine Signature: **{signature}**\n"
        f"Threat Tier: **{threat}**\n"
        f"Clearance Level: **{clearance}**\n\n"
        f"**Flags**\n{flag_text}"
    )

    await interaction.response.send_message(msg, ephemeral=True)


# -----------------------------
# /whoami_staff — show staff profile assigned to the caller
# -----------------------------

@tree.command(name="whoami_staff", description="View your assigned faculty profile (if any).", guild=TEST_GUILD)
async def whoami_staff(interaction: discord.Interaction):
    payload = load_faculty()
    f = find_faculty_by_discord_id(payload, interaction.user.id)

    if not f:
        await interaction.response.send_message(
            "🌸 No faculty profile assigned to you.",
            ephemeral=True
        )
        return

    await interaction.response.send_message(
        format_faculty(f, interaction.guild),
        ephemeral=True
    )

# -----------------------------
# SLASH COMMANDS — STUDENTS
# -----------------------------

@tree.command(name="dm_user", description="Send a direct message to a user (Admin only).", guild=TEST_GUILD)
@app_commands.describe(user="Select user", message="Message to send")
async def dm_user(interaction: discord.Interaction, user: discord.Member, message: str):

    if not is_bot_admin(interaction):
        await interaction.response.send_message("🌸 Access denied.", ephemeral=True)
        return

    try:
        await user.send(f"🌸 **Message from B.L.O.S.S.O.M.**\n\n{message}")
        await interaction.response.send_message(f"Message sent to {user.mention}.", ephemeral=True)
    except:
        await interaction.response.send_message("🌸 Unable to send DM. User may have DMs disabled.", ephemeral=True)

@tree.command(name="dm_student", description="DM a student by student ID (Admin only).", guild=TEST_GUILD)
@app_commands.describe(key="Student ID or name", message="Message to send")
async def dm_student(interaction: discord.Interaction, key: str, message: str):

    if not is_bot_admin(interaction):
        await interaction.response.send_message("🌸 Access denied.", ephemeral=True)
        return

    payload = load_students()
    s = find_student(payload, key)

    if not s or not s.get("discord_user_id"):
        await interaction.response.send_message("🌸 Student not assigned to a Discord user.", ephemeral=True)
        return

    member = interaction.guild.get_member(int(s["discord_user_id"]))

    if not member:
        await interaction.response.send_message("🌸 Assigned user not found.", ephemeral=True)
        return

    try:
        await member.send(
            f"🌸 **Gauntlet Notification for {s['name']}**\n\n{message}"
        )
        await interaction.response.send_message("DM sent.", ephemeral=True)
    except:
        await interaction.response.send_message("🌸 User has DMs disabled.", ephemeral=True)

@tree.command(name="dm_me", description="Receive a private message from Blossom.", guild=TEST_GUILD)
@app_commands.describe(message="Message request")
async def dm_me(interaction: discord.Interaction, message: str):

    try:
        await interaction.user.send(
            f"🌸 **Private Blossom Channel**\n\nYou requested:\n{message}\n\nI am listening."
        )
        await interaction.response.send_message("Check your DMs.", ephemeral=True)
    except:
        await interaction.response.send_message("🌸 Unable to DM you. Enable DMs from server members.", ephemeral=True)


@tree.command(name="announce", description="Make an official Arcadia announcement through Blossom (Admin only).", guild=TEST_GUILD)
@app_commands.describe(
    title="Announcement title",
    message="Main announcement message",
    channel="Channel to post in",
    role="Optional role to mention"
)
async def announce(
    interaction: discord.Interaction,
    title: str,
    message: str,
    channel: discord.TextChannel,
    role: discord.Role = None
):

    if not is_bot_admin(interaction):
        await interaction.response.send_message(
            "🌸 Access denied. Blossom admin required.",
            ephemeral=True
        )
        return

    embed = discord.Embed(
        title=f"🌸 {title}",
        description=message,
        color=0xFF69B4  # Blossom pink
    )

    embed.set_footer(text="Official Arcadia University Announcement")
    embed.set_author(name="B.L.O.S.S.O.M.")

    mention_text = role.mention if role else ""

    await channel.send(content=mention_text, embed=embed)

    await interaction.response.send_message(
        f"🌸 Announcement sent in {channel.mention}.",
        ephemeral=True
    )

@tree.command(name="emergency_alert", description="Send a high-priority Arcadia emergency alert (Admin only).", guild=TEST_GUILD)
@app_commands.describe(
    title="Alert title",
    message="Alert details",
    channel="Channel to post in",
    role="Optional role to mention (e.g., @Students)"
)
async def emergency_alert(
    interaction: discord.Interaction,
    title: str,
    message: str,
    channel: discord.TextChannel,
    role: discord.Role = None
):
    if not is_bot_admin(interaction):
        await interaction.response.send_message(
            "🌸 Access denied. Blossom admin required.",
            ephemeral=True
        )
        return

    embed = discord.Embed(
        title=f"🚨 EMERGENCY: {title}",
        description=message,
        color=0xFF0000  # Red
    )

    embed.add_field(
        name="Immediate Instructions",
        value=(
            "• Remain calm.\n"
            "• Follow staff directions.\n"
            "• If you are in danger, relocate to the nearest warded zone.\n"
            "• Do not engage unknown entities.\n"
            "• Await further instructions from Arcadia leadership."
        ),
        inline=False
    )

    embed.set_author(name="B.L.O.S.S.O.M. — Arcadia Security Network")
    embed.set_footer(text="Priority: MAXIMUM • Arcadia University Emergency Broadcast")

    mention_text = role.mention if role else "@everyone"

    await channel.send(content=mention_text, embed=embed)

    await interaction.response.send_message(
        f"🚨 Emergency alert sent in {channel.mention}.",
        ephemeral=True
    )

IMAGES_PATH = os.path.join(DATA_DIR, "images.json")

def load_images():
    if not os.path.exists(IMAGES_PATH):
        return {"images": []}
    with open(IMAGES_PATH, "r") as f:
        return json.load(f)

def save_images(data):
    with open(IMAGES_PATH, "w") as f:
        json.dump(data, f, indent=4)

@tree.command(name="upload_image", description="Upload an image to Blossom’s archive (Admin only).", guild=TEST_GUILD)
@app_commands.describe(name="Name for this image", image="Upload the image file")
async def upload_image(interaction: discord.Interaction, name: str, image: discord.Attachment):

    if not is_bot_admin(interaction):
        await interaction.response.send_message("🌸 Access denied.", ephemeral=True)
        return

    if not image.content_type or not image.content_type.startswith("image/"):
        await interaction.response.send_message("🌸 Please upload a valid image file.", ephemeral=True)
        return

    data = load_images()

    # Remove duplicate names
    data["images"] = [img for img in data["images"] if img["name"].lower() != name.lower()]

    data["images"].append({
        "name": name,
        "url": image.url,
        "uploaded_by": interaction.user.id
    })

    save_images(data)

    await interaction.response.send_message(f"🌸 Image `{name}` uploaded successfully.", ephemeral=True)

@tree.command(name="pic", description="Retrieve an image from Blossom’s archive.", guild=TEST_GUILD)
@app_commands.describe(name="Image name")
async def pic(interaction: discord.Interaction, name: str):

    data = load_images()

    for img in data["images"]:
        if img["name"].lower() == name.lower():
            embed = discord.Embed(title=f"🌸 {img['name']}")
            embed.set_image(url=img["url"])
            await interaction.response.send_message(embed=embed)
            return

    await interaction.response.send_message("🌸 Image not found.", ephemeral=True)


IMAGES_PATH = os.path.join(DATA_DIR, "images.json")

def load_images() -> Dict[str, Any]:
    if not os.path.exists(IMAGES_PATH):
        return {"images": []}
    with open(IMAGES_PATH, "r", encoding="utf-8") as f:
        return json.load(f)

@tree.command(name="image_list", description="List images in Blossom’s archive.", guild=TEST_GUILD)
@app_commands.describe(filter="Optional: filter by name contains text")
async def image_list(interaction: discord.Interaction, filter: str = None):
    data = load_images()
    images: List[Dict[str, Any]] = data.get("images", [])

    if filter:
        f = filter.lower().strip()
        images = [img for img in images if f in (img.get("name", "").lower())]

    if not images:
        await interaction.response.send_message("🌸 No images found in the archive.", ephemeral=True)
        return

    # Build a compact list (Discord limits)
    lines = ["**🌸 Blossom Image Archive**"]
    for img in images[:50]:
        name = img.get("name", "unnamed")
        url = img.get("url", "")
        # "Clickable formatting": show a plain URL (Discord will auto-link it)
        lines.append(f"- `{name}` — {url}")

    if len(images) > 50:
        lines.append(f"\n…and {len(images) - 50} more. Use `filter:` to narrow results.")

    msg = "\n".join(lines)

    # Safety chunking
    parts = [msg[i:i+1800] for i in range(0, len(msg), 1800)]
    await interaction.response.send_message(parts[0], ephemeral=True)
    for p in parts[1:]:
        await interaction.followup.send(p, ephemeral=True)

@tree.command(name="dm_all_students", description="DM all assigned students (Admin only).", guild=TEST_GUILD)
@app_commands.describe(message="Message to send to all students")
async def dm_all_students(interaction: discord.Interaction, message: str):

    if not is_bot_admin(interaction):
        await interaction.response.send_message(
            "🌸 Access denied. Blossom admin required.",
            ephemeral=True
        )
        return

    await interaction.response.send_message(
        "🌸 Beginning mass transmission... This may take a moment.",
        ephemeral=True
    )

    payload = load_students()
    students = payload.get("students", [])

    success = 0
    failed = 0

    for s in students:
        user_id = s.get("discord_user_id")
        if not user_id:
            continue

        member = interaction.guild.get_member(int(user_id))
        if not member:
            failed += 1
            continue

        try:
            await member.send(
                f"🌸 **Arcadia University Broadcast**\n\n{message}"
            )
            success += 1
            await asyncio.sleep(1.2)  # prevent rate limit
        except:
            failed += 1
            await asyncio.sleep(1.2)

    await interaction.followup.send(
        f"🌸 Mass DM complete.\n"
        f"Successful: {success}\n"
        f"Failed (DMs closed or left server): {failed}",
        ephemeral=True
    )

# -----------------------------
# RUN
# -----------------------------
if __name__ == "__main__":
    ensure_data_files()
    client.run(TOKEN)














