"""
바이낸스 선물 자동매매 봇 유틸리티 함수들
데이터 가져오기, 기술적 지표 계산, 로깅 등의 공통 기능을 제공합니다.
"""

import os
import pandas as pd
import numpy as np
import requests
import time
from datetime import datetime, timedelta
from typing import Optional, Dict, List, Tuple, Any
import logging
from config import *
from api import BASE_URL

# =============================================================================
# 데이터 가져오기 함수들
# =============================================================================

def get_klines(symbol: str, interval: str, limit: int = 500) -> pd.DataFrame:
    """
    바이낸스에서 캔들 데이터를 가져옵니다.

    Args:
        symbol (str): 거래 심볼 (예: 'BTCUSDT')
        interval (str): 캔들 간격 (1m, 5m, 15m, 1h, 4h, 1d 등)
        limit (int): 가져올 캔들 개수 (최대 1000)

    Returns:
        pd.DataFrame: 캔들 데이터
            - timestamp: 시간
            - open: 시가
            - high: 고가
            - low: 저가
            - close: 종가
            - volume: 거래량
    """
    endpoint = '/fapi/v1/klines'
    url = BASE_URL + endpoint

    params = {
        'symbol': symbol,
        'interval': interval,
        'limit': limit
    }

    try:
        response = requests.get(url, params=params, timeout=API_TIMEOUT)
        if response.status_code == 200:
            data = response.json()

            # 데이터프레임 생성
            df = pd.DataFrame(data, columns=[
                'timestamp', 'open', 'high', 'low', 'close', 'volume',
                'close_time', 'quote_asset_volume', 'number_of_trades',
                'taker_buy_base_asset_volume', 'taker_buy_quote_asset_volume', 'ignore'
            ])

            # 데이터 타입 변환
            df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
            df['open'] = df['open'].astype(float)
            df['high'] = df['high'].astype(float)
            df['low'] = df['low'].astype(float)
            df['close'] = df['close'].astype(float)
            df['volume'] = df['volume'].astype(float)

            # 필요한 컬럼만 선택
            df = df[['timestamp', 'open', 'high', 'low', 'close', 'volume']]

            log_message(f"✓ {symbol} {interval} 캔들 데이터 {len(df)}개 가져오기 성공", "INFO")
            return df
        else:
            log_message(f"✗ 캔들 데이터 가져오기 실패: {response.text}", "ERROR")
            return pd.DataFrame()

    except Exception as e:
        log_message(f"✗ 캔들 데이터 가져오기 오류: {e}", "ERROR")
        return pd.DataFrame()

# =============================================================================
# 기술적 지표 계산 함수들
# =============================================================================

def calculate_rsi(prices: np.ndarray, period: int = 14) -> np.ndarray:
    """
    RSI (Relative Strength Index) 지표를 계산합니다.

    Args:
        prices (np.ndarray): 종가 배열
        period (int): RSI 계산 기간

    Returns:
        np.ndarray: RSI 값 배열 (0-100)
    """
    if len(prices) < period + 1:
        return np.array([])

    # 가격 변화 계산
    delta = np.diff(prices)

    # 상승/하락 가격 계산
    gain = np.where(delta > 0, delta, 0)
    loss = np.where(delta < 0, -delta, 0)

    # 초기 평균 계산
    avg_gain = np.mean(gain[:period])
    avg_loss = np.mean(loss[:period])

    rsi = np.zeros(len(prices))
    rsi[:period] = np.nan

    # RSI 계산
    for i in range(period, len(prices)):
        if i == period:
            rsi[i] = 100 - (100 / (1 + (avg_gain / avg_loss) if avg_loss != 0 else 1))
        else:
            avg_gain = (rsi[i-1] * (period - 1) + gain[i-1]) / period
            avg_loss = (rsi[i-1] * (period - 1) + loss[i-1]) / period
            rs = avg_gain / avg_loss if avg_loss != 0 else 0
            rsi[i] = 100 - (100 / (1 + rs))

    return rsi

