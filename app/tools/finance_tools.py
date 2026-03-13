from langchain_core.tools import tool
import yfinance as yf
from typing import Optional, Dict, Any
import logging

logger = logging.getLogger(__name__)

@tool
def retrieve_realtime_stock_price(ticker: str) -> str:
    """
    Fetches the current real-time or most recent closing stock price for a given ticker symbol.
    Args:
        ticker: The stock ticker symbol (e.g., 'AMZN', 'AAPL').
    Returns:
        A formatted string with the current stock price or an error message.
    """
    try:
        stock = yf.Ticker(ticker)
        # Using fast_info or info to get current price efficiently
        info = stock.info
        
        if 'currentPrice' in info:
            price = info['currentPrice']
        elif 'regularMarketPrice' in info:
            price = info['regularMarketPrice']
        else:
            # Fallback to fetching history if info is incomplete
            hist = stock.history(period="1d")
            if hist.empty:
                return f"Error: Could not retrieve price for {ticker}. Symbol may be invalid."
            price = hist['Close'].iloc[-1]
            
        currency = info.get('currency', 'USD')
        return f"The current real-time price of {ticker} is {price} {currency}."
    
    except Exception as e:
        logger.error(f"Error fetching real-time price for {ticker}: {str(e)}")
        return f"Error fetching data for {ticker}. Please verify the ticker."

@tool
def retrieve_historical_stock_price(ticker: str, period: str = "1mo", start_date: Optional[str] = None, end_date: Optional[str] = None) -> str:
    """
    Fetches historical stock prices for a given ticker over a specified period or date range.
    Args:
        ticker: The stock ticker symbol (e.g., 'AMZN').
        period: The period to retrieve (e.g., '1d', '5d', '1mo', '3mo', '6mo', '1y', '2y', '5y', '10y', 'ytd', 'max'). Default is '1mo'. Used if dates are not provided.
        start_date: The start date in format YYYY-MM-DD (e.g., '2024-01-01').
        end_date: The end date in format YYYY-MM-DD (e.g., '2024-12-31').
    Returns:
        A summarized string of the historical stock performance or an error message.
    """
    try:
        stock = yf.Ticker(ticker)
        
        if start_date and end_date:
            hist = stock.history(start=start_date, end=end_date)
            range_str = f"from {start_date} to {end_date}"
        else:
            hist = stock.history(period=period)
            range_str = f"for the period '{period}'"
            
        if hist.empty:
            return f"No historical data found for {ticker} {range_str}."
            
        first_close = round(hist['Close'].iloc[0], 2)
        last_close = round(hist['Close'].iloc[-1], 2)
        high = round(hist['High'].max(), 2)
        low = round(hist['Low'].min(), 2)
        
        currency = stock.info.get('currency', 'USD')
        
        summary = (
            f"Historical performance of {ticker} {range_str}:\n"
            f"- Starting Price: {first_close} {currency}\n"
            f"- Ending Price: {last_close} {currency}\n"
            f"- Period High: {high} {currency}\n"
            f"- Period Low: {low} {currency}\n"
            f"- Total change: {round(last_close - first_close, 2)} {currency} ({(round((last_close - first_close)/first_close * 100, 2))}%)"
        )
        return summary
        
    except Exception as e:
        logger.error(f"Error fetching historical price for {ticker}: {str(e)}")
        return f"Error fetching historical data for {ticker}. Please verify the parameters."
