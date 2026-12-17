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
    "dim_text":          "#3a6b4b",
    "secure_color":      "#39ff14",
    "accent_cyan":       "#38e8ff",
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
    "cam_bg":            "#060a10",
    "cam_secure_bg":     "#091016",
    "grid_stroke":       "#1a2a38",
    "tire_stripe":       "#2e7d32",
    "tire_hub":          "#1e3448",
    "tire_hub2":         "#0b1118",
    "bar_fill":          "#39ff14",
    "bar_empty":         "#111c24",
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
    "panel_color":       "rgba(255, 255, 255, 0.95)",
    "panel_stroke":      "#82b394",
    "panel_dark":        "#e8eef2",
    "primary_text":      "#116329",
    "secondary_text":    "#1f6f3d",
    "dim_text":          "#57606a",
    "secure_color":      "#116329",
    "accent_cyan":       "#0969da",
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
    "cam_bg":            "#eaeef2",
    "cam_secure_bg":     "#eef4f0",
    "grid_stroke":       "#cfd8df",
    "tire_stripe":       "#3b7a57",
    "tire_hub":          "#b6c4cf",
    "tire_hub2":         "#6e7f8d",
    "bar_fill":          "#1a7f37",
    "bar_empty":         "#dfe6eb",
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

# --- MESSAGES ---
MSG_OVERKILL = [
    "OVERWHELMING FIREPOWER AT SECTOR {date}. ZERO SURVIVING HOSTILES.",
    "DRONE OVERWATCH CONFIRMS TOTAL CLEAR ON {date}.",
]
MSG_CLEARED = [
    "CLOSE CALL ON {date}. PERIMETER BARELY SECURED.",
    "HAND-TO-HAND COMBAT ON {date}. WE HOLD THE LINE.",
]
MSG_FAILED = [
    "MAYDAY! BARRICADES BREACHED ON {date}!",
    "SECTOR {date} OVERRUN. ELIMINATED {commits} BEFORE FALLING BACK.",
]
MSG_ZERO = [
    "RADIO SILENCE ON {date}. SECTOR ASSUMED LOST.",
    "NO DEFENSIVE ACTION TAKEN ON {date}. WALKERS ROAM FREE.",
]
MSG_GENERIC = [
    "STATIC... ADJUSTING FREQUENCY...",
    "OUTPOST ALPHA REPORTING ALL CLEAR...",
    "SCANNING PERIMETER SENSORS...",
]

MSG_BY_STATE = {
    "standby":  ["SATELLITE UPLINK ONLINE. MONITORING SECTOR FOR FIRST SIGNAL."],
    "en_route": ["RADAR CONTACT ON THE MOVE. SQUAD EN ROUTE TO INTERCEPT."],
    "overrun":  ["RED ALERT! MASSIVE HORDE WAVE DETECTED AT OUTER GATE!"],
    "combat":   ["HOT DROP! WE HAVE ENGAGED THE ENEMY! HOLD THE LINE!"],
    "secure":   ["SECTOR CLEAR. REBUILDING BARRICADES AND RESTOCKING SUPPLIES."],
    "overkill": ["AIR SUPERIORITY ESTABLISHED! SECTOR DOMINATED WITH OVERKILL FIREPOWER."],
}

# --- 10-TIER TACTICAL RANK SYSTEM (with native vector SVG emblems — zero OS emoji drift) ---
# Tuple: (min_level, rank_name, tier_roman, emblem_id)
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

