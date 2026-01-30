#!/usr/bin/env python3
"""
바이낸스 선물 자동매매 봇 테스트 스크립트
기본 기능들을 테스트합니다.
"""

import os
import sys
from datetime import datetime

# 프로젝트 모듈 임포트
from config import *
from api import *
from utils import *
from strategy import *

def test_api_connection():
    """API 연결 테스트"""
    print("🔗 API 연결 테스트...")
    try:
        if not validate_api_keys():
            print("❌ API 키 검증 실패")
            return False

        if not test_connectivity():
            print("❌ 서버 연결 실패")
            return False

        account = get_account_info()
        if account:
            print("✅ API 연결 및 계좌 조회 성공")
            return True
        else:
            print("❌ 계좌 정보 조회 실패")
            return False
    except Exception as e:
        print(f"❌ API 연결 테스트 실패: {e}")
        return False

def test_data_fetching():
    """데이터 가져오기 테스트"""
    print("\n📊 데이터 가져오기 테스트...")
    try:
        # 캔들 데이터 테스트
        data = get_klines(SYMBOL, TIMEFRAME, limit=10)
        if data.empty:
            print("❌ 캔들 데이터 가져오기 실패")
            return False

        print(f"✅ 캔들 데이터 {len(data)}개 가져오기 성공")

        # 현재 가격 테스트
        price_data = get_ticker_price(SYMBOL)
        if not price_data:
            print("❌ 현재 가격 조회 실패")
            return False

        print(f"✅ 현재 {SYMBOL} 가격: ${float(price_data['price']):,.2f}")
        return True

    except Exception as e:
        print(f"❌ 데이터 가져오기 테스트 실패: {e}")
        return False

def test_indicators():
    """기술적 지표 계산 테스트"""
    print("\n📈 기술적 지표 계산 테스트...")
    try:
        # 테스트 데이터 생성
        data = get_klines(SYMBOL, TIMEFRAME, limit=100)
        if data.empty:
            print("❌ 테스트 데이터 부족")
            return False

        closes = data['close'].values

        # RSI 계산 테스트
        rsi = calculate_rsi(closes, RSI_PERIOD)
        if len(rsi) == 0:
            print("❌ RSI 계산 실패")
            return False
        print(f"✅ RSI 계산 성공 (최근 값: {rsi[-1]:.2f})")

        # MACD 계산 테스트
        macd_line, signal_line, histogram = calculate_macd(closes, MACD_FAST, MACD_SLOW, MACD_SIGNAL)
        if len(macd_line) == 0:
            print("❌ MACD 계산 실패")
            return False
        print(f"✅ MACD 계산 성공 (히스토그램: {histogram[-1]:.6f})")

        # 볼린저 밴드 계산 테스트
        upper, middle, lower = calculate_bollinger_bands(closes, BOLLINGER_PERIOD, BOLLINGER_STD_DEV)
        if len(upper) == 0:
            print("❌ 볼린저 밴드 계산 실패")
            return False
        print(f"✅ 볼린저 밴드 계산 성공 (상단: {upper[-1]:.2f}, 중간: {middle[-1]:.2f}, 하단: {lower[-1]:.2f})")

        return True

    except Exception as e:
        print(f"❌ 기술적 지표 계산 테스트 실패: {e}")
        return False

def test_strategies():
    """전략 로직 테스트"""
    print("\n🎯 전략 로직 테스트...")
    try:
        # 테스트 데이터 생성
        data = get_klines(SYMBOL, TIMEFRAME, limit=100)
        if data.empty:
            print("❌ 테스트 데이터 부족")
            return False

        # RSI_MACD 전략 테스트
        strategy = RSI_MACD_Strategy()
        print(f"✅ {strategy.name} 전략 초기화 성공")

        # 전략 분석 테스트 (실제 포지션은 None으로 설정)
        signal = strategy.analyze(data, {}, None)
        print(f"✅ 전략 분석 성공 (신호: {signal['signal']}, 신뢰도: {signal['confidence']:.2f})")

        return True

    except Exception as e:
        print(f"❌ 전략 로직 테스트 실패: {e}")
        return False

def test_logging():
    """로깅 시스템 테스트"""
    print("\n📝 로깅 시스템 테스트...")
    try:
        # 로그 메시지 테스트
        log_message("테스트 로그 메시지", "INFO")
        log_message("테스트 경고 메시지", "WARNING")
        log_message("테스트 에러 메시지", "ERROR")

        # 로그 파일 존재 확인
        today = datetime.now().strftime('%Y%m%d')
        log_file = os.path.join(LOG_DIR, f'trading_{today}.log')

        if os.path.exists(log_file):
            print("✅ 로그 파일 생성 성공")
            return True
        else:
            print("❌ 로그 파일 생성 실패")
            return False

    except Exception as e:
        print(f"❌ 로깅 시스템 테스트 실패: {e}")
        return False

def run_all_tests():
    """모든 테스트 실행"""
    print("=" * 60)
    print("🧪 바이낸스 선물 자동매매 봇 테스트")
    print("=" * 60)
    print(f"테스트 시간: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"심볼: {SYMBOL}")
    print(f"백테스팅 모드: {BACKTEST_MODE}")
    print()

    tests = [
        ("API 연결", test_api_connection),
        ("데이터 가져오기", test_data_fetching),
        ("기술적 지표", test_indicators),
        ("전략 로직", test_strategies),
        ("로깅 시스템", test_logging),
    ]

    passed = 0
    total = len(tests)

    for test_name, test_func in tests:
        try:
            if test_func():
                passed += 1
            else:
                print(f"❌ {test_name} 테스트 실패")
        except Exception as e:
            print(f"❌ {test_name} 테스트 중 예외 발생: {e}")

    print("\n" + "=" * 60)
    print("📊 테스트 결과 요약")
    print("=" * 60)
    print(f"통과: {passed}/{total}")
    print(f"성공률: {passed/total*100:.1f}%")
    if passed == total:
        print("🎉 모든 테스트 통과! 봇을 사용할 준비가 되었습니다.")
        print("\n실행 방법:")
        print("- 실시간 거래: python trading_bot.py")
        print("- 백테스팅: python trading_bot.py --backtest")
        print("- 도움말: python trading_bot.py --help")
    else:
        print("⚠️  일부 테스트 실패. 설정을 확인해주세요.")
        print("문제 해결:")
        print("- .env 파일의 API 키가 올바른지 확인")
        print("- 인터넷 연결 상태 확인")
        print("- 필요한 라이브러리가 설치되었는지 확인")

    print("=" * 60)
    return passed == total

if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
