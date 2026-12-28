"""Read-only SH999PLiE YouTube audit. Reports stay on your computer."""
import argparse
import datetime as dt
import getpass
import json
import os
from pathlib import Path

CHANNEL = "UCF9Xl0cDo_8fa9k99iT7NwA"
SCOPES = ["https://www.googleapis.com/auth/youtube.readonly",
          "https://www.googleapis.com/auth/yt-analytics.readonly"]


def pages(method, **kwargs):
    while True:
        response = method(**kwargs).execute()
        yield from response.get("items", [])
        token = response.get("nextPageToken")
        if not token:
            return
        kwargs["pageToken"] = token


def get_channel(api, owner):
    selectors = {"mine": True} if owner else {"id": CHANNEL}
    matches = [c for c in pages(api.channels().list,
               part="snippet,contentDetails,statistics", **selectors)
               if c["id"] == CHANNEL]
    if not matches:
        raise SystemExit("SH999PLiE is not available under this authorization.")
    return matches[0]


def video_details(api, ids):
    ids = list(dict.fromkeys(ids))
    for i in range(0, len(ids), 50):
        yield from api.videos().list(
            part="snippet,contentDetails,statistics,status",
            id=",".join(ids[i:i+50])).execute().get("items", [])


def flatten(video):
    s = video["snippet"]
    st = video.get("status", {})
    return {"id": video["id"], "title": s["title"],
            "description": s.get("description", ""),
            "tags": s.get("tags"), "publishedAt": s.get("publishedAt"),
            "channel": s.get("channelTitle"), "privacy": st.get("privacyStatus"),
            "scheduledAt": st.get("publishAt"),
            "duration": video.get("contentDetails", {}).get("duration"),
            "views": int(video.get("statistics", {}).get("viewCount", 0)),
            "likes": video.get("statistics", {}).get("likeCount"),
            "comments": video.get("statistics", {}).get("commentCount")}


def catalog(api, channel, owner):
    playlist = channel["contentDetails"]["relatedPlaylists"]["uploads"]
    ids = [x["contentDetails"]["videoId"] for x in pages(
        api.playlistItems().list, part="contentDetails", playlistId=playlist,
        maxResults=50)]
    items = [flatten(v) for v in video_details(api, ids)
             if v["snippet"].get("channelId") == CHANNEL
             and (owner or v.get("status", {}).get("privacyStatus") == "public")]
    return items, len(set(ids)) - len(items)


def report(analytics, start, end, **params):
    try:
        response = analytics.reports().query(
            ids="channel==" + CHANNEL, startDate=start, endDate=end, **params
        ).execute()
        columns = [c["name"] for c in response.get("columnHeaders", [])]
        return {"status": "ok", "rows": [
            dict(zip(columns, row)) for row in response.get("rows", [])]}
    except Exception as error:
        # Never store exception URLs, headers, tokens or credentials.
        status = getattr(getattr(error, "resp", None), "status", None)
        return {"status": "unavailable", "http_status": status, "rows": []}


def analytics_reports(api, start, end, retention_ids):
    base = "views,estimatedMinutesWatched"
    engagement = base + ",averageViewDuration,averageViewPercentage"
    queries = {
        "daily": dict(dimensions="day", metrics=engagement, sort="day"),
        "formats": dict(dimensions="day,creatorContentType", metrics=base, sort="day"),
        "top_videos": dict(dimensions="video", metrics=engagement,
                           sort="-views", maxResults=200),
        "traffic": dict(dimensions="insightTrafficSourceType", metrics=base,
                        sort="-views"),
        "search_terms": dict(dimensions="insightTrafficSourceDetail",
                             filters="insightTrafficSourceType==YT_SEARCH",
                             metrics=base, sort="-views", maxResults=25),
    }
    for vid in retention_ids:
        queries["retention:" + vid] = dict(dimensions="elapsedVideoTimeRatio",
            metrics="audienceWatchRatio,relativeRetentionPerformance",
            filters="video==" + vid, sort="elapsedVideoTimeRatio")
    return {k: report(api, start, end, **p) for k, p in queries.items()}


def public_search(api, keywords):
    results = {}
    for keyword in keywords:
        hits = api.search().list(part="snippet", q=keyword, type="video",
                                 order="relevance", maxResults=25).execute()
        ids = [x["id"]["videoId"] for x in hits.get("items", [])]
        videos = {v["id"]: flatten(v) for v in video_details(api, ids)
                  if v.get("status", {}).get("privacyStatus") == "public"
                  and v["snippet"].get("channelId") != CHANNEL}
        results[keyword] = [videos[i] for i in ids if i in videos]
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--oauth-client", type=Path, help="Local Desktop OAuth JSON")
    mode.add_argument("--public", action="store_true", help="Public data only; no analytics")
    parser.add_argument("--days", type=int, default=28)
    parser.add_argument("--keyword", action="append", default=[])
    parser.add_argument("--retention", action="append", default=[])
    parser.add_argument("--output", type=Path, default=Path("data/report.json"))
    args = parser.parse_args()
    if args.days < 1 or len(args.keyword) > 5 or len(args.retention) > 20:
        parser.error("Use positive days, at most 5 keywords and 20 retention IDs.")
    from googleapiclient.discovery import build
    if args.oauth_client:
        from google_auth_oauthlib.flow import InstalledAppFlow
        credentials = InstalledAppFlow.from_client_secrets_file(
            str(args.oauth_client), SCOPES).run_local_server(port=0)
        youtube = build("youtube", "v3", credentials=credentials)
        analytics = build("youtubeAnalytics", "v2", credentials=credentials)
    else:
        key = os.environ.get("YOUTUBE_API_KEY") or getpass.getpass("YouTube API key: ")
        youtube = build("youtube", "v3", developerKey=key)
        analytics = None
    channel = get_channel(youtube, bool(analytics))
    videos, missing = catalog(youtube, channel, bool(analytics))
    if not set(args.retention).issubset({v["id"] for v in videos}):
        parser.error("Retention IDs must belong to the retrieved channel catalog.")
    end = dt.date.today() - dt.timedelta(days=1)
    start = end - dt.timedelta(days=args.days - 1)
    output = {"channel": CHANNEL, "mode": "owner" if analytics else "public",
              "start": str(start), "end": str(end),
              "generatedAt": dt.datetime.now(dt.timezone.utc).isoformat(),
              "catalog": videos, "catalog_missing": missing,
              "analytics": analytics_reports(analytics, str(start), str(end),
                  args.retention) if analytics else {},
              "competitors": public_search(youtube, args.keyword)}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Saved {len(videos)} videos locally to {args.output}")


if __name__ == "__main__":
    main()
