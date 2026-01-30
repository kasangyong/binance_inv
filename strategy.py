"""
바이낸스 선물 자동매매 봇 전략 모듈
다양한 매매 전략들을 구현한 클래스들입니다.
"""

import pandas as pd
import numpy as np
from typing import Dict, Optional, Tuple
from abc import ABC, abstractmethod
from config import *
from utils import calculate_rsi, calculate_macd, calculate_bollinger_bands, calculate_ema, log_message

# =============================================================================
# 기본 전략 클래스
# =============================================================================

class BaseStrategy(ABC):
    """
    모든 매매 전략들의 기본 클래스입니다.
    다른 전략들은 이 클래스를 상속받아 구현합니다.
    """

    def __init__(self, symbol: str = SYMBOL):
        """
        전략 초기화

        Args:
            symbol (str): 거래 심볼
        """
        self.symbol = symbol
        self.name = "BaseStrategy"

    @abstractmethod
    def should_open_long(self, data: pd.DataFrame) -> bool:
        """
        롱 포지션 진입 조건을 확인합니다.

        Args:
            data (pd.DataFrame): 시장 데이터 (OHLCV + 지표들)

        Returns:
            bool: 롱 진입 신호 여부
        """
        pass

    @abstractmethod
    def should_open_short(self, data: pd.DataFrame) -> bool:
        """
        숏 포지션 진입 조건을 확인합니다.

        Args:
            data (pd.DataFrame): 시장 데이터 (OHLCV + 지표들)

        Returns:
            bool: 숏 진입 신호 여부
        """
        pass

    @abstractmethod
    def should_close_position(self, data: pd.DataFrame, position: Dict) -> bool:
        """
        포지션 청산 조건을 확인합니다.

        Args:
            data (pd.DataFrame): 시장 데이터 (OHLCV + 지표들)
            position (Dict): 현재 포지션 정보

        Returns:
            bool: 청산 신호 여부
        """
        pass

    def analyze(self, data: pd.DataFrame, indicators: Dict, current_position: Optional[Dict] = None) -> Dict:
        """
        시장 데이터를 분석하여 매매 신호를 생성합니다.

        Args:
            data (pd.DataFrame): 시장 데이터
            indicators (Dict): 계산된 기술적 지표들
            current_position (Optional[Dict]): 현재 포지션 정보

        Returns:
            Dict: 분석 결과
                - signal: 'BUY', 'SELL', 'CLOSE', 'HOLD'
                - confidence: 신호 강도 (0-1)
                - reason: 신호 발생 이유
        """
        # 지표들을 데이터프레임에 추가
        for key, values in indicators.items():
            if len(values) == len(data):
                data[key] = values
            elif len(values) > len(data):
                # 길이가 더 긴 경우 뒷부분만 사용
                data[key] = values[-len(data):]
            else:
                # 길이가 짧은 경우 NaN으로 채움
                data[key] = np.nan
                data.loc[len(data)-len(values):, key] = values

        # 청산 신호 확인
        if current_position and self.should_close_position(data, current_position):
            return {
                'signal': 'CLOSE',
                'confidence': 0.8,
                'reason': '전략별 청산 조건 만족'
            }

        # 진입 신호 확인 (포지션이 없는 경우에만)
        if not current_position:
            if self.should_open_long(data):
                return {
                    'signal': 'BUY',
                    'confidence': 0.7,
                    'reason': '롱 진입 조건 만족'
                }

            if self.should_open_short(data):
                return {
                    'signal': 'SELL',
                    'confidence': 0.7,
                    'reason': '숏 진입 조건 만족'
                }

        return {
            'signal': 'HOLD',
            'confidence': 0.0,
            'reason': '매매 조건 불만족'
        }

    def get_strategy_info(self) -> Dict:
        """
        전략 정보를 반환합니다.

        Returns:
            Dict: 전략 정보
        """
        return {
            'name': self.name,
            'symbol': self.symbol,
            'description': self.__doc__ or "설명 없음"
        }

# =============================================================================
# RSI + MACD 조합 전략
# =============================================================================

