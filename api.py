import os
import time
import hmac
import hashlib
import requests
from dotenv import load_dotenv
from urllib.parse import urlencode

load_dotenv()

# 선물 테스트넷 설정
BASE_URL = 'https://testnet.binancefuture.com'
api_key = os.getenv("BINANCE_FUTURES_API_KEY")
api_secret = os.getenv("BINANCE_FUTURES_API_SECRET")


def create_signature(params, secret):
    """HMAC SHA256 서명 생성"""
    query_string = urlencode(params)
    signature = hmac.new(
        secret.encode('utf-8'),
        query_string.encode('utf-8'),
        hashlib.sha256
    ).hexdigest()
    return signature


def test_connectivity():
    """서버 연결 테스트"""
    endpoint = '/fapi/v1/ping'
    url = BASE_URL + endpoint
    
    try:
        response = requests.get(url, timeout=10)
        if response.status_code == 200:
            print("✓ 바이낸스 선물 테스트넷 서버 연결 성공")
            return True
        else:
            print(f"✗ 서버 응답 오류: {response.status_code}")
            return False
    except Exception as e:
        print(f"✗ 연결 실패: {e}")
        return False


def get_server_time():
    """서버 시간 조회"""
    endpoint = '/fapi/v1/time'
    url = BASE_URL + endpoint
    
    try:
        response = requests.get(url, timeout=10)
        if response.status_code == 200:
            server_time = response.json()['serverTime']
            print(f"✓ 서버 시간: {server_time}")
            return server_time
        else:
            print(f"✗ 서버 시간 조회 실패")
            return None
    except Exception as e:
        print(f"✗ 오류: {e}")
        return None


