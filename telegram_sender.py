"""1단계: 텔레그램으로 메시지를 보내는 모듈
- 단독 실행하면 테스트 메시지를 보낸다:  python telegram_sender.py
- 나중에 main.py에서 send_message()를 가져다 쓴다.
"""
import os

import requests
from dotenv import load_dotenv

load_dotenv()  # .env 파일의 값을 환경변수로 읽어온다

TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")
MAX_LEN = 4000  # 텔레그램 한 메시지 최대 길이는 4096자라 여유를 둔다


def send_message(text: str) -> None:
    """메시지를 텔레그램으로 보낸다. 길면 여러 개로 나눠 보낸다."""
    if not TOKEN or not CHAT_ID:
        raise RuntimeError(".env에 TELEGRAM_BOT_TOKEN과 TELEGRAM_CHAT_ID를 넣어주세요.")

    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    for i in range(0, len(text), MAX_LEN):
        resp = requests.post(
            url,
            data={
                "chat_id": CHAT_ID,
                "text": text[i : i + MAX_LEN],
                "disable_web_page_preview": True,  # 링크 미리보기 끄기 (메시지가 깔끔해짐)
            },
            timeout=10,
        )
        if not resp.ok:
            # 텔레그램이 알려주는 실패 이유(description)까지 에러 메시지에 담는다
            raise RuntimeError(f"텔레그램 전송 실패 ({resp.status_code}): {resp.text}")


if __name__ == "__main__":
    send_message("✅ 테스트 성공! 뉴스 봇이 연결되었습니다.")
    print("메시지를 보냈습니다. 텔레그램을 확인하세요.")
