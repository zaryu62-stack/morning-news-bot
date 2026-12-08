"""2단계: Google 뉴스 RSS로 경제·IT 뉴스를 모으는 모듈 (API 키 필요 없음)
- 단독 실행하면 수집 결과를 화면에 출력한다:  python news_collector.py
- 나중에 main.py에서 collect_news()를 가져다 쓴다.
"""
import html
import re
from datetime import datetime, timedelta, timezone

import feedparser
import requests

RSS_URL = "https://news.google.com/rss/search"

# ── 설정: 원하는 대로 바꿔보세요 ─────────────────────────
KEYWORDS = {
    "경제": ["경제", "금리", "환율", "증시"],
    "IT": ["IT 기술", "인공지능", "반도체", "스타트업"],
}
PER_KEYWORD = 10   # 키워드마다 살펴볼 기사 수
PER_CATEGORY = 8   # 카테고리마다 최종으로 남길 기사 수
HOURS = 24         # 최근 몇 시간 이내 기사만 남길지
# ────────────────────────────────────────────────────


def clean(text: str) -> str:
    """HTML 태그와 &quot; 같은 특수문자를 정리한다."""
    text = re.sub(r"<[^>]+>", "", text)
    return html.unescape(text).strip()


def search_news(query: str) -> list:
    """키워드 하나로 Google 뉴스(한국판) RSS를 검색한다."""
    resp = requests.get(
        RSS_URL,
        params={
            "q": f"{query} when:1d",  # when:1d = 최근 1일 기사만
            "hl": "ko",
            "gl": "KR",
            "ceid": "KR:ko",
        },
        headers={"User-Agent": "Mozilla/5.0 (morning-news-bot)"},
        timeout=10,
    )
    resp.raise_for_status()
    feed = feedparser.parse(resp.content)
    return feed.entries[:PER_KEYWORD]


def parse_entry(entry) -> dict:
    """RSS 항목 하나를 {제목, 언론사, 링크, 발행시각}으로 바꾼다."""
    source = entry.get("source", {}).get("title", "")
    title = clean(entry.get("title", ""))
    # Google 뉴스 제목은 "기사 제목 - 언론사" 형태라 언론사 부분을 떼어낸다
    if source and title.endswith(f" - {source}"):
        title = title[: -len(f" - {source}")]

    published = entry.get("published_parsed")
    pub_date = (
        datetime(*published[:6], tzinfo=timezone.utc) if published else datetime.now(timezone.utc)
    )
    return {"title": title, "source": source, "link": entry.get("link", ""), "pub_date": pub_date}


def collect_news() -> dict[str, list[dict]]:
    """카테고리별로 최근 기사를 모아 중복을 없애고 최신순으로 정리한다.

    반환 예시:
    {"경제": [{"title": ..., "source": ..., "link": ..., "pub_date": datetime}, ...],
     "IT":   [...]}
    """
    since = datetime.now(timezone.utc) - timedelta(hours=HOURS)
    result = {}

    for category, keywords in KEYWORDS.items():
        seen_titles = set()
        articles = []

        for keyword in keywords:
            # 키워드 하나가 실패해도 나머지는 계속 수집한다
            try:
                entries = search_news(keyword)
            except Exception as e:
                print(f"[경고] '{keyword}' 검색 실패: {e}")
                continue

            for entry in entries:
                article = parse_entry(entry)
                if article["title"] in seen_titles or article["pub_date"] < since:
                    continue  # 중복 기사이거나 오래된 기사는 건너뜀
                seen_titles.add(article["title"])
                articles.append(article)

        articles.sort(key=lambda a: a["pub_date"], reverse=True)
        result[category] = articles[:PER_CATEGORY]

    return result


def format_news(news: dict[str, list[dict]]) -> str:
    """AI 요약 없이 '제목 (언론사) + 링크'로 메시지를 만든다.
    (5단계에서 AI 요약이 실패했을 때 대체용으로도 쓴다)"""
    lines = []
    for category, articles in news.items():
        lines.append(f"📰 {category} 뉴스")
        if not articles:
            lines.append("- 최근 기사가 없습니다.")
        for a in articles:
            source = f" ({a['source']})" if a["source"] else ""
            lines.append(f"• {a['title']}{source}\n  {a['link']}")
        lines.append("")
    return "\n".join(lines).strip()


if __name__ == "__main__":
    news = collect_news()
    for category, articles in news.items():
        print(f"{category}: {len(articles)}건")
    print("-" * 40)
    print(format_news(news))
