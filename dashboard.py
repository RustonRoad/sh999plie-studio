"""Local read-only dashboard: streamlit run dashboard.py --server.address 127.0.0.1."""
import json
from pathlib import Path
import pandas as pd
import streamlit as st

st.set_page_config(page_title="SH999PLiE Studio", layout="wide")
st.title("SH999PLiE Studio")
path = Path("data/report.json")
if not path.exists():
    st.info("Run studio.py to create a local report first. No data has been fabricated.")
    st.stop()
data = json.loads(path.read_text(encoding="utf-8"))
st.caption(f"{data['mode']} access | {data['start']} to {data['end']} | snapshot: {data['generatedAt']}")
videos = pd.DataFrame(data["catalog"])
st.metric("Videos retrieved", len(videos))
if data["catalog_missing"]:
    st.warning(f"{data['catalog_missing']} upload IDs were not returned or visible.")
if not videos.empty:
    tabs = st.tabs(["Catalog", "Search & traffic", "Performance", "Retention", "Competitors"])
else:
    st.info("No videos returned.")
    tabs = st.tabs(["Catalog", "Search & traffic", "Performance", "Retention", "Competitors"])

def show(key):
    item = data["analytics"].get(key)
    if not item or item["status"] != "ok":
        st.info("Report unavailable: owner authorization or supported data may be required.")
        return pd.DataFrame()
    frame = pd.DataFrame(item["rows"])
    if frame.empty:
        st.info("No data returned for this date range.")
    else:
        st.dataframe(frame, hide_index=True, use_container_width=True)
    return frame

with tabs[0]:
    if not videos.empty:
        query = st.text_input("Filter titles or descriptions")
        view = videos.copy()
        if query:
            view = view[view["title"].str.contains(query, case=False, regex=False) |
                        view["description"].str.contains(query, case=False, regex=False)]
        view["tag_count"] = view["tags"].map(lambda x: len(x) if isinstance(x, list) else None)
        st.dataframe(view, hide_index=True, use_container_width=True)
        st.caption("A missing tag field means the API did not return tags; it is not a ranking score.")
with tabs[1]:
    st.subheader("Traffic sources")
    show("traffic")
    st.subheader("YouTube search terms")
    show("search_terms")
    st.caption("Low-volume terms may be withheld by YouTube.")
with tabs[2]:
    st.subheader("Daily performance")
    daily = show("daily")
    if not daily.empty and {"day", "views"}.issubset(daily.columns):
        st.line_chart(daily.set_index("day")["views"])
    st.subheader("Content formats")
    show("formats")
    st.subheader("Top videos in period")
    show("top_videos")
with tabs[3]:
    keys = [k for k in data["analytics"] if k.startswith("retention:")]
    if not keys:
        st.info("Select video IDs with --retention when generating an owner report.")
    for key in keys:
        st.subheader(key.split(":", 1)[1])
        frame = show(key)
        if not frame.empty and {"elapsedVideoTimeRatio", "audienceWatchRatio"}.issubset(frame.columns):
            st.line_chart(frame.set_index("elapsedVideoTimeRatio")["audienceWatchRatio"])
with tabs[4]:
    st.caption("Public relevance samples, not keyword search volume or guaranteed rankings.")
    if not data["competitors"]:
        st.info("Pass --keyword to sample relevant public videos.")
    for keyword, matches in data["competitors"].items():
        st.subheader(keyword)
        st.dataframe(pd.DataFrame(matches), hide_index=True, use_container_width=True)
