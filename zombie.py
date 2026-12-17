import html
import json
import math
import os
import random
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


def _load_local_dotenv() -> None:
    """Lightweight stdlib .env loader for local runs (zero external dependencies)."""
    env_path = Path(".env")
    if not env_path.is_file():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


_load_local_dotenv()

TOKEN = os.getenv("GITHUB_TOKEN", "").strip()
USERNAME = (os.getenv("GITHUB_USERNAME") or os.getenv("GITHUB_REPOSITORY_OWNER") or "achexus").strip()
DIFFICULTY = os.getenv("GITHUB_DIFFICULTY", "normal").lower().strip()
TIMEZONE_NAME = os.getenv("GITHUB_TIMEZONE", "UTC").strip() or "UTC"
START_DATE_OVERRIDE = os.getenv("GITHUB_START_DATE", "").strip()
OUTPUT_PATH = os.getenv("GITHUB_OUTPUT_PATH", "zombie-graph.svg").strip() or "zombie-graph.svg"

# --- CLASSIC PALETTES (AUTO DARK / LIGHT) ---
CLASSIC_DARK = {
    "bg_color":          "#0d1117",
    "bg_stroke":         "#1e3528",
    "panel_color":       "rgba(13, 17, 23, 0.90)",
    "panel_stroke":      "#235334",
    "panel_dark":        "#080c12",
    "primary_text":      "#39ff14",
    "secondary_text":    "#9be9a8",
    "dim_text":          "#4d7c5d",
    "secure_color":      "#39ff14",
    "accent_cyan":       "#38e8ff",
    "accent_amber":      "#ffbe3b",
    "danger_color":      "#ff3344",
    "danger_dark":       "#a11b28",
    "warning_color":     "#ff9f1c",
    "radar_ring":        "#1e5631",
    "radar_tick":        "#2d7a46",
    "radar_sweep_start": "#39ff14",
    "scanline":          "rgba(57, 255, 20, 0.055)",
    "crosshair":         "#39ff14",
    "crosshair_bg":      "rgba(57, 255, 20, 0.08)",
    "secure_bg":         "rgba(57, 255, 20, 0.14)",
    "danger_bg":         "rgba(255, 51, 68, 0.16)",
    "cyan_bg":           "rgba(56, 232, 255, 0.14)",
    "amber_bg":          "rgba(255, 190, 59, 0.14)",
    "cam_bg":            "#060a10",
    "cam_secure_bg":     "#091016",
    "grid_stroke":       "#1a2a38",
    "tire_stripe":       "#2e7d32",
    "tire_hub":          "#1e3448",
    "tire_hub2":         "#0b1118",
    "bar_fill":          "#39ff14",
    "bar_empty":         "#111c24",
    "gauge_track":       "#172734",
    # Non-commit cells (recessed fill + muted dashed border)
    "past_0":            "#111720",
    "past_0_stroke":     "#253140",
    "inv_2":             "#2a0b12",
    "inv_2_stroke":      "#5a1c29",
    # Commit cells (vivid fill + crisp solid border)
    "past_1":            "#17334d",
    "past_1_stroke":     "#2b5c8a",
    "past_2":            "#21527c",
    "past_2_stroke":     "#3d84bf",
    "past_3":            "#2d74ad",
    "past_3_stroke":     "#58a6e8",
    "past_4":            "#3f96db",
    "past_4_stroke":     "#79c0ff",
    "surv_1":            "#1c6b24",
    "surv_1_stroke":     "#35a841",
    "surv_2":            "#25962c",
    "surv_2_stroke":     "#4cd954",
    "surv_3":            "#32c832",
    "surv_3_stroke":     "#72ff68",
    "surv_4":            "#66ff2a",
    "surv_4_stroke":     "#c6ff9e",
    "inv_1":             "#8c1228",
    "inv_1_stroke":      "#ff4d6a",
    "fog_fill":          "#0f151d",
    "fog_stroke":        "#1e2d3b",
    "current_stroke":    "#ffffff",
}

CLASSIC_LIGHT = {
    "bg_color":          "#f6f8fa",
    "bg_stroke":         "#c8d6cc",
    "panel_color":       "rgba(255, 255, 255, 0.96)",
    "panel_stroke":      "#82b394",
    "panel_dark":        "#e8eef2",
    "primary_text":      "#116329",
    "secondary_text":    "#1f6f3d",
    "dim_text":          "#57606a",
    "secure_color":      "#116329",
    "accent_cyan":       "#0969da",
    "accent_amber":      "#9a6700",
    "danger_color":      "#cf222e",
    "danger_dark":       "#a40e26",
    "warning_color":     "#bf5700",
    "radar_ring":        "#86b898",
    "radar_tick":        "#4c8c64",
    "radar_sweep_start": "#1a7f37",
    "scanline":          "rgba(17, 99, 41, 0.035)",
    "crosshair":         "#116329",
    "crosshair_bg":      "rgba(26, 127, 55, 0.09)",
    "secure_bg":         "rgba(26, 127, 55, 0.13)",
    "danger_bg":         "rgba(207, 34, 46, 0.12)",
    "cyan_bg":           "rgba(9, 105, 218, 0.12)",
    "amber_bg":          "rgba(154, 103, 0, 0.12)",
    "cam_bg":            "#eaeef2",
    "cam_secure_bg":     "#eef4f0",
    "grid_stroke":       "#cfd8df",
    "tire_stripe":       "#3b7a57",
    "tire_hub":          "#b6c4cf",
    "tire_hub2":         "#6e7f8d",
    "bar_fill":          "#1a7f37",
    "bar_empty":         "#dfe6eb",
    "gauge_track":       "#d8e2e9",
    # Non-commit cells (clean light recessed fill + muted dashed border)
    "past_0":            "#ebedf0",
    "past_0_stroke":     "#c9d1d9",
    "inv_2":             "#fce4e7",
    "inv_2_stroke":      "#e3a8b0",
    # Commit cells (vivid fill + crisp solid border)
    "past_1":            "#b6d8f2",
    "past_1_stroke":     "#6cb0e0",
    "past_2":            "#79b8e8",
    "past_2_stroke":     "#3885c4",
    "past_3":            "#3a8fd6",
    "past_3_stroke":     "#1a65a6",
    "past_4":            "#1768b5",
    "past_4_stroke":     "#0b4680",
    "surv_1":            "#9be9a8",
    "surv_1_stroke":     "#40a858",
    "surv_2":            "#40c463",
    "surv_2_stroke":     "#1f883d",
    "surv_3":            "#26a641",
    "surv_3_stroke":     "#116329",
    "surv_4":            "#116329",
    "surv_4_stroke":     "#063d18",
    "inv_1":             "#e55362",
    "inv_1_stroke":      "#9e1222",
    "fog_fill":          "#eef1f4",
    "fog_stroke":        "#cfd7df",
    "current_stroke":    "#0969da",
}

# --- MASSIVELY EXPANDED TACTICAL RADIO TRANSMISSION ARCHIVE (130+ UNIQUE LOGS) ---
MSG_OVERKILL = [
    "OVERWHELMING FIREPOWER AT SECTOR {date}. {commits} HOSTILES VAPORIZED.",
    "UAV OVERWATCH CONFIRMS TOTAL CLEAN SWEEP ON {date}. ZERO SURVIVORS.",
    "ARTILLERY BARRAGE ON {date}: {commits} CONFIRMED KILLS, ZERO DAMAGE TAKEN.",
    "SECTOR {date} STERILIZED. BARRICADES UNTOUCHED, AMMO RESERVES FULL.",
    "AIR SUPERIORITY ESTABLISHED OVER {date}. HORDE COMPLETELY SCATTERED.",
    "THERMAL SCANNERS SHOW ZERO HEAT SIGNATURES AFTER {date} ASSAULT.",
    "CLEAN EXECUTION ON {date} ({commits} COMMITS). MORALE AT OUTPOST ALPHA SURGING.",
    "HEAVY ORDNANCE DEPLOYED AT {date}. PERIMETER EXPANDED BY 200 METERS.",
    "SNIPER NEST REPORTS 100 PERCENT ACCURACY ACROSS SECTOR {date}.",
    "SHOCKWAVE CLEARED THE ENTIRE NORTHERN APPROACH ON {date}.",
    "COMMAND COMMENDATION LOGGED FOR {date}: DOMINANT TACTICAL RESPONSE.",
    "ALL {commits} TARGETS ELIMINATED BEFORE REACHING THE OUTER WIRE ON {date}.",
    "AUTONOMOUS TURRETS COOLED DOWN AFTER FLAWLESS {date} DEFENSE.",
    "SUPPLY CONVOY PASSED SAFELY THROUGH {date} THANKS TO OVERKILL CLEAR.",
    "SECTOR {date} RECLASSIFIED AS FORTIFIED GREEN ZONE.",
    "NIGHT VISION FEED CONFIRMS TOTAL SILENCE ACROSS {date} GRID.",
    "PRECISION STRIKE ON {date} DISMANTLED THE ENTIRE WAVE IN MINUTES.",
    "OUTPOST WATCHTOWER REPORTS ZERO BREACH ATTEMPTS SURVIVED ON {date}.",
    "TACTICAL RECORD SET AT {date}: {commits} STRIKES LANDED ON TARGET.",
    "DRONE RECON DROPPED FLARES OVER {date} — NOTHING LEFT STANDING.",
]

MSG_CLEARED = [
    "CLOSE CALL ON {date}. PERIMETER BARELY HELD WITH {commits} STRIKES.",
    "HAND-TO-HAND COMBAT AT THE NORTH GATE ON {date}. LINE SECURED.",
    "LAST MAGAZINE SPENT ON {date}, BUT EVERY HOSTILE DROPPED.",
    "WATCHTOWER SPOTLIGHT CAUGHT THE FINAL RUNNER ON {date}. CLEAR.",
    "BARRICADES STRAINED ON {date} — REINFORCEMENT WELDED BEFORE DAWN.",
    "DISCIPLINED VOLLEY FIRE SAVED SECTOR {date} ({commits} ELIMINATED).",
    "PERIMETER SENSORS BACK TO GREEN AFTER TOUGH {date} SKIRMISH.",
    "SHORT-RANGE DEFENSE HELD FIRM AT {date}. NO CASUALTIES REPORTED.",
    "OUTPOST GENERATOR KEPT RUNNING THROUGH THE {date} STANDOFF.",
    "TACTICAL CHECKPOINT {date} SECURED RIGHT BEFORE MIDNIGHT.",
    "SCAVENGER SQUAD RETURNED INTACT AFTER CLEARING {date}.",
    "FLARE SIGNAL CONFIRMED: SECTOR {date} SURVIVED THE WAVE.",
    "STEADY FIRE CONTROL NEUTRALIZED ALL THREATS ON {date}.",
    "GATE LOCKS RE-ENGAGED AFTER HARD-FOUGHT {date} DEFENSE.",
    "FOG CLEARED AT SUNRISE OVER {date}. SECTOR STILL OURS.",
    "PERIMETER MOTION ALARMS SILENCED ON {date}. GOOD WORK.",
    "DEFENSIVE FORMATION HELD WITHOUT BREAKING ON {date}.",
    "RADIO RELAY TOWER PROTECTED THROUGH {date} NIGHT SHIFT.",
    "EVERY SINGLE WALKER STOPPED AT THE SANDBAGS ON {date}.",
    "SECTOR {date} LOGGED AS SECURE. MEDBAY QUIET TONIGHT.",
]

MSG_FAILED = [
    "HIT-AND-RUN ON {date}: TOOK DOWN {commits} BEFORE TACTICAL RETREAT.",
    "BARRICADES BREACHED ON {date}, BUT SQUAD ESCAPED ALIVE AFTER {commits} KILLS.",
    "SECTOR {date} OVERRUN — EVACUATED TO FALLBACK BUNKER WITH {commits} CONFIRMED.",
    "OUTNUMBERED ON {date}! FOUGHT THROUGH THE GATE ({commits} DOWN) AND KEPT MOVING.",
    "EMERGENCY FLARE OVER {date}: DELAYED THE HORDE BY {commits}, SURVIVED TO FIGHT AGAIN.",
    "HEAVY WAVE BROKE OUTER FENCE ON {date}. GUERRILLA COUNTER-STRIKE LANDED {commits}.",
    "MAYDAY FROM {date}: HELD FOR HOURS ({commits} KILLS), THEN SLIPPED INTO THE SHADOWS.",
    "AMMO DEPLETED AT {date} AFTER {commits} HITS — EXECUTED CLEAN EXTRACTION.",
    "PARTIAL DEFENSE ON {date}: {commits} NEUTRALIZED, REGROUPING AT SECTOR BETA.",
    "PERIMETER LOST ON {date}, YET THE SURVIVAL CHAIN STILL STANDS.",
    "SMOKE GRENADES COVERED OUR EXIT FROM {date} AFTER {commits} TAKEDOWNS.",
    "ROOFTOP EXTRACTION SUCCEEDED ON {date} — {commits} WALKERS LEFT BEHIND.",
    "UNDER HEAVY PRESSURE ON {date}: STRUCK {commits} TARGETS AND VANISHED.",
    "BRIDGE BLOWN BEHIND US ON {date} AFTER ELIMINATING {commits}.",
    "TACTICAL WITHDRAWAL AT {date}: LOST THE BLOCK, KEPT OUR LIVES.",
    "NIGHT AMBUSH ON {date} COST THE GATE, BUT {commits} HOSTILES FELL.",
    "EMERGENCY PROTOCOL GAMMA ON {date}: {commits} DOWN, MOVING TO HIGH GROUND.",
    "OVERRUN AT CHECKPOINT {date} — MOBILE SQUAD STILL OPERATIONAL.",
    "FLASHBANGS CLEARED AN ESCAPE CORRIDOR ON {date} ({commits} CONFIRMED).",
    "SECTOR {date} COMPROMISED, BUT HEARTBEAT SIGNAL REMAINS ACTIVE.",
]

