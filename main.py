"""5단계: 날씨 + 뉴스 요약 + 원문 링크를 모아 텔레그램으로 보내는 메인 프로그램
실행:  python main.py
"""
import logging
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

from news_collector import collect_news, format_news
from summarizer import summarize_news
from telegram_sender import send_message
from weather import format_weather, get_weather

BASE_DIR = Path(__file__).resolve().parent
KST = timezone(timedelta(hours=9))
LINKS_PER_CATEGORY = 3  # 원문 링크를 카테고리별로 몇 개 붙일지

# 화면과 파일(news_bot.log) 양쪽에 실행 기록을 남긴다
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(BASE_DIR / "news_bot.log", encoding="utf-8"),
        logging.StreamHandler(),
    ],
)
log = logging.getLogger(__name__)


def make_header() -> str:
    now = datetime.now(KST)
    weekday = "월화수목금토일"[now.weekday()]
    return f"☀️ {now.month}월 {now.day}일 ({weekday}) 아침 브리핑"


def make_links(news: dict[str, list[dict]]) -> str:
    """카테고리별 상위 기사 몇 개의 원문 링크를 정리한다."""
    lines = ["🔗 주요 기사 원문"]
    for category, articles in news.items():
        for a in articles[:LINKS_PER_CATEGORY]:
            lines.append(f"[{category}] {a['title']}\n{a['link']}")
    return "\n\n".join(lines)


def build_messages() -> list[str]:
    """보낼 메시지들을 만든다. 각 부분이 실패해도 나머지는 계속 진행한다."""
    # 1) 날씨: 실패해도 뉴스는 보낸다
    try:
        weather_text = format_weather(get_weather())
        log.info("날씨 수집 성공")
    except Exception as e:
        log.warning(f"날씨 수집 실패: {e}")
        weather_text = "🌡️ 오늘은 날씨 정보를 가져오지 못했어요."

    # 2) 뉴스 수집
    try:
        news = collect_news()
        log.info("뉴스 수집 성공: " + ", ".join(f"{k} {len(v)}건" for k, v in news.items()))
    except Exception as e:
        log.error(f"뉴스 수집 실패: {e}")
        return [f"{make_header()}\n\n{weather_text}\n\n📰 오늘은 뉴스를 가져오지 못했어요."]

    # 3) AI 요약: 실패하면 제목 목록으로 대신 보낸다 (폴백)
    try:
        summary = summarize_news(news)
        log.info("AI 요약 성공")
        return [
            f"{make_header()}\n\n{weather_text}\n\n{summary}",
            make_links(news),
        ]
    except Exception as e:
        log.warning(f"AI 요약 실패, 제목 목록으로 대체: {e}")
        return [
            f"{make_header()}\n\n{weather_text}\n\n(AI 요약을 못 해서 기사 제목으로 보내드려요)",
            format_news(news),
        ]


def main() -> int:
    log.info("===== 아침 브리핑 시작 =====")
    try:
        for message in build_messages():
            send_message(message)
        log.info("텔레그램 전송 완료")
        return 0
    except Exception as e:
        log.exception(f"텔레그램 전송 실패: {e}")
        return 1  # 실패했다는 신호 (6단계 작업 스케줄러에서 확인 가능)


if __name__ == "__main__":
    sys.exit(main())
