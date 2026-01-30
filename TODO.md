# 바이낸스 선물 자동매매 봇 개발 TODO 리스트

## 1. config.py 생성
- [x] 거래 설정 (SYMBOL, LEVERAGE 등)
- [x] 전략 설정 (RSI_MACD 파라미터 등)
- [x] 리스크 관리 설정
- [x] 타임프레임 설정
- [x] 알림 설정
- [x] 백테스팅 설정

## 2. utils.py 생성
- [x] get_klines 함수 (캔들 데이터 가져오기)
- [x] calculate_rsi 함수 (RSI 계산)
- [x] calculate_macd 함수 (MACD 계산)
- [x] calculate_bollinger_bands 함수 (볼린저 밴드 계산)
- [x] calculate_ema 함수 (지수이동평균 계산)
- [x] calculate_position_size 함수 (포지션 크기 계산)
- [x] format_number 함수 (숫자 포맷팅)
- [x] log_message 함수 (로깅)
- [x] get_current_pnl 함수 (손익 계산)

## 3. strategy.py 생성
- [x] BaseStrategy 클래스 (기본 전략 클래스)
- [x] RSI_MACD_Strategy 클래스 (RSI + MACD 전략)
- [x] BollingerStrategy 클래스 (볼린저 밴드 전략)
- [x] MA_Cross_Strategy 클래스 (이동평균 교차 전략)

## 4. trading_bot.py 생성
- [x] FuturesBot 클래스 구조
- [x] __init__ 메서드 (초기화)
- [x] initialize 메서드 (API 연결, 레버리지 설정 등)
- [x] get_market_data 메서드 (시장 데이터 수집)
- [x] analyze_market 메서드 (시장 분석)
- [x] check_risk_limits 메서드 (리스크 체크)
- [x] open_position 메서드 (포지션 열기)
- [x] close_position 메서드 (포지션 닫기)
- [x] update_stop_loss 메서드 (트레일링 스탑)
- [x] monitor_positions 메서드 (포지션 모니터링)
- [x] run 메서드 (메인 실행 루프)
- [x] print_status 메서드 (상태 출력)

## 5. .env 샘플 파일 생성
- [x] API 키 설정 예시

## 6. logs 폴더 및 통계 파일 생성
- [x] logs/ 폴더 생성
- [x] trades.csv 생성
- [x] daily_stats.csv 생성

## 7. 추가 기능 구현
- [x] 백테스팅 모드
- [x] 텔레그램 알림
- [x] 에러 복구 기능
- [x] 안전장치

## 8. 테스트 및 실행
- [x] 라이브러리 설치
- [x] 기본 테스트 실행
- [x] 백테스팅 테스트
