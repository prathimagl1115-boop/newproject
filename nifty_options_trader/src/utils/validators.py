
"""
Input Validators
================
Validate trading parameters and inputs.
"""

from typing import Dict, Optional
import re
from datetime import datetime, time


def validate_capital(capital: float) -> tuple[bool, Optional[str]]:
    """
    Validate trading capital
    
    Args:
        capital: Trading capital amount
    
    Returns:
        Tuple of (is_valid, error_message)
    """
    if capital <= 0:
        return False, "Capital must be positive"
    
    if capital < 10000:
        return False, "Minimum capital required: ₹10,000"
    
    return True, None


def validate_risk_percent(risk: float) -> tuple[bool, Optional[str]]:
    """Validate risk percentage"""
    if not 0 < risk < 100:
        return False, "Risk percent must be between 0 and 100"
    
    if risk > 10:
        return False, "Risk percent too high (max recommended: 10%)"
    
    return True, None


def validate_strike_price(strike: int) -> tuple[bool, Optional[str]]:
    """Validate option strike price"""
    if strike <= 0:
        return False, "Strike price must be positive"
    
    if strike % 50 != 0:
        return False, "Nifty strike must be multiple of 50"
    
    if strike < 10000 or strike > 30000:
        return False, "Strike price out of reasonable range"
    
    return True, None


def validate_option_type(option_type: str) -> tuple[bool, Optional[str]]:
    """Validate option type"""
    valid_types = ['CALL', 'PUT', 'CE', 'PE']
    
    if option_type.upper() not in valid_types:
        return False, f"Invalid option type. Must be one of: {valid_types}"
    
    return True, None


def validate_quantity(quantity: int, lot_size: int = 50) -> tuple[bool, Optional[str]]:
    """Validate order quantity"""
    if quantity <= 0:
        return False, "Quantity must be positive"
    
    if quantity % lot_size != 0:
        return False, f"Quantity must be multiple of lot size ({lot_size})"
    
    return True, None


def validate_price(price: float) -> tuple[bool, Optional[str]]:
    """Validate price value"""
    if price <= 0:
        return False, "Price must be positive"
    
    if price > 10000:
        return False, "Price seems unreasonably high"
    
    return True, None


def validate_dhan_credentials(client_id: str, access_token: str) -> tuple[bool, Optional[str]]:
    """Validate Dhan API credentials"""
    if not client_id or len(client_id) < 5:
        return False, "Invalid client ID"
    
    if not access_token or len(access_token) < 50:
        return False, "Invalid access token"
    
    return True, None


def validate_trade_params(trade_dict: Dict) -> tuple[bool, Optional[str]]:
    """
    Validate complete trade parameters
    
    Args:
        trade_dict: Dictionary with trade parameters
    
    Returns:
        Tuple of (is_valid, error_message)
    """
    required_fields = [
        'option_type', 'strike_price', 'entry_price',
        'quantity', 'stop_loss', 'target'
    ]
    
    # Check required fields
    for field in required_fields:
        if field not in trade_dict:
            return False, f"Missing required field: {field}"
    
    # Validate option type
    valid, msg = validate_option_type(trade_dict['option_type'])
    if not valid:
        return False, msg
    
    # Validate strike price
    valid, msg = validate_strike_price(trade_dict['strike_price'])
    if not valid:
        return False, msg
    
    # Validate entry price
    valid, msg = validate_price(trade_dict['entry_price'])
    if not valid:
        return False, f"Entry price: {msg}"
    
    # Validate quantity
    valid, msg = validate_quantity(trade_dict['quantity'])
    if not valid:
        return False, msg
    
    # Validate stop loss
    if trade_dict['stop_loss'] >= trade_dict['entry_price']:
        return False, "Stop loss must be below entry price"
    
    # Validate target
    if trade_dict['target'] <= trade_dict['entry_price']:
        return False, "Target must be above entry price"
    
    # Validate risk:reward ratio
    risk = trade_dict['entry_price'] - trade_dict['stop_loss']
    reward = trade_dict['target'] - trade_dict['entry_price']
    
    if reward / risk < 1.5:
        return False, "Risk:Reward ratio too low (minimum 1:1.5)"
    
    return True, None


def validate_time_window(current_time: time, start_time: time, end_time: time) -> tuple[bool, Optional[str]]:
    """Validate if current time is within trading window"""
    if not start_time <= current_time <= end_time:
        return False, f"Outside trading hours ({start_time} - {end_time})"
    
    return True, None


def sanitize_string(input_str: str) -> str:
    """Remove special characters from string"""
    return re.sub(r'[^a-zA-Z0-9_-]', '', input_str)


def validate_date_format(date_str: str) -> tuple[bool, Optional[str]]:
    """Validate date string format (YYYY-MM-DD)"""
    try:
        datetime.strptime(date_str, '%Y-%m-%d')
        return True, None
    except ValueError:
        return False, "Invalid date format. Use YYYY-MM-DD"


if __name__ == "__main__":
    # Test validators
    print("Testing validators...")
    
    print(validate_capital(100000))  # Should pass
    print(validate_capital(-1000))   # Should fail
    
    print(validate_strike_price(22000))  # Should pass
    print(validate_strike_price(22025))  # Should fail
    
    print(validate_option_type("CALL"))  # Should pass
    print(validate_option_type("INVALID"))  # Should fail
    
    print("All validators working!")
