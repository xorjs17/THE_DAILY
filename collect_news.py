"""Collect the previous day's BBC and Yonhap RSS articles using Korea Standard Time."""

import json
import sys
from collections import Counter
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
from xml.etree import ElementTree


KST = timezone(timedelta(hours=9))
BBC_BASE = "https://feeds.bbci.co.uk/news"
BBC_SECTIONS = (
    "politics", "world", "business", "entertainment_and_arts",
    "science_and_environment", "technology", "education", "health",
)
YONHAP_SECTIONS = (
    "news", "politics", "international", "economy", "market", "culture",
    "entertainment", "industry", "society", "local", "health",
)
FEEDS = [("BBC", "news", f"{BBC_BASE}/rss.xml")]
FEEDS += [("BBC", section, f"{BBC_BASE}/{section}/rss.xml") for section in BBC_SECTIONS]
FEEDS += [
    ("연합뉴스", section, f"https://www.yna.co.kr/rss/{section}.xml")
    for section in YONHAP_SECTIONS
]


def parse_articles(feed_xml, target_date, source="BBC"):
    articles = []
    seen_urls = set()
    channel = ElementTree.fromstring(feed_xml).find("channel")
    if channel is None:
        raise ValueError("RSS channel not found")
    for item in channel.findall("item"):
        title = (item.findtext("title") or "").strip()
        url = (item.findtext("link") or "").strip()
        rss_date = (item.findtext("pubDate") or "").strip()
        if not title or not url or not rss_date or url in seen_urls:
            continue

        try:
            published = parsedate_to_datetime(rss_date)
        except (ValueError, OverflowError):
            continue
        if published.tzinfo is None:
            continue
        published_kst = published.astimezone(KST)
        if published_kst.date() != target_date:
            continue

        seen_urls.add(url)
        articles.append({
            "title": title,
            "url": url,
            "source": source,
            "published_at": published_kst.isoformat(),
        })
    return articles


def main():
    target_date = datetime.now(KST).date() - timedelta(days=1)
    articles_by_url = {}
    for source, feed_section, feed_url in FEEDS:
        request = Request(feed_url, headers={"User-Agent": "THE-DAILY-RSS/1.0"})
        try:
            with urlopen(request, timeout=10) as response:
                articles = parse_articles(response.read(), target_date, source)
        except (OSError, ElementTree.ParseError, ValueError) as error:
            print(f"Feed failed ({feed_url}): {error}", file=sys.stderr)
            continue
        print(f"{feed_url}: {len(articles)} matches for {target_date}", file=sys.stderr)
        for article in articles:
            url = urlsplit(article["url"])
            if url.scheme in ("https", "http") and url.hostname:
                collected = articles_by_url.setdefault(
                    (url.hostname, url.path), {**article, "feed_sections": []}
                )
                if feed_section not in collected["feed_sections"]:
                    collected["feed_sections"].append(feed_section)

    articles = sorted(articles_by_url.values(), key=lambda article: article["published_at"], reverse=True)
    counts = Counter(article["source"] for article in articles)
    for source in ("BBC", "연합뉴스"):
        print(f"{source}: {counts[source]} unique articles", file=sys.stderr)
    print(json.dumps({"date": target_date.isoformat(), "articles": articles},
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
