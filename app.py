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
# 2. LIVE ESPN API FETCHER (CACHED 60s)
# ==========================================
@st.cache_data(ttl=60)
def fetch_live_big_ten_scores():
    url = "https://espn.com"
    results = {}
    try:
        resp = requests.get(url, timeout=6)
        data = resp.json()
        for event in data.get("events", []):
            comp = event["competitions"][0]
            competitors = comp["competitors"]
            home = next(c for c in competitors if c["homeAway"] == "home")
            away = next(c for c in competitors if c["homeAway"] == "away")
            h_abbr = home["team"]["abbreviation"]
            a_abbr = away["team"]["abbreviation"]
            status_type = comp["status"]["type"]["state"]  # pre, in, post
            detail = comp["status"]["type"]["shortDetail"]
            h_score = int(home.get("score", 0))
            a_score = int(away.get("score", 0))

            winner = None
            if status_type == "post":
                winner = h_abbr if h_score > a_score else a_abbr

            key = f"{a_abbr}@{h_abbr}"
            results[key] = {
                "state": status_type,
                "detail": detail,
                "away": a_abbr,
                "home": h_abbr,
                "away_score": a_score,
                "home_score": h_score,
                "winner": winner,
            }
    except Exception:
        pass
    return results


# ==========================================
# 3. CORE GAMES DATA (ALL IN CENTRAL TIME)
# ==========================================
KEY_GAMES = [
    {
        "id": "UCLA@USC",
        "label": "UCLA Bruins at USC Trojans",
        "window": "Window 2 • Afternoon Swing Game",
        "kickoff_ct": "2:30 PM CT",
        "tv": "NBC",
        "away": "UCLA",
        "home": "USC",
        "favorite": "USC (-4.5)",
        "fav_code": "USC",
        "dog_code": "UCLA",
        "note": "Primary 56% path wants USC to win so tonight's favorites lock Iowa in."
    },
    {
        "id": "PUR@IU",
        "label": "Purdue Boilermakers at Indiana Hoosiers",
        "window": "Window 3 • Prime Time",
        "kickoff_ct": "6:00 PM CT",
        "tv": "BTN",
        "away": "PUR",
        "home": "IU",
        "favorite": "Indiana (-23.5)",
        "fav_code": "IU",
        "dog_code": "PUR",
        "note": "Indiana winning creates the 4-way tiebreaker that sends Iowa vs. Oregon."
    },
    {
        "id": "WASH@ORE",
        "label": "Washington Huskies at Oregon Ducks",
        "window": "Window 3 • Prime Time",
        "kickoff_ct": "6:30 PM CT",
        "tv": "NBC",
        "away": "WASH",
        "home": "ORE",
        "favorite": "Oregon (-13.5)",
        "fav_code": "ORE",
        "dog_code": "WASH",
        "note": "If USC wins, root for Oregon. If UCLA wins, root for Washington upset."
    }
]

EARLY_GAMES = [
    {"matchup": "Michigan at Ohio State", "kickoff_ct": "11:00 AM CT", "tv": "FOX", "impact": "Eliminated after Iowa beat Nebraska; affects tiebreaker depth only."},
    {"matchup": "Illinois at Northwestern", "kickoff_ct": "11:30 AM CT", "tv": "BTN", "impact": "Deep 6-team analytics tiebreaker backup only."},
    {"matchup": "Penn State at Maryland", "kickoff_ct": "2:30 PM CT", "tv": "FS1", "impact": "Deep tiebreaker backup only."},
    {"matchup": "Michigan State at Rutgers", "kickoff_ct": "3:15 PM CT", "tv": "BTN", "impact": "Deep tiebreaker backup only."},
]