def calculate_macd(prices: np.ndarray, fast: int = 12, slow: int = 26, signal: int = 9) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    MACD (Moving Average Convergence Divergence) 지표를 계산합니다.

    Args:
        prices (np.ndarray): 종가 배열
        fast (int): 빠른 EMA 기간
        slow (int): 느린 EMA 기간
        signal (int): 시그널 라인 EMA 기간

    Returns:
        Tuple[np.ndarray, np.ndarray, np.ndarray]: (MACD 라인, 시그널 라인, 히스토그램)
    """
    if len(prices) < slow:
        return np.array([]), np.array([]), np.array([])

    # EMA 계산
    fast_ema = calculate_ema(prices, fast)
    slow_ema = calculate_ema(prices, slow)

    # MACD 라인 = 빠른 EMA - 느린 EMA
    macd_line = fast_ema - slow_ema

    # 시그널 라인 = MACD 라인의 EMA
    signal_line = calculate_ema(macd_line, signal)

    # 히스토그램 = MACD 라인 - 시그널 라인
    histogram = macd_line - signal_line

    return macd_line, signal_line, histogram

def calculate_bollinger_bands(prices: np.ndarray, period: int = 20, std_dev: float = 2) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    볼린저 밴드를 계산합니다.

    Args:
        prices (np.ndarray): 종가 배열
        period (int): 이동평균 기간
        std_dev (float): 표준편차 배수

    Returns:
        Tuple[np.ndarray, np.ndarray, np.ndarray]: (상단 밴드, 중간 밴드, 하단 밴드)
    """
    if len(prices) < period:
        return np.array([]), np.array([]), np.array([])

    # 중간 밴드 = 단순 이동평균
    middle_band = np.convolve(prices, np.ones(period)/period, mode='valid')

    # 표준편차 계산
    std = np.zeros(len(prices) - period + 1)
    for i in range(len(std)):
        std[i] = np.std(prices[i:i+period])

    # 상단/하단 밴드 계산
    upper_band = middle_band + (std_dev * std)
    lower_band = middle_band - (std_dev * std)

    return upper_band, middle_band, lower_band

def calculate_ema(prices: np.ndarray, period: int) -> np.ndarray:
    """
    지수 이동평균 (EMA)을 계산합니다.

    Args:
        prices (np.ndarray): 가격 배열
        period (int): EMA 기간

    Returns:
        np.ndarray: EMA 값 배열
    """
    if len(prices) < period:
        return np.array([])

    ema = np.zeros(len(prices))
    ema[:period-1] = np.nan

    # 초기 SMA 계산
    ema[period-1] = np.mean(prices[:period])

    # EMA 계산
    multiplier = 2 / (period + 1)
    for i in range(period, len(prices)):
        ema[i] = (prices[i] * multiplier) + (ema[i-1] * (1 - multiplier))

    return ema

def calculate_position_size(account_balance: float, risk_percent: float, entry_price: float, stop_loss_price: float) -> float:
    """
    리스크 관리를 고려하여 적절한 포지션 크기를 계산합니다.

    Args:
        account_balance (float): 계좌 잔고
        risk_percent (float): 리스크 비율 (%)
        entry_price (float): 진입 가격
        stop_loss_price (float): 손절 가격

    Returns:
        float: 포지션 크기 (USDT)
    """
    # 리스크 금액 = 계좌 잔고 * 리스크 비율
    risk_amount = account_balance * (risk_percent / 100)

    # 가격 변동폭 = 진입가 - 손절가
    price_range = abs(entry_price - stop_loss_price)

    if price_range == 0:
        return 0

    # 포지션 크기 = 리스크 금액 / 가격 변동폭
    position_size = risk_amount / price_range

    # 최대 포지션 크기 제한
    max_position = min(account_balance * (POSITION_SIZE_PERCENT / 100), MAX_POSITION_SIZE)
    position_size = min(position_size, max_position)

    return position_size

# =============================================================================
# 유틸리티 함수들
# =============================================================================

def format_number(number: float, decimals: int = 2) -> str:
    """
    숫자를 지정된 소수점 자리수로 포맷팅합니다.

    Args:
        number (float): 포맷팅할 숫자
        decimals (int): 소수점 자리수

    Returns:
        str: 포맷팅된 문자열
    """
    return f"{number:.{decimals}f}"

def log_message(message: str, level: str = 'INFO') -> None:
    """
    로그 메시지를 출력하고 파일에 저장합니다.

    Args:
        message (str): 로그 메시지
        level (str): 로그 레벨 (INFO, WARNING, ERROR, SUCCESS)
    """
    # 로그 디렉토리 생성
    if not os.path.exists(LOG_DIR):
        os.makedirs(LOG_DIR)

    # 현재 날짜로 로그 파일명 생성
    today = datetime.now().strftime('%Y%m%d')
    log_file = os.path.join(LOG_DIR, f'trading_{today}.log')

    # 로그 포맷
    timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    log_entry = f"[{timestamp}] {level}: {message}\n"

    # 콘솔 출력
    print(log_entry.strip())

    # 파일에 저장
    try:
        with open(log_file, 'a', encoding='utf-8') as f:
            f.write(log_entry)
    except Exception as e:
        print(f"로그 파일 저장 실패: {e}")

