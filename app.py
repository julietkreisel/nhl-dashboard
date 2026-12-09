"""Quick NHL dashboard built on the public NHL web API (no key needed).

Run:  streamlit run app.py
"""
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

import pandas as pd
import plotly.express as px
import requests
import streamlit as st

API = "https://api-web.nhle.com/v1"
ACCENT = "#2563eb"
MUTED = "#94a3b8"
ET = ZoneInfo("America/New_York")  # Streamlit Cloud servers run on UTC

st.set_page_config(page_title="NHL Dashboard", page_icon="🏒", layout="wide")


@st.cache_data(ttl=60)
def get(path: str) -> dict:
    r = requests.get(f"{API}/{path}", timeout=15)
    r.raise_for_status()
    return r.json()


def name(obj) -> str:
    return obj.get("default", "") if isinstance(obj, dict) else str(obj or "")


# ---------- data ----------
@st.cache_data(ttl=60)
def load_standings() -> pd.DataFrame:
    rows = []
    for t in get("standings/now")["standings"]:
        rows.append({
            "Logo": t["teamLogo"],
            "Team": name(t["teamName"]),
            "Abbr": name(t["teamAbbrev"]),
            "Conf": t["conferenceName"],
            "Div": t["divisionName"],
            "GP": t["gamesPlayed"],
            "W": t["wins"],
            "L": t["losses"],
            "OTL": t["otLosses"],
            "PTS": t["points"],
            "P%": t["pointPctg"],
            "GF": t["goalFor"],
            "GA": t["goalAgainst"],
            "DIFF": t["goalDifferential"],
            "L10": f'{t["l10Wins"]}-{t["l10Losses"]}-{t["l10OtLosses"]}',
            "Streak": f'{t.get("streakCode", "")}{t.get("streakCount", "")}',
        })
    return pd.DataFrame(rows).sort_values(["PTS", "P%"], ascending=False)


def kpi(col, label, value, sub=None):
    col.metric(label, value)
    if sub:
        col.caption(sub)


def game_status(g: dict) -> str:
    state = g["gameState"]
    if state in ("FUT", "PRE"):
        t = datetime.fromisoformat(g["startTimeUTC"].replace("Z", "+00:00"))
        return t.astimezone(ET).strftime("%-I:%M %p ET")
    pd_ = g.get("periodDescriptor") or {}
    if state in ("OFF", "FINAL"):
        return "Final" + ("" if pd_.get("periodType") == "REG" else f' ({pd_.get("periodType")})')
    clock = g.get("clock") or {}
    period = pd_.get("periodType") if pd_.get("periodType") != "REG" else f'P{pd_.get("number")}'
    if clock.get("inIntermission"):
        return f"{period} intermission"
    return f'🔴 {period} · {clock.get("timeRemaining", "")}'


# ---------- header ----------
st.title("🏒 NHL Dashboard")
st.caption(f"Live from api-web.nhle.com · refreshed {datetime.now(ET).strftime('%b %-d, %-I:%M %p')} ET · cached 60s")
if st.button("Refresh now"):
    st.cache_data.clear()
    st.rerun()

standings = load_standings()
scores = get("score/now")
games = scores.get("games", [])
pts_leaders = get("skater-stats-leaders/current?categories=points&limit=1")["points"]

leader = standings.iloc[0]
top = pts_leaders[0] if pts_leaders else None
live = sum(g["gameState"] in ("LIVE", "CRIT") for g in games)

k1, k2, k3, k4 = st.columns(4)
kpi(k1, "Games today", len(games), f"{live} live" if live else None)
kpi(k2, "League leader", leader["Team"], f'{leader["PTS"]} pts')
kpi(k3, "Best goal diff", standings.loc[standings["DIFF"].idxmax(), "Abbr"], f'{standings["DIFF"].max():+d}')
if top:
    kpi(k4, "Points leader", f'{name(top["firstName"])} {name(top["lastName"])}', f'{top["value"]} pts')

# ---------- scoreboard ----------
st.subheader(f"Scoreboard · {scores.get('currentDate', '')}")
if not games:
    st.info("No games today.")
