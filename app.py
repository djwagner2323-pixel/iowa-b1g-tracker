import datetime
import requests
import streamlit as st
from streamlit_autorefresh import st_autorefresh

st.set_page_config(
    page_title="Iowa Big Ten Championship Path",
    page_icon="🏈",
    layout="centered",
)

st_autorefresh(interval=60000, key="scoreboard_autorefresh")

st.markdown(
    """
    <style>
      .stApp { background-color: #f4f5f7; }
      .header-box {
        background-color: #111111;
        color: #ffffff;
        padding: 24px 28px;
        border-radius: 10px;
        border-bottom: 5px solid #ffcd00;
        margin-bottom: 20px;
      }
      .header-box h1 {
        color: #ffffff !important;
        font-size: 1.5rem !important;
        font-weight: 800 !important;
        margin: 0 0 6px 0 !important;
        text-transform: uppercase;
        letter-spacing: 0.03em;
      }
      .header-box p {
        color: #ffcd00 !important;
        font-size: 0.9rem !important;
        font-weight: 600 !important;
        margin: 0 !important;
      }
      .window-header {
        font-size: 0.85rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        color: #5a6270;
        border-bottom: 2px solid #e1e4e8;
        padding-bottom: 6px;
        margin: 20px 0 12px 0;
      }
      .game-card {
        display: flex;
        justify-content: space-between;
        align-items: center;
        background-color: #ffffff;
        padding: 12px 16px;
        border-radius: 8px;
        border: 1px solid #e1e4e8;
        margin-bottom: 8px;
        font-size: 0.92rem;
      }
      .game-card.primary {
        background-color: #fffdf2;
        border-color: #ffcd00;
        border-left: 5px solid #ffcd00;
      }
      .game-left {
        display: flex;
        align-items: center;
        gap: 12px;
        flex-wrap: wrap;
      }
      .matchup-text { font-weight: 600; color: #1a1a1a; }
      .score-pill {
        font-weight: 800;
        font-size: 0.85rem;
        color: #111111;
        background: #e1e4e8;
        padding: 3px 8px;
        border-radius: 5px;
      }
      .score-pill.live { background: #d73a49; color: #ffffff; }
      .root-badge {
        font-weight: 800;
        font-size: 0.78rem;
        padding: 4px 10px;
        border-radius: 6px;
        background-color: #111111;
        color: #ffcd00;
        text-transform: uppercase;
        letter-spacing: 0.04em;
        white-space: nowrap;
      }
      .root-badge.secondary { background-color: #e1e4e8; color: #1a1a1a; }
      .status-banner {
        padding: 18px 22px;
        border-radius: 10px;
        font-weight: 700;
        font-size: 1.05rem;
        margin: 16px 0;
        text-align: center;
      }
      .status-clinched {
        background-color: #111111;
        color: #ffcd00;
        border: 2px solid #ffcd00;
      }
      .status-alive {
        background-color: #ffffff;
        color: #1a1a1a;
        border: 1px solid #d0d7de;
      }
      .status-eliminated {
        background-color: #ffeef0;
        color: #b31d28;
        border: 1px solid #f97583;
      }
    </style>
    """,
    unsafe_allow_html=True,
)

GAMES = [
    {"key": "osu_mich", "window": "Early Window • 11:00 AM – 2:30 PM CST", "time": "11:00 AM", "tv": "FOX", "away": "Ohio State", "home": "Michigan", "root": "Ohio State", "primary": True},
    {"key": "ind_pur", "window": "Early Window • 11:00 AM – 2:30 PM CST", "time": "11:00 AM", "tv": "BTN", "away": "Indiana", "home": "Purdue", "root": "Purdue", "primary": False},
    {"key": "rut_msu", "window": "Early Window • 11:00 AM – 2:30 PM CST", "time": "2:30 PM", "tv": "FS1", "away": "Rutgers", "home": "Michigan State", "root": "Rutgers", "primary": False},
    {"key": "md_psu", "window": "Early Window • 11:00 AM – 2:30 PM CST", "time": "2:30 PM", "tv": "BTN", "away": "Maryland", "home": "Penn State", "root": "Maryland", "primary": False},
    {"key": "wash_ore", "window": "Late Window • 6:30 PM – 9:30 PM CST", "time": "6:30 PM", "tv": "NBC", "away": "Washington", "home": "Oregon", "root": "Washington", "primary": True},
    {"key": "ucla_usc", "window": "Late Window • 6:30 PM – 9:30 PM CST", "time": "9:30 PM", "tv": "FOX", "away": "UCLA", "home": "USC", "root": "UCLA", "primary": True},
]

@st.cache_data(ttl=55)
def fetch_live_scores():
    url = "https://espn.com"
    live_data = {}
    try:
        resp = requests.get(url, timeout=5)
        data = resp.json()
        for event in data.get("events", []):
            competitions = event.get("competitions", [])
            if not competitions:
                continue
            comp = competitions[0]
            competitors = comp.get("competitors", [])
            status_obj = event.get("status", {}).get("type", {})
            state = status_obj.get("state", "pre")
            detail = status_obj.get("shortDetail", "")
            if len(competitors) == 2:
                teams = {}
                winner = None
                for c in competitors:
                    name = c.get("team", {}).get("location", "")
                    score = c.get("score", "0")
                    teams[name] = score
                    if state == "post" and c.get("winner"):
                        winner = name
                live_data[frozenset(teams.keys())] = {
                    "state": state,
                    "detail": detail,
                    "scores": teams,
                    "winner": winner,
                }
    except Exception:
        pass
    return live_data

