"""Stock market tool for finance queries."""
from typing import Dict
import yfinance as yf
from datetime import datetime


def get_stock_price(ticker: str) -> Dict:
    """
    Get live stock price data using yfinance.
    
    Args:
        ticker: Stock ticker symbol or company name (e.g., "AAPL", "TSLA", "Apple")
    
    Returns:
        Dict with stock data or error message
    """
    try:
        # Try both original case and uppercase
        for ticker_variant in [ticker, ticker.upper()]:
            try:
                stock = yf.Ticker(ticker_variant)
                
                # Use history as primary method (more reliable)
                hist = stock.history(period="2d")
                if not hist.empty:
                    current_price = float(hist["Close"].iloc[-1])
                    prev_close = float(hist["Close"].iloc[-2]) if len(hist) > 1 else current_price
                    
                    # Try to get symbol from info, fallback to ticker
                    try:
                        info = stock.info
                        actual_symbol = info.get("symbol", ticker_variant.upper())
                    except:
                        actual_symbol = ticker_variant.upper()
                    
                    # Calculate change
                    change = current_price - prev_close
                    change_percent = (change / prev_close * 100) if prev_close > 0 else 0
                    
                    return {
                        "success": True,
                        "symbol": actual_symbol,
                        "price": round(current_price, 2),
                        "change": round(change, 2),
                        "change_percent": round(change_percent, 2),
                        "currency": "USD",
                        "timestamp": datetime.utcnow().isoformat()
                    }
            except:
                continue  # Try next variant
        
        # All variants failed
        return {
            "success": False,
            "error": f"Stock data not found for '{ticker}'. Please use the stock ticker symbol (e.g., AAPL for Apple).",
            "symbol": ticker.upper()
        }
    
    except Exception as e:
        return {
            "success": False,
            "error": f"Error fetching stock data: {str(e)}",
            "symbol": ticker.upper()
        }


def format_stock_result(result: Dict) -> str:
    """Format stock result as context string for LLM."""
    if not result.get("success"):
        return f"Stock data error: {result.get('error', 'Unknown error')}"
    
    symbol = result.get("symbol", "Unknown")
    price = result.get("price", 0)
    change = result.get("change", 0)
    change_percent = result.get("change_percent", 0)
    currency = result.get("currency", "USD")
    
    change_str = f"+{change}" if change >= 0 else str(change)
    percent_str = f"+{change_percent}%" if change_percent >= 0 else f"{change_percent}%"
    
    formatted = f"Stock Market Data:\n"
    formatted += f"Symbol: {symbol}\n"
    formatted += f"Price: {currency} {price:.2f}\n"
    formatted += f"Change: {change_str} ({percent_str})\n"
    formatted += f"Timestamp: {result.get('timestamp', 'N/A')}\n"
    
    return formatted
