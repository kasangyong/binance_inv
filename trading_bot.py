"""
바이낸스 선물 자동매매 봇 메인 파일
실시간으로 시장을 모니터링하고 전략에 따라 자동으로 매매를 실행합니다.
"""

import time
import sys
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
import pandas as pd
import numpy as np

from config import *
from api import *
from utils import *
from strategy import *

class FuturesBot:
    """
    바이낸스 선물 자동매매 봇 클래스
    """

    def __init__(self):
        """
        봇 초기화
        """
        self.symbol = SYMBOL
        self.leverage = LEVERAGE
        self.strategy_type = STRATEGY_TYPE
        self.backtest_mode = BACKTEST_MODE

        # 전략 객체
        self.strategy = None

        # 계좌 정보
        self.account_balance = 0
        self.available_balance = 0

        # 포지션 정보
        self.current_position = None  # {'side': 'LONG/SHORT', 'size': float, 'entry_price': float, 'stop_loss': float, 'take_profit': float}

        # 거래 기록
        self.trades = []
        self.daily_stats = {}

        # 리스크 관리
        self.daily_loss = 0
        self.consecutive_losses = 0
        self.last_trade_time = None

        # 백테스팅용
        if self.backtest_mode:
            self.backtest_balance = BACKTEST_INITIAL_BALANCE
            self.backtest_data = None
            self.backtest_index = 0

        log_message("✓ FuturesBot 초기화 완료", "INFO")

    def initialize(self) -> bool:
        """
        봇 초기화 및 환경 설정

        Returns:
            bool: 초기화 성공 여부
        """
        try:
            log_message("봇 초기화 시작...", "INFO")

            # 1. API 키 검증
            if not validate_api_keys():
                return False

            # 2. 서버 연결 테스트
            if not test_connectivity():
                log_message("서버 연결 실패", "ERROR")
                return False

            # 3. 전략 초기화
            if not self._initialize_strategy():
                return False

            # 4. 레버리지 설정
            if not self.backtest_mode:
                change_leverage(self.symbol, self.leverage)

            # 5. 계좌 정보 조회
            if not self._update_account_info():
                return False

            # 6. 기존 포지션 확인
            self._check_existing_positions()

            # 7. 백테스팅 데이터 로드 (백테스팅 모드일 경우)
            if self.backtest_mode:
                if not self._load_backtest_data():
                    return False

            log_message("✓ 봇 초기화 완료", "INFO")
            return True

        except Exception as e:
            log_message(f"초기화 실패: {e}", "ERROR")
            return False

    def _initialize_strategy(self) -> bool:
        """
        매매 전략 초기화

        Returns:
            bool: 전략 초기화 성공 여부
        """
        try:
            if self.strategy_type == 'RSI_MACD':
                self.strategy = RSI_MACD_Strategy()
            elif self.strategy_type == 'BOLLINGER':
                self.strategy = BollingerStrategy()
            elif self.strategy_type == 'MA_CROSS':
                self.strategy = MA_Cross_Strategy()
            else:
                log_message(f"알 수 없는 전략 타입: {self.strategy_type}", "ERROR")
                return False

            log_message(f"✓ 전략 초기화 완료: {self.strategy_type}", "INFO")
            return True

        except Exception as e:
            log_message(f"전략 초기화 실패: {e}", "ERROR")
            return False

    def _update_account_info(self) -> bool:
        """
        계좌 정보 업데이트

        Returns:
            bool: 업데이트 성공 여부
        """
        try:
            if self.backtest_mode:
                self.account_balance = self.backtest_balance
                self.available_balance = self.backtest_balance
                return True

            account = get_account_info()
            if account:
                self.account_balance = float(account.get('totalWalletBalance', 0))
                self.available_balance = float(account.get('availableBalance', 0))
                log_message(f"✓ 계좌 잔고: ${self.account_balance:,.2f}", "INFO")
                return True
            else:
                log_message("계좌 정보 조회 실패", "ERROR")
                return False

        except Exception as e:
            log_message(f"계좌 정보 업데이트 실패: {e}", "ERROR")
            return False

    def _check_existing_positions(self) -> None:
        """
        기존 포지션 확인 및 로드
        """
        try:
            if self.backtest_mode:
                return

            positions = get_position_info(self.symbol)
            if positions:
                for pos in positions:
                    if float(pos.get('positionAmt', 0)) != 0:
                        side = 'LONG' if float(pos.get('positionAmt', 0)) > 0 else 'SHORT'
                        size = abs(float(pos.get('positionAmt', 0)))
                        entry_price = float(pos.get('entryPrice', 0))

                        self.current_position = {
                            'side': side,
                            'size': size,
                            'entry_price': entry_price,
                            'stop_loss': entry_price * (1 - STOP_LOSS_PERCENT / 100) if side == 'LONG' else entry_price * (1 + STOP_LOSS_PERCENT / 100),
                            'take_profit': entry_price * (1 + TAKE_PROFIT_PERCENT / 100) if side == 'LONG' else entry_price * (1 - TAKE_PROFIT_PERCENT / 100)
                        }

                        log_message(f"✓ 기존 포지션 로드: {side} {size} @ ${entry_price:,.2f}", "INFO")
                        break

        except Exception as e:
            log_message(f"기존 포지션 확인 실패: {e}", "ERROR")

    def _load_backtest_data(self) -> bool:
        """
        백테스팅용 과거 데이터 로드

        Returns:
            bool: 데이터 로드 성공 여부
        """
        try:
            log_message("백테스팅 데이터 로드 중...", "INFO")

            # 날짜 범위 계산
            start_date = datetime.strptime(BACKTEST_START_DATE, '%Y-%m-%d')
            end_date = datetime.strptime(BACKTEST_END_DATE, '%Y-%m-%d')

            # 데이터 로드 (실제로는 더 많은 데이터를 로드해야 함)
            self.backtest_data = get_klines(self.symbol, TIMEFRAME, limit=1000)

            if self.backtest_data.empty:
                log_message("백테스팅 데이터 로드 실패", "ERROR")
                return False

            log_message(f"✓ 백테스팅 데이터 로드 완료: {len(self.backtest_data)}개 캔들", "INFO")
            return True

        except Exception as e:
            log_message(f"백테스팅 데이터 로드 실패: {e}", "ERROR")
            return False

    def get_market_data(self) -> pd.DataFrame:
        """
        시장 데이터 수집

        Returns:
            pd.DataFrame: 시장 데이터
        """
        try:
            if self.backtest_mode:
                # 백테스팅 모드: 저장된 데이터에서 현재 인덱스 데이터 반환
                if self.backtest_index >= len(self.backtest_data):
                    return pd.DataFrame()

                data = self.backtest_data.iloc[:self.backtest_index + 1].copy()
                return data
            else:
                # 실시간 모드: 최신 데이터 가져오기
                data = get_klines(self.symbol, TIMEFRAME, limit=100)
                return data

        except Exception as e:
            log_message(f"시장 데이터 수집 실패: {e}", "ERROR")
            return pd.DataFrame()

    def analyze_market(self, data: pd.DataFrame) -> Dict[str, Any]:
        """
        시장 분석 및 매매 신호 생성

        Args:
            data (pd.DataFrame): 시장 데이터

        Returns:
            Dict[str, Any]: 분석 결과
                - signal: 'BUY', 'SELL', 'CLOSE', 'HOLD'
                - confidence: 신호 강도 (0-1)
                - reason: 신호 발생 이유
        """
        try:
            if data.empty or len(data) < 50:
                return {'signal': 'HOLD', 'confidence': 0, 'reason': '데이터 부족'}

            # 가격 데이터 추출
            closes = data['close'].values

            # 기술적 지표 계산
            indicators = self._calculate_indicators(closes)

            # 전략에 따른 신호 생성
            signal = self.strategy.analyze(data, indicators, self.current_position)

            return signal

        except Exception as e:
            log_message(f"시장 분석 실패: {e}", "ERROR")
            return {'signal': 'HOLD', 'confidence': 0, 'reason': '분석 오류'}

    def _calculate_indicators(self, closes: np.ndarray) -> Dict[str, np.ndarray]:
        """
        기술적 지표 계산

        Args:
            closes (np.ndarray): 종가 배열

        Returns:
            Dict[str, np.ndarray]: 계산된 지표들
        """
        indicators = {}

        # RSI 계산
        indicators['rsi'] = calculate_rsi(closes, RSI_PERIOD)

        # MACD 계산
        macd_line, signal_line, histogram = calculate_macd(closes, MACD_FAST, MACD_SLOW, MACD_SIGNAL)
        indicators['macd_line'] = macd_line
        indicators['macd_signal'] = signal_line
        indicators['macd_histogram'] = histogram

        # 볼린저 밴드 계산
        upper, middle, lower = calculate_bollinger_bands(closes, BOLLINGER_PERIOD, BOLLINGER_STD_DEV)
        indicators['bollinger_upper'] = upper
        indicators['bollinger_middle'] = middle
        indicators['bollinger_lower'] = lower

        # 이동평균 계산
        indicators['ma_fast'] = calculate_ema(closes, MA_FAST_PERIOD)
        indicators['ma_slow'] = calculate_ema(closes, MA_SLOW_PERIOD)

        return indicators

    def check_risk_limits(self) -> bool:
        """
        리스크 한도 확인

        Returns:
            bool: 리스크 한도 내 여부
        """
        try:
            # 일일 손실 한도 확인
            if self.daily_loss >= MAX_DAILY_LOSS:
                log_message(f"일일 손실 한도 초과: {self.daily_loss:.2f}%", "WARNING")
                return False

            # 연속 손실 확인
            if self.consecutive_losses >= MAX_CONSECUTIVE_LOSSES:
                log_message(f"연속 손실 한도 초과: {self.consecutive_losses}회", "WARNING")
                return False

            # 계좌 잔고 확인 (90% 이상 손실 시 중지)
            if self.account_balance <= BACKTEST_INITIAL_BALANCE * 0.1:
                log_message("계좌 잔고가 90% 이상 감소하여 중지", "ERROR")
                return False

            return True

        except Exception as e:
            log_message(f"리스크 확인 실패: {e}", "ERROR")
            return False

    def open_position(self, side: str, quantity: float) -> bool:
        """
        포지션 열기

        Args:
            side (str): 포지션 방향 ('BUY' 또는 'SELL')
            quantity (float): 주문 수량

        Returns:
            bool: 포지션 오픈 성공 여부
        """
        try:
            if self.backtest_mode:
                # 백테스팅 모드
                current_price = self.backtest_data.iloc[self.backtest_index]['close']
                position_side = 'LONG' if side == 'BUY' else 'SHORT'

                self.current_position = {
                    'side': position_side,
                    'size': quantity,
                    'entry_price': current_price,
                    'stop_loss': current_price * (1 - STOP_LOSS_PERCENT / 100) if position_side == 'LONG' else current_price * (1 + STOP_LOSS_PERCENT / 100),
                    'take_profit': current_price * (1 + TAKE_PROFIT_PERCENT / 100) if position_side == 'LONG' else current_price * (1 - TAKE_PROFIT_PERCENT / 100)
                }

                log_message(f"✓ 백테스팅 포지션 오픈: {position_side} {quantity} @ ${current_price:,.2f}", "INFO")
                return True

            # 실시간 모드
            order_result = place_futures_order(self.symbol, side, str(quantity), 'MARKET')

            if order_result:
                # 포지션 정보 업데이트
                position_side = 'LONG' if side == 'BUY' else 'SHORT'
                entry_price = float(order_result.get('avgPrice', 0))

                self.current_position = {
                    'side': position_side,
                    'size': quantity,
                    'entry_price': entry_price,
                    'stop_loss': entry_price * (1 - STOP_LOSS_PERCENT / 100) if position_side == 'LONG' else entry_price * (1 + STOP_LOSS_PERCENT / 100),
                    'take_profit': entry_price * (1 + TAKE_PROFIT_PERCENT / 100) if position_side == 'LONG' else entry_price * (1 - TAKE_PROFIT_PERCENT / 100)
                }

                # 거래 기록
                trade = {
                    'timestamp': datetime.now(),
                    'symbol': self.symbol,
                    'side': position_side,
                    'size': quantity,
                    'entry_price': entry_price,
                    'exit_price': None,
                    'pnl': 0,
                    'status': 'OPEN'
                }
                self.trades.append(trade)

                # 로그 및 알림
                message = f"포지션 오픈: {position_side} {quantity} {self.symbol} @ ${entry_price:,.2f}"
                log_message(message, "SUCCESS")
                send_telegram_message(message)

                return True
            else:
                log_message("포지션 오픈 실패", "ERROR")
                return False

        except Exception as e:
            log_message(f"포지션 오픈 오류: {e}", "ERROR")
            return False

    def close_position(self, position: Dict[str, Any]) -> bool:
        """
        포지션 닫기

        Args:
            position (Dict[str, Any]): 포지션 정보

        Returns:
            bool: 포지션 클로즈 성공 여부
        """
        try:
            side = 'SELL' if position['side'] == 'LONG' else 'BUY'
            quantity = position['size']

            if self.backtest_mode:
                # 백테스팅 모드
                current_price = self.backtest_data.iloc[self.backtest_index]['close']
                pnl = get_current_pnl(position['entry_price'], current_price, quantity, position['side'])

                # 거래 기록 업데이트
                if self.trades:
                    self.trades[-1]['exit_price'] = current_price
                    self.trades[-1]['pnl'] = pnl
                    self.trades[-1]['status'] = 'CLOSED'

                # 잔고 업데이트
                self.backtest_balance += pnl
                self.daily_loss -= pnl if pnl < 0 else 0

                log_message(f"✓ 백테스팅 포지션 클로즈: {position['side']} PNL ${pnl:,.2f}", "INFO")
                self.current_position = None
                return True

            # 실시간 모드
            order_result = place_futures_order(self.symbol, side, str(quantity), 'MARKET')

            if order_result:
                exit_price = float(order_result.get('avgPrice', 0))
                pnl = get_current_pnl(position['entry_price'], exit_price, quantity, position['side'])

                # 거래 기록 업데이트
                if self.trades:
                    self.trades[-1]['exit_price'] = exit_price
                    self.trades[-1]['pnl'] = pnl
                    self.trades[-1]['status'] = 'CLOSED'

                # 일일 손실 업데이트
                if pnl < 0:
                    self.daily_loss += abs(pnl)
                    self.consecutive_losses += 1
                else:
                    self.consecutive_losses = 0

                # 잔고 업데이트
                self._update_account_info()

                # 로그 및 알림
                message = f"포지션 클로즈: {position['side']} PNL ${pnl:,.2f}"
                log_message(message, "SUCCESS" if pnl > 0 else "WARNING")
                send_telegram_message(message)

                self.current_position = None
                return True
            else:
                log_message("포지션 클로즈 실패", "ERROR")
                return False

        except Exception as e:
            log_message(f"포지션 클로즈 오류: {e}", "ERROR")
            return False

    def update_stop_loss(self, position: Dict[str, Any]) -> None:
        """
        트레일링 스탑 업데이트

        Args:
            position (Dict[str, Any]): 포지션 정보
        """
        try:
            if not position or TRAILING_STOP_PERCENT <= 0:
                return

            current_price = self.backtest_data.iloc[self.backtest_index]['close'] if self.backtest_mode else float(get_ticker_price(self.symbol).get('price', 0))

            if position['side'] == 'LONG':
                # 롱 포지션: 수익이 나면 손절가를 올림
                if current_price > position['entry_price']:
                    new_stop_loss = current_price * (1 - TRAILING_STOP_PERCENT / 100)
                    if new_stop_loss > position['stop_loss']:
                        position['stop_loss'] = new_stop_loss
                        log_message(f"트레일링 스탑 업데이트: ${new_stop_loss:,.2f}", "INFO")
            else:
                # 숏 포지션: 수익이 나면 손절가를 내림
                if current_price < position['entry_price']:
                    new_stop_loss = current_price * (1 + TRAILING_STOP_PERCENT / 100)
                    if new_stop_loss < position['stop_loss']:
                        position['stop_loss'] = new_stop_loss
                        log_message(f"트레일링 스탑 업데이트: ${new_stop_loss:,.2f}", "INFO")

        except Exception as e:
            log_message(f"트레일링 스탑 업데이트 실패: {e}", "ERROR")

    def monitor_positions(self) -> None:
        """
        포지션 모니터링 및 자동 청산
        """
        try:
            if not self.current_position:
                return

            current_price = 0
            if self.backtest_mode:
                current_price = self.backtest_data.iloc[self.backtest_index]['close']
            else:
                price_data = get_ticker_price(self.symbol)
                if price_data:
                    current_price = float(price_data.get('price', 0))
                else:
                    return

            position = self.current_position

            # 손절가 도달 확인
            should_close = False
            reason = ""

            if position['side'] == 'LONG':
                if current_price <= position['stop_loss']:
                    should_close = True
                    reason = f"손절가 도달: ${current_price:,.2f} <= ${position['stop_loss']:,.2f}"
                elif current_price >= position['take_profit']:
                    should_close = True
                    reason = f"익절가 도달: ${current_price:,.2f} >= ${position['take_profit']:,.2f}"
            else:  # SHORT
                if current_price >= position['stop_loss']:
                    should_close = True
                    reason = f"손절가 도달: ${current_price:,.2f} >= ${position['stop_loss']:,.2f}"
                elif current_price <= position['take_profit']:
                    should_close = True
                    reason = f"익절가 도달: ${current_price:,.2f} <= ${position['take_profit']:,.2f}"

            if should_close:
                log_message(reason, "WARNING")
                self.close_position(position)
                return

            # 트레일링 스탑 업데이트
            self.update_stop_loss(position)

        except Exception as e:
            log_message(f"포지션 모니터링 실패: {e}", "ERROR")

    def run(self) -> None:
        """
        메인 실행 루프
        """
        try:
            log_message("자동매매 봇 시작...", "INFO")

            if not self.initialize():
                log_message("초기화 실패로 프로그램 종료", "ERROR")
                return

            while True:
                try:
                    # 1. 시장 데이터 수집
                    market_data = self.get_market_data()
                    if market_data.empty:
                        log_message("시장 데이터 수집 실패", "WARNING")
                        time.sleep(CHECK_INTERVAL)
                        continue

                    # 2. 리스크 한도 확인
                    if not self.check_risk_limits():
                        log_message("리스크 한도 초과로 중지", "ERROR")
                        break

                    # 3. 포지션 모니터링
                    self.monitor_positions()

                    # 4. 신규 매매 신호 분석
                    if not self.current_position:
                        signal = self.analyze_market(market_data)

                        if signal['signal'] in ['BUY', 'SELL'] and signal['confidence'] > 0.5:
                            # 포지션 크기 계산
                            current_price = market_data.iloc[-1]['close']
                            stop_loss_price = current_price * (1 - STOP_LOSS_PERCENT / 100) if signal['signal'] == 'BUY' else current_price * (1 + STOP_LOSS_PERCENT / 100)
                            position_size = calculate_position_size(self.available_balance, STOP_LOSS_PERCENT, current_price, stop_loss_price)

                            if position_size > 0:
                                # 최소 주문 수량 확인
                                min_qty = MIN_QUANTITY.get(self.symbol, 0.001)
                                if position_size >= min_qty:
                                    self.open_position(signal['signal'], position_size)
                                    log_message(f"매매 신호 실행: {signal['signal']} ({signal['reason']})", "INFO")
                                else:
                                    log_message(f"포지션 크기가 최소 주문 수량보다 작음: {position_size} < {min_qty}", "WARNING")

                    # 5. 상태 출력
                    self.print_status()

                    # 6. 백테스팅 인덱스 업데이트
                    if self.backtest_mode:
                        self.backtest_index += 1
                        if self.backtest_index >= len(self.backtest_data):
                            log_message("백테스팅 완료", "INFO")
                            self._generate_backtest_report()
                            break

                    # 7. 대기
                    time.sleep(CHECK_INTERVAL)

                except KeyboardInterrupt:
                    log_message("사용자에 의해 중지됨", "INFO")
                    break
                except Exception as e:
                    log_message(f"메인 루프 오류: {e}", "ERROR")
                    time.sleep(CHECK_INTERVAL)

        except Exception as e:
            log_message(f"봇 실행 실패: {e}", "ERROR")
        finally:
            # 정리 작업
            self._cleanup()

    def print_status(self) -> None:
        """
        현재 상태 출력
        """
        try:
            print("\n" + "="*60)
            print(f"📊 봇 상태 - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            print("="*60)

            # 계좌 정보
            print(f"💰 계좌 잔고: ${self.account_balance:,.2f}")
            print(f"💰 사용 가능: ${self.available_balance:,.2f}")

            # 포지션 정보
            if self.current_position:
                pnl = get_current_pnl(
                    self.current_position['entry_price'],
                    self.backtest_data.iloc[self.backtest_index]['close'] if self.backtest_mode else float(get_ticker_price(self.symbol).get('price', 0)),
                    self.current_position['size'],
                    self.current_position['side']
                )
                print(f"📈 포지션: {self.current_position['side']} {self.current_position['size']}")
                print(f"📈 진입가: ${self.current_position['entry_price']:,.2f}")
                print(f"📈 현재 PNL: ${pnl:,.2f}")
            else:
                print("📈 포지션: 없음")

            # 오늘의 통계
            today_trades = [t for t in self.trades if t['timestamp'].date() == datetime.now().date()]
            today_pnl = sum(t.get('pnl', 0) for t in today_trades if t.get('status') == 'CLOSED')
            print(f"📊 오늘 거래: {len(today_trades)}회")
            print(f"📊 오늘 PNL: ${today_pnl:,.2f}")

            print(f"⏰ 다음 체크: {CHECK_INTERVAL}초 후")
            print("="*60)

        except Exception as e:
            log_message(f"상태 출력 실패: {e}", "ERROR")

    def _generate_backtest_report(self) -> None:
        """
        백테스팅 결과 리포트 생성
        """
        try:
            if not self.trades:
                log_message("백테스팅 결과: 거래 없음", "INFO")
                return

            # 통계 계산
            closed_trades = [t for t in self.trades if t.get('status') == 'CLOSED']
            total_trades = len(closed_trades)
            winning_trades = sum(1 for t in closed_trades if t.get('pnl', 0) > 0)
            losing_trades = total_trades - winning_trades

            win_rate = (winning_trades / total_trades * 100) if total_trades > 0 else 0
            total_pnl = sum(t.get('pnl', 0) for t in closed_trades)
            profit_factor = calculate_profit_factor(closed_trades)

            # 최대 낙폭 계산
            balance_history = [BACKTEST_INITIAL_BALANCE]
            for trade in closed_trades:
                balance_history.append(balance_history[-1] + trade.get('pnl', 0))
            max_drawdown = calculate_max_drawdown(balance_history)

            # 결과 출력
            print("\n" + "="*60)
            print("📊 백테스팅 결과 리포트")
            print("="*60)
            print(f"전략: {self.strategy_type}")
            print(f"심볼: {self.symbol}")
            print(f"기간: {BACKTEST_START_DATE} ~ {BACKTEST_END_DATE}")
            print(f"총 거래: {total_trades}회")
            print(f"승률: {win_rate:.1f}%")
            print(f"총 손익: ${total_pnl:,.2f}")
            print(f"손익비: {profit_factor:.2f}")
            print(f"최대 낙폭: {max_drawdown:.2f}%")
            print("="*60)

            log_message(f"백테스팅 완료 - 승률: {win_rate:.1f}%, 총 손익: ${total_pnl:,.2f}", "SUCCESS")

        except Exception as e:
            log_message(f"백테스팅 리포트 생성 실패: {e}", "ERROR")

    def _cleanup(self) -> None:
        """
        정리 작업 수행
        """
        try:
            log_message("봇 정리 작업 시작...", "INFO")

            # 열려있는 포지션 정리 (실시간 모드에서만)
            if not self.backtest_mode and self.current_position:
                log_message("열려있는 포지션 정리 중...", "WARNING")
                self.close_position(self.current_position)

            # 거래 기록 저장
            self._save_trades_to_csv()

            log_message("✓ 봇 정리 완료", "INFO")

        except Exception as e:
            log_message(f"정리 작업 실패: {e}", "ERROR")

    def _save_trades_to_csv(self) -> None:
        """
        거래 기록을 CSV 파일로 저장
        """
        try:
            if not self.trades:
                return

            df = pd.DataFrame(self.trades)
            df.to_csv(TRADES_CSV, index=False)
            log_message(f"✓ 거래 기록 저장 완료: {TRADES_CSV}", "INFO")

        except Exception as e:
            log_message(f"거래 기록 저장 실패: {e}", "ERROR")


def main():
    """
    메인 함수
    """
    import argparse

    parser = argparse.ArgumentParser(description='바이낸스 선물 자동매매 봇')
    parser.add_argument('--backtest', action='store_true', help='백테스팅 모드 실행')
    parser.add_argument('--strategy', type=str, help='사용할 전략 (RSI_MACD, BOLLINGER, MA_CROSS)')
    parser.add_argument('--symbol', type=str, help='거래 심볼 (BTCUSDT, ETHUSDT 등)')

    args = parser.parse_args()

    # 설정 업데이트
    global BACKTEST_MODE, STRATEGY_TYPE, SYMBOL
    if args.backtest:
        BACKTEST_MODE = True
    if args.strategy:
        STRATEGY_TYPE = args.strategy
    if args.symbol:
        SYMBOL = args.symbol

    # 봇 실행
    bot = FuturesBot()
    bot.run()


if __name__ == "__main__":
    main()
