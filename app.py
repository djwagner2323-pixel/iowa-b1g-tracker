import streamlit as st
import requests
import pandas as pd
from datetime import datetime
from zoneinfo import ZoneInfo

# ==========================================
# 1. PAGE CONFIG & MOBILE-FIRST STYLING
# ==========================================
st.set_page_config(
    page_title="Iowa Big Ten Championship Path",
    page_icon="🏈",
    layout="wide",
    initial_sidebar_state="collapsed"
)

st.markdown("""
<style>
    .main { background-color: #0E1117; }
    .hawkeye-banner {
        background: linear-gradient(90deg, #000000 0%, #1C1C1C 100%);
        border-left: 6px solid #FFCD00;
        padding: 16px 20px;
        border-radius: 8px;
        margin-bottom: 16px;
    }
    .hawkeye-banner h1 {
        color: #FFCD00;
        margin: 0;
        font-size: 1.65rem;
    }
    .hawkeye-banner p {
        color: #E0E0E0;
        margin: 4px 0 0 0;
        font-size: 0.95rem;
    }
    .status-card {
        background-color: #1A1D24;
        border: 1px solid #2E3440;
        border-radius: 8px;
        padding: 14px 18px;
        margin-bottom: 14px;
    }
    .clinch-card {
        background-color: #142618;
        border: 2px solid #2EA043;
        border-radius: 8px;
        padding: 16px;
        margin-bottom: 16px;
    }
    .elim-card {
        background-color: #2A1517;
        border: 2px solid #F85149;
        border-radius: 8px;
        padding: 16px;
        margin-bottom: 16px;
    }
    div.stButton > button {
        width: 100%;
        min-height: 46px;
        font-weight: 600;
        border-radius: 8px;
    }
</style>
""", unsafe_allow_html=True)

CT = ZoneInfo("America/Chicago")

# ==========================================
# 2. GAME DEFINITIONS & SCENARIO ENGINE
# ==========================================
GAMES = [
    {
        "id": "ind_pur",
        "label": "Indiana vs. Purdue",
        "teams": ["Indiana", "Purdue"],
        "default_root": "Indiana",
        "time_ct": "11:00 AM CT",
        "tv": "FOX",
        "tier": "Primary Rooting Guide (Highest Probability Path ~56%)",
        "note": "Indiana win locks in top-tier tiebreaker strength for Iowa."
    },
    {
        "id": "usc_ucla",
        "label": "USC vs. UCLA",
        "teams": ["USC", "UCLA"],
        "default_root": "USC",
        "time_ct": "2:30 PM CT",
        "tv": "NBC",
        "tier": "Primary Rooting Guide (Highest Probability Path ~56%)",
        "note": "USC win is the highest-probability anchor for Iowa's tiebreaker."
    },
    {
        "id": "ore_wash",
        "label": "Oregon vs. Washington",
        "teams": ["Oregon", "Washington"],
        "default_root": "Oregon",
        "time_ct": "6:30 PM CT",
        "tv": "NBC",
        "tier": "Primary Rooting Guide (Highest Probability Path ~56%)",
        "note": "Oregon win completes the primary 3-game clinching path."
    },
    {
        "id": "psu_md",
        "label": "Penn State vs. Maryland",
        "teams": ["Penn State", "Maryland"],
        "default_root": "Penn State",
        "time_ct": "2:30 PM CT",
        "tv": "BTN",
        "tier": "Secondary / Backup Tiebreaker Games",
        "note": "Affects opponent win-percentage tiebreakers if primary path splits."
    },
    {
        "id": "msu_rut",
        "label": "Michigan State vs. Rutgers",
        "teams": ["Michigan State", "Rutgers"],
        "default_root": "Rutgers",
        "time_ct": "2:30 PM CT",
        "tv": "FS1",
        "tier": "Secondary / Backup Tiebreaker Games",
        "note": "Down-ballot Big Ten cumulative record factor."
    }
]