class RSI_MACD_Strategy(BaseStrategy):
    """
    RSI와 MACD를 조합한 매매 전략입니다.

    롱 진입 조건:
    - RSI가 과매도 구간 (RSI < 30)
    - MACD 히스토그램이 양수 (상승 모멘텀)
    - MACD 라인이 시그널 라인을 상향 돌파

    숏 진입 조건:
    - RSI가 과매수 구간 (RSI > 70)
    - MACD 히스토그램이 음수 (하락 모멘텀)
    - MACD 라인이 시그널 라인을 하향 돌파

    청산 조건:
    - 손절/익절 가격 도달
    - 반대 신호 발생 (RSI가 중립 구간으로 진입)
    - MACD 다이버전스 신호
    """

    def __init__(self, symbol: str = SYMBOL):
        super().__init__(symbol)
        self.name = "RSI_MACD"

        # RSI 설정
        self.rsi_period = RSI_PERIOD
        self.rsi_overbought = RSI_OVERBOUGHT
        self.rsi_oversold = RSI_OVERSOLD

        # MACD 설정
        self.macd_fast = MACD_FAST
        self.macd_slow = MACD_SLOW
        self.macd_signal = MACD_SIGNAL

        log_message(f"✓ RSI_MACD 전략 초기화 완료 (심볼: {symbol})", "INFO")

    def should_open_long(self, data: pd.DataFrame) -> bool:
        """
        롱 포지션 진입 조건 확인
        """
        if len(data) < max(self.rsi_period, self.macd_slow) + 10:
            return False

        try:
            # 최신 데이터 가져오기
            latest = data.iloc[-1]
            prev = data.iloc[-2]

            # RSI 조건: 과매도
            rsi = latest.get('rsi', 0)
            if rsi >= self.rsi_oversold:
                return False

            # MACD 조건: 히스토그램 양수
            macd_hist = latest.get('macd_histogram', 0)
            if macd_hist <= 0:
                return False

            # MACD 골든크로스: MACD 라인이 시그널 라인을 상향 돌파
            macd_line = latest.get('macd_line', 0)
            signal_line = latest.get('signal_line', 0)
            prev_macd_line = prev.get('macd_line', 0)
            prev_signal_line = prev.get('signal_line', 0)

            # 이전에는 MACD < 시그널, 현재는 MACD > 시그널
            if not (prev_macd_line < prev_signal_line and macd_line > signal_line):
                return False

            log_message(f"✓ 롱 진입 신호 감지 (RSI: {rsi:.2f}, MACD 히스토그램: {macd_hist:.6f})", "INFO")
            return True

        except Exception as e:
            log_message(f"✗ 롱 진입 조건 확인 중 오류: {e}", "ERROR")
            return False

    def should_open_short(self, data: pd.DataFrame) -> bool:
        """
        숏 포지션 진입 조건 확인
        """
        if len(data) < max(self.rsi_period, self.macd_slow) + 10:
            return False

        try:
            # 최신 데이터 가져오기
            latest = data.iloc[-1]
            prev = data.iloc[-2]

            # RSI 조건: 과매수
            rsi = latest.get('rsi', 0)
            if rsi <= self.rsi_overbought:
                return False

            # MACD 조건: 히스토그램 음수
            macd_hist = latest.get('macd_histogram', 0)
            if macd_hist >= 0:
                return False

            # MACD 데드크로스: MACD 라인이 시그널 라인을 하향 돌파
            macd_line = latest.get('macd_line', 0)
            signal_line = latest.get('signal_line', 0)
            prev_macd_line = prev.get('macd_line', 0)
            prev_signal_line = prev.get('signal_line', 0)

            # 이전에는 MACD > 시그널, 현재는 MACD < 시그널
            if not (prev_macd_line > prev_signal_line and macd_line < signal_line):
                return False

            log_message(f"✓ 숏 진입 신호 감지 (RSI: {rsi:.2f}, MACD 히스토그램: {macd_hist:.6f})", "INFO")
            return True

        except Exception as e:
            log_message(f"✗ 숏 진입 조건 확인 중 오류: {e}", "ERROR")
            return False

    def should_close_position(self, data: pd.DataFrame, position: Dict) -> bool:
        """
        포지션 청산 조건 확인
        """
        if len(data) < max(self.rsi_period, self.macd_slow) + 10:
            return False

        try:
            latest = data.iloc[-1]
            position_side = position.get('side', '').upper()
            entry_price = position.get('entry_price', 0)
            current_price = latest.get('close', 0)

            # RSI 중립 구간 진입으로 청산
            rsi = latest.get('rsi', 50)
            neutral_zone = (self.rsi_oversold + 10, self.rsi_overbought - 10)  # 40-60 구간

            if neutral_zone[0] <= rsi <= neutral_zone[1]:
                log_message(f"✓ RSI 중립 구간 진입으로 청산 (RSI: {rsi:.2f})", "INFO")
                return True

            # MACD 다이버전스 신호
            macd_hist = latest.get('macd_histogram', 0)
            prev_macd_hist = data.iloc[-2].get('macd_histogram', 0)

            # 히스토그램 방향이 가격 방향과 반대인 경우
            price_trend = 1 if current_price > entry_price else -1
            macd_trend = 1 if macd_hist > prev_macd_hist else -1

            if price_trend != macd_trend:
                log_message(f"✓ MACD 다이버전스 감지로 청산", "INFO")
                return True

            return False

        except Exception as e:
            log_message(f"✗ 청산 조건 확인 중 오류: {e}", "ERROR")
            return False

