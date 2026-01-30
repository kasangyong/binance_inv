# 바이낸스 선물 자동매매 봇

바이낸스 선물(Futures) 시장에서 자동으로 매매를 수행하는 Python 기반 트레이딩 봇입니다. RSI, MACD, 볼린저 밴드, 이동평균 교차 등 다양한 기술적 지표를 활용한 전략을 지원합니다.

## ⚠️ 중요 경고

**이 봇은 실제 돈을 사용합니다!** 테스트넷에서 충분히 테스트한 후에만 실거래를 진행하세요.

- **리스크 관리**: 손실 한도를 설정하고 절대 감당할 수 없는 금액을 투자하지 마세요
- **백테스팅**: 실거래 전 반드시 백테스팅으로 전략을 검증하세요
- **모니터링**: 봇 실행 중 정기적으로 상태를 확인하세요
- **법적 책임**: 모든 거래 결과에 대한 책임은 사용자에게 있습니다

## 특징

- ✅ **다양한 전략 지원**: RSI+MACD, 볼린저 밴드, 이동평균 교차
- ✅ **실시간 모니터링**: 24시간 시장 감시 및 자동 매매
- ✅ **리스크 관리**: 손절매, 익절, 트레일링 스탑, 일일 손실 한도
- ✅ **백테스팅**: 과거 데이터로 전략 성능 검증
- ✅ **텔레그램 알림**: 실시간 거래 알림
- ✅ **상세 로깅**: 모든 거래 기록 및 통계 저장
- ✅ **안전장치**: API 연결 끊김, 비정상 가격 변동 감지

## 설치 방법

### 1. Python 환경 설정

```bash
# Python 3.8 이상 권장
python --version

# 가상환경 생성 (선택사항)
python -m venv venv
source venv/bin/activate  # Linux/Mac
# 또는
venv\Scripts\activate     # Windows
```

### 2. 의존성 설치

```bash
pip install -r requirements.txt
```

### 3. API 키 설정

