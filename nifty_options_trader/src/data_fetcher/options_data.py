"""
Options Data Fetcher
====================
Fetch options chain and options-specific data.
"""

import requests
import pandas as pd
from datetime import datetime
from typing import List, Dict, Optional
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent.parent))
from src.data_fetcher.dhan_client import DhanAPI
from config.settings import OPTIONS_DATA_DIR


class OptionsDataFetcher:
    """Fetch options chain and option prices"""
    
    def __init__(self, dhan_client: DhanAPI = None):
        """
        Initialize options data fetcher
        
        Args:
            dhan_client: DhanAPI instance (optional)
        """
        self.dhan = dhan_client or DhanAPI()
        self.options_dir = OPTIONS_DATA_DIR
        
    def get_nse_option_chain(self, symbol: str = "NIFTY") -> Optional[pd.DataFrame]:
        """
        Fetch option chain from NSE (without authentication)
        
        Note: NSE has rate limiting and may require headers
        
        Args:
            symbol: Index symbol (NIFTY, BANKNIFTY)
        
        Returns:
            DataFrame with option chain or None
        """
        print(f"\nFetching option chain for {symbol}...")
        
        # NSE option chain URL
        url = f"https://www.nseindia.com/api/option-chain-indices?symbol={symbol}"
        
        headers = {
            'User-Agent': 'Mozilla/5.0',
            'Accept': 'application/json',
            'Accept-Language': 'en-US,en;q=0.9'
        }
        
        try:
            session = requests.Session()
            # First request to get cookies
            session.get("https://www.nseindia.com", headers=headers)
            
            # Get option chain
            response = session.get(url, headers=headers)
            
            if response.status_code == 200:
                data = response.json()
                
                # Extract option chain data
                records = data.get('records', {}).get('data', [])
                
                if not records:
                    print("✗ No option chain data found")
                    return None
                
                # Process data
                options_list = []
                
                for record in records:
                    strike = record.get('strikePrice')
                    expiry = record.get('expiryDate')
                    
                    # Call data
                    if 'CE' in record:
                        ce_data = record['CE']
                        options_list.append({
                            'strike': strike,
                            'expiry': expiry,
                            'option_type': 'CALL',
                            'ltp': ce_data.get('lastPrice'),
                            'oi': ce_data.get('openInterest'),
                            'volume': ce_data.get('totalTradedVolume'),
                            'iv': ce_data.get('impliedVolatility'),
                            'bid': ce_data.get('bidprice'),
                            'ask': ce_data.get('askPrice')
                        })
                    
                    # Put data
                    if 'PE' in record:
                        pe_data = record['PE']
                        options_list.append({
                            'strike': strike,
                            'expiry': expiry,
                            'option_type': 'PUT',
                            'ltp': pe_data.get('lastPrice'),
                            'oi': pe_data.get('openInterest'),
                            'volume': pe_data.get('totalTradedVolume'),
                            'iv': pe_data.get('impliedVolatility'),
                            'bid': pe_data.get('bidprice'),
                            'ask': pe_data.get('askPrice')
                        })
                
                df = pd.DataFrame(options_list)
                print(f"✓ Fetched {len(df)} option contracts")
                
                return df
            else:
                print(f"✗ Failed to fetch option chain: {response.status_code}")
                return None
                
        except Exception as e:
            print(f"✗ Error fetching option chain: {str(e)}")
            return None
    
    def get_atm_options(
        self,
        spot_price: float,
        option_chain: pd.DataFrame,
        expiry_date: str = None
    ) -> Dict:
        """
        Get ATM call and put options
        
        Args:
            spot_price: Current spot price
            option_chain: Option chain DataFrame
            expiry_date: Specific expiry date (optional)
        
        Returns:
            Dict with ATM call and put data
        """
        # Round to nearest 50
        atm_strike = round(spot_price / 50) * 50
        
        # Filter by strike
        atm_options = option_chain[option_chain['strike'] == atm_strike]
        
        # Filter by expiry if specified
        if expiry_date:
            atm_options = atm_options[atm_options['expiry'] == expiry_date]
        
        # Get call and put
        atm_call = atm_options[atm_options['option_type'] == 'CALL']
        atm_put = atm_options[atm_options['option_type'] == 'PUT']
        
        result = {
            'atm_strike': atm_strike,
            'spot_price': spot_price,
            'call': atm_call.to_dict('records')[0] if not atm_call.empty else None,
            'put': atm_put.to_dict('records')[0] if not atm_put.empty else None
        }
        
        return result
    
    def get_option_greeks_approximation(
        self,
        spot_price: float,
        strike_price: float,
        option_type: str,
        days_to_expiry: int
    ) -> Dict:
        """
        Approximate option Greeks (simplified)
        
        Note: This is a basic approximation. For accurate Greeks,
        use Black-Scholes model with volatility.
        
        Args:
            spot_price: Current spot price
            strike_price: Strike price
            option_type: CALL or PUT
            days_to_expiry: Days to expiration
        
        Returns:
            Dict with approximate Greeks
        """
        # Calculate moneyness
        moneyness = spot_price / strike_price
        
        # Approximate delta
        if option_type.upper() == 'CALL':
            if moneyness > 1.02:  # ITM
                delta = 0.7
            elif moneyness < 0.98:  # OTM
                delta = 0.3
            else:  # ATM
                delta = 0.5
        else:  # PUT
            if moneyness < 0.98:  # ITM
                delta = -0.7
            elif moneyness > 1.02:  # OTM
                delta = -0.3
            else:  # ATM
                delta = -0.5
        
        # Approximate gamma (highest at ATM)
        gamma = 0.01 if 0.98 <= moneyness <= 1.02 else 0.005
        
        # Approximate theta (time decay)
        theta = -20 if days_to_expiry < 7 else -10
        
        # Approximate vega
        vega = 15 if 0.98 <= moneyness <= 1.02 else 10
        
        return {
            'delta': delta,
            'gamma': gamma,
            'theta': theta,
            'vega': vega,
            'moneyness': moneyness
        }
    
    def find_strike_by_delta(
        self,
        spot_price: float,
        target_delta: float,
        option_type: str,
        strike_interval: int = 50
    ) -> int:
        """
        Find strike price for target delta
        
        Args:
            spot_price: Current spot price
            target_delta: Target delta (e.g., 0.3 for 30 delta)
            option_type: CALL or PUT
            strike_interval: Strike interval (50 for Nifty)
        
        Returns:
            Strike price
        """
        # Simplified: Delta ~0.5 at ATM
        # For CALL: Delta decreases as strike increases
        # For PUT: Delta becomes more negative as strike decreases
        
        if option_type.upper() == 'CALL':
            if target_delta >= 0.5:  # ITM
                offset = -strike_interval * 2
            elif target_delta <= 0.3:  # OTM
                offset = strike_interval * 2
            else:  # ATM
                offset = 0
        else:  # PUT
            if abs(target_delta) >= 0.5:  # ITM
                offset = strike_interval * 2
            elif abs(target_delta) <= 0.3:  # OTM
                offset = -strike_interval * 2
            else:  # ATM
                offset = 0
        
        strike = round((spot_price + offset) / strike_interval) * strike_interval
        
        return int(strike)
    
    def save_option_chain(self, df: pd.DataFrame, filename: str = None):
        """Save option chain to CSV"""
        if filename is None:
            filename = f"option_chain_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        
        filepath = self.options_dir / filename
        df.to_csv(filepath, index=False)
        print(f"✓ Option chain saved to: {filepath}")
    
    def get_weekly_expiry_options(
        self,
        option_chain: pd.DataFrame,
        spot_price: float
    ) -> pd.DataFrame:
        """
        Get weekly expiry options near ATM
        
        Args:
            option_chain: Full option chain
            spot_price: Current spot price
        
        Returns:
            Filtered DataFrame with weekly expiry near ATM
        """
        # Get nearest weekly expiry
        expiries = sorted(option_chain['expiry'].unique())
        nearest_expiry = expiries[0] if expiries else None
        
        if not nearest_expiry:
            return pd.DataFrame()
        
        # Filter by expiry
        weekly_options = option_chain[option_chain['expiry'] == nearest_expiry]
        
        # Filter strikes near ATM (±500 points)
        atm_strike = round(spot_price / 50) * 50
        weekly_options = weekly_options[
            (weekly_options['strike'] >= atm_strike - 500) &
            (weekly_options['strike'] <= atm_strike + 500)
        ]
        
        return weekly_options