MSG_ZERO = [
    "RADIO SILENCE ON {date}. NO DEFENSIVE SIGNAL RECEIVED.",
    "DEAD FREQUENCY ACROSS SECTOR {date}. WALKERS ROAMING UNCONTESTED.",
    "OUTPOST {date} WENT DARK. ZERO COMMITS DETECTED ON MAINLINE.",
    "POWER GRID FAILURE ON {date}. PERIMETER UNGUARDED UNTIL DAWN.",
    "NO MOVEMENT LOGGED AT {date}. HORDE CLAIMED THE INTERSECTION.",
    "BLACKOUT REPORTED IN SECTOR {date}. AUTOMATIC TURRETS OFFLINE.",
    "ABANDONED POST ON {date}. RECON DRONE FOUND EMPTY SANDBAGS.",
    "SILENT NIGHT AT {date} — FOG THICKENED OVER UNDEFENDED STREETS.",
    "NO TRANSMISSIONS FROM {date}. SATELLITE FLAGS ZONE AS HOSTILE.",
    "CONTAINMENT LAPSED ON {date}. ZERO SHOTS FIRED.",
    "UNATTENDED BEACON ON {date}. STATIC ONLY ON CHANNEL 4.",
    "ZERO ACTIVITY AT {date}. SCAVENGERS ADVISED TO DETOUR AROUND SECTOR.",
    "PERIMETER MOTION LOGGED NO RESISTANCE ON {date}.",
    "SIGNAL LOST AT {date}. RE-ESTABLISH LINK AS SOON AS POSSIBLE.",
    "DARK SECTOR {date}: NO REPOSITORY SIGNATURES FOUND.",
    "WATCHTOWER LOG EMPTY FOR {date}. ZONE MARKED RED.",
    "NO FIREPOWER DEPLOYED ON {date}. BARRICADE INTEGRITY ZERO.",
    "COMMUNICATIONS SEVERED ON {date}. AWAITING OPERATOR RETURN.",
]

MSG_GENERIC = [
    "STATIC... CALIBRATING SHORTWAVE FREQUENCY 144.800 MHZ...",
    "OUTPOST ALPHA REPORTING ALL SENSORS NOMINAL...",
    "DISTANT SIRENS ECHOING FROM THE EASTERN INDUSTRIAL DISTRICT...",
    "SATELLITE TELEMETRY SYNCED WITH GITHUB COMMAND MAINFRAME...",
    "SOLAR ARRAY CHARGING AT 94 PERCENT EFFICIENCY...",
    "WEATHER INTERCEPT: ACID RAIN FRONT PASSING SOUTH OF SECTOR 7...",
    "AUTOMATED SUPPLY DRONE EN ROUTE TO COORDINATES 41.01N 28.97E...",
    "ENCRYPTION KEYS ROTATED — CHANNEL SECURE...",
    "PERIMETER LIDAR CALIBRATION COMPLETE. ZERO BLIND SPOTS...",
    "NIGHT WATCH SHIFT HANDOVER COMPLETED AT WATCHTOWER 3...",
    "INTERCEPTED CIVILIAN BEACON: STAY INSIDE, KEEP COMMITTING...",
    "BACKUP GENERATOR FUEL RESERVES AT 87 PERCENT...",
    "LONG-RANGE ANTENNA LOCKED ONTO ORBITAL RELAY SAT-09...",
    "SEISMIC SENSORS DETECTING LOW RUMBLE THREE KILOMETERS NORTH...",
    "FIELD MEDIC REPORTS ZERO INFECTIONS INSIDE SAFE ZONE...",
    "ARMORY INVENTORY CHECKED: COMPILERS LOADED, TESTS ARMED...",
    "DRONE BATTERY SWAP COMPLETE — RESUMING HIGH-ALTITUDE PATROL...",
    "CODEBASE INTEGRITY CHECK PASSED. ZERO CORRUPTED SECTORS...",
    "LISTENING POST 2 DETECTED FAINT MORSE CODE ON BAND 9...",
    "REMEMBER RULE #1 OF SURVIVAL: NEVER LEAVE A DAY UNCOMMITTED...",
]

MSG_BY_STATE = {
    "standby": [
        "SATELLITE UPLINK ONLINE. MONITORING SECTOR FOR FIRST SIGNAL.",
        "ORBITAL SCANNER WARMING UP. SYSTEM STANDBY ACTIVE.",
        "PRE-INVASION DIAGNOSTICS GREEN. ALL TELEMETRY CHANNELS READY.",
        "AWAITING INITIAL COMMIT TRANSMISSION TO ACTIVATE DEFENSE GRID.",
        "DEEP SPACE RELAY SYNCED. WATCHING HORIZON FOR EARLY CONTACTS.",
        "PASSIVE RADAR MODE ENGAGED. ZERO HOSTILES DETECTED YET.",
    ],
    "en_route": [
        "RADAR CONTACT ON THE MOVE! SQUAD EN ROUTE TO INTERCEPT!",
        "ARMORED RECON ROLLING OUT AT 64 KM/H — COMMIT TO ENGAGE!",
        "MOTION SENSORS TRIPPED AT MILE MARKER 4. INTERCEPTORS LAUNCHED.",
        "HEADLIGHTS CUTTING THROUGH THE FOG — WAVE APPROACHING FAST.",
        "DISPATCHING MOBILE DEFENSE UNIT TO TODAY'S SECTOR!",
        "CONVOY CLOSING IN ON HOSTILE COORDINATES. WEAPONS FREE ON ARRIVAL.",
        "ENGINE RPM MAXED — REACHING BARRICADE BEFORE ZOMBIE LANDFALL.",
        "ALERT: ZERO COMMITS LOGGED TODAY. PUSH CODE TO OPEN FIRE!",
    ],
    "overrun": [
        "RED ALERT! MASSIVE HORDE WAVE DETECTED AT OUTER GATE!",
        "EMERGENCY SIRENS ACTIVE — MULTIPLE BREACH POINTS ON SECTOR WALL!",
        "HEAVY HORDE SWARMING THE FENCE! IMMEDIATE CODE PUSH REQUIRED!",
        "CONTAINMENT CRITICAL! BARRICADE INTEGRITY DROPPING RAPIDLY!",
        "ALL UNITS TO BATTLE STATIONS — CLASS-4 WAVE AT THE PERIMETER!",
        "FLASH ALERT: GATE SENSORS OVERLOADED BY INCOMING WALKERS!",
        "DISTRESS BEACON BROADCASTING ON ALL FREQUENCIES — SEND BACKUP!",
        "ZERO RESISTANCE DETECTED AGAINST HEAVY WAVE — PUSH TO COUNTER-ATTACK!",
    ],
    "combat": [
        "HOT DROP! WE HAVE ENGAGED THE ENEMY! FIRE AT WILL!",
        "TARGET LOCK ACQUIRED — HOSTILES ADVANCING THROUGH SMOKE!",
        "THERMAL OPTICS ACTIVE: ELIMINATE REMAINING TARGETS TO CLEAR SECTOR!",
        "SNIPER TEAM TRACKING MULTIPLE MOVERS — MORE COMMITS NEEDED!",
        "PERIMETER UNDER FIRE! KEEP PUSHING TO SEAL THE BREACH!",
        "WE HAVE THEM IN OUR SIGHTS — FINISH THE WAVE BEFORE MIDNIGHT!",
        "TRACER ROUNDS LIGHTING UP SECTOR 7 — HALFWAY TO FULL CLEAR!",
        "DO NOT LET THEM CROSS THE INNER WIRE! KEEP THE PRESSURE ON!",
    ],
    "secure": [
        "SECTOR CLEAR. REBUILDING BARRICADES AND RESTOCKING SUPPLIES.",
        "ALL HOSTILES NEUTRALIZED. LIDAR SWEEP CONFIRMS GREEN ZONE.",
        "PERIMETER LOCKED DOWN. WATCHTOWERS ON ROUTINE PATROL.",
        "SAFE ZONE ESTABLISHED — SURVIVORS RESTING BEHIND REINFORCED WALLS.",
        "TODAY'S WAVE CRUSHED. RADAR SCREEN COMPLETELY CLEAR.",
        "MISSION ACCOMPLISHED FOR TODAY. KEEPING SENSORS ARMED FOR TOMORROW.",
        "OUTPOST DEFENSES HOLDING AT 100 PERCENT INTEGRITY.",
        "ALL GATES SEALED. QUIET NIGHT OVER SECTOR ALPHA-07.",
    ],
    "overkill": [
        "AIR SUPERIORITY ESTABLISHED! SECTOR DOMINATED WITH OVERKILL FIREPOWER.",
        "UAV OVERWATCH CRUISING HIGH — ENTIRE VALLEY COMPLETELY STERILIZED.",
        "OVERKILL CONFIRMED! COMMIT VELOCITY SHATTERED THE ZOMBIE WAVE.",
        "TACTICAL DRONE SHOWS ZERO MOVEMENT WITHIN 5 KILOMETERS.",
        "LEGENDARY DEFENSE TODAY — ENEMY FORCES ANNIHILATED ON CONTACT.",
        "COMMAND HQ SALUTES TODAY'S OVERWHELMING OUTPUT. ZERO THREAT REMAINING.",
        "MAX-TIER CLEAR! SHOCKWAVES STILL ECHOING ACROSS THE RADAR GRID.",
        "UNSTOPPABLE MOMENTUM — AIRSPACE AND GROUND 100 PERCENT CONTROLLED.",
    ],
}

# --- 10-TIER TACTICAL RANK SYSTEM (native SVG vector emblems) ---
ORDERED_RANKS = [
    (0,   "RECRUIT",       "I",    "chev1"),
    (5,   "SCAVENGER",     "II",   "chev2"),
    (12,  "SCOUT",         "III",  "compass"),
    (20,  "SURVIVOR",      "IV",   "shield"),
    (30,  "VANGUARD",      "V",    "spear"),
    (45,  "DEFENDER",      "VI",   "fort"),
    (65,  "VETERAN",       "VII",  "chev3star"),
    (90,  "COMMANDER",     "VIII", "star"),
    (120, "SLAYER",        "IX",   "crosshair"),
    (160, "LIVING LEGEND", "X",    "crown"),
]

_DIFFICULTY_RANGES = {
    "easy":      (1, 2),
    "normal":    (1, 4),
    "hard":      (3, 6),
    "nightmare": (5, 10),
}

GRAPHQL_MAIN_QUERY = """
query ($login: String!) {
  user(login: $login) {
    repositories(ownerAffiliations: OWNER, first: 100) {
      totalCount
      nodes {
        stargazerCount
      }
    }
    contributionsCollection {
      contributionYears
      totalCommitContributions
      restrictedContributionsCount
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            contributionCount
            date
          }
        }
      }
    }
  }
}
"""


def _deterministic_choice(items: list[str], seed: str) -> str:
    return random.Random(seed).choice(items)


def _format_compact(num: int) -> str:
    if num >= 1_000_000:
        return f"{num / 1_000_000:.1f}M"
    if num >= 10_000:
        return f"{num / 1_000:.1f}K"
    return f"{num:,}"


def resolve_today_str(days: list[dict], tz_name: str = "UTC") -> str:
    if not days:
        return datetime.now(timezone.utc).strftime("%Y-%m-%d")
    available = {d["date"] for d in days}
    try:
        tz = ZoneInfo(tz_name)
    except ZoneInfoNotFoundError:
        print(f"[WARN] Unknown timezone '{tz_name}', falling back to UTC.", file=sys.stderr)
        tz = timezone.utc
    local_today = datetime.now(tz).strftime("%Y-%m-%d")
    if local_today in available:
        return local_today
    earlier = [d["date"] for d in days if d["date"] <= local_today]
    return earlier[-1] if earlier else days[-1]["date"]


def get_zombie_count_for_date(date_str: str, difficulty: str | None = None) -> int:
    if not date_str:
        return 0
    diff = (difficulty or DIFFICULTY).lower().strip()
    lo, hi = _DIFFICULTY_RANGES.get(diff, _DIFFICULTY_RANGES["normal"])
    try:
        return random.Random(date_str).randint(lo, hi)
    except Exception:
        return 0


def calculate_level_info(total_commits: int) -> tuple[int, int, int]:
    if total_commits <= 0:
        return 0, 0, 1
    level = int((math.sqrt(8 * total_commits + 1) - 1) / 2)
    current_level_base_xp = (level * (level + 1)) // 2
    next_level_base_xp = ((level + 1) * (level + 2)) // 2
    current_xp_in_level = total_commits - current_level_base_xp
    xp_needed_for_next = next_level_base_xp - current_level_base_xp
    return level, current_xp_in_level, xp_needed_for_next


