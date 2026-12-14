"""Collect the previous day's BBC RSS articles using Korea Standard Time."""

import json
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from urllib.request import Request, urlopen
from xml.etree import ElementTree


KST = timezone(timedelta(hours=9))
BBC_FEED = "https://feeds.bbci.co.uk/news/rss.xml"


def parse_articles(feed_xml, target_date):
    articles = []
    seen_urls = set()
    for item in ElementTree.fromstring(feed_xml).findall("./channel/item"):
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
            "source": "BBC",
            "published_at": published_kst.isoformat(),
        })
    return articles


def main():
    target_date = datetime.now(KST).date() - timedelta(days=1)
    request = Request(BBC_FEED, headers={"User-Agent": "THE-DAILY-RSS/1.0"})
    with urlopen(request, timeout=20) as response:
        feed_xml = response.read()
    articles = parse_articles(feed_xml, target_date)
    print(json.dumps({"date": target_date.isoformat(), "articles": articles},
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