else:
    cols = st.columns(min(len(games), 4))
    for i, g in enumerate(games):
        a, h = g["awayTeam"], g["homeTeam"]
        with cols[i % len(cols)].container(border=True):
            st.caption(game_status(g))
            for side in (a, h):
                c1, c2, c3 = st.columns([1, 3, 1], vertical_alignment="center")
                c1.image(side["logo"], width=32)
                c2.markdown(f'**{side["abbrev"]}** {name(side.get("name"))}')
                if "score" in side:
                    c3.markdown(f'**{side["score"]}**')
            if g["gameState"] not in ("FUT", "PRE"):
                st.caption(f'SOG {a.get("sog", "-")}–{h.get("sog", "-")}')

# ---------- tabs ----------
tab_stand, tab_lead, tab_team = st.tabs(["Standings", "Leaders", "Team drilldown"])

with tab_stand:
    f1, f2 = st.columns([1, 3])
    view = f1.radio("Group by", ["League", "Conference", "Division"], horizontal=True)
    col_cfg = {
        "Logo": st.column_config.ImageColumn("", width="small"),
        "P%": st.column_config.NumberColumn(format="%.3f"),
        "DIFF": st.column_config.NumberColumn(format="%+d"),
    }
    show = standings.drop(columns=["Conf", "Div"])
    if view == "League":
        st.dataframe(show, hide_index=True, column_config=col_cfg, use_container_width=True, height=600)
    else:
        key = "Conf" if view == "Conference" else "Div"
        groups = sorted(standings[key].unique())
        gcols = st.columns(len(groups) if len(groups) <= 2 else 2)
        for i, grp in enumerate(groups):
            with gcols[i % len(gcols)]:
                st.markdown(f"**{grp}**")
                st.dataframe(show[standings[key] == grp], hide_index=True, column_config=col_cfg, use_container_width=True)

    c1, c2 = st.columns(2)
    with c1:
        bar = standings.sort_values("P%")
        fig = px.bar(bar, x="P%", y="Abbr", orientation="h", title="Points percentage",
                     hover_data=["Team", "PTS", "GP"], color_discrete_sequence=[ACCENT])
        fig.update_layout(height=700, yaxis_title=None, xaxis_title=None, margin=dict(l=0, r=0, t=40, b=0))
        fig.update_xaxes(tickformat=".0%")
        st.plotly_chart(fig, use_container_width=True)
    with c2:
        fig = px.scatter(standings, x="GF", y="GA", text="Abbr", title="Goals for vs. against",
                         hover_data=["Team", "DIFF"], color_discrete_sequence=[ACCENT])
        fig.update_traces(textposition="top center", marker=dict(size=9))
        fig.update_yaxes(autorange="reversed", title="Goals against (fewer = higher)")
        fig.update_xaxes(title="Goals for")
        avg_gf, avg_ga = standings["GF"].mean(), standings["GA"].mean()
        fig.add_vline(avg_gf, line_dash="dot", line_color=MUTED)
        fig.add_hline(avg_ga, line_dash="dot", line_color=MUTED)
        fig.add_annotation(x=1, y=1, xref="paper", yref="paper", text="Elite ↗", showarrow=False,
                           font=dict(color=MUTED), xanchor="right", yanchor="top")
        fig.update_layout(height=700, margin=dict(l=0, r=0, t=40, b=0))
        st.plotly_chart(fig, use_container_width=True)

with tab_lead:
    cats = {"Points": "points", "Goals": "goals", "Assists": "assists", "+/-": "plusMinus",
            "PP goals": "goalsPp", "Goalie SV%": "savePctg", "Goalie GAA": "goalsAgainstAverage", "Goalie wins": "wins"}
    choice = st.radio("Category", list(cats), horizontal=True)
    cat = cats[choice]
    kind = "goalie" if choice.startswith("Goalie") else "skater"
    data = get(f"{kind}-stats-leaders/current?categories={cat}&limit=15").get(cat, [])
    df = pd.DataFrame([{
        "": p["headshot"],
        "Player": f'{name(p["firstName"])} {name(p["lastName"])}',
        "Team": p["teamAbbrev"],
        "Pos": p.get("position", "G"),
        choice: p["value"],
    } for p in data])
    if df.empty:
        st.info("No data for this category yet.")
    else:
        c1, c2 = st.columns([2, 3])
        fmt = "%.3f" if cat == "savePctg" else "%.2f" if cat == "goalsAgainstAverage" else "%d"
        c1.dataframe(df, hide_index=True, use_container_width=True, height=560,
                     column_config={"": st.column_config.ImageColumn(width="small"),
                                    choice: st.column_config.NumberColumn(format=fmt)})
        fig = px.bar(df.iloc[::-1], x=choice, y="Player", orientation="h", text=choice,
                     hover_data=["Team"], color_discrete_sequence=[ACCENT])
        fig.update_traces(texttemplate="%{text:.3f}" if cat == "savePctg" else
                          "%{text:.2f}" if cat == "goalsAgainstAverage" else "%{text}")
        if cat in ("savePctg", "goalsAgainstAverage"):
            lo, hi = df[choice].min(), df[choice].max()
            pad = (hi - lo) * 0.5 or 0.01
            fig.update_xaxes(range=[lo - pad, hi + pad / 2])
        fig.update_layout(height=560, yaxis_title=None, xaxis_title=None, margin=dict(l=0, r=0, t=10, b=0))
        c2.plotly_chart(fig, use_container_width=True)