def get_account_info():
    """선물 계좌 정보 조회"""
    endpoint = '/fapi/v2/account'
    
    timestamp = int(time.time() * 1000)
    
    params = {
        'timestamp': timestamp
    }
    
    signature = create_signature(params, api_secret)
    params['signature'] = signature
    
    headers = {
        'X-MBX-APIKEY': api_key
    }
    
    url = BASE_URL + endpoint
    
    try:
        print("\n📊 선물 계좌 정보 조회 중...")
        response = requests.get(url, params=params, headers=headers, timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            print("✓ API 키 인증 성공!\n")
            
            print(f"선물 계좌 정보:")
            print(f"  - 총 지갑 잔고: {float(data.get('totalWalletBalance', 0)):,.2f} USDT")
            print(f"  - 사용 가능 잔고: {float(data.get('availableBalance', 0)):,.2f} USDT")
            print(f"  - 총 미실현 손익: {float(data.get('totalUnrealizedProfit', 0)):,.2f} USDT")
            print(f"  - 총 마진 잔고: {float(data.get('totalMarginBalance', 0)):,.2f} USDT")
            print(f"  - 총 포지션 초기 마진: {float(data.get('totalPositionInitialMargin', 0)):,.2f} USDT")
            
            # 자산 정보
            assets = data.get('assets', [])
            if assets:
                print(f"\n💰 자산 내역:")
                for asset in assets:
                    wallet_balance = float(asset.get('walletBalance', 0))
                    if wallet_balance > 0:
                        print(f"  - {asset['asset']}: {wallet_balance:,.8f}")
            
            # 포지션 정보
            positions = [p for p in data.get('positions', []) 
                        if float(p.get('positionAmt', 0)) != 0]
            
            if positions:
                print(f"\n📊 보유 포지션:")
                for pos in positions:
                    pos_amt = float(pos.get('positionAmt', 0))
                    entry_price = float(pos.get('entryPrice', 0))
                    unrealized_profit = float(pos.get('unrealizedProfit', 0))
                    leverage = pos.get('leverage', 'N/A')
                    
                    side = "LONG" if pos_amt > 0 else "SHORT"
                    print(f"  - {pos['symbol']} ({side})")
                    print(f"    수량: {abs(pos_amt)}")
                    print(f"    진입가: ${entry_price:,.2f}")
                    print(f"    미실현 손익: ${unrealized_profit:,.2f}")
                    print(f"    레버리지: {leverage}x")
                    print()
            else:
                print(f"\n⚠ 보유 포지션이 없습니다.")
            
            return data
        else:
            print(f"✗ API 키 인증 실패")
            print(f"상태 코드: {response.status_code}")
            print(f"응답: {response.text}")
            return None
            
    except Exception as e:
        print(f"✗ 오류 발생: {e}")
        return None


def get_ticker_price(symbol='BTCUSDT'):
    """현재 가격 조회"""
    endpoint = '/fapi/v1/ticker/price'
    url = BASE_URL + endpoint
    
    params = {'symbol': symbol}
    
    try:
        response = requests.get(url, params=params, timeout=10)
        if response.status_code == 200:
            data = response.json()
            price = float(data['price'])
            print(f"✓ {symbol} 현재 가격: ${price:,.2f}")
            return data
        else:
            print(f"✗ 가격 조회 실패: {response.text}")
            return None
    except Exception as e:
        print(f"✗ 오류: {e}")
        return None


def get_exchange_info():
    """거래소 정보 조회"""
    endpoint = '/fapi/v1/exchangeInfo'
    url = BASE_URL + endpoint
    
    try:
        response = requests.get(url, timeout=10)
        if response.status_code == 200:
            data = response.json()
            print(f"\n✓ 선물 거래소 정보:")
            print(f"  - 시간대: {data.get('timezone')}")
            print(f"  - 거래 가능 심볼 수: {len(data.get('symbols', []))}")
            return data
        else:
            print(f"✗ 거래소 정보 조회 실패")
            return None
    except Exception as e:
        print(f"✗ 오류: {e}")
        return None


def change_leverage(symbol='BTCUSDT', leverage=10):
    """레버리지 변경"""
    endpoint = '/fapi/v1/leverage'
    
    timestamp = int(time.time() * 1000)
    
    params = {
        'symbol': symbol,
        'leverage': leverage,
        'timestamp': timestamp
    }
    
    signature = create_signature(params, api_secret)
    params['signature'] = signature
    
    headers = {
        'X-MBX-APIKEY': api_key
    }
    
    url = BASE_URL + endpoint
    
    try:
        print(f"\n⚙️ {symbol} 레버리지를 {leverage}x로 변경 중...")
        response = requests.post(url, params=params, headers=headers, timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            print(f"✓ 레버리지 변경 성공!")
            print(f"  - 심볼: {data.get('symbol')}")
            print(f"  - 레버리지: {data.get('leverage')}x")
            return data
        else:
            print(f"✗ 레버리지 변경 실패: {response.text}")
            return None
            
    except Exception as e:
        print(f"✗ 오류 발생: {e}")
        return None


def place_futures_order(symbol='BTCUSDT', side='BUY', quantity='0.001', order_type='MARKET'):
    """선물 주문 생성"""
    endpoint = '/fapi/v1/order'
    
    timestamp = int(time.time() * 1000)
    
    params = {
        'symbol': symbol,
        'side': side,  # BUY or SELL
        'type': order_type,  # MARKET, LIMIT 등
        'quantity': quantity,
        'timestamp': timestamp
    }
    
    signature = create_signature(params, api_secret)
    params['signature'] = signature
    
    headers = {
        'X-MBX-APIKEY': api_key
    }
    
    url = BASE_URL + endpoint
    
    try:
        print(f"\n🚀 선물 주문 생성 중...")
        print(f"  - 심볼: {symbol}")
        print(f"  - 방향: {side}")
        print(f"  - 수량: {quantity}")
        print(f"  - 주문 타입: {order_type}")
        
        response = requests.post(url, params=params, headers=headers, timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            print(f"✓ 주문 체결 성공!")
            print(f"\n주문 정보:")
            print(f"  - 주문 ID: {data.get('orderId')}")
            print(f"  - 심볼: {data.get('symbol')}")
            print(f"  - 상태: {data.get('status')}")
            print(f"  - 체결 수량: {data.get('executedQty')}")
            print(f"  - 평균 가격: {data.get('avgPrice')}")
            return data
        else:
            print(f"✗ 주문 실패: {response.text}")
            return None
            
    except Exception as e:
        print(f"✗ 오류 발생: {e}")
        return None


def get_position_info(symbol='BTCUSDT'):
    """포지션 정보 조회"""
    endpoint = '/fapi/v2/positionRisk'
    
    timestamp = int(time.time() * 1000)
    
    params = {
        'timestamp': timestamp
    }
    
    if symbol:
        params['symbol'] = symbol
    
    signature = create_signature(params, api_secret)
    params['signature'] = signature
    
    headers = {
        'X-MBX-APIKEY': api_key
    }
    
    url = BASE_URL + endpoint
    
    try:
        response = requests.get(url, params=params, headers=headers, timeout=10)
        
        if response.status_code == 200:
            positions = response.json()
            
            active_positions = [p for p in positions if float(p.get('positionAmt', 0)) != 0]
            
            if active_positions:
                print(f"\n📊 포지션 상세 정보:")
                for pos in active_positions:
                    print(f"\n{pos['symbol']}:")
                    print(f"  - 포지션 수량: {pos.get('positionAmt')}")
                    print(f"  - 진입가: ${float(pos.get('entryPrice', 0)):,.2f}")
                    print(f"  - 마크 가격: ${float(pos.get('markPrice', 0)):,.2f}")
                    print(f"  - 미실현 손익: ${float(pos.get('unRealizedProfit', 0)):,.2f}")
                    print(f"  - 레버리지: {pos.get('leverage')}x")
                    print(f"  - 청산 가격: ${float(pos.get('liquidationPrice', 0)):,.2f}")
            else:
                print(f"\n⚠ {symbol}에 활성 포지션이 없습니다.")
            
            return positions
        else:
            print(f"✗ 포지션 조회 실패: {response.text}")
            return None
            
    except Exception as e:
        print(f"✗ 오류 발생: {e}")
        return None


if __name__ == "__main__":
    print("=" * 60)
    print("바이낸스 선물 테스트넷 API")
    print("=" * 60)
    print()
    
    # 환경 변수 확인
    if not api_key or not api_secret:
        print("✗ .env 파일에 API 키가 설정되지 않았습니다.\n")
        print("발급 방법:")
        print("1. https://testnet.binancefuture.com/ 접속")
        print("2. GitHub 계정으로 로그인")
        print("3. API 키 생성\n")
        print(".env 파일 형식:")
        print("BINANCE_FUTURES_API_KEY=your_futures_api_key_here")
        print("BINANCE_FUTURES_API_SECRET=your_futures_api_secret_here")
        exit()
    
    print(f"✓ API_KEY: {api_key[:10]}...{api_key[-10:]}")
    print(f"✓ API_SECRET: {api_secret[:10]}...***")
    print()
    
    # 1. 서버 연결 테스트
    print("1. 서버 연결 테스트")
    print("-" * 60)
    connectivity = test_connectivity()
    print()
    
    if not connectivity:
        print("서버 연결에 실패했습니다.")
        exit()
    
    # 2. 서버 시간 조회
    print("2. 서버 시간 조회")
    print("-" * 60)
    get_server_time()
    print()
    
    # 3. 거래소 정보
    print("3. 거래소 정보 조회")
    print("-" * 60)
    get_exchange_info()
    print()
    
    # 4. 현재 가격 조회
    print("4. 비트코인 가격 조회")
    print("-" * 60)
    get_ticker_price('BTCUSDT')
    print()
    
    # 5. 계좌 정보 조회
    print("5. 선물 계좌 정보 조회")
    print("-" * 60)
    account = get_account_info()
    print()
    
    # 6. 포지션 정보 조회
    print("6. 포지션 정보 조회")
    print("-" * 60)
    get_position_info('BTCUSDT')
    print()
    
    # 7. 레버리지 변경 테스트
    print("7. 레버리지 변경 테스트")
    print("-" * 60)
    user_input = input("레버리지를 변경하시겠습니까? (y/n): ")
    if user_input.lower() == 'y':
        leverage = input("레버리지 배수 입력 (1-125): ")
        change_leverage('BTCUSDT', int(leverage))
    else:
        print("레버리지 변경을 건너뜁니다.")
    print()
    
    # 8. 주문 테스트
    print("8. 주문 테스트")
    print("-" * 60)
    user_input = input("테스트 주문을 생성하시겠습니까? (y/n): ")
    if user_input.lower() == 'y':
        print("\n⚠️ 주의: 테스트넷이지만 실제로 주문이 체결됩니다!")
        side = input("방향 (BUY/SELL): ").upper()
        quantity = input("수량 (예: 0.001): ")
        place_futures_order('BTCUSDT', side, quantity)
    else:
        print("주문을 취소했습니다.")
    print()
    
    print("=" * 60)
    print("테스트 완료!")
    print("=" * 60)