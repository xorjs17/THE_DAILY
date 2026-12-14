"""Clean collected headlines and remove near-duplicates before scoring."""

import argparse
import json
import re
import unicodedata
from collections import Counter
from difflib import SequenceMatcher
from pathlib import Path


TITLE_SIMILARITY = 0.90
UPDATE_SUFFIX = re.compile(r"\s*\((?:종합\d*보?|속보|\d+보)\)\s*$")
FEED_CATEGORIES = {
    "BBC": {
        "politics": "정치", "world": "국제", "business": "경제",
        "entertainment_and_arts": "문화", "science_and_environment": "과학기술",
        "technology": "과학기술", "education": "사회", "health": "사회",
    },
    "연합뉴스": {
        "politics": "정치", "international": "국제", "economy": "경제",
        "market": "경제", "culture": "문화", "entertainment": "문화",
        "society": "사회", "local": "사회", "health": "사회",
    },
}
CATEGORY_PATTERNS = {
    "정치": r"국회|대통령|여당|야당|국민의힘|더불어민주당|정당|선거|\b(parliament|election|senate)\b",
    "국제": r"외교|정상회담|유엔|나토|우크라이나|가자지구|\b(nato|ukraine|gaza|diplomacy)\b",
    "경제": r"증시|코스피|환율|금리|물가|수출|무역|매출|\b(inflation|tariffs?|stocks?|economy)\b",
    "문화": r"영화|공연|전시회|박물관|문학|음악|문화재|\b(film|museum|music|theatre)\b",
    "과학기술": r"인공지능|반도체|로봇|위성|우주선|양자컴퓨터|\b(ai|nasa|robotics|satellite)\b",
    "사회": r"경찰|법원|재판|노동|교육|학교|복지|보건|\b(police|court|school|health)\b",
}


def comparison_title(title):
    title = UPDATE_SUFFIX.sub("", unicodedata.normalize("NFKC", title)).casefold()
    return " ".join(re.findall(r"[^\W_]+", title)) or title.strip()


def title_category(title):
    matches = [
        category for category, pattern in CATEGORY_PATTERNS.items()
        if re.search(pattern, title, re.IGNORECASE)
    ]
    return matches[0] if len(matches) == 1 else "미분류"


def preprocess(data):
    articles = []
    duplicates = []
    previous_titles = {}
    title_only_unclassified = 0
    counts = Counter(dict.fromkeys((*CATEGORY_PATTERNS, "미분류"), 0))
    for raw in data["articles"]:
        title = " ".join(raw["title"].split())
        normalized = comparison_title(title)
        source_titles = previous_titles.setdefault(raw["source"], [])
        for kept_title, kept_url in source_titles:
            similarity = SequenceMatcher(None, kept_title, normalized, autojunk=False).ratio()
            if similarity >= TITLE_SIMILARITY:
                duplicates.append({"url": raw["url"], "kept_url": kept_url, "similarity": round(similarity, 3)})
                break
        else:
            title_hint = title_category(normalized)
            title_only_unclassified += title_hint == "미분류"
            section_categories = FEED_CATEGORIES.get(raw["source"], {})
            feed_categories = {
                section_categories[section]
                for section in raw.get("feed_sections", [])
                if section in section_categories
            }
            if raw["source"] == "BBC" and len(feed_categories) > 1:
                feed_categories.discard("국제")
            if len(feed_categories) == 1:
                category = next(iter(feed_categories))
            elif not feed_categories or title_hint in feed_categories:
                category = title_hint
            else:
                category = "미분류"
            articles.append({**raw, "title": title, "category": category})
            source_titles.append((normalized, raw["url"]))
            counts[category] += 1
    return {"date": data["date"], "articles": articles, "category_counts": dict(counts), "duplicates": duplicates, "title_only_unclassified": title_only_unclassified}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    data = json.loads(args.input.read_text(encoding="utf-8"))
    result = preprocess(data)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Input: {len(data['articles'])}, kept: {len(result['articles'])}, duplicates: {len(result['duplicates'])}")
    print(f"Title-only unclassified: {result['title_only_unclassified']}")
    for category, count in result["category_counts"].items():
        print(f"{category}: {count}")
    missing = [category for category in CATEGORY_PATTERNS if result["category_counts"][category] == 0]
    if missing:
        print("No candidates: " + ", ".join(missing))


if __name__ == "__main__":
    main()
