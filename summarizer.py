"""4단계: Gemini API로 뉴스를 요약하는 모듈
- 단독 실행하면 뉴스를 모아 요약 결과를 화면에 출력한다:  python summarizer.py
- 나중에 main.py에서 summarize_news()를 가져다 쓴다.
"""
import os

from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY")

# 앞 모델이 실패하면(한도 초과·장애 등) 다음 모델로 다시 시도한다
MODELS = ["gemini-3.5-flash", "gemini-3.1-flash-lite"]

PROMPT = """너는 취업 준비생을 위한 아침 뉴스 브리핑 담당자야.
아래는 지난 24시간 동안의 경제·IT 뉴스 제목 목록이야.

규칙:
- 제목에 나온 내용만 근거로 쓰고, 제목에 없는 수치나 사실은 지어내지 마.
- 비슷한 기사는 하나의 흐름으로 묶어서 정리해.
- 텔레그램에 그대로 보낼 거라 마크다운 기호(**, ##, 표)는 쓰지 말고, 이모지와 줄바꿈만 써.
- 전체 길이는 1,500자 이내로.
- 취업 준비생이 참고할만한 시장에 끼칠 영향이나 흐름도 한 출씩 덧붙여줘.

출력 형식:
📈 경제 핵심
• (흐름 1) 한두 문장 요약
• (흐름 2) ...
(3~4개)

💻 IT 핵심
• (흐름 1) 한두 문장 요약
• ...
(3~4개)

🎯 오늘의 면접 키워드
• 키워드: 면접에서 쓸 수 있게 한 줄로 설명
(2~3개)

뉴스 목록:
{articles}
"""


def build_article_list(news: dict[str, list[dict]]) -> str:
    """2단계에서 모은 뉴스를 프롬프트에 넣을 텍스트로 만든다."""
    lines = []
    for category, articles in news.items():
        lines.append(f"[{category}]")
        for i, a in enumerate(articles, 1):
            source = f" ({a['source']})" if a.get("source") else ""
            lines.append(f"{i}. {a['title']}{source}")
    return "\n".join(lines)


def summarize_news(news: dict[str, list[dict]]) -> str:
    """뉴스를 Gemini로 요약한다. 모든 모델이 실패하면 에러를 낸다
    (5단계에서 이 에러를 잡아 '제목 목록'으로 대신 보낸다)."""
    if not API_KEY:
        raise RuntimeError(".env에 GEMINI_API_KEY를 넣어주세요.")
    if not any(news.values()):
        raise RuntimeError("요약할 뉴스가 없습니다.")

    client = genai.Client(api_key=API_KEY)
    prompt = PROMPT.format(articles=build_article_list(news))
    last_error = None

    for model in MODELS:
        try:
            response = client.models.generate_content(
                model=model,
                contents=prompt,
                config=types.GenerateContentConfig(temperature=0.3),  # 낮을수록 사실 위주로 답함
            )
            if response.text:
                return response.text.strip()
        except Exception as e:
            print(f"[경고] {model} 요약 실패: {e}")
            last_error = e

    raise RuntimeError(f"모든 모델에서 요약 실패: {last_error}")


if __name__ == "__main__":
    from news_collector import collect_news

    news = collect_news()
    print(summarize_news(news))