# ==========================================
# 4. CLINCH LOGIC ENGINE
# ==========================================
def evaluate_iowa_path(usc_win, iu_win, ore_win):
    """
    Returns (status_code, title, explanation, opponent)
    status_code: 'CLINCHED', 'ELIMINATED', 'ALIVE'
    """
    if usc_win is True and iu_win is True and ore_win is True:
        return ("CLINCHED", "CLINCHED: Iowa vs. Oregon in Indianapolis!",
                "USC, Indiana, and Oregon all won. The 4-way tiebreaker eliminates UCLA and Indiana, sending Iowa to face Oregon on Dec. 5.",
                "Oregon")

    if ore_win is False and iu_win is False:
        opp = "UCLA" if usc_win is False else "USC / Indiana"
        return ("CLINCHED", "CLINCHED: Iowa Advances via Oregon & Indiana Losses!",
                "With both Oregon and Indiana dropping to 6–3, Iowa (7–2) locks up a top-two spot in the Big Ten standings.",
                opp)

    if usc_win is False and ore_win is False and iu_win is True:
        return ("CLINCHED", "CLINCHED: Iowa vs. UCLA in Indianapolis!",
                "UCLA won the West Coast matchup and Washington upset Oregon, leaving UCLA (8–1) and Iowa (7–2) at the top.",
                "UCLA")

    if usc_win is False and ore_win is True:
        return ("ELIMINATED", "ELIMINATED: UCLA & Oregon Both Won",
                "UCLA finishes 8–1 and Oregon finishes 7–2 with the head-to-head/common-opponent edge, locking Iowa out of Indianapolis.",
                None)

    if usc_win is True and ore_win is False and iu_win is True:
        return ("ELIMINATED", "ELIMINATED: Washington Upset Backfired",
                "Because USC beat UCLA and Indiana beat Purdue, Washington's upset of Oregon leaves UCLA and Indiana ahead on tiebreakers.",
                None)

    if usc_win is None:
        return ("ALIVE", "ACTIVE: Watch UCLA @ USC (2:30 PM CT)",
                "Best Path (~56%): Root for USC (-4.5), Indiana (-23.5), and Oregon (-13.5) to all win. Backup Path: If UCLA wins, root for Washington to upset Oregon tonight.",
                "TBD")
    elif usc_win is True:
        return ("ALIVE", "USC WON! Now Root for INDIANA & OREGON Tonight",
                "USC did its part! Iowa now clinches if BOTH Indiana (6:00 PM CT) and Oregon (6:30 PM CT) win—OR if BOTH lose.",
                "Oregon (Likely)")
    else:
        return ("ALIVE", "UCLA WON! Now Root for WASHINGTON Upset Tonight",
                "With UCLA at 8–1, Iowa MUST have Washington upset Oregon at 6:30 PM CT (alongside an Indiana win or Purdue upset).",
                "UCLA (If Ore loses)")


# ==========================================
# 5. GRAPHVIZ BRACKET FLOWCHART GENERATOR
# ==========================================
def build_bracket_graphviz(usc_win, iu_win, ore_win):
    gold = "#FFCD00"
    green = "#2EA043"
    red = "#F85149"
    dim = "#3A3F4B"
    active_bg = "#1E222B"

    c_usc = gold if usc_win is True else (dim if usc_win is False else "#8B949E")
    c_ucla = gold if usc_win is False else (dim if usc_win is True else "#8B949E")

    c_a_fav = green if (usc_win is True and iu_win is True and ore_win is True) else (gold if usc_win is True else "#8B949E")
    c_a_elim = red if (usc_win is True and iu_win is True and ore_win is False) else dim

    c_b_win = green if (usc_win is False and ore_win is False) else (gold if usc_win is False else "#8B949E")
    c_b_elim = red if (usc_win is False and ore_win is True) else dim

    dot = f"""
    digraph G {{
        rankdir=LR;
        bgcolor="transparent";
        splines=polyline;
        nodesep=0.35;
        ranksep=0.55;
        node [shape=box, style="rounded,filled", fontname="Helvetica", fontsize=11, penwidth=2, fontcolor="white", fillcolor="{active_bg}"];
        edge [fontname="Helvetica", fontsize=10, penwidth=2];

        IOWA [label="IOWA HAWKEYES\\n10-2 (7-2 B1G)\\nBeat Nebraska 31-7", color="{gold}", penwidth=3];

        G1 [label="2:30 PM CT Swing Game\\nUCLA @ USC (-4.5)", color="{gold}"];

        USC_W [label="USC Wins (Favorite)\\n~56% Primary Path", color="{c_usc}"];
        UCLA_W [label="UCLA Wins (Upset)\\nBackup Path", color="{c_ucla}"];

        IOWA -> G1 [color="{gold}"];
        G1 -> USC_W [label=" USC", color="{c_usc}", fontcolor="{c_usc}"];
        G1 -> UCLA_W [label=" UCLA", color="{c_ucla}", fontcolor="{c_ucla}"];

        A1 [label="6:00 & 6:30 PM CT\\nIndiana + Oregon Both Win", color="{c_a_fav}"];
        A2 [label="6:30 PM CT\\nIndiana Wins + Oregon Loses", color="{c_a_elim}"];

        USC_W -> A1 [color="{c_a_fav}"];
        USC_W -> A2 [color="{c_a_elim}"];

        INDY_ORE [label="CLINCHED!\\nIowa vs. Oregon (Dec 5)", color="{green}", fillcolor="#142618"];
        OUT_1 [label="ELIMINATED\\nTiebreaker to UCLA/IU", color="{red}", fillcolor="#2A1517"];