with tab_team:
    teams = standings.sort_values("Team")
    abbr = st.selectbox("Team", teams["Abbr"], format_func=lambda a: teams.set_index("Abbr").loc[a, "Team"])
    row = standings.set_index("Abbr").loc[abbr]
    rank = list(standings["Abbr"]).index(abbr) + 1
    t1, t2, t3, t4, t5 = st.columns(5)
    t1.image(row["Logo"], width=72)
    kpi(t2, "Record", f'{row["W"]}-{row["L"]}-{row["OTL"]}', f"#{rank} in league")
    kpi(t3, "Points", row["PTS"], f'{row["P%"]:.3f} P%')
    kpi(t4, "Goal diff", f'{row["DIFF"]:+d}', f'{row["GF"]} GF · {row["GA"]} GA')
    kpi(t5, "Last 10", row["L10"], f'Streak {row["Streak"]}')

    club = get(f"club-stats/{abbr}/now")
    sk = pd.DataFrame([{
        "": s["headshot"],
        "Player": f'{name(s["firstName"])} {name(s["lastName"])}',
        "Pos": s["positionCode"],
        "GP": s["gamesPlayed"], "G": s["goals"], "A": s["assists"], "P": s["points"],
        "+/-": s["plusMinus"], "PIM": s["penaltyMinutes"], "SOG": s["shots"],
        "SH%": s["shootingPctg"],
        "TOI/GP": f'{int(s["avgTimeOnIcePerGame"] // 60)}:{int(s["avgTimeOnIcePerGame"] % 60):02d}',
    } for s in club.get("skaters", [])]).sort_values("P", ascending=False)
    go = pd.DataFrame([{
        "": g["headshot"],
        "Goalie": f'{name(g["firstName"])} {name(g["lastName"])}',
        "GP": g["gamesPlayed"], "W": g["wins"], "L": g["losses"], "OTL": g["overtimeLosses"],
        "GAA": g["goalsAgainstAverage"], "SV%": g["savePercentage"], "SO": g["shutouts"],
    } for g in club.get("goalies", [])]).sort_values("GP", ascending=False)

    c1, c2 = st.columns([3, 2])
    with c1:
        st.markdown("**Skaters**")
        st.dataframe(sk, hide_index=True, use_container_width=True, height=520,
                     column_config={"": st.column_config.ImageColumn(width="small"),
                                    "SH%": st.column_config.NumberColumn(format="percent")})
    with c2:
        top10 = sk.head(10).iloc[::-1].melt(id_vars="Player", value_vars=["G", "A"], var_name="Type", value_name="Count")
        fig = px.bar(top10, x="Count", y="Player", color="Type", orientation="h", title="Top 10 scorers",
                     color_discrete_map={"G": ACCENT, "A": "#93c5fd"})
        fig.update_layout(height=380, yaxis_title=None, xaxis_title=None, legend_title=None,
                          margin=dict(l=0, r=0, t=40, b=0))
        st.plotly_chart(fig, use_container_width=True)
        st.markdown("**Goalies**")
        st.dataframe(go, hide_index=True, use_container_width=True,
                     column_config={"": st.column_config.ImageColumn(width="small"),
                                    "GAA": st.column_config.NumberColumn(format="%.2f"),
                                    "SV%": st.column_config.NumberColumn(format="%.3f")})
