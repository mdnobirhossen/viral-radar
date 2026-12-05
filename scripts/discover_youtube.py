import os
import json
import urllib.request
import urllib.parse
import urllib.error
from datetime import datetime, timedelta, timezone
from pathlib import Path

API_KEY = os.environ.get("YOUTUBE_API_KEY")

OUTPUT_FILE = Path("data/youtube-discovery.json")
MAX_VIDEOS = 1000
LOOKBACK_DAYS = 30

REGIONS = {
    "Bangladesh": "BD",
    "India": "IN",
    "International": None
}

LANGUAGES = {
    "Bangla": "bn",
    "English": "en",
    "Hindi": "hi"
}

CATEGORY_KEYWORDS = {
    "Tech": [
        "technology", "tech", "ai", "artificial intelligence",
        "gadget", "smartphone", "robot", "software", "টেকনোলজি",
        "প্রযুক্তি", "এআই", "মোবাইল"
    ],
    "Tutorial": [
        "tutorial", "how to", "how-to", "guide", "tips",
        "টিউটোরিয়াল", "কিভাবে", "শিখুন"
    ],
    "Podcast": [
        "podcast", "interview", "conversation", "আড্ডা",
        "পডকাস্ট", "সাক্ষাৎকার"
    ],
    "Education": [
        "education", "educational", "learning", "lesson",
        "science", "history", "শিক্ষা", "পাঠ", "জ্ঞান",
        "বিজ্ঞান", "ইতিহাস"
    ],
    "Islamic Lecture": [
        "islamic", "islam", "quran", "hadith", "waz",
        "lecture", "ইসলাম", "কুরআন", "হাদিস", "ওয়াজ",
        "তাফসির", "মাহফিল"
    ],
    "Song & Music": [
        "song", "music", "official video", "lyrics",
        "গান", "মিউজিক", "নতুন গান", "গজল"
    ],
    "Income & Business": [
        "online income", "make money", "freelancing",
        "business", "entrepreneur", "earn money",
        "অনলাইন ইনকাম", "ফ্রিল্যান্সিং", "ব্যবসা",
        "আয়", "উপার্জন"
    ],
    "Investment & Finance": [
        "investment", "investing", "stock market",
        "finance", "trading", "crypto", "personal finance",
        "বিনিয়োগ", "শেয়ার বাজার", "ফাইন্যান্স"
    ],
    "New Skills": [
        "new skills", "skill development", "career",
        "coding", "programming", "digital skills",
        "নতুন দক্ষতা", "ক্যারিয়ার", "প্রোগ্রামিং"
    ]
}

YOUTUBE_API = "https://www.googleapis.com/youtube/v3"


def utc_now():
    return datetime.now(timezone.utc)


def iso_time(value):
    return value.isoformat().replace("+00:00", "Z")


def api_get(endpoint, params):
    params["key"] = API_KEY
    url = f"{YOUTUBE_API}/{endpoint}?{urllib.parse.urlencode(params)}"

    request = urllib.request.Request(
        url,
        headers={"User-Agent": "VIRAL-RADAR/1.0"}
    )

    try:
        with urllib.request.urlopen(request, timeout=40) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        message = error.read().decode("utf-8", errors="replace")
        raise RuntimeError(
            f"YouTube API Error {error.code}: {message}"
        )


def classify_category(title, description, category_id):
    text = f"{title} {description}".lower()

    for category, keywords in CATEGORY_KEYWORDS.items():
        if any(keyword in text for keyword in keywords):
            return category

    youtube_categories = {
        "10": "Song & Music",
        "20": "Gaming",
        "27": "Education",
        "28": "Tech",
        "26": "Tutorial",
        "17": "Sports",
        "24": "Entertainment",
        "25": "News"
    }

    return youtube_categories.get(
        str(category_id),
        "Other"
    )


def load_existing():
    if not OUTPUT_FILE.exists():
        return {}

    try:
        with OUTPUT_FILE.open("r", encoding="utf-8") as file:
            data = json.load(file)

        return {
            item["videoId"]: item
            for item in data.get("videos", [])
            if item.get("videoId")
        }
    except (json.JSONDecodeError, KeyError, TypeError):
        return {}


