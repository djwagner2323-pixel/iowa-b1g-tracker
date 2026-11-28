import streamlit as st
import requests
from datetime import datetime
from zoneinfo import ZoneInfo

st.set_page_config(page_title="Iowa Big Ten Path", page_icon="🏈", layout="centered")

CT = ZoneInfo("America/Chicago")
now_ct = datetime.now(CT).strftime("%I:%M %p CT")

st.markdown(f"""
<div style="background:#111;border-left:6px solid #FFCD00;padding:16px;border-radius:8px;margin-bottom:16px;">
<h2 style="color:#FFCD00;margin:0;">🏈 Iowa Big Ten Championship Path</h2>
<p style="color:#ddd;margin:4px 0 0;">Live Tiebreaker Tracker • Updated {now_ct}</p>
</div>
""", unsafe_allow_html=True)

mode = st.radio("Mode", ["📡 Live ESPN Scores", "🎛️ Manual Simulator"], horizontal=True)

if st.button("🔄 Refresh Scores"):
    st.cache_data.clear()
    st.rerun()

@st.cache_data(ttl=60)
def get_scores():
    url = "https://espn.com"
    out = {}
    try:
        r = requests.get(url, timeout=6).json()
        for ev in r.get("events", []):
            comp = ev["competitions"][0]
            teams = comp["competitors"]
            t1, s1 = teams[0]["team"]["location"], int(teams[0].get("score", 0) or 0)
            t2, s2 = teams[1]["team"]["location"], int(teams[1].get("score", 0) or 0)
            st_state = comp["status"]["type"]["state"]
            detail = comp["status"]["type"]["shortDetail"]
            for pair in [("Indiana","Purdue"),("USC","UCLA"),("Oregon","Washington"),("Penn State","Maryland"),("Michigan State","Rutgers")]:
                if t1 in pair and t2 in pair:
                    out[f"{pair[0]} vs {pair[1]}"] = (t1, s1, t2, s2, st_state, detail)
    except Exception:
        pass
    return out

scores = get_scores()

games = [
    ("Indiana vs Purdue", "Indiana", "Purdue", "11:00 AM CT • FOX"),
    ("USC vs UCLA", "USC", "UCLA", "2:30 PM CT • NBC"),
    ("Oregon vs Washington", "Oregon", "Washington", "6:30 PM CT • NBC"),
    ("Penn State vs Maryland", "Penn State", "Maryland", "2:30 PM CT • BTN"),
    ("Michigan State vs Rutgers", "Rutgers", "Michigan State", "2:30 PM CT • FS1"),
]

picks = {}
for label, root, opp, info in games:
    live = scores.get(label)
    if mode.startswith("📡"):
        if live and live[4] != "pre":
            picks[label] = live[0] if live[1] >= live[3] else live[2]
        else:
            picks[label] = root
    else:
        picks[label] = st.radio(f"{label} ({info})", [root, opp], horizontal=True, key=label)

ind = picks["Indiana vs Purdue"] == "Indiana"
usc = picks["USC vs UCLA"] == "USC"
ore = picks["Oregon vs Washington"] == "Oregon"
psu = picks["Penn State vs Maryland"] == "Penn State"
rut = picks["Michigan State vs Rutgers"] == "Rutgers"

clinched = (
    (ind and usc and ore)
    or (ind and usc and not ore and psu)
    or (ind and not usc and ore and rut)
    or (not ind and usc and ore and psu and rut)
    or (ind and not usc and not ore and psu and rut)
    or (not ind and usc and not ore and psu and rut)
)

if clinched:
    st.success("✅ IOWA CLINCHES A SPOT IN THE BIG TEN CHAMPIONSHIP GAME!")
else:
    st.error("❌ IOWA ELIMINATED UNDER THIS SCENARIO — Flip USC, Oregon, or backup games.")

st.subheader("🗓️ Today's Big Ten Rooting Guide (Sat, Nov 28)")
for label, root, opp, info in games:
    live = scores.get(label)
    score_txt = f"{live[0]} {live[1]} — {live[2]} {live[3]} ({live[5]})" if live else "Scheduled"
    tag = "✅ Rooting Pick" if picks[label] == root else "⚠️ Upset"
    st.info(f"**{label}** ({info})\n\nScore: **{score_txt}** | Winner Picked: **{picks[label]}** ({tag})")

st.subheader("🏆 Championship & CFP Schedule (Central Time)")
st.table([
    {"Round": "Big Ten Championship", "Date": "Fri, Dec 5", "Time": "7:00 PM CT", "TV": "FOX"},
    {"Round": "CFP First Round", "Date": "Dec 18–19", "Time": "TBD CT", "TV": "ESPN / TNT"},
    {"Round": "CFP Quarterfinals", "Date": "Dec 30–31", "Time": "TBD CT", "TV": "ESPN"},
    {"Round": "CFP Semifinals", "Date": "Jan 14–15", "Time": "6:30 PM CT", "TV": "ESPN"},
    {"Round": "CFP National Title", "Date": "Mon, Jan 25", "Time": "6:30 PM CT", "TV": "ESPN"},
])