def evaluate_iowa_clinch(picks: dict):
    """
    Evaluates the 6 official Big Ten tiebreaker scenarios for Iowa.
    Returns (status_code, title, explanation).
    """
    ind = picks.get("ind_pur") == "Indiana"
    usc = picks.get("usc_ucla") == "USC"
    ore = picks.get("ore_wash") == "Oregon"
    psu = picks.get("psu_md") == "Penn State"
    rut = picks.get("msu_rut") == "Rutgers"

    # Scenario 1: Primary Path (Indiana + USC + Oregon)
    if ind and usc and ore:
        return (
            "CLINCH",
            "IOWA CLINCHES BIG TEN CHAMPIONSHIP BERTH (Primary Path)",
            "Wins by Indiana, USC, and Oregon give Iowa the highest-probability (~56%) tiebreaker edge to reach Indianapolis."
        )
    # Scenario 2: Indiana + USC + Washington + Penn State
    if ind and usc and not ore and psu:
        return (
            "CLINCH",
            "IOWA CLINCHES BIG TEN CHAMPIONSHIP BERTH (Scenario 2)",
            "Washington's upset of Oregon is offset by Indiana, USC, and Penn State wins preserving Iowa's conference opponent win %."
        )
    # Scenario 3: Indiana + UCLA + Oregon + Rutgers
    if ind and not usc and ore and rut:
        return (
            "CLINCH",
            "IOWA CLINCHES BIG TEN CHAMPIONSHIP BERTH (Scenario 3)",
            "UCLA's upset of USC is covered by Indiana, Oregon, and Rutgers wins holding Iowa's cumulative opponent record."
        )
    # Scenario 4: Purdue + USC + Oregon + Penn State + Rutgers
    if not ind and usc and ore and psu and rut:
        return (
            "CLINCH",
            "IOWA CLINCHES BIG TEN CHAMPIONSHIP BERTH (Scenario 4)",
            "Purdue's upset of Indiana requires USC, Oregon, Penn State, and Rutgers to all win to keep Iowa ahead on tiebreakers."
        )
    # Scenario 5: Indiana + UCLA + Washington + Penn State + Rutgers
    if ind and not usc and not ore and psu and rut:
        return (
            "CLINCH",
            "IOWA CLINCHES BIG TEN CHAMPIONSHIP BERTH (Chaos Backup Scenario 5)",
            "Both West Coast favorites fell, but Indiana, Penn State, and Rutgers wins rescue Iowa's multi-team tiebreaker."
        )
    # Scenario 6: Purdue + USC + Washington + Penn State + Rutgers
    if not ind and usc and not ore and psu and rut:
        return (
            "CLINCH",
            "IOWA CLINCHES BIG TEN CHAMPIONSHIP BERTH (Chaos Backup Scenario 6)",
            "USC's win paired with Indiana and Oregon losses holds only because Penn State and Rutgers both won."
        )

    return (
        "ELIM",
        "IOWA ELIMINATED UNDER THIS COMBINATION",
        "This specific combination of outcomes drops Iowa behind on Big Ten multi-team tiebreakers. Flip USC, Oregon, or backup games to restore a clinching path."
    )

# ==========================================
# 3. LIVE ESPN API FETCHER (CACHED 60s)
# ==========================================
@st.cache_data(ttl=60)
def fetch_live_big_ten_scores():
    url = "https://espn.com"
    results = {}
    try:
        resp = requests.get(url, timeout=6)
        resp.raise_for_status()
        data = resp.json()
        for event in data.get("events", []):
            comp = event["competitions"][0]
            competitors = comp.get("competitors", [])
            if len(competitors) < 2:
                continue

            team_map = {}
            for c in competitors:
                name = c["team"]["location"]
                score = int(c.get("score", 0) or 0)
                team_map[name] = score

            status_state = comp["status"]["type"]["state"]  # pre, in, post
            status_detail = comp["status"]["type"]["shortDetail"]

            for g in GAMES:
                t1, t2 = g["teams"]
                if t1 in team_map and t2 in team_map:
                    s1, s2 = team_map[t1], team_map[t2]
                    if status_state == "pre":
                        leader = g["default_root"]
                    else:
                        leader = t1 if s1 >= s2 else t2
                    results[g["id"]] = {
                        "t1": t1,
                        "s1": s1,
                        "t2": t2,
                        "s2": s2,
                        "state": status_state,
                        "detail": status_detail,
                        "leader": leader
                    }
    except Exception:
        pass
    return results

# ==========================================
# 4. GRAPHVIZ INTERACTIVE BRACKET
# ==========================================
def render_bracket_graphviz(picks: dict, clinched: bool):
    ind_col = "#FFCD00" if picks["ind_pur"] == "Indiana" else "#555555"
    usc_col = "#FFCD00" if picks["usc_ucla"] == "USC" else "#555555"
    ore_col = "#FFCD00" if picks["ore_wash"] == "Oregon" else "#555555"
    iowa_col = "#2EA043" if clinched else "#F85149"
    iowa_label = "IOWA HAWKEYES\\n(CLINCHED B1G TITLE GAME)" if clinched else "IOWA HAWKEYES\\n(ELIMINATED)"

    dot = f"""
    digraph B1G {{
        rankdir=LR;
        bgcolor="#0E1117";
        node [shape=box, style="rounded,filled", fontname="Helvetica", fontsize=11, fontcolor="#FFFFFF", color="#3A3F4B", fillcolor="#1A1D24"];
        edge [color="#555555", penwidth=2];

        G1 [label="11:00 AM CT | FOX\\nIndiana vs Purdue\\nWinner: {picks['ind_pur']}", color="{ind_col}", penwidth=2.5];
        G2 [label="2:30 PM CT | NBC\\nUSC vs UCLA\\nWinner: {picks['usc_ucla']}", color="{usc_col}", penwidth=2.5];
        G3 [label="6:30 PM CT | NBC\\nOregon vs Washington\\nWinner: {picks['ore_wash']}", color="{ore_col}", penwidth=2.5];
        G4 [label="Backup Tiebreakers\\nPSU/MD: {picks['psu_md']}\\nMSU/RUT: {picks['msu_rut']}", color="#FFCD00"];

        TB [label="Big Ten Multi-Team\\nTiebreaker Matrix", fillcolor="#252A34", color="#FFCD00"];
        IOWA [label="{iowa_label}", fillcolor="{iowa_col}", fontcolor="#FFFFFF", penwidth=3];
        INDY [label="Dec 5 | 7:00 PM CT\\nBig Ten Championship\\n(Indianapolis)", fillcolor="#1A1D24", color="{iowa_col}"];

        G1 -> TB [color="{ind_col}"];
        G2 -> TB [color="{usc_col}"];
        G3 -> TB [color="{ore_col}"];
        G4 -> TB [style=dashed, color="#888888"];
        TB -> IOWA [color="{iowa_col}", penwidth=3];
        IOWA -> INDY [color="{iowa_col}", style={"solid" if clinched else "dashed"}];
    }}
    """