def discover_videos():
    now = utc_now()
    published_after = iso_time(
        now - timedelta(days=LOOKBACK_DAYS)
    )

    existing = load_existing()
    discovered_ids = set()

    print("Starting VIRAL RADAR YouTube Discovery...")

    for region_name, region_code in REGIONS.items():

        for language_name, language_code in LANGUAGES.items():

            print(
                f"Searching: {region_name} / {language_name}"
            )

            params = {
                "part": "snippet",
                "type": "video",
                "order": "viewCount",
                "maxResults": 50,
                "publishedAfter": published_after,
                "relevanceLanguage": language_code
            }

            if region_code:
                params["regionCode"] = region_code

            result = api_get("search", params)

            for item in result.get("items", []):
                video_id = item.get("id", {}).get("videoId")

                if not video_id:
                    continue

                discovered_ids.add(video_id)

                if video_id not in existing:
                    existing[video_id] = {
                        "videoId": video_id,
                        "firstSeen": iso_time(now),
                        "snapshots": [],
                        "discoveryRegions": [],
                        "languageHints": []
                    }

                video = existing[video_id]

                if region_name not in video["discoveryRegions"]:
                    video["discoveryRegions"].append(region_name)

                if language_name not in video["languageHints"]:
                    video["languageHints"].append(language_name)

    print(f"Found {len(discovered_ids)} unique videos.")

    ids = list(discovered_ids)

    for start in range(0, len(ids), 50):
        batch = ids[start:start + 50]

        result = api_get(
            "videos",
            {
                "part": "snippet,statistics,contentDetails",
                "id": ",".join(batch)
            }
        )

        for item in result.get("items", []):
            video_id = item["id"]
            snippet = item.get("snippet", {})
            stats = item.get("statistics", {})
            details = item.get("contentDetails", {})

            video = existing[video_id]

            video.update({
                "title": snippet.get("title", ""),
                "description": snippet.get("description", ""),
                "channelTitle": snippet.get("channelTitle", ""),
                "channelId": snippet.get("channelId", ""),
                "publishedAt": snippet.get("publishedAt", ""),
                "categoryId": snippet.get("categoryId", ""),
                "thumbnail": (
                    snippet.get("thumbnails", {})
                    .get("high", {})
                    .get("url")
                    or snippet.get("thumbnails", {})
                    .get("default", {})
                    .get("url", "")
                ),
                "videoUrl": f"https://www.youtube.com/watch?v={video_id}",
                "channelUrl": (
                    "https://www.youtube.com/channel/"
                    + snippet.get("channelId", "")
                ),
                "views": int(stats.get("viewCount", 0)),
                "likes": int(stats.get("likeCount", 0)),
                "comments": int(stats.get("commentCount", 0)),
                "duration": details.get("duration", ""),
                "category": classify_category(
                    snippet.get("title", ""),
                    snippet.get("description", ""),
                    snippet.get("categoryId", "")
                ),
                "lastUpdated": iso_time(now)
            })

            snapshot = {
                "collectedAt": iso_time(now),
                "views": int(stats.get("viewCount", 0)),
                "likes": int(stats.get("likeCount", 0)),
                "comments": int(stats.get("commentCount", 0))
            }

            snapshots = video.get("snapshots", [])

            # Avoid duplicate snapshots from the same run
            if not snapshots or snapshots[-1]["collectedAt"] != snapshot["collectedAt"]:
                snapshots.append(snapshot)

            cutoff = now - timedelta(days=LOOKBACK_DAYS)

            video["snapshots"] = [
                s for s in snapshots
                if datetime.fromisoformat(
                    s["collectedAt"].replace("Z", "+00:00")
                ) >= cutoff
            ]

    # Retain older known videos for historical tracking
    for video_id, video in existing.items():
        if video_id not in discovered_ids:
            snapshots = video.get("snapshots", [])
            cutoff = now - timedelta(days=LOOKBACK_DAYS)

            video["snapshots"] = [
                s for s in snapshots
                if datetime.fromisoformat(
                    s["collectedAt"].replace("Z", "+00:00")
                ) >= cutoff
            ]

    videos = sorted(
        existing.values(),
        key=lambda item: item.get("views", 0),
        reverse=True
    )[:MAX_VIDEOS]

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

    output = {
        "updatedAt": iso_time(now),
        "source": "YouTube Data API v3",
        "total": len(videos),
        "lookbackDays": LOOKBACK_DAYS,
        "regions": list(REGIONS.keys()),
        "languages": list(LANGUAGES.keys()),
        "videos": videos
    }

    with OUTPUT_FILE.open("w", encoding="utf-8") as file:
        json.dump(
            output,
            file,
            ensure_ascii=False,
            indent=2
        )

    print(f"Success! Saved {len(videos)} videos.")
    print(f"Output: {OUTPUT_FILE}")


if __name__ == "__main__":
    if not API_KEY:
        raise SystemExit(
            "ERROR: YOUTUBE_API_KEY environment variable is missing."
        )

    discover_videos()