def resolve_rank_info(level: int) -> dict:
    active_idx = 0
    for idx, (req, _name, _tier, _emb) in enumerate(ORDERED_RANKS):
        if level >= req:
            active_idx = idx
    cur_req, cur_name, cur_tier, cur_emb = ORDERED_RANKS[active_idx]
    if active_idx + 1 < len(ORDERED_RANKS):
        next_req, next_name, next_tier, _ = ORDERED_RANKS[active_idx + 1]
        lvls_left = max(0, next_req - level)
        span = max(1, next_req - cur_req)
        progress_pct = min(1.0, max(0.0, (level - cur_req) / float(span)))
    else:
        next_req, next_name, next_tier = cur_req, "MAX RANK", cur_tier
        lvls_left = 0
        progress_pct = 1.0
    return {
        "active_idx": active_idx,
        "req": cur_req,
        "name": cur_name,
        "tier": cur_tier,
        "emblem": cur_emb,
        "next_req": next_req,
        "next_name": next_name,
        "next_tier": next_tier,
        "lvls_left": lvls_left,
        "progress_pct": progress_pct,
    }


def resolve_live_state(today_str: str, first_active_date: str, today_commits: int, today_zombies: int) -> tuple[str, str, str]:
    if today_str < first_active_date:
        return "standby", "SYSTEM STANDBY (UPLINK)", "accent_cyan"
    if today_commits == 0:
        if today_zombies >= 4:
            return "overrun", "BREACH ALERT (HORDE WAVE)", "danger_color"
        return "en_route", "CRITICAL (EN ROUTE)", "danger_color"
    if today_commits < today_zombies:
        return "combat", "BREACHED (ENGAGING)", "warning_color"
    if today_commits >= today_zombies + 3 or today_commits >= 10:
        return "overkill", "OVERKILL (AIR SUPERIORITY)", "accent_cyan"
    return "secure", "SECURE (CLEARED)", "secure_color"


def _render_rank_emblem(emblem_id: str, cx: float, cy: float, color: str) -> str:
    if emblem_id == "chev1":
        return f'<polyline points="{cx-7},{cy+3} {cx},{cy-4} {cx+7},{cy+3}" fill="none" stroke="{color}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" />'
    if emblem_id == "chev2":
        return (
            f'<polyline points="{cx-7},{cy+1} {cx},{cy-6} {cx+7},{cy+1}" fill="none" stroke="{color}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" />'
            f'<polyline points="{cx-7},{cy+6} {cx},{cy-1} {cx+7},{cy+6}" fill="none" stroke="{color}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" />'
        )
    if emblem_id == "compass":
        return (
            f'<circle cx="{cx}" cy="{cy}" r="7.5" fill="none" stroke="{color}" stroke-width="1.5" />'
            f'<polygon points="{cx},{cy-6} {cx+2.5},{cy} {cx},{cy+6} {cx-2.5},{cy}" fill="{color}" />'
        )
    if emblem_id == "shield":
        return (
            f'<path d="M {cx} {cy-8} L {cx+7} {cy-5} L {cx+6} {cy+2} Q {cx} {cy+8} {cx} {cy+8} Q {cx} {cy+8} {cx-6} {cy+2} L {cx-7} {cy-5} Z" '
            f'fill="none" stroke="{color}" stroke-width="1.7" stroke-linejoin="round" />'
            f'<polyline points="{cx-3.5},{cy+1} {cx},{cy-2.5} {cx+3.5},{cy+1}" fill="none" stroke="{color}" stroke-width="1.6" />'
        )
    if emblem_id == "spear":
        return (
            f'<line x1="{cx-6}" y1="{cy+6}" x2="{cx+6}" y2="{cy-6}" stroke="{color}" stroke-width="2" stroke-linecap="round" />'
            f'<line x1="{cx+6}" y1="{cy+6}" x2="{cx-6}" y2="{cy-6}" stroke="{color}" stroke-width="2" stroke-linecap="round" />'
            f'<polygon points="{cx},{cy-8} {cx+3},{cy-4} {cx-3},{cy-4}" fill="{color}" />'
        )
    if emblem_id == "fort":
        return (
            f'<path d="M {cx-7} {cy+7} L {cx-7} {cy-4} L {cx-4} {cy-4} L {cx-4} {cy-1} L {cx-1.5} {cy-1} L {cx-1.5} {cy-5} '
            f'L {cx+1.5} {cy-5} L {cx+1.5} {cy-1} L {cx+4} {cy-1} L {cx+4} {cy-4} L {cx+7} {cy-4} L {cx+7} {cy+7} Z" '
            f'fill="none" stroke="{color}" stroke-width="1.6" stroke-linejoin="round" />'
        )
    if emblem_id == "chev3star":
        return (
            f'<polygon points="{cx},{cy-8} {cx+1.8},{cy-4} {cx+6},{cy-4} {cx+2.6},{cy-1.5} {cx+3.8},{cy+2} {cx},{cy-0.2} {cx-3.8},{cy+2} {cx-2.6},{cy-1.5} {cx-6},{cy-4} {cx-1.8},{cy-4}" fill="{color}" />'
            f'<polyline points="{cx-6},{cy+6} {cx},{cy+2} {cx+6},{cy+6}" fill="none" stroke="{color}" stroke-width="1.8" stroke-linecap="round" />'
        )
    if emblem_id == "star":
        return (
            f'<polygon points="{cx},{cy-8} {cx+2.4},{cy-2.4} {cx+8},{cy-2.4} {cx+3.5},{cy+1.2} {cx+5.2},{cy+7} '
            f'{cx},{cy+3.6} {cx-5.2},{cy+7} {cx-3.5},{cy+1.2} {cx-8},{cy-2.4} {cx-2.4},{cy-2.4}" '
            f'fill="none" stroke="{color}" stroke-width="1.6" stroke-linejoin="round" />'
        )
    if emblem_id == "crosshair":
        return (
            f'<circle cx="{cx}" cy="{cy}" r="6.5" fill="none" stroke="{color}" stroke-width="1.6" />'
            f'<line x1="{cx-9}" y1="{cy}" x2="{cx-3.5}" y2="{cy}" stroke="{color}" stroke-width="1.6" />'
            f'<line x1="{cx+3.5}" y1="{cy}" x2="{cx+9}" y2="{cy}" stroke="{color}" stroke-width="1.6" />'
            f'<line x1="{cx}" y1="{cy-9}" x2="{cx}" y2="{cy-3.5}" stroke="{color}" stroke-width="1.6" />'
            f'<line x1="{cx}" y1="{cy+3.5}" x2="{cx}" y2="{cy+9}" stroke="{color}" stroke-width="1.6" />'
            f'<circle cx="{cx}" cy="{cy}" r="1.8" fill="{color}" />'
        )
    return (
        f'<polygon points="{cx-7.5},{cy+5} {cx-7.5},{cy-4} {cx-3},{cy+0.5} {cx},{cy-6.5} {cx+3},{cy+0.5} {cx+7.5},{cy-4} {cx+7.5},{cy+5}" '
        f'fill="none" stroke="{color}" stroke-width="1.7" stroke-linejoin="round" />'
        f'<line x1="{cx-7.5}" y1="{cy+7.5}" x2="{cx+7.5}" y2="{cy+7.5}" stroke="{color}" stroke-width="1.8" stroke-linecap="round" />'
    )


