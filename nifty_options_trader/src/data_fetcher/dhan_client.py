"""
Dhan API Client
===============
Wrapper for Dhan API to handle authentication, market data, and order placement.

Key Functions:
- authenticate(): Verify API credentials
- get_quote(): Get live market price for a security
- get_option_chain(): Fetch options chain for Nifty
- place_order(): Place buy/sell orders
- get_positions(): Get current open positions
- get_orders(): Get order history
"""

import requests
import json
from datetime import datetime
from typing import Dict, List, Optional
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent.parent))
from config.settings import (
    DHAN_CLIENT_ID, DHAN_ACCESS_TOKEN, DHAN_BASE_URL,
    IS_LIVE, PRODUCT_TYPE, ORDER_TYPE_MARKET
)

class DhanAPI:
    """Dhan API client for market data and order execution"""
    
    def __init__(self, client_id: str = None, access_token: str = None):
        """
        Initialize Dhan API client
        
        Args:
            client_id: Dhan client ID (defaults to config)
            access_token: Dhan access token (defaults to config)
        """
        self.client_id = client_id or DHAN_CLIENT_ID
        self.access_token = access_token or DHAN_ACCESS_TOKEN
        self.base_url = DHAN_BASE_URL
        
        self.headers = {
            "Content-Type": "application/json",
            "access-token": self.access_token,
            "client-id": self.client_id
        }
        
        self.authenticated = False
        
    def authenticate(self) -> bool:
        """
        Verify authentication with Dhan API
        
        Returns:
            bool: True if authenticated successfully
        """
        try:
            # Test authentication with fund limits endpoint
            url = f"{self.base_url}/fundlimit"
            response = requests.get(url, headers=self.headers)
            
            if response.status_code == 200:
                self.authenticated = True
                print(f"✓ Authenticated successfully (Mode: {'LIVE' if IS_LIVE else 'SANDBOX'})")
                return True
            else:
                print(f"✗ Authentication failed: {response.status_code} - {response.text}")
                return False
                
        except Exception as e:
            print(f"✗ Authentication error: {str(e)}")
            return False
    
    def get_fund_limits(self) -> Optional[Dict]:
        """
        Get account fund limits
        
        Returns:
            Dict with fund information or None if error
        """
        try:
            url = f"{self.base_url}/fundlimit"
            response = requests.get(url, headers=self.headers)
            
            if response.status_code == 200:
                return response.json()
            return None
            
        except Exception as e:
            print(f"Error fetching fund limits: {str(e)}")
            return None
    
    def get_ltp(self, security_id: str, exchange: str = "NSE") -> Optional[float]:
        """
        Get Last Traded Price (LTP) for a security
        
        Args:
            security_id: Security ID from Dhan
            exchange: Exchange segment (NSE, BSE, etc.)
            
        Returns:
            float: Last traded price or None
        """
        try:
            url = f"{self.base_url}/marketfeed/ltp"
            payload = {
                "NSE_EQ": [security_id] if exchange == "NSE" else [],
                "NSE_FNO": [security_id] if exchange == "NSE_FNO" else [],
            }
            
            response = requests.post(url, headers=self.headers, json=payload)
            
            if response.status_code == 200:
                data = response.json()
                if data.get("data"):
                    return float(data["data"][0].get("last_price", 0))
            return None
            
        except Exception as e:
            print(f"Error fetching LTP: {str(e)}")
            return None
    
    def get_quote(self, security_id: str, exchange: str = "NSE_FNO") -> Optional[Dict]:
        """
        Get full quote for a security
        
        Args:
            security_id: Security ID from Dhan
            exchange: Exchange segment
            
        Returns:
            Dict with quote data or None
        """
        try:
            url = f"{self.base_url}/marketfeed/quote"
            payload = {
                "NSE_FNO": [security_id]
            }
            
            response = requests.post(url, headers=self.headers, json=payload)
            
            if response.status_code == 200:
                data = response.json()
                if data.get("data"):
                    return data["data"][0]
            return None
            
        except Exception as e:
            print(f"Error fetching quote: {str(e)}")
            return None
    
    def get_option_chain(self, symbol: str = "NIFTY") -> Optional[List[Dict]]:
        """
        Get options chain for an index
        
        Args:
            symbol: Index symbol (NIFTY, BANKNIFTY, etc.)
            
        Returns:
            List of option contracts or None
        """
        try:
            # Note: This is a placeholder. Dhan's actual option chain endpoint
            # may be different. Check Dhan API documentation.
            url = f"{self.base_url}/optionchain"
            payload = {"symbol": symbol}
            
            response = requests.post(url, headers=self.headers, json=payload)
            
            if response.status_code == 200:
                return response.json().get("data", [])
            return None
            
        except Exception as e:
            print(f"Error fetching option chain: {str(e)}")
            return None
    
    def place_order(
        self,
        security_id: str,
        exchange: str,
        transaction_type: str,
        quantity: int,
        order_type: str = "MARKET",
        price: float = 0,
        trigger_price: float = 0,
        product_type: str = PRODUCT_TYPE,
        validity: str = "DAY"
    ) -> Optional[Dict]:
        """
        Place an order
        
        Args:
            security_id: Security ID from Dhan
            exchange: Exchange segment (NSE_FNO for options)
            transaction_type: 'BUY' or 'SELL'
            quantity: Number of lots/shares
            order_type: 'MARKET' or 'LIMIT'
            price: Limit price (0 for market orders)
            trigger_price: Stop loss trigger price
            product_type: 'INTRADAY' or 'MARGIN'
            validity: Order validity ('DAY')
            
        Returns:
            Dict with order details or None
        """
        try:
            url = f"{self.base_url}/orders"
            
            payload = {
                "dhanClientId": self.client_id,
                "transactionType": transaction_type,
                "exchangeSegment": exchange,
                "productType": product_type,
                "orderType": order_type,
                "validity": validity,
                "securityId": security_id,
                "quantity": quantity,
                "disclosedQuantity": 0,
                "price": price,
                "triggerPrice": trigger_price,
                "afterMarketOrder": False
            }
            
            response = requests.post(url, headers=self.headers, json=payload)
            
            if response.status_code == 200:
                result = response.json()
                print(f"✓ Order placed: {result}")
                return result
            else:
                print(f"✗ Order failed: {response.status_code} - {response.text}")
                return None
                
        except Exception as e:
            print(f"✗ Error placing order: {str(e)}")
            return None
    
    def get_positions(self) -> Optional[List[Dict]]:
        """
        Get current open positions
        
        Returns:
            List of positions or None
        """
        try:
            url = f"{self.base_url}/positions"
            response = requests.get(url, headers=self.headers)
            
            if response.status_code == 200:
                data = response.json()
                return data.get("data", [])
            return None
            
        except Exception as e:
            print(f"Error fetching positions: {str(e)}")
            return None
    
    def get_orders(self) -> Optional[List[Dict]]:
        """
        Get order history
        
        Returns:
            List of orders or None
        """
        try:
            url = f"{self.base_url}/orders"
            response = requests.get(url, headers=self.headers)
            
            if response.status_code == 200:
                data = response.json()
                return data.get("data", [])
            return None
            
        except Exception as e:
            print(f"Error fetching orders: {str(e)}")
            return None
    
    def cancel_order(self, order_id: str) -> bool:
        """
        Cancel an order
        
        Args:
            order_id: Order ID to cancel
            
        Returns:
            bool: True if cancelled successfully
        """
        try:
            url = f"{self.base_url}/orders/{order_id}"
            response = requests.delete(url, headers=self.headers)
            
            if response.status_code == 200:
                print(f"✓ Order {order_id} cancelled")
                return True
            else:
                print(f"✗ Failed to cancel order {order_id}")
                return False
                
        except Exception as e:
            print(f"Error cancelling order: {str(e)}")
            return False
    
    def get_historical_data(
        self,
        security_id: str,
        exchange: str,
        instrument: str,
        from_date: str,
        to_date: str
    ) -> Optional[List[Dict]]:
        """
        Get historical data for a security
        
        Args:
            security_id: Security ID
            exchange: Exchange segment
            instrument: Instrument type
            from_date: Start date (YYYY-MM-DD)
            to_date: End date (YYYY-MM-DD)
            
        Returns:
            List of historical candles or None
        """
        try:
            url = f"{self.base_url}/charts/historical"
            payload = {
                "securityId": security_id,
                "exchangeSegment": exchange,
                "instrument": instrument,
                "expiryCode": 0,
                "fromDate": from_date,
                "toDate": to_date
            }
            
            response = requests.post(url, headers=self.headers, json=payload)
            
            if response.status_code == 200:
                return response.json().get("data", [])
            return None
            
        except Exception as e:
            print(f"Error fetching historical data: {str(e)}")
            return None


# Test function
def test_dhan_api():
    """Test Dhan API connectivity"""
    print("\n" + "="*50)
    print("TESTING DHAN API CONNECTION")
    print("="*50)
    
    dhan = DhanAPI()
    
    # Test authentication
    if dhan.authenticate():
        print("\n✓ Authentication successful!")
        
        # Test fund limits
        funds = dhan.get_fund_limits()
        if funds:
            print(f"\n✓ Fund limits fetched successfully")
            print(f"Available Margin: {funds.get('availableBalance', 'N/A')}")
        
        # Test positions
        positions = dhan.get_positions()
        if positions is not None:
            print(f"\n✓ Positions fetched: {len(positions)} positions")
        
        print("\n" + "="*50)
        print("API TEST COMPLETED SUCCESSFULLY")
        print("="*50)
    else:
        print("\n✗ Authentication failed!")
        print("Check your credentials in .env file")


if __name__ == "__main__":
    test_dhan_api()