def get_current_pnl(entry_price: float, current_price: float, position_size: float, position_side: str) -> float:
    """
    현재 포지션의 손익을 계산합니다.

    Args:
        entry_price (float): 진입 가격
        current_price (float): 현재 가격
        position_size (float): 포지션 크기
        position_side (str): 포지션 방향 ('LONG' or 'SHORT')

    Returns:
        float: 현재 손익 (USDT)
    """
    if position_side.upper() == 'LONG':
        # 롱 포지션: (현재가 - 진입가) * 포지션 크기
        pnl = (current_price - entry_price) * position_size
    elif position_side.upper() == 'SHORT':
        # 숏 포지션: (진입가 - 현재가) * 포지션 크기
        pnl = (entry_price - current_price) * position_size
    else:
        pnl = 0

    return pnl

def calculate_win_rate(trades: List[Dict]) -> float:
    """
    거래들의 승률을 계산합니다.

    Args:
        trades (List[Dict]): 거래 기록 리스트

    Returns:
        float: 승률 (%)
    """
    if not trades:
        return 0

    winning_trades = sum(1 for trade in trades if trade.get('pnl', 0) > 0)
    return (winning_trades / len(trades)) * 100

def calculate_profit_factor(trades: List[Dict]) -> float:
    """
    손익비를 계산합니다.

    Args:
        trades (List[Dict]): 거래 기록 리스트

    Returns:
        float: 손익비
    """
    if not trades:
        return 0

    gross_profit = sum(trade.get('pnl', 0) for trade in trades if trade.get('pnl', 0) > 0)
    gross_loss = abs(sum(trade.get('pnl', 0) for trade in trades if trade.get('pnl', 0) < 0))

    if gross_loss == 0:
        return float('inf')

    return gross_profit / gross_loss

def calculate_max_drawdown(balance_history: List[float]) -> float:
    """
    최대 낙폭을 계산합니다.

    Args:
        balance_history (List[float]): 잔고 변동 기록

    Returns:
        float: 최대 낙폭 (%)
    """
    if not balance_history:
        return 0

    peak = balance_history[0]
    max_drawdown = 0

    for balance in balance_history:
        if balance > peak:
            peak = balance

        drawdown = (peak - balance) / peak * 100
        max_drawdown = max(max_drawdown, drawdown)

    return max_drawdown

def send_telegram_message(message: str) -> bool:
    """
    텔레그램으로 메시지를 보냅니다.

    Args:
        message (str): 보낼 메시지

    Returns:
        bool: 전송 성공 여부
    """
    if not ENABLE_TELEGRAM or not TELEGRAM_TOKEN or not TELEGRAM_CHAT_ID:
        return False

    try:
        url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
        data = {
            'chat_id': TELEGRAM_CHAT_ID,
            'text': message,
            'parse_mode': 'HTML'
        }

        response = requests.post(url, data=data, timeout=10)

        if response.status_code == 200:
            log_message(f"✓ 텔레그램 메시지 전송 성공", "INFO")
            return True
        else:
            log_message(f"✗ 텔레그램 메시지 전송 실패: {response.text}", "ERROR")
            return False

    except Exception as e:
        log_message(f"✗ 텔레그램 메시지 전송 오류: {e}", "ERROR")
        return False

def validate_api_keys() -> bool:
    """
    API 키들이 올바르게 설정되어 있는지 확인합니다.

    Returns:
        bool: 유효성 검증 결과
    """
    from dotenv import load_dotenv
    load_dotenv()

    api_key = os.getenv('BINANCE_FUTURES_API_KEY')
    api_secret = os.getenv('BINANCE_FUTURES_API_SECRET')

    if not api_key or not api_secret:
        log_message("✗ .env 파일에 API 키가 설정되지 않았습니다.", "ERROR")
        return False

    if len(api_key) < 10 or len(api_secret) < 10:
        log_message("✗ API 키가 너무 짧습니다. 올바른 키인지 확인해주세요.", "ERROR")
        return False

    log_message("✓ API 키 검증 완료", "INFO")
    return True

def retry_api_call(func, max_retries: int = MAX_API_RETRIES, delay: int = 1):
    """
    API 호출을 재시도하는 데코레이터입니다.

    Args:
        func: API 함수
        max_retries (int): 최대 재시도 횟수
        delay (int): 재시도 간격 (초)

    Returns:
        함수 결과 또는 None
    """
    def wrapper(*args, **kwargs):
        for attempt in range(max_retries):
            try:
                return func(*args, **kwargs)
            except Exception as e:
                if attempt < max_retries - 1:
                    log_message(f"API 호출 실패, {delay}초 후 재시도 ({attempt + 1}/{max_retries}): {e}", "WARNING")
                    time.sleep(delay)
                else:
                    log_message(f"API 호출 최종 실패: {e}", "ERROR")
                    return None
    return wrapper
