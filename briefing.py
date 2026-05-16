import os
import base64
import json
import datetime
import urllib.request
import urllib.parse
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

import anthropic
import feedparser

RECIPIENT = 'jenna@joinandjoin.com'

# 커리큘럼 시작일 (2026-05-18 월요일 = 1일차)
CURRICULUM_START = datetime.date(2026, 5, 18)

CURRICULUM = {
    1:  ("A", "주식이란? 기초 개념 (주주, 지분, 상장의 의미)"),
    2:  ("B", "주식 시장 구조 (코스피, 코스닥, 나스닥, NYSE, S&P500)"),
    3:  ("C", "캔들차트 읽기 (봉차트, 시가/종가/고가/저가)"),
    4:  ("D", "기업 재무제표 기초 (매출액, 영업이익, 당기순이익)"),
    5:  ("E", "EPS(주당순이익) 이해와 활용"),
    6:  ("F", "펀더멘털 분석 기초 (기업 가치 평가 방법론)"),
    7:  ("G", "GDP와 주식시장의 관계 (거시경제 지표 읽기)"),
    8:  ("H", "호가창 읽기 (매수/매도 호가, 체결 원리)"),
    9:  ("I", "IPO(기업공개) 이해 (공모주 투자 방법)"),
    10: ("J", "투자 심리학 (탐욕과 공포, 군중 심리, 뇌동매매)"),
    11: ("K", "한국 주식시장 특성 (코스피200, 외국인·기관 수급)"),
    12: ("L", "ETF 기초 및 레버리지/인버스 ETF"),
    13: ("M", "이동평균선 (MA5, MA20, MA60, MA120 / 골든크로스·데드크로스)"),
    14: ("N", "미국 주식시장 이해 (나스닥, S&P500, 다우존스, 빅테크)"),
    15: ("O", "업종·섹터 분석 (테마주, 업종 순환, 경기민감주·방어주)"),
    16: ("P", "PER·PBR·ROE 밸류에이션 핵심 지표"),
    17: ("Q", "금리와 주식시장의 관계 (중앙은행, 기준금리, 채권 역관계)"),
    18: ("R", "RSI와 MACD 기술적 지표 활용법"),
    19: ("S", "수급 분석 (외국인·기관·개인 매매 동향 보는 법)"),
    20: ("T", "차트 패턴 (W·V·헤드앤숄더·삼각수렴·박스권)"),
    21: ("U", "공매도와 숏셀링 이해"),
    22: ("V", "거래량(Volume) 분석과 의미"),
    23: ("W", "배당주 투자와 배당수익률(Yield) 전략"),
    24: ("X", "글로벌 매크로 이슈 (환율, 원자재, 국제 정세와 주식)"),
    25: ("Y", "포트폴리오 구성과 자산배분 전략"),
    26: ("Z", "퀀트 투자와 데이터 기반 투자법"),
}


def fetch_rss(url, max_items=5):
    try:
        feed = feedparser.parse(url)
        items = []
        for entry in feed.entries[:max_items]:
            items.append({
                'title': entry.get('title', ''),
                'link': entry.get('link', ''),
                'summary': entry.get('summary', '')[:400],
            })
        return items
    except Exception as e:
        print(f"RSS 수집 실패 ({url}): {e}")
        return []


def collect_news():
    return {
        'kr_economy': fetch_rss(
            'https://news.google.com/rss/search?q=한국경제+환율+주식+코스피&hl=ko&gl=KR&ceid=KR:ko', 5
        ),
        'kr_society': fetch_rss(
            'https://news.google.com/rss/search?q=한국+정치+사회+이슈&hl=ko&gl=KR&ceid=KR:ko', 4
        ),
        'global': fetch_rss(
            'https://news.google.com/rss/search?q=US+economy+Fed+interest+rate+global+market&hl=en&gl=US&ceid=US:en', 4
        ),
        'food_dessert': fetch_rss(
            'https://news.google.com/rss/search?q=디저트+카페+베이커리+식품+트렌드&hl=ko&gl=KR&ceid=KR:ko', 5
        ),
        'vegan_health': fetch_rss(
            'https://news.google.com/rss/search?q=비건+헬시푸드+건강식품+마케팅&hl=ko&gl=KR&ceid=KR:ko', 4
        ),
        'sns_marketing': fetch_rss(
            'https://news.google.com/rss/search?q=틱톡+인스타그램+바이럴+식품+마케팅&hl=ko&gl=KR&ceid=KR:ko', 4
        ),
    }