1. [바이낸스 선물 테스트넷](https://testnet.binancefuture.com/) 접속
2. GitHub 계정으로 로그인
3. API 키 생성 (Enable Futures: 체크)
4. `.env` 파일에 API 키 입력:

```bash
# .env 파일
BINANCE_FUTURES_API_KEY=your_api_key_here
BINANCE_FUTURES_API_SECRET=your_api_secret_here
```

## 설정 파일

### config.py 주요 설정

```python
# 거래 설정
SYMBOL = 'BTCUSDT'          # 거래 심볼
LEVERAGE = 10               # 레버리지 (1-125)
POSITION_SIZE_PERCENT = 5   # 계좌 잔고 사용 비율 (%)

# 전략 설정
STRATEGY_TYPE = 'RSI_MACD'  # 전략 종류
RSI_PERIOD = 14             # RSI 기간
RSI_OVERBOUGHT = 70         # RSI 과매수 기준
RSI_OVERSOLD = 30           # RSI 과매도 기준

# 리스크 관리
STOP_LOSS_PERCENT = 2       # 손절 비율 (%)
TAKE_PROFIT_PERCENT = 4     # 익절 비율 (%)
MAX_DAILY_LOSS = 10         # 일일 최대 손실 (%)

# 기타
TIMEFRAME = '15m'           # 캔들 주기
CHECK_INTERVAL = 60         # 체크 간격 (초)
```

## 사용 방법

### 기본 실행

```bash
# 실시간 자동매매 시작
python trading_bot.py
```

### 백테스팅 모드

```bash
# 과거 데이터로 전략 테스트
python trading_bot.py --backtest
```

### 전략 변경

```bash
# RSI_MACD 전략 사용
python trading_bot.py --strategy RSI_MACD

# 볼린저 밴드 전략 사용
python trading_bot.py --strategy BOLLINGER

# 이동평균 교차 전략 사용
python trading_bot.py --strategy MA_CROSS
```

### 심볼 변경

```bash
# 이더리움 선물 거래
python trading_bot.py --symbol ETHUSDT
```

### 옵션 조합

```bash
# 백테스팅 + 전략 변경 + 심볼 변경
python trading_bot.py --backtest --strategy BOLLINGER --symbol ETHUSDT
```

## 전략 설명

### 1. RSI + MACD 전략 (기본)

**롱 진입 조건:**
- RSI < 30 (과매도)
- MACD 히스토그램 > 0 (상승 모멘텀)
- MACD 라인이 시그널 라인 상향 돌파

**숏 진입 조건:**
- RSI > 70 (과매수)
- MACD 히스토그램 < 0 (하락 모멘텀)
- MACD 라인이 시그널 라인 하향 돌파

### 2. 볼린저 밴드 전략

**롱 진입:** 가격이 하단 밴드 터치 후 반등
**숏 진입:** 가격이 상단 밴드 터치 후 하락
**청산:** 중간 밴드 도달 시

### 3. 이동평균 교차 전략

**롱 진입:** 단기 MA가 장기 MA 상향 돌파 (골든크로스)
**숏 진입:** 단기 MA가 장기 MA 하향 돌파 (데드크로스)

## 출력 파일

### logs/trading_YYYYMMDD.log
실시간 거래 로그가 날짜별로 저장됩니다.

### trades.csv
모든 거래 기록이 저장됩니다:
- timestamp: 거래 시간
- symbol: 거래 심볼
- side: LONG/SHORT
- size: 포지션 크기
- entry_price: 진입 가격
- exit_price: 청산 가격
- pnl: 손익
- status: OPEN/CLOSED

### daily_stats.csv
일별 통계가 저장됩니다:
- date: 날짜
- total_trades: 총 거래수
- win_rate: 승률
- total_pnl: 총 손익
- profit_factor: 손익비
- max_drawdown: 최대 낙폭

## 텔레그램 알림 설정 (선택사항)

1. [@BotFather](https://t.me/botfather) 에게 `/newbot` 명령어로 봇 생성
2. 봇 토큰과 채팅 ID 확인
3. config.py에 설정:

```python
ENABLE_TELEGRAM = True
TELEGRAM_TOKEN = 'your_bot_token'
TELEGRAM_CHAT_ID = 'your_chat_id'
```

## 안전장치

- **API 연결 끊김**: 자동 재연결 시도
- **주문 실패**: 재시도 로직
- **일일 손실 한도**: 설정된 손실 초과 시 중지
- **연속 손실**: 5회 연속 손실 시 경고
- **가격 변동 감지**: 갑작스러운 가격 변동 시 중지
- **포지션 정리**: 프로그램 종료 시 열려있는 포지션 자동 청산

## 모니터링

봇 실행 중 실시간으로 다음 정보를 확인할 수 있습니다:

```
============================================================
📊 봇 상태 - 2024-01-15 14:30:25
============================================================
💰 계좌 잔고: $1,000.00
💰 사용 가능: $950.00
📈 포지션: LONG 0.001
📈 진입가: $43,250.00
📈 현재 PNL: $12.50
📊 오늘 거래: 3회
📊 오늘 PNL: $45.80
⏰ 다음 체크: 60초 후
============================================================
```

## 문제 해결

### API 키 오류
```
✗ .env 파일에 API 키가 설정되지 않았습니다.
```
→ `.env` 파일에 올바른 API 키를 입력하세요.

### 연결 실패
```
✗ 서버 연결 실패
```
→ 인터넷 연결을 확인하고 바이낸스 서버 상태를 체크하세요.

### 전략 오류
```
알 수 없는 전략 타입: UNKNOWN_STRATEGY
```
→ `RSI_MACD`, `BOLLINGER`, `MA_CROSS` 중 하나를 사용하세요.

## 개발자 정보

- **언어**: Python 3.8+
- **라이브러리**: requests, pandas, numpy, ta-lib, python-telegram-bot
- **API**: Binance Futures API (Testnet)
- **전략**: 기술적 분석 기반 자동매매

## 라이선스

이 프로젝트는 교육 및 개인 사용 목적으로 제공됩니다. 상업적 사용은 별도 협의가 필요합니다.

## 면책 조항

이 소프트웨어는 "있는 그대로" 제공되며, 어떠한 종류의 보증도 하지 않습니다. 암호화폐 거래는 높은 리스크를 수반하며, 모든 투자 결정은 사용자의 책임입니다.