def _post_graphql(query: str, variables: dict, token: str, timeout: int = 20) -> dict:
    payload = json.dumps({"query": query, "variables": variables}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "github-zombie-graph/2.3",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            status = getattr(resp, "status", 200)
            body = resp.read().decode("utf-8")
    except urllib.error.HTTPError as err:
        detail = err.read().decode("utf-8", errors="replace")[:300]
        raise RuntimeError(f"GitHub GraphQL HTTP {err.code}: {detail}") from err
    except urllib.error.URLError as err:
        raise RuntimeError(f"Network error contacting GitHub GraphQL API: {err}") from err

    if status != 200:
        raise RuntimeError(f"Unexpected HTTP status {status} from GitHub GraphQL API.")
    data = json.loads(body)
    if data.get("errors"):
        raise RuntimeError(f"GitHub GraphQL errors: {data['errors']}")
    return data


def get_github_profile_data(username: str = USERNAME, token: str = TOKEN, timeout: int = 20) -> dict:
    """
    Fetch 1-year calendar + owned repo count + total stars + all-time GitHub commits across all contribution years.
    Uses parameterized GraphQL variables ($login) and at most 2 API calls total.
    """
    if not token:
        raise RuntimeError("GITHUB_TOKEN is missing. Provide a valid token via environment or action input.")
    if not username:
        raise RuntimeError("GITHUB_USERNAME is empty.")

    print(f"[INTEL] Fetching live GitHub profile & contribution telemetry for '{username}'...")
    data = _post_graphql(GRAPHQL_MAIN_QUERY, {"login": username}, token=token, timeout=timeout)
    user_node = (data.get("data") or {}).get("user")
    if not user_node:
        raise RuntimeError(f"GitHub user '{username}' not found in GraphQL response.")

    cc = user_node["contributionsCollection"]
    cal = cc["contributionCalendar"]
    days: list[dict] = []
    for week in cal["weeks"]:
        for day in week["contributionDays"]:
            days.append(day)
    if not days:
        raise RuntimeError("GitHub GraphQL returned zero contribution days.")

    repos_node = user_node.get("repositories") or {}
    total_repos = int(repos_node.get("totalCount", 0))
    total_stars = sum(int((r or {}).get("stargazerCount", 0)) for r in (repos_node.get("nodes") or []))

    # Fetch all-time commits across every active year in ONE aliased GraphQL query
    years = [int(y) for y in (cc.get("contributionYears") or []) if isinstance(y, int) or str(y).isdigit()]
    all_time_commits = int(cal.get("totalContributions", 0))
    if years:
        try:
            year_fields = []
            for yr in sorted(set(years)):
                year_fields.append(
                    f'y{yr}: contributionsCollection(from: "{yr}-01-01T00:00:00Z", to: "{yr}-12-31T23:59:59Z") '
                    f'{{ totalCommitContributions restrictedContributionsCount contributionCalendar {{ totalContributions }} }}'
                )
            all_time_query = f"query ($login: String!) {{ user(login: $login) {{ {' '.join(year_fields)} }} }}"
            yt_data = _post_graphql(all_time_query, {"login": username}, token=token, timeout=timeout)
            yt_user = (yt_data.get("data") or {}).get("user") or {}
            summed = 0
            for yr in sorted(set(years)):
                blk = yt_user.get(f"y{yr}") or {}
                cal_tot = int((blk.get("contributionCalendar") or {}).get("totalContributions", 0))
                comm_tot = int(blk.get("totalCommitContributions", 0)) + int(blk.get("restrictedContributionsCount", 0))
                summed += max(cal_tot, comm_tot)
            if summed > 0:
                all_time_commits = max(all_time_commits, summed)
        except Exception as err:
            print(f"[WARN] Could not aggregate multi-year commits ({err}); using 1-year total.", file=sys.stderr)

    return {
        "days": days,
        "total_repos": total_repos,
        "total_stars": total_stars,
        "all_time_commits": all_time_commits,
        "active_years": len(set(years)) or 1,
    }


def get_contribution_data(username: str = USERNAME, token: str = TOKEN, timeout: int = 20) -> list[dict]:
    """Backward-compatible wrapper returning calendar days."""
    return get_github_profile_data(username=username, token=token, timeout=timeout)["days"]


def _css_vars_block(palette: dict[str, str], status_key: str) -> str:
    status_val = palette[status_key]
    lines = [f"            --{k.replace('_', '-')}: {v};" for k, v in palette.items()]
    lines.append(f"            --status-color: {status_val};")
    return "\n".join(lines)


def get_radar_svg(remaining_zombies: int, x: int, y: int, width: int, height: int) -> str:
    cx = x + 94
    cy = y + 94
    r_outer = 55

    ticks = []
    for deg in range(0, 360, 15):
        rad = math.radians(deg)
        is_major = (deg % 45 == 0)
        r_in = r_outer - (5.5 if is_major else 2.8)
        x1 = cx + r_in * math.cos(rad)
        y1 = cy + r_in * math.sin(rad)
        x2 = cx + r_outer * math.cos(rad)
        y2 = cy + r_outer * math.sin(rad)
        sw = "1.3" if is_major else "0.75"
        ticks.append(
            f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
            f'stroke="var(--radar-tick)" stroke-width="{sw}" />'
        )
    ticks_svg = "\n        ".join(ticks)

    coords = [(-26, -22), (24, 15), (-14, 32), (30, -18), (-34, 12), (10, -34)]
    dots_svg = ""
    for idx in range(min(remaining_zombies, len(coords))):
        dx, dy = coords[idx]
        bx, by = cx + dx, cy + dy
        delay = f"{idx * 0.55:.2f}s"
        dots_svg += f"""
        <g>
            <circle cx="{bx}" cy="{by}" r="3" fill="none" stroke="var(--danger-color)" stroke-width="1.2">
                <animate attributeName="r" values="3;12" dur="2.6s" begin="{delay}" repeatCount="indefinite" />
                <animate attributeName="opacity" values="0.9;0" dur="2.6s" begin="{delay}" repeatCount="indefinite" />
            </circle>
            <circle cx="{bx}" cy="{by}" r="3.2" fill="var(--danger-color)">
                <animate attributeName="opacity" values="0.25;1;0.25" dur="2.6s" begin="{delay}" repeatCount="indefinite" />
            </circle>
        </g>
        """

    tx = x + 170
    threat_label = f"{remaining_zombies} ACTIVE" if remaining_zombies > 0 else "CLEAR"
    threat_class = "text-danger" if remaining_zombies > 0 else "text-neon"
    signal_bars = ""
    for b in range(5):
        bh = 5 + b * 3
        bx_bar = tx + b * 9
        by_bar = y + 142 - bh
        op = "1" if b < 4 else "0.45"
        signal_bars += f'<rect x="{bx_bar}" y="{by_bar}" width="5.5" height="{bh}" rx="1" fill="var(--primary-text)" opacity="{op}" />'

    return f"""
    <rect x="{x}" y="{y}" width="{width}" height="{height}" class="intel-panel" />
    <text x="{x+12}" y="{y+19}" class="text-neon text-micro">LOCAL RADAR [50M]</text>
    <text x="{x+width-12}" y="{y+19}" class="text-dim text-tiny" text-anchor="end">PPI-SCAN</text>
    <line x1="{x+10}" y1="{y+26}" x2="{x+width-10}" y2="{y+26}" stroke="var(--panel-stroke)" stroke-width="0.8" />

    <circle cx="{cx}" cy="{cy}" r="{r_outer}" fill="url(#radarDishGrad)" stroke="var(--radar-tick)" stroke-width="1.4" />
    <circle cx="{cx}" cy="{cy}" r="37" stroke="var(--radar-ring)" stroke-width="0.9" stroke-dasharray="3,2" fill="none" />
    <circle cx="{cx}" cy="{cy}" r="19" stroke="var(--radar-ring)" stroke-width="0.9" fill="none" />
    <line x1="{cx}" y1="{cy-r_outer}" x2="{cx}" y2="{cy+r_outer}" stroke="var(--radar-ring)" stroke-width="0.8" />
    <line x1="{cx-r_outer}" y1="{cy}" x2="{cx+r_outer}" y2="{cy}" stroke="var(--radar-ring)" stroke-width="0.8" />
    {ticks_svg}

    <text x="{cx}" y="{cy-r_outer+11}" class="text-dim text-tiny" text-anchor="middle">N</text>
    <text x="{cx}" y="{cy+r_outer-4}" class="text-dim text-tiny" text-anchor="middle">S</text>
    <text x="{cx-r_outer+6}" y="{cy+3}" class="text-dim text-tiny" text-anchor="middle">W</text>
    <text x="{cx+r_outer-6}" y="{cy+3}" class="text-dim text-tiny" text-anchor="middle">E</text>
    <text x="{cx+20}" y="{cy-2}" class="text-dim text-tiny">20m</text>
    <text x="{cx+38}" y="{cy-2}" class="text-dim text-tiny">40m</text>

    <g>
        <path d="M {cx} {cy} L {cx} {cy-r_outer} A {r_outer} {r_outer} 0 0 1 {cx+r_outer} {cy} Z" fill="url(#radarSweepGrad)" />
        <line x1="{cx}" y1="{cy}" x2="{cx}" y2="{cy-r_outer}" stroke="var(--primary-text)" stroke-width="1.4" opacity="0.9" />
        <animateTransform attributeName="transform" type="rotate" from="0 {cx} {cy}" to="360 {cx} {cy}" dur="3.2s" repeatCount="indefinite" />
    </g>

    <polygon points="{cx},{cy-4} {cx-3.5},{cy+3} {cx+3.5},{cy+3}" fill="var(--primary-text)" />
    {dots_svg}

    <line x1="{x+160}" y1="{y+34}" x2="{x+160}" y2="{y+height-12}" stroke="var(--panel-stroke)" stroke-width="0.8" stroke-dasharray="2,2" />
    <text x="{tx}" y="{y+48}" class="text-dim text-tiny">SECTOR</text>
    <text x="{tx}" y="{y+61}" class="text-neon text-micro">ALPHA-07</text>
    <text x="{tx}" y="{y+82}" class="text-dim text-tiny">THREATS</text>
    <text x="{tx}" y="{y+95}" class="{threat_class} text-micro">{threat_label}</text>
    <text x="{tx}" y="{y+116}" class="text-dim text-tiny">SIGNAL</text>
    {signal_bars}
    """


def get_live_cam_svg(state: str, x: int, y: int, width: int, height: int) -> str:
    vx, vy, vw, vh = x + 10, y + 31, width - 20, height - 41
    cam_labels = {
        "standby":  "CAM-00 // UPLINK",
        "en_route": "CAM-02 // ROAD",
        "overrun":  "CAM-05 // BREACH",
        "combat":   "CAM-04 // PERIMETER",
        "secure":   "CAM-01 // OUTPOST",
        "overkill": "CAM-06 // OVERWATCH",
    }
    cam_label = cam_labels.get(state, "CAM-01 // OUTPOST")
    rec_dot_color = "var(--accent-cyan)" if state in ("standby", "overkill") else "var(--danger-color)"

    b_len = 9
    brackets = f"""
        <path d="M {vx+6} {vy+6+b_len} L {vx+6} {vy+6} L {vx+6+b_len} {vy+6}
                 M {vx+vw-6-b_len} {vy+6} L {vx+vw-6} {vy+6} L {vx+vw-6} {vy+6+b_len}
                 M {vx+6} {vy+vh-6-b_len} L {vx+6} {vy+vh-6} L {vx+6+b_len} {vy+vh-6}
                 M {vx+vw-6-b_len} {vy+vh-6} L {vx+vw-6} {vy+vh-6} L {vx+vw-6} {vy+vh-6-b_len}"
              fill="none" stroke="var(--primary-text)" stroke-width="1.2" opacity="0.72" />
    """

    header = f"""
    <rect x="{x}" y="{y}" width="{width}" height="{height}" class="intel-panel" />
    <circle cx="{x+17}" cy="{y+16}" r="3.6" fill="{rec_dot_color}">
        <animate attributeName="opacity" values="1;0.15;1" dur="1.2s" repeatCount="indefinite" />
    </circle>
    <text x="{x+26}" y="{y+19}" class="text-neon text-micro">LIVE</text>
    <text x="{x+width-12}" y="{y+19}" class="text-dim text-tiny" text-anchor="end">{cam_label}</text>
    <line x1="{x+10}" y1="{y+25}" x2="{x+width-10}" y2="{y+25}" stroke="var(--panel-stroke)" stroke-width="0.8" />
    """

    if state == "standby":
        dcx, dcy = vx + 68, vy + 66
        inner = f"""
        <clipPath id="live_cam_clip"><rect x="{vx}" y="{vy}" width="{vw}" height="{vh}" rx="4" /></clipPath>
        <g clip-path="url(#live_cam_clip)">
            <rect x="{vx}" y="{vy}" width="{vw}" height="{vh}" fill="var(--cam-bg)" />
            <path d="M {vx+12} {vy+vh-26} L {vx+48} {vy+vh-26} L {vx+58} {vy+vh-42} L {vx+68} {vy+vh-14} L {vx+78} {vy+vh-26} L {vx+vw-12} {vy+vh-26}"
                  fill="none" stroke="var(--accent-cyan)" stroke-width="1.5" opacity="0.8">
                <animate attributeName="opacity" values="0.45;1;0.45" dur="2.2s" repeatCount="indefinite" />
            </path>
            <path d="M {dcx-22} {dcy-6} Q {dcx} {dcy+16} {dcx+22} {dcy-6}" fill="none" stroke="var(--accent-cyan)" stroke-width="2.2" />
            <line x1="{dcx}" y1="{dcy+5}" x2="{dcx}" y2="{dcy+22}" stroke="var(--panel-stroke)" stroke-width="2.5" />
            <line x1="{dcx-14}" y1="{dcy+22}" x2="{dcx+14}" y2="{dcy+22}" stroke="var(--panel-stroke)" stroke-width="2.2" />
            <line x1="{dcx}" y1="{dcy+4}" x2="{dcx}" y2="{dcy-14}" stroke="var(--accent-cyan)" stroke-width="1.4" />
            <circle cx="{dcx}" cy="{dcy-15}" r="2.5" fill="var(--accent-cyan)" />
            <circle cx="{dcx}" cy="{dcy-15}" r="6" fill="none" stroke="var(--accent-cyan)" stroke-width="1">
                <animate attributeName="r" values="5;24" dur="2.6s" repeatCount="indefinite" />
                <animate attributeName="opacity" values="0.9;0" dur="2.6s" repeatCount="indefinite" />
            </circle>
            <rect x="{vx+122}" y="{vy+26}" width="108" height="36" rx="3" fill="var(--cyan-bg)" stroke="var(--accent-cyan)" stroke-width="1.1" />
            <text x="{vx+176}" y="{vy+42}" class="text-cyan text-micro" text-anchor="middle">UPLINK READY</text>
            <text x="{vx+176}" y="{vy+54}" class="text-dim text-tiny" text-anchor="middle">AWAITING SIGNAL</text>
            {brackets}
        </g>
        <rect x="{vx}" y="{vy}" width="{vw}" height="{vh}" fill="none" stroke="var(--panel-stroke)" stroke-width="1" rx="4" />
        """
    elif state == "overrun":
        inner = f"""
        <clipPath id="live_cam_clip"><rect x="{vx}" y="{vy}" width="{vw}" height="{vh}" rx="4" /></clipPath>
        <g clip-path="url(#live_cam_clip)">
            <rect x="{vx}" y="{vy}" width="{vw}" height="{vh}" fill="var(--cam-bg)" />
            <rect x="{vx}" y="{vy}" width="{vw}" height="{vh}" fill="var(--danger-bg)">
                <animate attributeName="opacity" values="0.2;0.75;0.2" dur="1.1s" repeatCount="indefinite" />
            </rect>
            <line x1="{vx}" y1="{vy+6}" x2="{vx+vw}" y2="{vy+6}" stroke="var(--danger-color)" stroke-width="4" stroke-dasharray="10,8">
                <animate attributeName="stroke-dashoffset" from="18" to="0" dur="0.5s" repeatCount="indefinite" />
            </line>
            <line x1="{vx}" y1="{vy+vh-6}" x2="{vx+vw}" y2="{vy+vh-6}" stroke="var(--danger-color)" stroke-width="4" stroke-dasharray="10,8">
                <animate attributeName="stroke-dashoffset" from="0" to="18" dur="0.5s" repeatCount="indefinite" />
            </line>
            <path d="M {vx+34} {vy+22} L {vx+38} {vy+48} L {vx+28} {vy+62} L {vx+42} {vy+82} L {vx+34} {vy+vh-16}"
                  fill="none" stroke="var(--warning-color)" stroke-width="2.4" />
            <g>
                <animateTransform attributeName="transform" type="translate" values="36,0; -14,0; 36,0" dur="2.6s" repeatCount="indefinite" />
                <circle cx="{vx+135}" cy="{vy+58}" r="7" fill="var(--danger-color)" />
                <path d="M {vx+125} {vy+92} Q {vx+135} {vy+66} {vx+145} {vy+92} Z" fill="var(--danger-dark)" stroke="var(--danger-color)" stroke-width="1" />
                <circle cx="{vx+165}" cy="{vy+62}" r="6.5" fill="var(--danger-color)" opacity="0.9" />
                <path d="M {vx+156} {vy+94} Q {vx+165} {vy+70} {vx+174} {vy+94} Z" fill="var(--danger-dark)" stroke="var(--danger-color)" stroke-width="1" />
                <circle cx="{vx+192}" cy="{vy+56}" r="7.5" fill="var(--warning-color)" opacity="0.85" />
                <path d="M {vx+182} {vy+92} Q {vx+192} {vy+65} {vx+202} {vy+92} Z" fill="var(--danger-dark)" stroke="var(--warning-color)" stroke-width="1" />
            </g>
            <rect x="{vx+54}" y="{vy+18}" width="136" height="22" rx="3" fill="var(--panel-color)" stroke="var(--danger-color)" stroke-width="1.3" />
            <text x="{vx+122}" y="{vy+32}" class="text-danger text-micro" text-anchor="middle">! HORDE BREACH !</text>
            {brackets}
        </g>
        <rect x="{vx}" y="{vy}" width="{vw}" height="{vh}" fill="none" stroke="var(--danger-color)" stroke-width="1.2" rx="4" />
        """
    elif state == "en_route":
        wcx = vx + vw * 0.48
        wcy = vy + 16
        inner = f"""
        <clipPath id="live_cam_clip"><rect x="{vx}" y="{vy}" width="{vw}" height="{vh}" rx="4" /></clipPath>
        <g clip-path="url(#live_cam_clip)">
            <rect x="{vx}" y="{vy}" width="{vw}" height="{vh}" fill="var(--panel-dark)" />
            <line x1="{vx}" y1="{vy+36}" x2="{vx+vw}" y2="{vy+36}" stroke="var(--grid-stroke)" stroke-width="1" stroke-dasharray="14,18">
                <animate attributeName="stroke-dashoffset" from="32" to="0" dur="0.3s" repeatCount="indefinite" />
            </line>
            <line x1="{vx}" y1="{vy+62}" x2="{vx+vw}" y2="{vy+62}" stroke="var(--grid-stroke)" stroke-width="1" stroke-dasharray="22,16">
                <animate attributeName="stroke-dashoffset" from="38" to="0" dur="0.22s" repeatCount="indefinite" />
            </line>
            <rect x="{vx}" y="{vy+vh-22}" width="{vw}" height="22" fill="var(--cam-bg)" />
            <line x1="{vx}" y1="{vy+vh-22}" x2="{vx+vw}" y2="{vy+vh-22}" stroke="var(--panel-stroke)" stroke-width="1.2" />
            <line x1="{vx}" y1="{vy+vh-10}" x2="{vx+vw}" y2="{vy+vh-10}" stroke="var(--tire-stripe)" stroke-dasharray="28,20" stroke-width="3">
                <animate attributeName="stroke-dashoffset" from="48" to="0" dur="0.16s" repeatCount="indefinite" />
            </line>
            <g>
                <animateTransform attributeName="transform" type="translate" values="0,0; 0,3; 0,-1; 0,0" dur="0.28s" repeatCount="indefinite" />
                <path d="M {wcx-80} {vy} Q {wcx} {vy+46} {wcx+80} {vy}" fill="none" stroke="var(--panel-stroke)" stroke-width="3" />
                <g>
                    <animateTransform attributeName="transform" type="rotate" from="0 {wcx} {wcy+30}" to="360 {wcx} {wcy+30}" dur="0.7s" repeatCount="indefinite" />
                    <circle cx="{wcx}" cy="{wcy+30}" r="50" fill="var(--panel-dark)" stroke="var(--grid-stroke)" stroke-width="7" />
                    <circle cx="{wcx}" cy="{wcy+30}" r="47" fill="none" stroke="var(--tire-hub2)" stroke-width="7" stroke-dasharray="10,7" />
                    <circle cx="{wcx}" cy="{wcy+30}" r="30" fill="var(--tire-hub)" stroke="var(--panel-stroke)" stroke-width="2" />
                    <line x1="{wcx}" y1="{wcy}" x2="{wcx}" y2="{wcy+60}" stroke="var(--tire-hub2)" stroke-width="5" />
                    <line x1="{wcx-30}" y1="{wcy+30}" x2="{wcx+30}" y2="{wcy+30}" stroke="var(--tire-hub2)" stroke-width="5" />
                    <line x1="{wcx-21}" y1="{wcy+9}" x2="{wcx+21}" y2="{wcy+51}" stroke="var(--tire-hub2)" stroke-width="4" />
                    <line x1="{wcx-21}" y1="{wcy+51}" x2="{wcx+21}" y2="{wcy+9}" stroke="var(--tire-hub2)" stroke-width="4" />
                    <circle cx="{wcx}" cy="{wcy+30}" r="10" fill="var(--tire-hub2)" stroke="var(--primary-text)" stroke-width="1" />
                </g>
            </g>
            <circle cx="{wcx-44}" cy="{vy+vh-20}" r="2.2" fill="var(--warning-color)">
                <animate attributeName="cx" values="{wcx-38};{vx+12}" dur="0.45s" repeatCount="indefinite" />
                <animate attributeName="cy" values="{vy+vh-20};{vy+vh-40}" dur="0.45s" repeatCount="indefinite" />
                <animate attributeName="opacity" values="0.9;0" dur="0.45s" repeatCount="indefinite" />
            </circle>
            {brackets}
            <rect x="{vx+10}" y="{vy+10}" width="88" height="16" rx="2" fill="var(--panel-color)" stroke="var(--danger-color)" stroke-width="0.9" />
            <text x="{vx+54}" y="{vy+21}" class="text-danger text-tiny" text-anchor="middle">SQUAD EN ROUTE</text>
            <text x="{vx+vw-12}" y="{vy+21}" class="text-warning text-tiny" text-anchor="end">64 KM/H</text>
        </g>
        <rect x="{vx}" y="{vy}" width="{vw}" height="{vh}" fill="none" stroke="var(--panel-stroke)" stroke-width="1" rx="4" />
        """
    elif state == "combat":
        scx = vx + vw / 2
        scy = vy + vh / 2
        inner = f"""
        <clipPath id="live_cam_clip"><rect x="{vx}" y="{vy}" width="{vw}" height="{vh}" rx="4" /></clipPath>
        <g clip-path="url(#live_cam_clip)">
            <rect x="{vx}" y="{vy}" width="{vw}" height="{vh}" fill="var(--cam-bg)" />
            <line x1="{vx}" y1="{scy}" x2="{vx+vw}" y2="{scy}" stroke="var(--grid-stroke)" stroke-width="0.8" />
            <line x1="{scx}" y1="{vy}" x2="{scx}" y2="{vy+vh}" stroke="var(--grid-stroke)" stroke-width="0.8" />
            <g opacity="0.9">
                <animateTransform attributeName="transform" type="translate" values="84,4; 20,-2; -34,4" dur="4.2s" repeatCount="indefinite" />
                <animate attributeName="opacity" values="0.95;0.95;0.1;0" keyTimes="0;0.74;0.84;1" dur="4.2s" repeatCount="indefinite" />
                <circle cx="{scx}" cy="{scy-8}" r="7.5" fill="var(--danger-color)" />
                <path d="M {scx-11} {scy+18} Q {scx-9} {scy+1} {scx} {scy+1} Q {scx+9} {scy+1} {scx+11} {scy+18} Z" fill="var(--danger-dark)" stroke="var(--danger-color)" stroke-width="1" />
                <line x1="{scx-6}" y1="{scy+5}" x2="{scx-16}" y2="{scy+2}" stroke="var(--danger-color)" stroke-width="2.2" stroke-linecap="round" />
            </g>
            <g opacity="0.75">
                <animateTransform attributeName="transform" type="translate" values="102,16; 32,12; -18,16" dur="5.2s" repeatCount="indefinite" />
                <animate attributeName="opacity" values="0.85;0.85;0.1;0" keyTimes="0;0.78;0.88;1" dur="5.2s" repeatCount="indefinite" />
                <circle cx="{scx}" cy="{scy-6}" r="6" fill="var(--warning-color)" />
                <path d="M {scx-9} {scy+15} Q {scx} {scy+1} {scx+9} {scy+15} Z" fill="var(--danger-dark)" stroke="var(--warning-color)" stroke-width="0.9" />
            </g>
            <g stroke="var(--crosshair)" stroke-width="1.2">
                <animateTransform attributeName="transform" type="translate" values="0,0; 20,5; -16,-6; 0,0" dur="3.6s" repeatCount="indefinite" />
                <circle cx="{scx}" cy="{scy}" r="33" fill="var(--crosshair-bg)" />
                <circle cx="{scx}" cy="{scy}" r="17" fill="none" stroke-dasharray="4,3" />
                <line x1="{scx-44}" y1="{scy}" x2="{scx-9}" y2="{scy}" />
                <line x1="{scx+9}" y1="{scy}" x2="{scx+44}" y2="{scy}" />
                <line x1="{scx}" y1="{scy-40}" x2="{scx}" y2="{scy-9}" />
                <line x1="{scx}" y1="{scy+9}" x2="{scx}" y2="{scy+40}" />
                <circle cx="{scx}" cy="{scy}" r="2.6" fill="var(--danger-color)" stroke="none">
                    <animate attributeName="opacity" values="1;0.15;1" dur="0.45s" repeatCount="indefinite" />
                </circle>
            </g>
            {brackets}
            <rect x="{vx+10}" y="{vy+10}" width="78" height="16" rx="2" fill="var(--panel-color)" stroke="var(--warning-color)" stroke-width="0.9" />
            <text x="{vx+49}" y="{vy+21}" class="text-warning text-tiny" text-anchor="middle">TARGET LOCK</text>
            <text x="{vx+vw-12}" y="{vy+vh-10}" class="text-danger text-tiny" text-anchor="end">ENGAGING</text>
        </g>
        <rect x="{vx}" y="{vy}" width="{vw}" height="{vh}" fill="none" stroke="var(--panel-stroke)" stroke-width="1" rx="4" />
        """
    elif state == "overkill":
        inner = f"""
        <clipPath id="live_cam_clip"><rect x="{vx}" y="{vy}" width="{vw}" height="{vh}" rx="4" /></clipPath>
        <g clip-path="url(#live_cam_clip)">
            <rect x="{vx}" y="{vy}" width="{vw}" height="{vh}" fill="var(--cam-secure-bg)" />
            <path d="M {vx} {vy+26} L {vx+vw} {vy+26} M {vx} {vy+54} L {vx+vw} {vy+54} M {vx} {vy+82} L {vx+vw} {vy+82} M {vx} {vy+106} L {vx+vw} {vy+106}
                     M {vx+42} {vy} L {vx+24} {vy+vh} M {vx+88} {vy} L {vx+80} {vy+vh} M {vx+134} {vy} L {vx+142} {vy+vh} M {vx+180} {vy} L {vx+198} {vy+vh} M {vx+222} {vy} L {vx+240} {vy+vh}"
                  stroke="var(--grid-stroke)" stroke-width="0.85" />
            <g>
                <circle cx="{vx+54}" cy="{vy+78}" r="4" fill="none" stroke="var(--accent-cyan)" stroke-width="1.2">
                    <animate attributeName="r" values="4;22" dur="2.4s" repeatCount="indefinite" />
                    <animate attributeName="opacity" values="0.9;0" dur="2.4s" repeatCount="indefinite" />
                </circle>
                <path d="M {vx+50} {vy+74} L {vx+58} {vy+82} M {vx+58} {vy+74} L {vx+50} {vy+82}" stroke="var(--primary-text)" stroke-width="1.4" />
            </g>
            <g>
                <circle cx="{vx+190}" cy="{vy+52}" r="4" fill="none" stroke="var(--primary-text)" stroke-width="1.2">
                    <animate attributeName="r" values="4;20" dur="2.4s" begin="1.2s" repeatCount="indefinite" />
                    <animate attributeName="opacity" values="0.85;0" dur="2.4s" begin="1.2s" repeatCount="indefinite" />
                </circle>
                <path d="M {vx+186} {vy+48} L {vx+194} {vy+56} M {vx+194} {vy+48} L {vx+186} {vy+56}" stroke="var(--primary-text)" stroke-width="1.4" />
            </g>
            <g>
                <animateTransform attributeName="transform" type="translate" values="-28,12; 14,-8; 56,8; 14,-4; -28,12" dur="6.5s" repeatCount="indefinite" />
                <polygon points="{vx+115},{vy+42} {vx+88},{vy+96} {vx+142},{vy+96}" fill="var(--cyan-bg)" opacity="0.65" />
                <path d="M {vx+115} {vy+26} L {vx+120} {vy+38} L {vx+146} {vy+43} L {vx+146} {vy+47} L {vx+119} {vy+46} L {vx+117} {vy+56} L {vx+124} {vy+60} L {vx+115} {vy+58} L {vx+106} {vy+60} L {vx+113} {vy+56} L {vx+111} {vy+46} L {vx+84} {vy+47} L {vx+84} {vy+43} L {vx+110} {vy+38} Z"
                      fill="var(--accent-cyan)" stroke="var(--panel-dark)" stroke-width="0.9" />
                <circle cx="{vx+115}" cy="{vy+42}" r="2.2" fill="var(--primary-text)">
                    <animate attributeName="opacity" values="1;0.2;1" dur="0.7s" repeatCount="indefinite" />
                </circle>
            </g>
            <rect x="{vx+10}" y="{vy+10}" width="114" height="22" rx="3" fill="var(--cyan-bg)" stroke="var(--accent-cyan)" stroke-width="1.1" />
            <text x="{vx+67}" y="{vy+24}" class="text-cyan text-tiny" text-anchor="middle">UAV OVERWATCH // MAX</text>
            <rect x="{vx+vw-106}" y="{vy+vh-28}" width="96" height="18" rx="2" fill="var(--secure-bg)" stroke="var(--secure-color)" stroke-width="1" />
            <text x="{vx+vw-58}" y="{vy+vh-16}" class="text-neon text-tiny" text-anchor="middle">AIR SUPERIORITY</text>
            {brackets}
        </g>
        <rect x="{vx}" y="{vy}" width="{vw}" height="{vh}" fill="none" stroke="var(--accent-cyan)" stroke-width="1" rx="4" />
        """
    else:
        inner = f"""
        <clipPath id="live_cam_clip"><rect x="{vx}" y="{vy}" width="{vw}" height="{vh}" rx="4" /></clipPath>
        <g clip-path="url(#live_cam_clip)">
            <rect x="{vx}" y="{vy}" width="{vw}" height="{vh}" fill="var(--cam-secure-bg)" />
            <path d="M {vx} {vy+28} L {vx+vw} {vy+28} M {vx} {vy+56} L {vx+vw} {vy+56} M {vx} {vy+84} L {vx+vw} {vy+84} M {vx} {vy+110} L {vx+vw} {vy+110}
                     M {vx+40} {vy} L {vx+40} {vy+vh} M {vx+80} {vy} L {vx+80} {vy+vh} M {vx+120} {vy} L {vx+120} {vy+vh} M {vx+160} {vy} L {vx+160} {vy+vh} M {vx+200} {vy} L {vx+200} {vy+vh}"
                  stroke="var(--grid-stroke)" stroke-width="0.8" />
            <rect x="{vx+16}" y="{vy+15}" width="46" height="27" rx="2" fill="var(--tire-hub)" stroke="var(--panel-stroke)" stroke-width="1" />
            <rect x="{vx+74}" y="{vy+15}" width="62" height="27" rx="2" fill="var(--panel-dark)" stroke="var(--panel-stroke)" stroke-width="1" />
            <rect x="{vx+148}" y="{vy+15}" width="80" height="27" rx="2" fill="var(--tire-hub)" stroke="var(--panel-stroke)" stroke-width="1" />
            <rect x="{vx+16}" y="{vy+52}" width="46" height="48" rx="2" fill="var(--panel-dark)" stroke="var(--panel-stroke)" stroke-width="1" />
            <rect x="{vx+74}" y="{vy+52}" width="44" height="22" rx="2" fill="var(--tire-hub)" stroke="var(--panel-stroke)" stroke-width="1" />
            <circle cx="{vx+39}" cy="{vy+28}" r="2.5" fill="var(--secure-color)" />
            <circle cx="{vx+39}" cy="{vy+28}" r="3" fill="none" stroke="var(--secure-color)" stroke-width="1">
                <animate attributeName="r" values="3;16" dur="2.8s" repeatCount="indefinite" />
                <animate attributeName="opacity" values="0.8;0" dur="2.8s" repeatCount="indefinite" />
            </circle>
            <circle cx="{vx+210}" cy="{vy+28}" r="2.5" fill="var(--secure-color)" />
            <circle cx="{vx+210}" cy="{vy+28}" r="3" fill="none" stroke="var(--secure-color)" stroke-width="1">
                <animate attributeName="r" values="3;16" dur="2.8s" begin="1.4s" repeatCount="indefinite" />
                <animate attributeName="opacity" values="0.8;0" dur="2.8s" begin="1.4s" repeatCount="indefinite" />
            </circle>
            <rect x="{vx+126}" y="{vy+66}" width="104" height="34" rx="3" fill="var(--secure-bg)" stroke="var(--secure-color)" stroke-width="1.2" />
            <circle cx="{vx+140}" cy="{vy+80}" r="3.2" fill="var(--secure-color)">
                <animate attributeName="opacity" values="1;0.2;1" dur="1.4s" repeatCount="indefinite" />
            </circle>
            <text x="{vx+182}" y="{vy+83}" class="text-neon text-micro" text-anchor="middle">SAFE ZONE</text>
            <text x="{vx+178}" y="{vy+94}" class="text-dim text-tiny" text-anchor="middle">PERIMETER LOCKED</text>
            <rect x="{vx-24}" y="{vy}" width="24" height="{vh}" fill="url(#lidarBeamGrad)">
                <animate attributeName="x" values="{vx-24};{vx+vw};{vx-24}" dur="4.6s" repeatCount="indefinite" />
            </rect>
            {brackets}
        </g>
        <rect x="{vx}" y="{vy}" width="{vw}" height="{vh}" fill="none" stroke="var(--panel-stroke)" stroke-width="1" rx="4" />
        """

    return header + inner


def get_command_telemetry_svg(stats: dict, y_top: int = 736) -> str:
    """
    Bottom extended animated telemetry deck (exact x=25..955, y=y_top..y_top+216):
      - Left panel  (x=25..479, w=454, h=216): Animated Monthly Commit Bar Chart + Glowing Avg Line + Sweep Scanner
      - Right panel (x=493..955, w=462, h=216): 3 Animated Radial Orbital Gauges (Monthly Avg, Total GitHub Commits, Total Repos)
                                                + Survival Rate, Best Streak, and Stars telemetry bar.
    """
    month_days = stats["month_days"]
    month_label = html.escape(stats["month_label"])
    month_avg = stats["month_avg"]
    month_total = stats["month_total"]
    month_peak = stats["month_peak"]
    all_time_commits = stats["all_time_commits"]
    total_repos = stats["total_repos"]
    total_stars = stats["total_stars"]
    best_streak = stats["best_streak"]
    win_rate = stats["win_rate"]

    # --- SECTION HEADER ---
    header = (
        f'<text x="25" y="{y_top - 10}" class="text-neon text-medal">COMMAND TELEMETRY [LIVE GITHUB ANALYTICS]</text>\n'
        f'<text x="955" y="{y_top - 10}" class="text-cyan text-medal" text-anchor="end">'
        f'{month_label} &#8226; AVG {month_avg:.2f} COMMITS/DAY</text>\n'
    )

    # --- LEFT PANEL: ANIMATED MONTHLY COMMIT BAR CHART ---
    lx, ly, lw, lh = 25, y_top, 454, 216
    cx0, cy0, cw, ch = lx + 34, ly + 46, lw - 50, 128
    max_val = max(4, month_peak, int(math.ceil(month_avg * 1.4)))

    # Horizontal gridlines + Y labels
    grid_lines = []
    for step in range(4):
        frac = step / 3.0
        gy = cy0 + ch - (frac * ch)
        val = int(round(frac * max_val))
        grid_lines.append(
            f'<line x1="{cx0}" y1="{gy:.1f}" x2="{cx0 + cw}" y2="{gy:.1f}" stroke="var(--grid-stroke)" stroke-width="0.8" stroke-dasharray="3,3" />'
            f'<text x="{cx0 - 6}" y="{gy + 3:.1f}" class="text-dim text-tiny" text-anchor="end">{val}</text>'
        )

    # Animated bars for each elapsed day of the current month
    n_bars = max(1, len(month_days))
    slot_w = cw / float(n_bars)
    bar_w = max(4.0, min(14.0, slot_w * 0.68))
    bars_svg = []
    x_labels = []
    for idx, d in enumerate(month_days):
        cnt = int(d["contributionCount"])
        bx = cx0 + idx * slot_w + (slot_w - bar_w) / 2.0
        target_h = max(2.0, (cnt / float(max_val)) * ch) if cnt > 0 else 2.0
        by = cy0 + ch - target_h
        is_above = cnt >= month_avg and cnt > 0
        bar_col = "var(--primary-text)" if is_above else ("var(--accent-cyan)" if cnt > 0 else "var(--bar-empty)")
        delay = f"{min(1.5, idx * 0.045):.2f}s"
        bars_svg.append(
            f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bar_w:.1f}" height="{target_h:.1f}" rx="1.5" fill="{bar_col}" opacity="0.92">'
            f'<animate attributeName="height" from="2" to="{target_h:.1f}" dur="0.75s" begin="{delay}" fill="freeze" />'
            f'<animate attributeName="y" from="{cy0 + ch - 2:.1f}" to="{by:.1f}" dur="0.75s" begin="{delay}" fill="freeze" />'
            f'</rect>'
        )
        # X-axis day ticks (first, every 5th, last)
        day_num = d["date"][-2:]
        if idx == 0 or idx == n_bars - 1 or (int(day_num) % 5 == 0):
            x_labels.append(
                f'<text x="{bx + bar_w / 2:.1f}" y="{cy0 + ch + 14}" class="text-dim text-tiny" text-anchor="middle">{day_num}</text>'
            )

    # Animated glowing horizontal AVERAGE line
    avg_y = cy0 + ch - min(ch, (month_avg / float(max_val)) * ch)
    avg_line_svg = f"""
        <line x1="{cx0}" y1="{avg_y:.1f}" x2="{cx0 + cw}" y2="{avg_y:.1f}" stroke="var(--accent-amber)" stroke-width="1.4" stroke-dasharray="5,3">
            <animate attributeName="stroke-dashoffset" from="16" to="0" dur="1.6s" repeatCount="indefinite" />
        </line>
        <circle cx="{cx0 + cw}" cy="{avg_y:.1f}" r="3.2" fill="var(--accent-amber)">
            <animate attributeName="opacity" values="1;0.3;1" dur="1.4s" repeatCount="indefinite" />
        </circle>
        <rect x="{cx0 + cw - 76}" y="{max(cy0 + 2, avg_y - 17):.1f}" width="74" height="14" rx="2" fill="var(--panel-color)" stroke="var(--accent-amber)" stroke-width="0.9" />
        <text x="{cx0 + cw - 39}" y="{max(cy0 + 12, avg_y - 7):.1f}" class="text-amber text-tiny" text-anchor="middle">AVG {month_avg:.1f}/DAY</text>
    """

    # Subtle animated telemetry scanline sweeping horizontally over the chart
    scan_svg = f"""
        <clipPath id="month_chart_clip"><rect x="{cx0}" y="{cy0}" width="{cw}" height="{ch}" /></clipPath>
        <g clip-path="url(#month_chart_clip)">
            <rect x="{cx0 - 28}" y="{cy0}" width="28" height="{ch}" fill="url(#lidarBeamGrad)" opacity="0.45">
                <animate attributeName="x" values="{cx0 - 28};{cx0 + cw + 12};{cx0 - 28}" dur="5.8s" repeatCount="indefinite" />
            </rect>
        </g>
    """

    left_panel = f"""
    <rect x="{lx}" y="{ly}" width="{lw}" height="{lh}" class="intel-panel" />
    <text x="{lx + 14}" y="{ly + 21}" class="text-neon text-micro">MONTHLY COMMIT TELEMETRY ({month_label})</text>
    <text x="{lx + lw - 14}" y="{ly + 21}" class="text-dim text-tiny" text-anchor="end">SUM: {month_total} &#8226; PEAK: {month_peak}</text>
    <line x1="{lx + 12}" y1="{ly + 29}" x2="{lx + lw - 12}" y2="{ly + 29}" stroke="var(--panel-stroke)" stroke-width="0.8" />
    {''.join(grid_lines)}
    {''.join(bars_svg)}
    {scan_svg}
    {avg_line_svg}
    <line x1="{cx0}" y1="{cy0 + ch}" x2="{cx0 + cw}" y2="{cy0 + ch}" stroke="var(--panel-stroke)" stroke-width="1" />
    {''.join(x_labels)}
    <text x="{lx + 14}" y="{ly + lh - 10}" class="text-dim text-tiny">DAYS ELAPSED: {n_bars} &#8226; GREEN = ABOVE AVG &#8226; CYAN = ACTIVE</text>
    """

    # --- RIGHT PANEL: 3 ANIMATED RADIAL ORBITAL GAUGES + GLOBAL KPI STRIP ---
    rx, ry, rw, rh = 493, y_top, 462, 216
    r_g = 36
    circ = 2.0 * math.pi * r_g

    # Normalized fill ratios for visual gauge arcs (always clearly visible between 18% and 95%)
    avg_ratio = min(0.95, max(0.18, month_avg / 5.0))
    commit_ratio = min(0.96, max(0.22, math.log10(max(10, all_time_commits)) / 4.0))
    repo_ratio = min(0.95, max(0.18, total_repos / 40.0))

    gauges = [
        {
            "cx": rx + 82,
            "cy": ry + 92,
            "ratio": avg_ratio,
            "color": "var(--accent-amber)",
            "text_cls": "text-amber",
            "val": f"{month_avg:.1f}",
            "unit": "/DAY",
            "title": "MONTH AVG",
            "sub": f"{month_total} THIS MO",
            "dur": "3.6s",
        },
        {
            "cx": rx + 231,
            "cy": ry + 92,
            "ratio": commit_ratio,
            "color": "var(--primary-text)",
            "text_cls": "text-neon",
            "val": _format_compact(all_time_commits),
            "unit": "ALL-TIME",
            "title": "TOTAL COMMITS",
            "sub": f"{stats['active_years']}Y ARCHIVE",
            "dur": "4.2s",
        },
        {
            "cx": rx + 380,
            "cy": ry + 92,
            "ratio": repo_ratio,
            "color": "var(--accent-cyan)",
            "text_cls": "text-cyan",
            "val": str(total_repos),
            "unit": "REPOS",
            "title": "TOTAL REPOS",
            "sub": f"{total_stars} STARS",
            "dur": "4.8s",
        },
    ]

    gauges_svg = []
    for g in gauges:
        gcx, gcy = g["cx"], g["cy"]
        target_off = circ * (1.0 - g["ratio"])
        gauges_svg.append(f"""
        <g>
            <!-- Outer rotating dashed tactical ring -->
            <circle cx="{gcx}" cy="{gcy}" r="{r_g + 7}" fill="none" stroke="{g['color']}" stroke-width="0.9" stroke-dasharray="4,5" opacity="0.45">
                <animateTransform attributeName="transform" type="rotate" from="0 {gcx} {gcy}" to="360 {gcx} {gcy}" dur="18s" repeatCount="indefinite" />
            </circle>
            <!-- Gauge track -->
            <circle cx="{gcx}" cy="{gcy}" r="{r_g}" fill="var(--panel-dark)" stroke="var(--gauge-track)" stroke-width="6.5" />
            <!-- Animated progress arc -->
            <circle cx="{gcx}" cy="{gcy}" r="{r_g}" fill="none" stroke="{g['color']}" stroke-width="6.5" stroke-linecap="round"
                    stroke-dasharray="{circ:.1f}" stroke-dashoffset="{target_off:.1f}"
                    transform="rotate(-90 {gcx} {gcy})">
                <animate attributeName="stroke-dashoffset" from="{circ:.1f}" to="{target_off:.1f}" dur="1.15s" fill="freeze" />
            </circle>
            <!-- Center readout -->
            <text x="{gcx}" y="{gcy + 2}" class="{g['text_cls']} text-gauge" text-anchor="middle">{html.escape(g['val'])}</text>
            <text x="{gcx}" y="{gcy + 14}" class="text-dim text-tiny" text-anchor="middle">{html.escape(g['unit'])}</text>
            <!-- Label below gauge -->
            <text x="{gcx}" y="{gcy + r_g + 21}" class="{g['text_cls']} text-micro" text-anchor="middle">{html.escape(g['title'])}</text>
            <text x="{gcx}" y="{gcy + r_g + 33}" class="text-dim text-tiny" text-anchor="middle">{html.escape(g['sub'])}</text>
        </g>
        """)

    # Bottom 3 compact tactical KPI mini-badges inside Right Panel
    kpis = [
        ("BEST STREAK", f"{best_streak} DAYS", "text-neon"),
        ("DEFENSE WIN RATE", f"{win_rate:.1f}%", "text-cyan"),
        ("TOTAL STARS", f"{total_stars} &#9733;", "text-amber"),
    ]
    kpi_svg = []
    kw = 140
    kgap = 9
    for idx, (k_lbl, k_val, k_cls) in enumerate(kpis):
        kx = rx + 12 + idx * (kw + kgap)
        ky = ry + 174
        kpi_svg.append(
            f'<rect x="{kx}" y="{ky}" width="{kw}" height="30" rx="3" fill="var(--panel-dark)" stroke="var(--panel-stroke)" stroke-width="0.9" />'
            f'<text x="{kx + 8}" y="{ky + 12}" class="text-dim text-tiny">{k_lbl}</text>'
            f'<text x="{kx + 8}" y="{ky + 25}" class="{k_cls} text-micro">{k_val}</text>'
        )

    right_panel = f"""
    <rect x="{rx}" y="{ry}" width="{rw}" height="{rh}" class="intel-panel" />
    <text x="{rx + 14}" y="{ry + 21}" class="text-neon text-micro">GLOBAL GITHUB COMMAND METRICS</text>
    <text x="{rx + rw - 14}" y="{ry + 21}" class="text-dim text-tiny" text-anchor="end">LIVE SYNC</text>
    <line x1="{rx + 12}" y1="{ry + 29}" x2="{rx + rw - 12}" y2="{ry + 29}" stroke="var(--panel-stroke)" stroke-width="0.8" />
    {''.join(gauges_svg)}
    {''.join(kpi_svg)}
    """

    return header + left_panel + right_panel