# =============================================================================
# 볼린저 밴드 전략
# =============================================================================

class BollingerStrategy(BaseStrategy):
    """
    볼린저 밴드를 활용한 매매 전략입니다.

    롱 진입: 가격이 하단 밴드에 닿은 후 반등하는 경우
    숏 진입: 가격이 상단 밴드에 닿은 후 하락하는 경우
    청산: 가격이 중간 밴드에 도달하는 경우
    """

    def __init__(self, symbol: str = SYMBOL):
        super().__init__(symbol)
        self.name = "Bollinger"

        # 볼린저 밴드 설정
        self.period = BOLLINGER_PERIOD
        self.std_dev = BOLLINGER_STD_DEV

        log_message(f"✓ 볼린저 밴드 전략 초기화 완료 (심볼: {symbol})", "INFO")

    def should_open_long(self, data: pd.DataFrame) -> bool:
        """
        롱 포지션 진입 조건 확인
        """
        if len(data) < self.period + 5:
            return False

        try:
            # 최근 3개의 캔들 확인
            recent = data.iloc[-3:]

            # 가격이 하단 밴드에 닿았는지 확인
            touched_lower = False
            for _, row in recent.iterrows():
                if row['low'] <= row.get('lower_band', float('inf')):
                    touched_lower = True
                    break

            if not touched_lower:
                return False

            # 현재 가격이 하단 밴드 위에 있는지 확인
            current = data.iloc[-1]
            if current['close'] <= current.get('lower_band', float('inf')):
                return False

            # 상승 모멘텀 확인 (현재 가격 > 이전 가격)
            if len(recent) >= 2:
                prev_close = recent.iloc[-2]['close']
                if current['close'] <= prev_close:
                    return False

            log_message(f"✓ 볼린저 밴드 롱 진입 신호 감지", "INFO")
            return True

        except Exception as e:
            log_message(f"✗ 볼린저 롱 진입 조건 확인 중 오류: {e}", "ERROR")
            return False

    def should_open_short(self, data: pd.DataFrame) -> bool:
        """
        숏 포지션 진입 조건 확인
        """
        if len(data) < self.period + 5:
            return False

        try:
            # 최근 3개의 캔들 확인
            recent = data.iloc[-3:]

            # 가격이 상단 밴드에 닿았는지 확인
            touched_upper = False
            for _, row in recent.iterrows():
                if row['high'] >= row.get('upper_band', 0):
                    touched_upper = True
                    break

            if not touched_upper:
                return False

            # 현재 가격이 상단 밴드 아래에 있는지 확인
            current = data.iloc[-1]
            if current['close'] >= current.get('upper_band', 0):
                return False

            # 하락 모멘텀 확인 (현재 가격 < 이전 가격)
            if len(recent) >= 2:
                prev_close = recent.iloc[-2]['close']
                if current['close'] >= prev_close:
                    return False

            log_message(f"✓ 볼린저 밴드 숏 진입 신호 감지", "INFO")
            return True

        except Exception as e:
            log_message(f"✗ 볼린저 숏 진입 조건 확인 중 오류: {e}", "ERROR")
            return False

    def should_close_position(self, data: pd.DataFrame, position: Dict) -> bool:
        """
        포지션 청산 조건 확인
        """
        if len(data) < self.period:
            return False

        try:
            current = data.iloc[-1]
            middle_band = current.get('middle_band', 0)
            current_price = current['close']

            # 중간 밴드 도달 시 청산
            if abs(current_price - middle_band) / middle_band < 0.001:  # 0.1% 이내
                log_message(f"✓ 볼린저 밴드 중간선 도달로 청산", "INFO")
                return True

            return False

        except Exception as e:
            log_message(f"✗ 볼린저 청산 조건 확인 중 오류: {e}", "ERROR")
            return False

# =============================================================================
# 이동평균 교차 전략
# =============================================================================

