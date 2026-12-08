"""3단계: Open-Meteo API로 오늘 날씨를 가져오는 모듈 (API 키 필요 없음)
- 단독 실행하면 날씨 메시지를 화면에 출력한다:  python weather.py
- 나중에 main.py에서 get_weather()를 가져다 쓴다.
"""
import requests

API_URL = "https://api.open-meteo.com/v1/forecast"

# ── 설정: 내 지역으로 바꿔보세요 (위도, 경도) ─────────────────
CITY = "대전"
LATITUDE, LONGITUDE = 36.3504, 127.3845
# 예시) 대전 36.3504, 127.3845 / 부산 35.1796, 129.0756 / 대구 35.8714, 128.6014
#       광주 35.1595, 126.8526 / 인천 37.4563, 126.7052 / 세종 36.4800, 127.2890
# 다른 지역은 구글 지도에서 장소를 우클릭하면 좌표가 나옵니다.
# ────────────────────────────────────────────────────

# 세계기상기구(WMO) 날씨 코드 → 한국어
WEATHER_CODES = {
    0: "☀️ 맑음",
    1: "🌤️ 대체로 맑음", 2: "⛅ 구름 조금", 3: "☁️ 흐림",
    45: "🌫️ 안개", 48: "🌫️ 짙은 안개",
    51: "🌦️ 약한 이슬비", 53: "🌦️ 이슬비", 55: "🌧️ 강한 이슬비",
    56: "🌧️ 어는 이슬비", 57: "🌧️ 강한 어는 이슬비",
    61: "🌧️ 약한 비", 63: "🌧️ 비", 65: "🌧️ 강한 비",
    66: "🌧️ 어는 비", 67: "🌧️ 강한 어는 비",
    71: "🌨️ 약한 눈", 73: "🌨️ 눈", 75: "❄️ 강한 눈", 77: "🌨️ 싸락눈",
    80: "🌦️ 약한 소나기", 81: "🌧️ 소나기", 82: "⛈️ 강한 소나기",
    85: "🌨️ 약한 눈 소나기", 86: "❄️ 강한 눈 소나기",
    95: "⛈️ 뇌우", 96: "⛈️ 우박 동반 뇌우", 99: "⛈️ 강한 우박 동반 뇌우",
}


def get_weather() -> dict:
    """오늘 날씨를 가져와 필요한 값만 정리해 돌려준다."""
    resp = requests.get(
        API_URL,
        params={
            "latitude": LATITUDE,
            "longitude": LONGITUDE,
            "current": "temperature_2m,weather_code",
            "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max",
            "timezone": "Asia/Seoul",
            "forecast_days": 1,
        },
        timeout=10,
    )
    resp.raise_for_status()
    data = resp.json()
    current, daily = data["current"], data["daily"]

    return {
        "city": CITY,
        "now_temp": current["temperature_2m"],
        "now_desc": WEATHER_CODES.get(current["weather_code"], "알 수 없음"),
        "today_desc": WEATHER_CODES.get(daily["weather_code"][0], "알 수 없음"),
        "max_temp": daily["temperature_2m_max"][0],
        "min_temp": daily["temperature_2m_min"][0],
        "rain_prob": daily["precipitation_probability_max"][0] or 0,
    }


def make_tip(w: dict) -> str:
    """날씨에 맞는 한 줄 조언을 만든다."""
    tips = []
    if w["rain_prob"] >= 50:
        tips.append("☂️ 우산 챙기세요")
    if w["min_temp"] <= 0:
        tips.append("🧣 영하권이에요, 따뜻하게 입으세요")
    elif w["max_temp"] - w["min_temp"] >= 10:
        tips.append("🧥 일교차가 커요, 겉옷을 챙기세요")
    if w["max_temp"] >= 30:
        tips.append("🥵 더워요, 물 자주 드세요")
    return " / ".join(tips) if tips else "😊 활동하기 무난한 날씨예요"


def format_weather(w: dict) -> str:
    """텔레그램으로 보낼 날씨 메시지를 만든다."""
    return (
        f"🌡️ {w['city']} 오늘 날씨\n"
        f"지금 {w['now_temp']:.0f}°C, {w['now_desc']}\n"
        f"오늘 {w['today_desc']} | 최저 {w['min_temp']:.0f}°C / 최고 {w['max_temp']:.0f}°C"
        f" | 강수확률 {w['rain_prob']}%\n"
        f"{make_tip(w)}"
    )


if __name__ == "__main__":
    print(format_weather(get_weather()))