def build_pipboy_svg(
    days: list[dict],
    level: int,
    xp_current: int,
    xp_needed: int,
    survived: int,
    invaded: int,
    survival_day: int,
    total_commits: int,
    first_active_date: str,
    today_str: str,
    *,
    mode: str = "auto",
    username: str = USERNAME,
    difficulty: str = DIFFICULTY,
    telemetry: dict | None = None,
) -> str:
    """
    Build extended responsive, pixel-aligned Classic Zombie Survival SVG (980x978, x=25..955 across every section).
    """
    svg_width = 980
    svg_height = 978

    day_map = {d["date"]: d["contributionCount"] for d in days}
    today_commits = day_map.get(today_str, 0)
    today_zombies = get_zombie_count_for_date(today_str, difficulty=difficulty) if today_str >= first_active_date else 0
    remaining_zombies = 0 if today_str < first_active_date else max(0, today_zombies - today_commits)

    cam_state, today_status, status_key = resolve_live_state(
        today_str, first_active_date, today_commits, today_zombies
    )
    current_msgs = MSG_BY_STATE.get(cam_state, MSG_BY_STATE["secure"])
    rank_info = resolve_rank_info(level)

    safe_user = html.escape(username.upper())
    safe_rank = html.escape(rank_info["name"])
    safe_status = html.escape(today_status)
    safe_diff = html.escape(difficulty.upper())

    if mode == "light":
        theme_css = f"        :root {{\n{_css_vars_block(CLASSIC_LIGHT, status_key)}\n        }}"
    elif mode == "dark":
        theme_css = f"        :root {{\n{_css_vars_block(CLASSIC_DARK, status_key)}\n        }}"
    else:
        theme_css = (
            f"        :root {{\n{_css_vars_block(CLASSIC_DARK, status_key)}\n        }}\n"
            f"        @media (prefers-color-scheme: light) {{\n"
            f"            :root {{\n{_css_vars_block(CLASSIC_LIGHT, status_key)}\n            }}\n"
            f"        }}"
        )

    svg_content = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {svg_width} {svg_height}" width="100%" role="img" aria-label="{safe_user} Survival System">
    <defs>
        <radialGradient id="radarDishGrad" cx="50%" cy="50%" r="50%">
            <stop offset="0%" stop-color="var(--secure-color)" stop-opacity="0.14" />
            <stop offset="70%" stop-color="var(--panel-dark)" stop-opacity="0.92" />
            <stop offset="100%" stop-color="var(--panel-dark)" stop-opacity="1" />
        </radialGradient>
        <linearGradient id="radarSweepGrad" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stop-color="var(--radar-sweep-start)" stop-opacity="0.40" />
            <stop offset="100%" stop-color="var(--radar-sweep-start)" stop-opacity="0.02" />
        </linearGradient>
        <linearGradient id="lidarBeamGrad" x1="0%" y1="0%" x2="100%" y2="0%">
            <stop offset="0%" stop-color="var(--secure-color)" stop-opacity="0" />
            <stop offset="75%" stop-color="var(--secure-color)" stop-opacity="0.22" />
            <stop offset="100%" stop-color="var(--secure-color)" stop-opacity="0.7" />
        </linearGradient>
    </defs>
    <style>
{theme_css}
        .bg {{ fill: var(--bg-color); stroke: var(--bg-stroke); stroke-width: 1.5; }}
        .scanline {{ stroke: var(--scanline); stroke-width: 1; }}
        .text-neon {{ fill: var(--primary-text); font-family: 'Courier New', Courier, monospace; font-weight: bold; }}
        .text-cyan {{ fill: var(--accent-cyan); font-family: 'Courier New', Courier, monospace; font-weight: bold; }}
        .text-amber {{ fill: var(--accent-amber); font-family: 'Courier New', Courier, monospace; font-weight: bold; }}
        .text-dim {{ fill: var(--dim-text); font-family: 'Courier New', Courier, monospace; font-weight: bold; }}
        .text-danger {{ fill: var(--danger-color); font-family: 'Courier New', Courier, monospace; font-weight: bold; }}
        .text-warning {{ fill: var(--warning-color); font-family: 'Courier New', Courier, monospace; font-weight: bold; }}
        .text-title {{ font-size: 22px; }}
        .text-gauge {{ font-size: 16px; }}
        .text-info {{ font-size: 13.5px; }}
        .text-medal {{ font-size: 12px; }}
        .text-micro {{ font-size: 10.5px; }}
        .text-tiny {{ font-size: 9px; }}
        .text-status {{ fill: var(--status-color); font-family: 'Courier New', Courier, monospace; font-weight: bold; font-size: 13.5px; }}
        .box-medal-active {{ fill: var(--secure-bg); stroke: var(--primary-text); stroke-width: 1.5; }}
        .box-medal-earned {{ fill: var(--panel-color); stroke: var(--panel-stroke); stroke-width: 1.2; }}
        .box-medal-next {{ fill: var(--panel-color); stroke: var(--accent-cyan); stroke-width: 1.2; stroke-dasharray: 5 3; }}
        .box-medal-locked {{ fill: transparent; stroke: var(--dim-text); stroke-width: 1; stroke-dasharray: 4 3; opacity: 0.75; }}
        .intel-panel {{ fill: var(--panel-color); stroke: var(--panel-stroke); stroke-width: 1.2; rx: 5; ry: 5; }}

        /* Uniform outer cell geometry: 19x19 + 1px stroke = exact 20x20 aligned grid */
        .cell {{ stroke-width: 1; rx: 2.5; ry: 2.5; shape-rendering: geometricPrecision; }}
        .cell-empty {{ stroke-dasharray: 3 2; }}
        .cell-active {{ stroke-dasharray: none; }}

        .past-0 {{ fill: var(--past-0); stroke: var(--past-0-stroke); }}
        .past-1 {{ fill: var(--past-1); stroke: var(--past-1-stroke); }}
        .past-2 {{ fill: var(--past-2); stroke: var(--past-2-stroke); }}
        .past-3 {{ fill: var(--past-3); stroke: var(--past-3-stroke); }}
        .past-4 {{ fill: var(--past-4); stroke: var(--past-4-stroke); }}

        .game-survived-1 {{ fill: var(--surv-1); stroke: var(--surv-1-stroke); }}
        .game-survived-2 {{ fill: var(--surv-2); stroke: var(--surv-2-stroke); }}
        .game-survived-3 {{ fill: var(--surv-3); stroke: var(--surv-3-stroke); }}
        .game-survived-4 {{ fill: var(--surv-4); stroke: var(--surv-4-stroke); }}

        .game-invaded-1 {{ fill: var(--inv-1); stroke: var(--inv-1-stroke); }}
        .game-invaded-2 {{ fill: var(--inv-2); stroke: var(--inv-2-stroke); }}
        .fog-of-war {{ fill: var(--fog-fill); stroke: var(--fog-stroke); stroke-dasharray: 2 2; opacity: 0.75; }}

        @keyframes pulse-beacon {{
            0% {{ stroke: var(--current-stroke); stroke-opacity: 1; }}
            50% {{ stroke: var(--secure-color); stroke-opacity: 0.55; }}
            100% {{ stroke: var(--current-stroke); stroke-opacity: 1; }}
        }}
        .current-day-ring {{ fill: none; stroke-width: 1.5; rx: 3; ry: 3; animation: pulse-beacon 1.8s infinite; }}

        @keyframes crt-ambient {{
            0% {{ opacity: 0.99; }}
            50% {{ opacity: 0.96; }}
            100% {{ opacity: 0.99; }}
        }}
        .screen {{ animation: crt-ambient 4.5s ease-in-out infinite; }}

        @media (prefers-reduced-motion: reduce) {{
            .screen, .current-day-ring {{ animation: none; }}
        }}
    </style>
    <rect x="0.75" y="0.75" width="{svg_width - 1.5}" height="{svg_height - 1.5}" rx="8" ry="8" class="bg" />
    <g class="screen">
    """

    for y in range(0, svg_height, 4):
        svg_content += f'<line x1="0" y1="{y}" x2="{svg_width}" y2="{y}" class="scanline" />\n'

    # --- HEADER ---
    svg_content += f'<text x="25" y="39" class="text-neon text-title">{safe_user} SURVIVAL SYSTEM</text>\n'
    svg_content += '<rect x="815" y="21" width="140" height="22" rx="3" fill="var(--secure-bg)" stroke="var(--panel-stroke)" stroke-width="1" />\n'
    svg_content += f'<text x="885" y="35" class="text-neon text-micro" text-anchor="middle">MODE: {safe_diff}</text>\n'

    svg_content += f'<text x="25" y="70" class="text-neon text-info">SURVIVAL DAY : {survival_day}</text>\n'
    svg_content += f'<text x="25" y="92" class="text-neon text-info">RANK         : {safe_rank} (TIER {rank_info["tier"]} &#8226; LVL {level})</text>\n'
    svg_content += f'<text x="495" y="70" class="text-neon text-info">TOTAL XP : {total_commits} XP</text>\n'
    svg_content += f'<text x="495" y="92" class="text-neon text-info">STATUS   : {survived} CLEARED / {invaded} INVADED</text>\n'

    display_zombies = 0 if today_str < first_active_date else today_zombies
    display_commits = 0 if today_str < first_active_date else today_commits

    # --- TODAY INTEL BAR ---
    svg_content += '<rect x="25" y="112" width="930" height="32" class="intel-panel" />\n'
    svg_content += (
        f'<text x="37" y="132" class="text-neon text-info">'
        f'TODAY INTEL | INCOMING ZOMBIES: {display_zombies} | ELIMINATED: {display_commits}</text>\n'
    )
    svg_content += f'<text x="943" y="132" class="text-status" text-anchor="end">STATUS: {safe_status}</text>\n'

    # --- MAIN TACTICAL GRID ---
    cell_pitch, cell_draw = 24, 19
    start_x, start_y = 25, 158
    ticker_logs = [
        _deterministic_choice(current_msgs, f"lead:{today_str}:{cam_state}"),
        _deterministic_choice(MSG_GENERIC, f"generic1:{today_str}"),
        _deterministic_choice(MSG_GENERIC, f"generic2:{today_str}"),
    ]

    for i in range(378):
        week_idx, day_idx = i // 7, i % 7
        col = week_idx if week_idx < 27 else week_idx - 27
        row = day_idx if week_idx < 27 else day_idx + 7
        x = start_x + (col * cell_pitch) + 0.5
        y = start_y + (row * cell_pitch) + 0.5

        if i < len(days):
            day = days[i]
            date_str, commits = day["date"], day["contributionCount"]
            is_today = (date_str == today_str)
            frame_class = "cell-active" if commits > 0 else "cell-empty"

            if date_str > today_str:
                color_class = "fog-of-war"
                frame_class = "cell-empty"
            elif date_str < first_active_date:
                if commits == 0:
                    color_class = "past-0"
                elif commits <= 2:
                    color_class = "past-1"
                elif commits <= 4:
                    color_class = "past-2"
                elif commits <= 6:
                    color_class = "past-3"
                else:
                    color_class = "past-4"
            else:
                zombies = get_zombie_count_for_date(date_str, difficulty=difficulty)
                if commits >= zombies:
                    fark = commits - zombies
                    if fark == 0:
                        color_class = "game-survived-1"
                    elif fark == 1:
                        color_class = "game-survived-2"
                    elif fark == 2:
                        color_class = "game-survived-3"
                    else:
                        color_class = "game-survived-4"

                    if date_str < today_str:
                        pool = MSG_OVERKILL if fark >= 2 else MSG_CLEARED
                        msg = _deterministic_choice(pool, f"ok:{date_str}")
                        ticker_logs.append(msg.format(date=date_str, commits=commits))
                else:
                    if commits > 0:
                        color_class = "game-invaded-1"
                        if date_str < today_str:
                            msg = _deterministic_choice(MSG_FAILED, f"fail:{date_str}")
                            ticker_logs.append(msg.format(date=date_str, commits=commits))
                    else:
                        color_class = "game-invaded-2"
                        if date_str < today_str:
                            msg = _deterministic_choice(MSG_ZERO, f"zero:{date_str}")
                            ticker_logs.append(msg.format(date=date_str, commits=commits))

            svg_content += f'<rect x="{x:.1f}" y="{y:.1f}" width="{cell_draw}" height="{cell_draw}" class="cell {frame_class} {color_class}" />\n'
            if is_today:
                svg_content += f'<rect x="{x - 1.0:.1f}" y="{y - 1.0:.1f}" width="{cell_draw + 2}" height="{cell_draw + 2}" class="current-day-ring" />\n'
        else:
            svg_content += f'<rect x="{x:.1f}" y="{y:.1f}" width="{cell_draw}" height="{cell_draw}" class="cell fog-of-war" />\n'

    # --- RIGHT TACTICAL PANELS ---
    panel_x, panel_width, panel_height = 690, 265, 160
    svg_content += get_live_cam_svg(cam_state, panel_x, 158, panel_width, panel_height)
    svg_content += get_radar_svg(remaining_zombies, panel_x, 330, panel_width, panel_height)

    # --- RANK PROGRESSION (exact x=25..955) ---
    active_idx = rank_info["active_idx"]
    start_idx = max(0, min(active_idx, len(ORDERED_RANKS) - 4))
    next_summary = (
        f"NEXT: {html.escape(rank_info['next_name'])} ({rank_info['lvls_left']} LVLS LEFT)"
        if rank_info["lvls_left"] > 0
        else "MAX RANK ACHIEVED"
    )
    svg_content += '<text x="25" y="516" class="text-neon text-medal">RANK PROGRESSION [10-TIER SYSTEM]</text>\n'
    svg_content += f'<text x="955" y="516" class="text-cyan text-medal" text-anchor="end">{next_summary}</text>\n'

    medal_y, card_w, card_h, card_gap = 526, 222, 64, 14
    for slot_pos in range(4):
        r_idx = start_idx + slot_pos
        if r_idx >= len(ORDERED_RANKS):
            break
        req, r_name, r_tier, r_emb = ORDERED_RANKS[r_idx]
        m_x = 25 + slot_pos * (card_w + card_gap)

        is_active = (r_idx == active_idx)
        is_next = (r_idx == active_idx + 1)
        is_unlocked = (level >= req)

        if is_active:
            box_cls, txt_cls, emb_col, sub_cls = "box-medal-active", "text-neon", "var(--primary-text)", "text-neon"
            badge = f"ACTIVE &#8226; TIER {r_tier}"
        elif is_unlocked:
            box_cls, txt_cls, emb_col, sub_cls = "box-medal-earned", "text-neon", "var(--primary-text)", "text-dim"
            badge = f"UNLOCKED &#8226; LVL {req}"
        elif is_next:
            box_cls, txt_cls, emb_col, sub_cls = "box-medal-next", "text-cyan", "var(--accent-cyan)", "text-cyan"
            badge = f"NEXT &#8226; LVL {req}"
        else:
            box_cls, txt_cls, emb_col, sub_cls = "box-medal-locked", "text-dim", "var(--dim-text)", "text-dim"
            badge = f"LOCKED &#8226; LVL {req}"

        svg_content += f'<rect x="{m_x}" y="{medal_y}" width="{card_w}" height="{card_h}" rx="4" ry="4" class="{box_cls}" />\n'
        svg_content += _render_rank_emblem(r_emb, m_x + 22, medal_y + 24, emb_col) + "\n"
        svg_content += f'<text x="{m_x + 42}" y="{medal_y + 21}" class="{txt_cls} text-medal">{html.escape(r_name)}</text>\n'
        svg_content += f'<text x="{m_x + 42}" y="{medal_y + 37}" class="{sub_cls} text-tiny">{badge}</text>\n'

        bar_mx, bar_my, bar_mw = m_x + 12, medal_y + 49, card_w - 24
        if is_active or is_unlocked:
            fill_w, fill_col = bar_mw, "var(--primary-text)"
        elif is_next:
            fill_w, fill_col = max(6, int(round(bar_mw * rank_info["progress_pct"]))), "var(--accent-cyan)"
        else:
            fill_w, fill_col = 0, "var(--dim-text)"

        svg_content += f'<rect x="{bar_mx}" y="{bar_my}" width="{bar_mw}" height="5" rx="2" fill="var(--bar-empty)" />\n'
        if fill_w > 0:
            svg_content += f'<rect x="{bar_mx}" y="{bar_my}" width="{fill_w}" height="5" rx="2" fill="{fill_col}" />\n'

    # --- SYSTEM UPGRADE PROGRESS ---
    xp_bar_y = 610
    total_blocks, block_width, block_gap, bar_x, bar_width = 77, 10, 2, 25, 930
    svg_content += f'<text x="25" y="{xp_bar_y + 10}" class="text-neon text-info">SYSTEM UPGRADE PROGRESS</text>\n'
    svg_content += f'<text x="955" y="{xp_bar_y + 10}" class="text-neon text-info" text-anchor="end">{xp_current} / {xp_needed} XP TO LVL {level + 1}</text>\n'
    svg_content += f'<rect x="{bar_x}" y="{xp_bar_y + 18}" width="{bar_width}" height="22" rx="3" fill="var(--bar-empty)" stroke="var(--panel-stroke)" stroke-width="1.4" />\n'

    fill_count = int(round((xp_current / xp_needed) * total_blocks)) if xp_needed > 0 else 0
    for i in range(total_blocks):
        b_x = bar_x + 4 + i * (block_width + block_gap)
        b_y = xp_bar_y + 22
        if i < fill_count:
            if i == fill_count - 1:
                svg_content += f'<rect x="{b_x}" y="{b_y}" width="{block_width}" height="14" rx="1" fill="var(--bar-fill)">\n'
                svg_content += '    <animate attributeName="opacity" values="1;0.25;1" dur="0.9s" repeatCount="indefinite" />\n'
                svg_content += "</rect>\n"
            else:
                svg_content += f'<rect x="{b_x}" y="{b_y}" width="{block_width}" height="14" rx="1" fill="var(--bar-fill)" />\n'

    # --- RADIO LOG TICKER BAR ---
    ticker_logs = ticker_logs[-24:]
    ticker_logs.append(_deterministic_choice(current_msgs, f"tail:{today_str}:{cam_state}"))
    ticker_logs.append(_deterministic_choice(MSG_GENERIC, f"generic3:{today_str}"))
    ticker_text = html.escape(" /// ".join(ticker_logs) + " ///")
    text_width_px = len(ticker_text) * 8
    to_x_coord = -text_width_px
    animation_duration = max(36, int(len(ticker_text) * 0.048))

    svg_content += f"""
        <rect x="25" y="670" width="930" height="32" class="intel-panel" />
        <rect x="31" y="676" width="66" height="20" rx="3" fill="var(--secure-bg)" stroke="var(--panel-stroke)" stroke-width="0.9" />
        <text x="64" y="689" class="text-neon text-tiny" text-anchor="middle">RADIO LOG</text>
        <clipPath id="ticker_clip">
            <rect x="106" y="672" width="842" height="28" />
        </clipPath>
        <g clip-path="url(#ticker_clip)">
            <text y="690" class="text-neon text-info">
                <animate attributeName="x" from="950" to="{to_x_coord}" dur="{animation_duration}s" repeatCount="indefinite" />
                {ticker_text}
            </text>
        </g>
    """

    # --- EXTENDED BOTTOM COMMAND TELEMETRY DECK ---
    if telemetry is None:
        telemetry = compute_telemetry_summary(days, today_str, survived, invaded, total_commits)
    svg_content += get_command_telemetry_svg(telemetry, y_top=736)

    svg_content += """
    </g>
    </svg>
    """
    return svg_content


def compute_telemetry_summary(
    days: list[dict],
    today_str: str,
    total_survived: int,
    total_invaded: int,
    fallback_total_commits: int,
    *,
    all_time_commits: int | None = None,
    total_repos: int = 0,
    total_stars: int = 0,
    active_years: int = 1,
) -> dict:
    month_prefix = today_str[:7]  # YYYY-MM
    month_days = [d for d in days if d["date"].startswith(month_prefix) and d["date"] <= today_str]
    if not month_days:
        month_days = [{"date": today_str, "contributionCount": 0}]

    month_total = sum(int(d["contributionCount"]) for d in month_days)
    month_avg = month_total / float(max(1, len(month_days)))
    month_peak = max((int(d["contributionCount"]) for d in month_days), default=0)

    try:
        month_label = datetime.strptime(month_prefix + "-01", "%Y-%m-%d").strftime("%b %Y").upper()
    except ValueError:
        month_label = month_prefix

    best_streak = 0
    cur_streak = 0
    for d in days:
        if d["date"] > today_str:
            break
        if int(d["contributionCount"]) > 0:
            cur_streak += 1
            if cur_streak > best_streak:
                best_streak = cur_streak
        else:
            cur_streak = 0

    decided = total_survived + total_invaded
    win_rate = (total_survived / float(decided) * 100.0) if decided > 0 else 100.0

    return {
        "month_days": month_days,
        "month_label": month_label,
        "month_total": month_total,
        "month_avg": month_avg,
        "month_peak": month_peak,
        "all_time_commits": max(fallback_total_commits, int(all_time_commits or 0)),
        "total_repos": int(total_repos),
        "total_stars": int(total_stars),
        "active_years": max(1, int(active_years)),
        "best_streak": best_streak,
        "win_rate": win_rate,
    }


def compute_survival_stats(
    days: list[dict],
    *,
    difficulty: str = DIFFICULTY,
    tz_name: str = TIMEZONE_NAME,
    start_date_override: str = START_DATE_OVERRIDE,
    all_time_commits: int | None = None,
    total_repos: int = 0,
    total_stars: int = 0,
    active_years: int = 1,
) -> dict:
    today_str = resolve_today_str(days, tz_name=tz_name)

    first_active_date = None
    if start_date_override:
        try:
            datetime.strptime(start_date_override, "%Y-%m-%d")
            first_active_date = start_date_override
        except ValueError:
            print(f"[WARN] Invalid start_date '{start_date_override}', falling back to first active day.", file=sys.stderr)

    if not first_active_date:
        for d in days:
            if d["date"] <= today_str and d["contributionCount"] > 0:
                first_active_date = d["date"]
                break
    if not first_active_date:
        first_active_date = today_str

    # Hit-and-run survival streak: any day with >=1 commit keeps the streak alive (even if invaded)
    survival_day = 0
    for d in days:
        if d["date"] > today_str:
            break
        if d["contributionCount"] > 0:
            survival_day += 1
        elif d["date"] < today_str:
            survival_day = 0

    total_survived = 0
    total_invaded = 0
    total_commits = 0

    active_days = [d for d in days if first_active_date <= d["date"] <= today_str]
    for d in active_days:
        date_str = d["date"]
        commits = d["contributionCount"]
        total_commits += commits
        if date_str >= today_str:
            continue
        zombies = get_zombie_count_for_date(date_str, difficulty=difficulty)
        if commits >= zombies:
            total_survived += 1
        else:
            total_invaded += 1

    level, xp_current, xp_needed = calculate_level_info(total_commits)
    telemetry = compute_telemetry_summary(
        days,
        today_str,
        total_survived,
        total_invaded,
        total_commits,
        all_time_commits=all_time_commits,
        total_repos=total_repos,
        total_stars=total_stars,
        active_years=active_years,
    )
    return {
        "today_str": today_str,
        "first_active_date": first_active_date,
        "survival_day": survival_day,
        "total_survived": total_survived,
        "total_invaded": total_invaded,
        "total_commits": total_commits,
        "level": level,
        "xp_current": xp_current,
        "xp_needed": xp_needed,
        "telemetry": telemetry,
    }


def simulate_zombie_survival(
    days: list[dict],
    *,
    difficulty: str = DIFFICULTY,
    tz_name: str = TIMEZONE_NAME,
    start_date_override: str = START_DATE_OVERRIDE,
    output_path: str = OUTPUT_PATH,
    username: str = USERNAME,
    all_time_commits: int | None = None,
    total_repos: int = 0,
    total_stars: int = 0,
    active_years: int = 1,
) -> list[Path]:
    stats = compute_survival_stats(
        days,
        difficulty=difficulty,
        tz_name=tz_name,
        start_date_override=start_date_override,
        all_time_commits=all_time_commits,
        total_repos=total_repos,
        total_stars=total_stars,
        active_years=active_years,
    )

    out_main = Path(output_path)
    out_main.parent.mkdir(parents=True, exist_ok=True)
    targets = [
        ("auto", out_main),
        ("dark", out_main.with_name(f"{out_main.stem}-dark{out_main.suffix}")),
        ("light", out_main.with_name(f"{out_main.stem}-light{out_main.suffix}")),
    ]

    written: list[Path] = []
    for mode, target in targets:
        svg = build_pipboy_svg(
            days,
            stats["level"],
            stats["xp_current"],
            stats["xp_needed"],
            stats["total_survived"],
            stats["total_invaded"],
            stats["survival_day"],
            stats["total_commits"],
            stats["first_active_date"],
            stats["today_str"],
            mode=mode,
            username=username,
            difficulty=difficulty,
            telemetry=stats["telemetry"],
        )
        target.write_text(svg, encoding="utf-8")
        written.append(target)
        t_sum = stats["telemetry"]
        print(
            f"[SUCCESS] Generated '{target}' (classic/{mode}, lvl={stats['level']}, "
            f"month_avg={t_sum['month_avg']:.2f}, all_time={t_sum['all_time_commits']}, repos={t_sum['total_repos']})"
        )

    return written


def main() -> int:
    try:
        profile = get_github_profile_data()
        simulate_zombie_survival(
            profile["days"],
            all_time_commits=profile["all_time_commits"],
            total_repos=profile["total_repos"],
            total_stars=profile["total_stars"],
            active_years=profile["active_years"],
        )
        return 0
    except Exception as err:
        print(f"[ERROR] {err}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