GRAPHQL_QUERY = """
query ($login: String!) {
  user(login: $login) {
    contributionsCollection {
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
    """Resolve current rank index, tier, and next-rank progression metadata."""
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
    """
    Determine LIVE CAM state (6 distinct tactical states):
      1. standby  : before invasion start
      2. overrun  : 0 commits against a heavy wave (>= 4 zombies)
      3. en_route : 0 commits against standard wave (1-3 zombies)
      4. combat   : active fight (0 < commits < zombies)
      5. overkill : overwhelming clear (commits >= zombies + 3 or commits >= 10)
      6. secure   : perimeter cleared (commits >= zombies)
    Returns (cam_state, status_label, status_color_key).
    """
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
    """Render a crisp 20x20 vector military insignia centered at (cx, cy)."""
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
    # crown (LIVING LEGEND)
    return (
        f'<polygon points="{cx-7.5},{cy+5} {cx-7.5},{cy-4} {cx-3},{cy+0.5} {cx},{cy-6.5} {cx+3},{cy+0.5} {cx+7.5},{cy-4} {cx+7.5},{cy+5}" '
        f'fill="none" stroke="{color}" stroke-width="1.7" stroke-linejoin="round" />'
        f'<line x1="{cx-7.5}" y1="{cy+7.5}" x2="{cx+7.5}" y2="{cy+7.5}" stroke="{color}" stroke-width="1.8" stroke-linecap="round" />'
    )


def get_contribution_data(username: str = USERNAME, token: str = TOKEN, timeout: int = 20) -> list[dict]:
    if not token:
        raise RuntimeError("GITHUB_TOKEN is missing. Provide a valid token via environment or action input.")
    if not username:
        raise RuntimeError("GITHUB_USERNAME is empty.")

    print(f"[INTEL] Fetching live GitHub contribution data for '{username}'...")
    payload = json.dumps({
        "query": GRAPHQL_QUERY,
        "variables": {"login": username},
    }).encode("utf-8")

    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "github-zombie-graph/2.2",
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

    user_node = (data.get("data") or {}).get("user")
    if not user_node:
        raise RuntimeError(f"GitHub user '{username}' not found in GraphQL response.")

    weeks = user_node["contributionsCollection"]["contributionCalendar"]["weeks"]
    days: list[dict] = []
    for week in weeks:
        for day in week["contributionDays"]:
            days.append(day)
    if not days:
        raise RuntimeError("GitHub GraphQL returned zero contribution days.")
    return days


def _css_vars_block(palette: dict[str, str], status_key: str) -> str:
    status_val = palette[status_key]
    lines = [f"            --{k.replace('_', '-')}: {v};" for k, v in palette.items()]
    lines.append(f"            --status-color: {status_val};")
    return "\n".join(lines)


def get_radar_svg(remaining_zombies: int, x: int, y: int, width: int, height: int) -> str:
    """High-detail tactical PPI radar aligned cleanly to (x, y, width=265, height=160)."""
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
    """
    6 distinct high-detail tactical LIVE CAM visuals:
      - standby  : Satellite uplink dish & telemetry waveform
      - en_route : Armored tactical wheel + suspension + sparks
      - overrun  : Breach alert hazard bars + horde wave at fractured gate
      - combat   : Thermal sniper reticle tracking advancing zombie silhouettes
      - secure   : Fortified outpost blueprint + watchtower pings + lidar scan
      - overkill : High-altitude UAV drone overwatch + blast shockwave rings
    """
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
        # Satellite dish + animated oscilloscope pulse
        dcx, dcy = vx + 68, vy + 66
        inner = f"""
        <clipPath id="live_cam_clip"><rect x="{vx}" y="{vy}" width="{vw}" height="{vh}" rx="4" /></clipPath>
        <g clip-path="url(#live_cam_clip)">
            <rect x="{vx}" y="{vy}" width="{vw}" height="{vh}" fill="var(--cam-bg)" />
            <path d="M {vx+12} {vy+vh-26} L {vx+48} {vy+vh-26} L {vx+58} {vy+vh-42} L {vx+68} {vy+vh-14} L {vx+78} {vy+vh-26} L {vx+vw-12} {vy+vh-26}"
                  fill="none" stroke="var(--accent-cyan)" stroke-width="1.5" opacity="0.8">
                <animate attributeName="opacity" values="0.45;1;0.45" dur="2.2s" repeatCount="indefinite" />
            </path>
            <!-- Satellite dish -->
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
        # Breach alert: hazard stripe top/bottom, fractured barrier, 3 advancing horde silhouettes
        inner = f"""
        <clipPath id="live_cam_clip"><rect x="{vx}" y="{vy}" width="{vw}" height="{vh}" rx="4" /></clipPath>
        <g clip-path="url(#live_cam_clip)">
            <rect x="{vx}" y="{vy}" width="{vw}" height="{vh}" fill="var(--cam-bg)" />
            <rect x="{vx}" y="{vy}" width="{vw}" height="{vh}" fill="var(--danger-bg)">
                <animate attributeName="opacity" values="0.2;0.75;0.2" dur="1.1s" repeatCount="indefinite" />
            </rect>
            <!-- Hazard warning strips -->
            <line x1="{vx}" y1="{vy+6}" x2="{vx+vw}" y2="{vy+6}" stroke="var(--danger-color)" stroke-width="4" stroke-dasharray="10,8">
                <animate attributeName="stroke-dashoffset" from="18" to="0" dur="0.5s" repeatCount="indefinite" />
            </line>
            <line x1="{vx}" y1="{vy+vh-6}" x2="{vx+vw}" y2="{vy+vh-6}" stroke="var(--danger-color)" stroke-width="4" stroke-dasharray="10,8">
                <animate attributeName="stroke-dashoffset" from="0" to="18" dur="0.5s" repeatCount="indefinite" />
            </line>
            <!-- Fractured perimeter barricade on left -->
            <path d="M {vx+34} {vy+22} L {vx+38} {vy+48} L {vx+28} {vy+62} L {vx+42} {vy+82} L {vx+34} {vy+vh-16}"
                  fill="none" stroke="var(--warning-color)" stroke-width="2.4" />
            <!-- 3 advancing horde silhouettes -->
            <g>
                <animateTransform attributeName="transform" type="translate" values="36,0; -14,0; 36,0" dur="2.6s" repeatCount="indefinite" />
                <circle cx="{vx+135}" cy="{vy+58}" r="7" fill="var(--danger-color)" />
                <path d="M {vx+125} {vy+92} Q {vx+135} {vy+66} {vx+145} {vy+92} Z" fill="var(--danger-dark)" stroke="var(--danger-color)" stroke-width="1" />
                <circle cx="{vx+165}" cy="{vy+62}" r="6.5" fill="var(--danger-color)" opacity="0.9" />
                <path d="M {vx+156} {vy+94} Q {vx+165} {vy+70} {vx+174} {vy+94} Z" fill="var(--danger-dark)" stroke="var(--danger-color)" stroke-width="1" />
                <circle cx="{vx+192}" cy="{vy+56}" r="7.5" fill="var(--warning-color)" opacity="0.85" />
                <path d="M {vx+182} {vy+92} Q {vx+192} {vy+65} {vx+202} {vy+92} Z" fill="var(--danger-dark)" stroke="var(--warning-color)" stroke-width="1" />
            </g>
            <!-- Alert banner -->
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
        # High-altitude UAV drone overwatch flying over tactical terrain grid + cleared shockwave rings
        inner = f"""
        <clipPath id="live_cam_clip"><rect x="{vx}" y="{vy}" width="{vw}" height="{vh}" rx="4" /></clipPath>
        <g clip-path="url(#live_cam_clip)">
            <rect x="{vx}" y="{vy}" width="{vw}" height="{vh}" fill="var(--cam-secure-bg)" />
            <!-- Perspective tactical terrain grid -->
            <path d="M {vx} {vy+26} L {vx+vw} {vy+26} M {vx} {vy+54} L {vx+vw} {vy+54} M {vx} {vy+82} L {vx+vw} {vy+82} M {vx} {vy+106} L {vx+vw} {vy+106}
                     M {vx+42} {vy} L {vx+24} {vy+vh} M {vx+88} {vy} L {vx+80} {vy+vh} M {vx+134} {vy} L {vx+142} {vy+vh} M {vx+180} {vy} L {vx+198} {vy+vh} M {vx+222} {vy} L {vx+240} {vy+vh}"
                  stroke="var(--grid-stroke)" stroke-width="0.85" />
            <!-- Neutralized sector impact shockwave pings -->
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
            <!-- Sweeping UAV Tactical Drone silhouette -->
            <g>
                <animateTransform attributeName="transform" type="translate" values="-28,12; 14,-8; 56,8; 14,-4; -28,12" dur="6.5s" repeatCount="indefinite" />
                <!-- Sensor cone beneath drone -->
                <polygon points="{vx+115},{vy+42} {vx+88},{vy+96} {vx+142},{vy+96}" fill="var(--cyan-bg)" opacity="0.65" />
                <!-- Drone wings & fuselage -->
                <path d="M {vx+115} {vy+26} L {vx+120} {vy+38} L {vx+146} {vy+43} L {vx+146} {vy+47} L {vx+119} {vy+46} L {vx+117} {vy+56} L {vx+124} {vy+60} L {vx+115} {vy+58} L {vx+106} {vy+60} L {vx+113} {vy+56} L {vx+111} {vy+46} L {vx+84} {vy+47} L {vx+84} {vy+43} L {vx+110} {vy+38} Z"
                      fill="var(--accent-cyan)" stroke="var(--panel-dark)" stroke-width="0.9" />
                <circle cx="{vx+115}" cy="{vy+42}" r="2.2" fill="var(--primary-text)">
                    <animate attributeName="opacity" values="1;0.2;1" dur="0.7s" repeatCount="indefinite" />
                </circle>
            </g>
            <!-- Air Superiority HUD Badge -->
            <rect x="{vx+10}" y="{vy+10}" width="114" height="22" rx="3" fill="var(--cyan-bg)" stroke="var(--accent-cyan)" stroke-width="1.1" />
            <text x="{vx+67}" y="{vy+24}" class="text-cyan text-tiny" text-anchor="middle">UAV OVERWATCH // MAX</text>
            <rect x="{vx+vw-106}" y="{vy+vh-28}" width="96" height="18" rx="2" fill="var(--secure-bg)" stroke="var(--secure-color)" stroke-width="1" />
            <text x="{vx+vw-58}" y="{vy+vh-16}" class="text-neon text-tiny" text-anchor="middle">AIR SUPERIORITY</text>
            {brackets}
        </g>
        <rect x="{vx}" y="{vy}" width="{vw}" height="{vh}" fill="none" stroke="var(--accent-cyan)" stroke-width="1" rx="4" />
        """
    else:
        # secure: fortified outpost blueprint + watchtowers + lidar sweep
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
) -> str:
    """
    Build responsive, pixel-aligned Classic Zombie Survival SVG (x=25..955 across every section).
    mode: 'auto' (CSS prefers-color-scheme), 'dark', or 'light'.
    """
    svg_width = 980
    svg_height = 740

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
        .text-dim {{ fill: var(--dim-text); font-family: 'Courier New', Courier, monospace; font-weight: bold; }}
        .text-danger {{ fill: var(--danger-color); font-family: 'Courier New', Courier, monospace; font-weight: bold; }}
        .text-warning {{ fill: var(--warning-color); font-family: 'Courier New', Courier, monospace; font-weight: bold; }}
        .text-title {{ font-size: 22px; }}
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

    # --- HEADER (exact x=25..955 alignment) ---
    svg_content += f'<text x="25" y="39" class="text-neon text-title">{safe_user} SURVIVAL SYSTEM</text>\n'
    svg_content += f'<rect x="815" y="21" width="140" height="22" rx="3" fill="var(--secure-bg)" stroke="var(--panel-stroke)" stroke-width="1" />\n'
    svg_content += f'<text x="885" y="35" class="text-neon text-micro" text-anchor="middle">MODE: {safe_diff}</text>\n'

    svg_content += f'<text x="25" y="70" class="text-neon text-info">SURVIVAL DAY : {survival_day}</text>\n'
    svg_content += f'<text x="25" y="92" class="text-neon text-info">RANK         : {safe_rank} (TIER {rank_info["tier"]} &#8226; LVL {level})</text>\n'
    svg_content += f'<text x="495" y="70" class="text-neon text-info">TOTAL XP : {total_commits} XP</text>\n'
    svg_content += f'<text x="495" y="92" class="text-neon text-info">STATUS   : {survived} CLEARED / {invaded} INVADED</text>\n'

    display_zombies = 0 if today_str < first_active_date else today_zombies
    display_commits = 0 if today_str < first_active_date else today_commits

    # --- TODAY INTEL BAR (exact x=25..955, y=112..144) ---
    svg_content += '<rect x="25" y="112" width="930" height="32" class="intel-panel" />\n'
    svg_content += (
        f'<text x="37" y="132" class="text-neon text-info">'
        f'TODAY INTEL | INCOMING ZOMBIES: {display_zombies} | ELIMINATED: {display_commits}</text>\n'
    )
    svg_content += (
        f'<text x="943" y="132" class="text-status" text-anchor="end">STATUS: {safe_status}</text>\n'
    )

    # --- MAIN TACTICAL GRID (exact y=158..490, x=25..669) ---
    cell_pitch, cell_draw = 24, 19
    start_x, start_y = 25, 158
    ticker_logs = [
        _deterministic_choice(current_msgs, f"lead:{today_str}:{cam_state}"),
        _deterministic_choice(MSG_GENERIC, f"generic:{today_str}"),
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

    # --- RIGHT TACTICAL PANELS (exact top y=158, bottom y=490 matching grid!) ---
    panel_x, panel_width, panel_height = 690, 265, 160
    svg_content += get_live_cam_svg(cam_state, panel_x, 158, panel_width, panel_height)
    svg_content += get_radar_svg(remaining_zombies, panel_x, 330, panel_width, panel_height)

    # --- RANK PROGRESSION (4 cards x 222px + 3 gaps x 14px = exact 930px: x=25..955!) ---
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
            box_cls = "box-medal-active"
            txt_cls = "text-neon"
            emb_col = "var(--primary-text)"
            badge = f"ACTIVE &#8226; TIER {r_tier}"
            sub_cls = "text-neon"
        elif is_unlocked:
            box_cls = "box-medal-earned"
            txt_cls = "text-neon"
            emb_col = "var(--primary-text)"
            badge = f"UNLOCKED &#8226; LVL {req}"
            sub_cls = "text-dim"
        elif is_next:
            box_cls = "box-medal-next"
            txt_cls = "text-cyan"
            emb_col = "var(--accent-cyan)"
            badge = f"NEXT &#8226; LVL {req}"
            sub_cls = "text-cyan"
        else:
            box_cls = "box-medal-locked"
            txt_cls = "text-dim"
            emb_col = "var(--dim-text)"
            badge = f"LOCKED &#8226; LVL {req}"
            sub_cls = "text-dim"

        svg_content += f'<rect x="{m_x}" y="{medal_y}" width="{card_w}" height="{card_h}" rx="4" ry="4" class="{box_cls}" />\n'
        svg_content += _render_rank_emblem(r_emb, m_x + 22, medal_y + 24, emb_col) + "\n"
        svg_content += f'<text x="{m_x + 42}" y="{medal_y + 21}" class="{txt_cls} text-medal">{html.escape(r_name)}</text>\n'
        svg_content += f'<text x="{m_x + 42}" y="{medal_y + 37}" class="{sub_cls} text-tiny">{badge}</text>\n'

        # Mini progress bar inside the active/next cards (full for active/unlocked, live % for next!)
        bar_mx = m_x + 12
        bar_my = medal_y + 49
        bar_mw = card_w - 24
        if is_active or is_unlocked:
            fill_w = bar_mw
            fill_col = "var(--primary-text)"
        elif is_next:
            fill_w = max(6, int(round(bar_mw * rank_info["progress_pct"])))
            fill_col = "var(--accent-cyan)"
        else:
            fill_w = 0
            fill_col = "var(--dim-text)"

        svg_content += f'<rect x="{bar_mx}" y="{bar_my}" width="{bar_mw}" height="5" rx="2" fill="var(--bar-empty)" />\n'
        if fill_w > 0:
            svg_content += f'<rect x="{bar_mx}" y="{bar_my}" width="{fill_w}" height="5" rx="2" fill="{fill_col}" />\n'

    # --- SYSTEM UPGRADE PROGRESS (exact x=25..955, width=930!) ---
    xp_bar_y = 610
    total_blocks = 77
    block_width = 10
    block_gap = 2
    bar_x = 25
    bar_width = 930  # 4px left + (77*10 + 76*2 = 922) + 4px right = exact 930px!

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

    # --- RADIO LOG TICKER BAR (exact x=25..955, y=670..704) ---
    ticker_logs = ticker_logs[-15:]
    ticker_logs.append(_deterministic_choice(current_msgs, f"tail:{today_str}:{cam_state}"))
    ticker_text = html.escape(" /// ".join(ticker_logs) + " ///")
    text_width_px = len(ticker_text) * 8
    to_x_coord = -text_width_px
    animation_duration = max(30, int(len(ticker_text) * 0.05))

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
    </g>
    </svg>
    """
    return svg_content


def compute_survival_stats(
    days: list[dict],
    *,
    difficulty: str = DIFFICULTY,
    tz_name: str = TIMEZONE_NAME,
    start_date_override: str = START_DATE_OVERRIDE,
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
    }


def simulate_zombie_survival(
    days: list[dict],
    *,
    difficulty: str = DIFFICULTY,
    tz_name: str = TIMEZONE_NAME,
    start_date_override: str = START_DATE_OVERRIDE,
    output_path: str = OUTPUT_PATH,
    username: str = USERNAME,
) -> list[Path]:
    stats = compute_survival_stats(
        days,
        difficulty=difficulty,
        tz_name=tz_name,
        start_date_override=start_date_override,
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
        )
        target.write_text(svg, encoding="utf-8")
        written.append(target)
        print(f"[SUCCESS] Generated '{target}' (classic/{mode}, lvl={stats['level']}, xp={stats['total_commits']})")

    return written


def main() -> int:
    try:
        real_github_data = get_contribution_data()
        simulate_zombie_survival(real_github_data)
        return 0
    except Exception as err:
        print(f"[ERROR] {err}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