class MA_Cross_Strategy(BaseStrategy):
    """
    이동평균선 교차를 활용한 매매 전략입니다.

    롱 진입: 단기 MA가 장기 MA를 상향 돌파 (골든크로스)
    숏 진입: 단기 MA가 장기 MA를 하향 돌파 (데드크로스)
    청산: 반대 방향 교차 발생
    """

    def __init__(self, symbol: str = SYMBOL):
        super().__init__(symbol)
        self.name = "MA_Cross"

        # 이동평균 설정
        self.fast_period = MA_FAST_PERIOD
        self.slow_period = MA_SLOW_PERIOD

        log_message(f"✓ 이동평균 교차 전략 초기화 완료 (심볼: {symbol})", "INFO")

    def should_open_long(self, data: pd.DataFrame) -> bool:
        """
        롱 포지션 진입 조건 확인 (골든크로스)
        """
        if len(data) < self.slow_period + 5:
            return False

        try:
            # 최근 2개의 캔들 확인
            current = data.iloc[-1]
            previous = data.iloc[-2]

            # 현재 골든크로스 발생
            fast_ma_current = current.get('fast_ma', 0)
            slow_ma_current = current.get('slow_ma', 0)
            fast_ma_prev = previous.get('fast_ma', 0)
            slow_ma_prev = previous.get('slow_ma', 0)

            # 이전에는 단기 MA < 장기 MA, 현재는 단기 MA > 장기 MA
            if not (fast_ma_prev < slow_ma_prev and fast_ma_current > slow_ma_current):
                return False

            log_message(f"✓ 골든크로스 발생으로 롱 진입 신호 감지", "INFO")
            return True

        except Exception as e:
            log_message(f"✗ MA 크로스 롱 진입 조건 확인 중 오류: {e}", "ERROR")
            return False

    def should_open_short(self, data: pd.DataFrame) -> bool:
        """
        숏 포지션 진입 조건 확인 (데드크로스)
        """
        if len(data) < self.slow_period + 5:
            return False

        try:
            # 최근 2개의 캔들 확인
            current = data.iloc[-1]
            previous = data.iloc[-2]

            # 현재 데드크로스 발생
            fast_ma_current = current.get('fast_ma', 0)
            slow_ma_current = current.get('slow_ma', 0)
            fast_ma_prev = previous.get('fast_ma', 0)
            slow_ma_prev = previous.get('slow_ma', 0)

            # 이전에는 단기 MA > 장기 MA, 현재는 단기 MA < 장기 MA
            if not (fast_ma_prev > slow_ma_prev and fast_ma_current < slow_ma_current):
                return False

            log_message(f"✓ 데드크로스 발생으로 숏 진입 신호 감지", "INFO")
            return True

        except Exception as e:
            log_message(f"✗ MA 크로스 숏 진입 조건 확인 중 오류: {e}", "ERROR")
            return False

    def should_close_position(self, data: pd.DataFrame, position: Dict) -> bool:
        """
        포지션 청산 조건 확인 (반대 방향 교차)
        """
        if len(data) < self.slow_period + 5:
            return False

        try:
            position_side = position.get('side', '').upper()

            if position_side == 'LONG':
                # 롱 포지션: 데드크로스 발생 시 청산
                return self.should_open_short(data)
            elif position_side == 'SHORT':
                # 숏 포지션: 골든크로스 발생 시 청산
                return self.should_open_long(data)

            return False

        except Exception as e:
            log_message(f"✗ MA 크로스 청산 조건 확인 중 오류: {e}", "ERROR")
            return False

# =============================================================================
# 전략 팩토리 함수
# =============================================================================

def create_strategy(strategy_type: str, symbol: str = SYMBOL) -> BaseStrategy:
    """
    전략 타입에 따라 적절한 전략 객체를 생성합니다.

    Args:
        strategy_type (str): 전략 타입 ('RSI_MACD', 'BOLLINGER', 'MA_CROSS')
        symbol (str): 거래 심볼

    Returns:
        BaseStrategy: 전략 객체

    Raises:
        ValueError: 지원하지 않는 전략 타입인 경우
    """
    strategies = {
        'RSI_MACD': RSI_MACD_Strategy,
        'BOLLINGER': BollingerStrategy,
        'MA_CROSS': MA_Cross_Strategy
    }

    if strategy_type not in strategies:
        available = list(strategies.keys())
        raise ValueError(f"지원하지 않는 전략 타입입니다: {strategy_type}. 사용 가능: {available}")

    return strategies[strategy_type](symbol)
