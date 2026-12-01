import pandas as pd
import ta
from iqoptionapi.stable_api import IQ_Option
from typing import Tuple


def get_ema_indicator_value(close_data:list) -> float:
    '''
        Uses candle to handle and returns the values to us
    '''

    if len(close_data)>250:
        close_data.pop()
    df = {
        "Close": close_data
    }
    data = pd.DataFrame(df)
    data["EMA20"] = ta.trend.EMAIndicator(close=data["Close"], window=20).ema_indicator()

    return data['EMA20'].iloc[-1]

def do_technical(iq:IQ_Option, instrument_str:str)->Tuple[list,str]:
    '''
        This is meant to get the candles, and ema indicator for us to compare and do what is necessary,
        Args:
            iq (IQ_Option): This is the iqoption object we are currently using
            instrument_str (str): This is the instrument we are trading
        Returns:
            tuple: where tuple[0] contains a list with `open_data`, `close_data`, `low_data`, `high_data` accordingly and tuple[1] is ema value


        Example:
            >>> list_of_data, ema_value = do_technical(iq, "BTCUSD")
    '''
    iq.start_candles_stream(instrument_str, 86400, 250)
    candles = iq.get_realtime_candles(instrument_str,86400)
    close_data = [data['close'] for obj, data in candles.items()]
    open_data = [data['open'] for obj, data in candles.items()]
    low_data = [data['min'] for obj, data in candles.items()]
    high_data = [data['max'] for obj, data in candles.items()]
    important_data = [open_data,close_data,low_data,high_data]
    # to remove the extra one that is there
    for imp in important_data:
        if len(imp)>250:
            imp.pop()
    ema = get_ema_indicator_value(close_data=close_data)
    iq.stop_candles_stream(instrument_str,86400) # for efficiency
    return important_data, ema

def calculate_atr(df: pd.DataFrame, period: int = 14) -> pd.Series:
    """Calculate Average True Range (ATR) to measure volatility scale-independently."""
    high = df['High']
    low = df['Low']
    close = df['Close']

    tr1 = high - low
    tr2 = (high - close.shift(1)).abs()
    tr3 = (low - close.shift(1)).abs()

    tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
    return tr.rolling(window=period).mean()


def detect_consolidation(
    df: pd.DataFrame, lookback: int = 20, max_atr_mult: float = 3
) -> pd.Series:
    """Identifies Daily Consolidation (Sideways Range).

    - lookback: Lookback window in daily bars (e.g., 20 days ~ 1 month).
    - max_atr_mult: Max ratio of (Highest High - Lowest Low) relative to ATR(14).
    A lower multiplier requires a tighter range.
    """
    atr = calculate_atr(df, period=14)

    # Calculate rolling channel height over the lookback period
    rolling_max = df['High'].rolling(window=lookback).max()
    rolling_min = df['Low'].rolling(window=lookback).min()
    channel_height = rolling_max - rolling_min

    # Normalize channel height by ATR (works for $60,000 BTC or $1.08 EURUSD)
    range_to_atr_ratio = channel_height / atr

    # Market is consolidating if total range fits within N multiples of ATR
    is_consolidating = range_to_atr_ratio <= max_atr_mult
    return is_consolidating


def detect_consolidation_and_breakout(
    df: pd.DataFrame, lookback: int = 20, max_atr_mult: float = 3.5
) -> bool:
    """Analyzes daily OHLC data to label Consolidation and Breakout signals.

    A breakout occurs when the market WAS in consolidation on the previous bar
    (t-1), and current bar (t) Close breaks outside the consolidation resistance
    or support.

    Basically returns false if there is no consolidation and returns true if there is
    """
    data = df.copy()

    # Step 1: Detect consolidation state for each row
    data['Consolidating'] = detect_consolidation(
        data, lookback=lookback, max_atr_mult=max_atr_mult
    )

    # Step 2: Reference prior window bounds (excluding the current candle)
    prior_resistance = data['High'].shift(1).rolling(window=lookback).max()
    prior_support = data['Low'].shift(1).rolling(window=lookback).min()

    # Step 3: Check if the market WAS consolidating as of yesterday (t-1)
    was_consolidating = data['Consolidating'].shift(1)

    # Step 4: Detect Breakout on Close price
    bullish_breakout = was_consolidating & (data['Close'] > prior_resistance)
    bearish_breakout = was_consolidating & (data['Close'] < prior_support)

    # Label signals
    data['Signal'] = 'RANGING / TRENDING'
    data.loc[data['Consolidating'], 'Signal'] = 'CONSOLIDATION'
    data.loc[bullish_breakout, 'Signal'] = 'BULLISH BREAKOUT'
    data.loc[bearish_breakout, 'Signal'] = 'BEARISH BREAKOUT'

    # Save level reference points
    data['Resistance'] = prior_resistance
    data['Support'] = prior_support

    if data['Signal'].iloc[-1]=='CONSOLIDATION' or (data['Signal'].iloc[-2]=='CONSOLIDATION' and 'BREAKOUT' not in data['Signal'].iloc[-1] and "RANGING" not in data['Signal'].iloc[-1]):
        del data
        return True
    del data
    return False