# Test function
def test_options_data():
    """Test options data fetcher"""
    print("\n" + "="*60)
    print("TESTING OPTIONS DATA FETCHER")
    print("="*60)
    
    fetcher = OptionsDataFetcher()
    
    # Test option chain fetch
    print("\nTest 1: Fetch option chain")
    option_chain = fetcher.get_nse_option_chain("NIFTY")
    
    if option_chain is not None:
        print(f"\nOption chain records: {len(option_chain)}")
        print("\nSample data:")
        print(option_chain.head())
        
        # Test ATM options
        print("\n" + "-"*60)
        print("Test 2: Get ATM options")
        spot_price = 22000  # Example
        atm_data = fetcher.get_atm_options(spot_price, option_chain)
        
        print(f"\nSpot: {spot_price}")
        print(f"ATM Strike: {atm_data['atm_strike']}")
        if atm_data['call']:
            print(f"ATM Call LTP: ₹{atm_data['call']['ltp']}")
        if atm_data['put']:
            print(f"ATM Put LTP: ₹{atm_data['put']['ltp']}")
    
    # Test Greeks approximation
    print("\n" + "-"*60)
    print("Test 3: Option Greeks approximation")
    greeks = fetcher.get_option_greeks_approximation(
        spot_price=22000,
        strike_price=22000,
        option_type='CALL',
        days_to_expiry=3
    )
    print(f"\nGreeks (ATM CALL, 3 DTE):")
    for key, value in greeks.items():
        print(f"  {key}: {value}")
    
    print("\n" + "="*60)
    print("OPTIONS DATA TEST COMPLETE")
    print("="*60)


if __name__ == "__main__":
    test_options_data()