def generate_html(client, today_str, step, letter, topic, news_json):
    prompt = f"""당신은 식품/디저트 브랜딩 회사의 마케터 Jenna를 위한 데일리 브리핑 어시스턴트입니다.

오늘 날짜: {today_str}
주식 커리큘럼: {step}단계 · {letter} — {topic}

아래 RSS로 수집한 실제 뉴스 데이터를 최대한 활용해 완전한 HTML 이메일을 작성하세요.

[수집된 뉴스 데이터]
{news_json}

=== HTML 구조 요구사항 ===

1. 헤더
   - 배경: #1a1a2e, 흰 글씨
   - "📊 데일리 브리핑" 타이틀 + 오늘 날짜 + 커리큘럼 단계 표시

2. 섹션1 📰 오늘의 경제·사회 이슈
   - 국내 3-5개: 제목, 2-3줄 설명, 출처 링크
   - 글로벌 2-3개: 제목, 2-3줄 설명, 출처 링크

3. 섹션2 📈 주식 A-Z + 시장 분석
   - 오늘의 개념 박스 (배경 #eff6ff): {letter} — {topic}에 대한 400-600자 설명, 핵심 bullet 3개, 실전 활용법
   - 주요 지수 현황 테이블 (코스피/코스닥/나스닥/S&P500/원달러, 최신 수집 데이터 기반)
   - 주목 종목 2-3개 (종목명, 추천이유, 차트패턴, 목표가/손절선)
   - 빨간 배경 투자 주의 문구

4. 섹션3 🍰 식품/디저트 브랜딩 & 마케팅
   - 디저트 카페 & 베이커리 트렌드 2-3개 (각 제목, 설명, 링크)
   - 비건 & 헬시푸드 동향 2개
   - SNS 바이럴 마케팅 사례 2개
   - 노란 배경 (#fefce8) 핵심 인사이트 박스 2개

5. 푸터
   - "본 브리핑은 Claude AI가 자동 생성했습니다. | 매일 오전 9시 (KST)"

=== 링크 규칙 (매우 중요) ===
- 뉴스 데이터의 각 항목에는 'link' 필드가 있습니다
- 모든 뉴스 출처 링크는 반드시 해당 기사의 실제 'link' 값을 그대로 사용하세요
- 임의로 URL을 만들거나 검색 링크로 대체하지 마세요
- 링크 형식: <a href="[기사의 실제 link값]" style="color:#4f8ef7;text-decoration:none;">📎 출처 →</a>

=== 스타일 규칙 ===
- 인라인 CSS만 사용 (외부 스타일시트 금지)
- 최대 너비 640px 중앙 정렬
- 섹션마다 흰 배경 카드 (border-radius:16px, box-shadow)
- 뉴스 항목: border-left 컬러 포인트 + 출처 링크
- 완전한 <!DOCTYPE html> 문서 반환
- 마크다운 없이 순수 HTML만 출력"""

    response = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=8000,
        messages=[{"role": "user", "content": prompt}],
    )
    return response.content[0].text


def get_access_token():
    data = urllib.parse.urlencode({
        'client_id': os.environ['GMAIL_CLIENT_ID'],
        'client_secret': os.environ['GMAIL_CLIENT_SECRET'],
        'refresh_token': os.environ['GMAIL_REFRESH_TOKEN'],
        'grant_type': 'refresh_token',
    }).encode()
    req = urllib.request.Request(
        'https://oauth2.googleapis.com/token', data=data, method='POST'
    )
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read())['access_token']


def send_email(access_token, subject, html_body):
    msg = MIMEMultipart('alternative')
    msg['Subject'] = subject
    msg['From'] = RECIPIENT
    msg['To'] = RECIPIENT
    msg.attach(MIMEText(html_body, 'html', 'utf-8'))

    raw = base64.urlsafe_b64encode(msg.as_bytes()).decode('utf-8')
    payload = json.dumps({'raw': raw}).encode()

    req = urllib.request.Request(
        'https://gmail.googleapis.com/gmail/v1/users/me/messages/send',
        data=payload,
        headers={
            'Authorization': f'Bearer {access_token}',
            'Content-Type': 'application/json',
        },
        method='POST',
    )
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read())


def main():
    # KST = UTC+9
    today = (datetime.datetime.utcnow() + datetime.timedelta(hours=9)).date()
    today_str = today.strftime('%Y년 %m월 %d일')

    days_elapsed = (today - CURRICULUM_START).days
    step = days_elapsed % 26 + 1
    letter, topic = CURRICULUM[step]

    print(f"[{today_str}] 커리큘럼 {step}단계: {letter} — {topic}")

    client = anthropic.Anthropic(api_key=os.environ['ANTHROPIC_API_KEY'])

    print("뉴스 수집 중...")
    news = collect_news()
    news_json = json.dumps(news, ensure_ascii=False, indent=2)

    print("이메일 HTML 생성 중 (Claude Haiku)...")
    html_body = generate_html(client, today_str, step, letter, topic, news_json)

    print("Gmail API 발송 중...")
    access_token = get_access_token()
    subject = f'[📊 데일리 브리핑] {today_str} - 마케팅/경제/주식 인사이트'
    result = send_email(access_token, subject, html_body)

    print(f'✅ 데일리 브리핑 발송 완료! Message ID: {result["id"]}')


if __name__ == '__main__':
    main()