def get_status_banner(outcomes):
    osu_mich = outcomes["osu_mich"]
    wash_ore = outcomes["wash_ore"]
    ucla_usc = outcomes["ucla_usc"]
    ind_pur = outcomes["ind_pur"]
    rut_msu = outcomes["rut_msu"]
    md_psu = outcomes["md_psu"]

    if osu_mich == "Michigan":
        return '<div class="status-banner status-eliminated">❌ ELIMINATED: A Michigan win eliminates Iowa from Big Ten Championship contention.</div>'
    if osu_mich == "Ohio State" and wash_ore == "Washington" and ucla_usc == "UCLA":
        return '<div class="status-banner status-clinched">🏆 CLINCHED! Iowa is heading to Indianapolis for the Big Ten Championship Game!</div>'
    if osu_mich == "Ohio State" and wash_ore == "Washington" and ucla_usc == "USC" and (ind_pur == "Purdue" or rut_msu == "Rutgers" or md_psu == "Maryland"):
        return '<div class="status-banner status-clinched">🏆 CLINCHED VIA TIEBREAKER! Iowa advances to Indianapolis!</div>'
    if osu_mich == "Ohio State" and wash_ore == "Oregon" and ucla_usc == "UCLA" and ind_pur == "Purdue" and rut_msu == "Rutgers":
        return '<div class="status-banner status-clinched">🏆 CLINCHED VIA MULTI-TEAM TIEBREAKER! Iowa advances to Indianapolis!</div>'
    if all(v != "Pending" for v in outcomes.values()):
        return '<div class="status-banner status-eliminated">❌ ELIMINATED: Tiebreakers do not fall in Iowa\'s favor under these results.</div>'
    return '<div class="status-banner status-alive">⏳ IN CONTENTION: Waiting on remaining games to finish.</div>'

st.markdown(
    """
    <div class="header-box">
      <h1>🏈 Iowa Big Ten Championship Path</h1>
      <p>Saturday, November 28, 2026 • Live Scoreboard & Clinch Tracker</p>
    </div>
    """,
    unsafe_allow_html=True,
)

mode = st.radio(
    "View Mode",
    ["📡 Live Auto-Updating Scoreboard", "🎛️ Manual What-If Simulator"],
    horizontal=True,
)

live_scores = fetch_live_scores()
outcomes = {}

if mode == "📡 Live Auto-Updating Scoreboard":
    st.caption(f"Auto-updates every 60 seconds • Last sync: {datetime.datetime.now().strftime('%I:%M:%S %p CST')}")
    current_window = ""
    for g in GAMES:
        if g["window"] != current_window:
            current_window = g["window"]
            st.markdown(f'<div class="window-header">{current_window}</div>', unsafe_allow_html=True)

        match_info = live_scores.get(frozenset([g["away"], g["home"]]))
        card_class = "game-card primary" if g["primary"] else "game-card"
        badge_class = "root-badge" if g["primary"] else "root-badge secondary"

        if match_info and match_info["state"] in ("in", "post"):
            away_sc = match_info["scores"].get(g["away"], "0")
            home_sc = match_info["scores"].get(g["home"], "0")
            pill_class = "score-pill live" if match_info["state"] == "in" else "score-pill"
            status_html = f'<span class="{pill_class}">{g["away"]} {away_sc} - {g["home"]} {home_sc} ({match_info["detail"]})</span>'
            outcomes[g["key"]] = match_info["winner"] or "Pending"
        else:
            status_html = f'<span class="score-pill">{g["time"]} • {g["tv"]}</span>'
            outcomes[g["key"]] = "Pending"

        st.markdown(
            f"""
            <div class="{card_class}">
              <div class="game-left">
                <span class="matchup-text">{g["away"]} @ {g["home"]}</span>
                {status_html}
              </div>
              <span class="{badge_class}">Root: {g["root"]}</span>
            </div>
            """,
            unsafe_allow_html=True,
        )
else:
    st.caption("Tap winners below to test hypothetical scenarios (completed games are pre-filled):")
    col1, col2 = st.columns(2)
    for g in GAMES:
        target_col = col1 if g["primary"] else col2
        match_info = live_scores.get(frozenset([g["away"], g["home"]]))
        default_val = match_info["winner"] if (match_info and match_info["winner"] in [g["away"], g["home"]]) else "Pending"
        options = ["Pending", g["away"], g["home"]]
        with target_col:
            outcomes[g["key"]] = st.radio(
                f"{g['time']} • {g['away']} @ {g['home']} (Root: {g['root']})",
                options,
                index=options.index(default_val),
                horizontal=True,
            )

banner_html = get_status_banner(outcomes)