st.graphviz_chart(dot, use_container_width=True)

==========================================


5. MAIN UI LAYOUT (MOBILE-FRIENDLY)


==========================================

now_ct = datetime.now(CT).strftime("%a, %b %d, %Y • %I:%M:%S %p CT")
st.markdown(f"""

🏈 Iowa Big Ten Championship Path
Live Tiebreaker Tracker & Scenario Simulator • Updated {now_ct}
""", unsafe_allow_html=True)

Top-level Mode Switcher (Mobile Friendly - No Sidebar Required)

col_mode, col_refresh = st.columns([3, 1])
with col_mode:
mode = st.radio(
"Tracker Mode",
["📡 Live ESPN Scoreboard Mode", "🎛️ Manual 'What-If' Simulator"],
horizontal=True,
label_visibility="collapsed"
)
with col_refresh:
if st.button("🔄 Refresh Scores"):
st.cache_data.clear()
st.rerun()
live_data = fetch_live_big_ten_scores()

Determine active picks based on mode

active_picks = {}
if mode.startswith("📡"):
for g in GAMES:
gid = g["id"]
if gid in live_data:
active_picks[gid] = live_data[gid]["leader"]
else:
active_picks[gid] = g["default_root"]
else:
st.markdown("### 🎛️ Tap Winners to Simulate Iowa's Path")
for g in GAMES:
gid = g["id"]
default_idx = g["teams"].index(g["default_root"])
choice = st.radio(
f"{g['label']} ({g['time_ct']} • {g['tv']})",
g["teams"],
index=default_idx,
horizontal=True,
key=f"manual_{gid}"
)
active_picks[gid] = choice

Evaluate Iowa Status

status_code, status_title, status_desc = evaluate_iowa_clinch(active_picks)
card_class = "clinch-card" if status_code == "CLINCH" else "elim-card"
st.markdown(f"""

{status_title}
{status_desc}
""", unsafe_allow_html=True)

Interactive Bracket Diagram

st.subheader("📊 Live Scenario & Tiebreaker Bracket")
render_bracket_graphviz(active_picks, status_code == "CLINCH")

Chronological Season Tiers

st.subheader("🗓️ Tier 1: Today's Big Ten Rooting Guide (Sat, Nov 28)")
for g in GAMES:
gid = g["id"]
info = live_data.get(gid)
if info:
score_str = f"{info['t1']} {info['s1']} — {info['t2']} {info['s2']} ({info['detail']})"
else:
score_str = f"{g['teams'][0]} vs. {g['teams'][1]} (Scheduled • {g['time_ct']})"
picked = active_picks[gid]
badge = "✅ Rooting Pick" if picked == g["default_root"] else "⚠️ Upset / Alt Path"
st.markdown(f"""


{g['time_ct']} • {g['tv']}
{badge}: {picked}

{score_str}
{g['note']}
""", unsafe_allow_html=True)
st.subheader("🏆 Tier 2 & 3: Postseason Schedule (Central Time)")
postseason_df = pd.DataFrame([
{"Tier": "Championship Week", "Date": "Fri, Dec 5, 2026", "Time (CT)": "7:00 PM CT", "Event": "Big Ten Championship Game (Indianapolis, IN)", "Network": "FOX"},
{"Tier": "CFP First Round", "Date": "Fri–Sat, Dec 18–19, 2026", "Time (CT)": "TBD CT", "Event": "College Football Playoff First Round (Campus Sites)", "Network": "ESPN / TNT"},
{"Tier": "CFP Quarterfinals", "Date": "Wed–Thu, Dec 30–31, 2026", "Time (CT)": "TBD CT", "Event": "Fiesta, Orange, Rose & Sugar Bowls", "Network": "ESPN"},
{"Tier": "CFP Semifinals", "Date": "Thu–Fri, Jan 14–15, 2027", "Time (CT)": "6:30 PM CT", "Event": "Cotton Bowl & Peach Bowl", "Network": "ESPN"},
{"Tier": "CFP National Title", "Date": "Mon, Jan 25, 2027", "Time (CT)": "6:30 PM CT", "Event": "CFP National Championship Game", "Network": "ESPN"},
])
st.dataframe(postseason_df, use_container_width=True, hide_index=True)
