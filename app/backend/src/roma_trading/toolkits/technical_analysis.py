"""
Technical Analysis Toolkit using TA-Lib.

Provides technical indicators for market analysis: MACD, RSI, EMA, ATR, etc.
"""

import numpy as np
import talib
from typing import List, Dict, Optional
from loguru import logger
import math


class TechnicalAnalysisToolkit:
    """Technical analysis toolkit for crypto market analysis."""

    @staticmethod
    def calculate_macd(prices: List[float], fast: int = 12, slow: int = 26, signal: int = 9) -> Dict:
        """
        Calculate MACD indicator.
        
        Args:
            prices: List of closing prices
            fast: Fast EMA period
            slow: Slow EMA period
            signal: Signal line period
            
        Returns:
            Dict with macd, signal, histogram values
        """
        prices_array = np.array(prices, dtype=float)
        macd, signal_line, histogram = talib.MACD(
            prices_array, fastperiod=fast, slowperiod=slow, signalperiod=signal
        )
        
        return {
            "macd": float(macd[-1]) if not np.isnan(macd[-1]) else 0.0,
            "signal": float(signal_line[-1]) if not np.isnan(signal_line[-1]) else 0.0,
            "histogram": float(histogram[-1]) if not np.isnan(histogram[-1]) else 0.0,
        }

    @staticmethod
    def calculate_rsi(prices: List[float], period: int = 14) -> float:
        """
        Calculate RSI indicator.
        
        Args:
            prices: List of closing prices
            period: RSI period
            
        Returns:
            RSI value (0-100)
        """
        prices_array = np.array(prices, dtype=float)
        rsi = talib.RSI(prices_array, timeperiod=period)
        return float(rsi[-1]) if not np.isnan(rsi[-1]) else 50.0

    @staticmethod
    def calculate_ema(prices: List[float], period: int = 20) -> float:
        """
        Calculate EMA (Exponential Moving Average).
        
        Args:
            prices: List of closing prices
            period: EMA period
            
        Returns:
            EMA value
        """
        prices_array = np.array(prices, dtype=float)
        ema = talib.EMA(prices_array, timeperiod=period)
        return float(ema[-1]) if not np.isnan(ema[-1]) else 0.0

    @staticmethod
    def calculate_atr(
        highs: List[float], lows: List[float], closes: List[float], period: int = 14
    ) -> float:
        """
        Calculate ATR (Average True Range).
        
        Args:
            highs: List of high prices
            lows: List of low prices
            closes: List of closing prices
            period: ATR period
            
        Returns:
            ATR value
        """
        highs_array = np.array(highs, dtype=float)
        lows_array = np.array(lows, dtype=float)
        closes_array = np.array(closes, dtype=float)
        
        atr = talib.ATR(highs_array, lows_array, closes_array, timeperiod=period)
        return float(atr[-1]) if not np.isnan(atr[-1]) else 0.0

    @staticmethod
    def calculate_bollinger_bands(prices: List[float], period: int = 20, std_dev: float = 2.0) -> tuple:
        """
        Calculate Bollinger Bands.
        
        Args:
            prices: List of closing prices
            period: Moving average period
            std_dev: Standard deviation multiplier
            
        Returns:
            Tuple of (upper_band, middle_band, lower_band)
        """
        prices_array = np.array(prices, dtype=float)
        
        # Calculate middle band (SMA)
        middle_band = talib.SMA(prices_array, timeperiod=period)
        
        # Calculate standard deviation
        std = talib.STDDEV(prices_array, timeperiod=period)
        
        # Calculate upper and lower bands
        upper_band = middle_band + (std * std_dev)
        lower_band = middle_band - (std * std_dev)
        
        return (
            float(upper_band[-1]) if not np.isnan(upper_band[-1]) else 0.0,
            float(middle_band[-1]) if not np.isnan(middle_band[-1]) else 0.0,
            float(lower_band[-1]) if not np.isnan(lower_band[-1]) else 0.0
        )

    @staticmethod
    def calculate_stoch_rsi(prices: List[float], rsi_period: int = 14, stoch_period: int = 14, 
                           k_smooth: int = 3, d_smooth: int = 3) -> Dict:
        """
        Calculate Stochastic RSI.
        
        Args:
            prices: List of closing prices
            rsi_period: RSI period
            stoch_period: Stochastic period
            k_smooth: %K smoothing period
            d_smooth: %D smoothing period
            
        Returns:
            Dict with Stoch RSI values
        """
        prices_array = np.array(prices, dtype=float)
        
        # Calculate RSI
        rsi = talib.RSI(prices_array, timeperiod=rsi_period)
        
        # Remove NaN values
        rsi = rsi[~np.isnan(rsi)]
        
        if len(rsi) < stoch_period:
            return {"k": 50.0, "d": 50.0}
        
        # Calculate Stochastic RSI
        lowest_low = talib.MIN(rsi, timeperiod=stoch_period)
        highest_high = talib.MAX(rsi, timeperiod=stoch_period)
        
        stoch_rsi = ((rsi - lowest_low) / (highest_high - lowest_low)) * 100
        
        # Smooth %K and %D
        k = talib.SMA(stoch_rsi, timeperiod=k_smooth)
        d = talib.SMA(k, timeperiod=d_smooth)
        
        return {
            "k": float(k[-1]) if not np.isnan(k[-1]) else 50.0,
            "d": float(d[-1]) if not np.isnan(d[-1]) else 50.0
        }

    @staticmethod
    def calculate_williams_r(highs: List[float], lows: List[float], closes: List[float], 
                            period: int = 14) -> float:
        """
        Calculate Williams %R.
        
        Args:
            highs: List of high prices
            lows: List of low prices
            closes: List of closing prices
            period: Lookback period
            
        Returns:
            Williams %R value (-100 to 0)
        """
        highs_array = np.array(highs, dtype=float)
        lows_array = np.array(lows, dtype=float)
        closes_array = np.array(closes, dtype=float)
        
        # Calculate highest high and lowest low
        highest_high = talib.MAX(highs_array, timeperiod=period)
        lowest_low = talib.MIN(lows_array, timeperiod=period)
        
        # Calculate Williams %R
        williams_r = ((highest_high - closes_array) / (highest_high - lowest_low)) * -100
        
        return float(williams_r[-1]) if not np.isnan(williams_r[-1]) else -50.0

    @classmethod
    def analyze_klines(cls, klines: List[Dict], interval: str = "3m") -> Dict:
        """
        Comprehensive analysis of kline data.
        
        Args:
            klines: List of kline dicts with OHLCV data
            interval: Timeframe ("3m", "1h", "4h")
            
        Returns:
            Dict with all technical indicators
        """
        if not klines or len(klines) < 50:
            logger.warning(f"Insufficient kline data: {len(klines)} candles")
            return cls._empty_analysis()
        
        # Extract price data
        opens = [k["open"] for k in klines]
        highs = [k["high"] for k in klines]
        lows = [k["low"] for k in klines]
        closes = [k["close"] for k in klines]
        volumes = [k["volume"] for k in klines]
        
        closes_array = np.array(closes, dtype=float)
        volumes_array = np.array(volumes, dtype=float)
        
        # Calculate indicators based on interval
        rsi_period = 7 if interval == "3m" else 14
        
        # Price changes
        price_change_1h = ((closes[-1] - closes[-20]) / closes[-20] * 100) if len(closes) >= 20 else 0.0
        price_change_4h = ((closes[-1] - closes[-80]) / closes[-80] * 100) if len(closes) >= 80 else 0.0
        
        # MACD
        macd_data = cls.calculate_macd(closes)
        
        # RSI
        rsi = cls.calculate_rsi(closes, period=rsi_period)
        
        # EMAs
        ema20 = cls.calculate_ema(closes, period=20)
        ema50 = cls.calculate_ema(closes, period=50) if len(closes) >= 50 else None
        
        # ATR
        atr = cls.calculate_atr(highs, lows, closes)
        
        # Bollinger Bands
        bb_upper, bb_middle, bb_lower = cls.calculate_bollinger_bands(closes)
        
        # Stochastic RSI
        stoch_rsi = cls.calculate_stoch_rsi(closes)
        
        # Williams %R
        williams_r = cls.calculate_williams_r(highs, lows, closes)
        
        # Volume analysis
        volume_avg = float(np.mean(volumes_array[-20:])) if len(volumes) >= 20 else 0.0
        volume_ratio = (volumes[-1] / volume_avg) if volume_avg > 0 else 1.0
        
        # Generate trading signals based on technical indicators
        signals = cls._generate_signals(closes, macd_data, rsi, ema20, ema50, volume_ratio)
        
        return {
            "current_price": float(closes[-1]),
            "price_change_1h": price_change_1h,
            "price_change_4h": price_change_4h,
            "macd": macd_data,
            "rsi": rsi,
            "ema20": ema20,
            "ema50": ema50,
            "atr": atr,
            "bb_upper": bb_upper,
            "bb_middle": bb_middle,
            "bb_lower": bb_lower,
            "stoch_rsi": stoch_rsi,
            "williams_r": williams_r,
            "volume": float(volumes[-1]),
            "volume_avg": volume_avg,
            "volume_ratio": volume_ratio,
            "interval": interval,
            "signals": signals,
        }

    @classmethod
    def _generate_signals(cls, closes: List[float], macd_data: Dict, rsi: float, 
                         ema20: float, ema50: Optional[float], volume_ratio: float) -> Dict:
        """Generate trading signals based on technical indicators."""
        signals = {
            "strong_buy": False,
            "buy": False,
            "neutral": True,
            "sell": False,
            "strong_sell": False,
            "reasons": []
        }
        
        current_price = closes[-1]
        
        # RSI signals
        if rsi < 30:
            signals["buy"] = True
            signals["neutral"] = False
            signals["reasons"].append(f"RSI oversold ({rsi:.1f})")
        elif rsi < 35:
            signals["buy"] = True
            signals["neutral"] = False
            signals["reasons"].append(f"RSI near oversold ({rsi:.1f})")
        elif rsi > 70:
            signals["sell"] = True
            signals["neutral"] = False
            signals["reasons"].append(f"RSI overbought ({rsi:.1f})")
        elif rsi > 65:
            signals["sell"] = True
            signals["neutral"] = False
            signals["reasons"].append(f"RSI near overbought ({rsi:.1f})")
        
        # MACD signals
        if macd_data["macd"] > macd_data["signal"] and macd_data["histogram"] > 0:
            signals["buy"] = True
            signals["neutral"] = False
            signals["reasons"].append("MACD bullish crossover")
        elif macd_data["macd"] < macd_data["signal"] and macd_data["histogram"] < 0:
            signals["sell"] = True
            signals["neutral"] = False
            signals["reasons"].append("MACD bearish crossover")
        
        # EMA signals
        if ema50 is not None:
            if current_price > ema20 > ema50:
                signals["strong_buy"] = True
                signals["neutral"] = False
                signals["reasons"].append("Strong uptrend: Price > EMA20 > EMA50")
            elif current_price < ema20 < ema50:
                signals["strong_sell"] = True
                signals["neutral"] = False
                signals["reasons"].append("Strong downtrend: Price < EMA20 < EMA50")
            elif current_price > ema20:
                signals["buy"] = True
                signals["neutral"] = False
                signals["reasons"].append("Price above EMA20")
            elif current_price < ema20:
                signals["sell"] = True
                signals["neutral"] = False
                signals["reasons"].append("Price below EMA20")
        
        # Volume confirmation
        if volume_ratio > 2.0 and (signals["buy"] or signals["strong_buy"]):
            signals["strong_buy"] = True
            signals["reasons"].append(f"High volume confirmation ({volume_ratio:.1f}x)")
        elif volume_ratio > 2.0 and (signals["sell"] or signals["strong_sell"]):
            signals["strong_sell"] = True
            signals["reasons"].append(f"High volume confirmation ({volume_ratio:.1f}x)")
        
        # Multiple signal confirmation
        buy_signals = sum([signals["strong_buy"], signals["buy"]])
        sell_signals = sum([signals["strong_sell"], signals["sell"]])
        
        if buy_signals >= 2:
            signals["strong_buy"] = True
            signals["buy"] = False
        elif sell_signals >= 2:
            signals["strong_sell"] = True
            signals["sell"] = False
        
        return signals

    @staticmethod
    def _empty_analysis() -> Dict:
        """Return empty analysis for insufficient data."""
        return {
            "current_price": 0.0,
            "price_change_1h": 0.0,
            "price_change_4h": 0.0,
            "macd": {"macd": 0.0, "signal": 0.0, "histogram": 0.0},
            "rsi": 50.0,
            "ema20": 0.0,
            "ema50": None,
            "atr": 0.0,
            "volume": 0.0,
            "volume_avg": 0.0,
            "volume_ratio": 1.0,
        }

    @classmethod
    def format_market_data(cls, symbol: str, data_3m: Dict, data_4h: Optional[Dict] = None) -> str:
        """
        Format market data for AI prompt.
        
        Args:
            symbol: Trading pair
            data_3m: 3-minute analysis data
            data_4h: 4-hour analysis data (optional)
            
        Returns:
            Formatted string for AI consumption
        """
        lines = [f"**{symbol}**"]
        lines.append(f"Price: ${data_3m['current_price']:.4f}")
        
        if data_3m['price_change_1h'] != 0:
            lines.append(f"1h: {data_3m['price_change_1h']:+.2f}%")
        
        lines.append(f"RSI(7): {data_3m['rsi']:.1f}")
        lines.append(f"MACD: {data_3m['macd']['macd']:.4f}")
        lines.append(f"EMA20: ${data_3m['ema20']:.4f}")
        
        if data_3m['volume_ratio'] > 1.5:
            lines.append(f"Volume: {data_3m['volume_ratio']:.1f}x avg ⬆")
        
        if data_4h:
            lines.append(f"\n4h Trend: {data_4h['price_change_4h']:+.2f}%")
            lines.append(f"RSI(14): {data_4h['rsi']:.1f}")
            if data_4h.get('ema50'):
                lines.append(f"EMA50: ${data_4h['ema50']:.4f}")
        
        return "\n".join(lines)

    @classmethod
    def generate_trading_signals(cls, klines: List[Dict], interval: str = "3m") -> Dict:
        """
        Generate comprehensive trading signals for indicator-based trading.
        
        Args:
            klines: List of kline dicts with OHLCV data
            interval: Timeframe ("3m", "1h", "4h")
            
        Returns:
            Dict with detailed trading signals and analysis
        """
        analysis = cls.analyze_klines(klines, interval)
        
        # Extract technical indicators
        current_price = analysis["current_price"]
        rsi = analysis["rsi"]
        macd = analysis["macd"]["macd"]
        macd_signal = analysis["macd"]["signal"]
        macd_histogram = analysis["macd"]["histogram"]
        ema20 = analysis["ema20"]
        ema50 = analysis["ema50"]
        volume_ratio = analysis["volume_ratio"]
        
        # Extract new technical indicators for short trading
        atr = analysis["atr"]
        bb_upper = analysis.get("bb_upper", 0.0)
        bb_lower = analysis.get("bb_lower", 0.0)
        stoch_rsi = analysis.get("stoch_rsi", {"k": 50.0, "d": 50.0})
        williams_r = analysis.get("williams_r", -50.0)
        
        # Generate trading signals
        signals = {
            "long_signals": [],
            "short_signals": [],
            "neutral_signals": [],
            "confidence": 0.0,
            "summary": "",
            "indicators": analysis
        }
        
        # RSI-based signals
        if rsi < 30:
            signals["long_signals"].append({
                "type": "RSI_OVERSOLD",
                "strength": "strong",
                "reason": f"RSI oversold at {rsi:.1f} (below 30)"
            })
        elif rsi < 35:
            signals["long_signals"].append({
                "type": "RSI_NEAR_OVERSOLD", 
                "strength": "moderate",
                "reason": f"RSI near oversold at {rsi:.1f} (below 35)"
            })
        elif rsi > 70:
            signals["short_signals"].append({
                "type": "RSI_OVERBOUGHT",
                "strength": "strong", 
                "reason": f"RSI overbought at {rsi:.1f} (above 70)"
            })
        elif rsi > 65:
            signals["short_signals"].append({
                "type": "RSI_NEAR_OVERBOUGHT",
                "strength": "moderate",
                "reason": f"RSI near overbought at {rsi:.1f} (above 65)"
            })
        
        # MACD-based signals
        if macd > macd_signal and macd_histogram > 0:
            signals["long_signals"].append({
                "type": "MACD_BULLISH_CROSSOVER",
                "strength": "strong",
                "reason": "MACD bullish crossover with positive histogram"
            })
        elif macd < macd_signal and macd_histogram < 0:
            signals["short_signals"].append({
                "type": "MACD_BEARISH_CROSSOVER", 
                "strength": "strong",
                "reason": "MACD bearish crossover with negative histogram"
            })
        
        # EMA-based signals
        if ema50 is not None:
            if current_price > ema20 > ema50:
                signals["long_signals"].append({
                    "type": "STRONG_UPTREND",
                    "strength": "very_strong",
                    "reason": "Strong uptrend: Price > EMA20 > EMA50"
                })
            elif current_price < ema20 < ema50:
                signals["short_signals"].append({
                    "type": "STRONG_DOWNTREND",
                    "strength": "very_strong", 
                    "reason": "Strong downtrend: Price < EMA20 < EMA50"
                })
            elif current_price > ema20:
                signals["long_signals"].append({
                    "type": "PRICE_ABOVE_EMA20",
                    "strength": "moderate",
                    "reason": "Price above EMA20 (short-term bullish)"
                })
            elif current_price < ema20:
                signals["short_signals"].append({
                    "type": "PRICE_BELOW_EMA20",
                    "strength": "moderate",
                    "reason": "Price below EMA20 (short-term bearish)"
                })
        
        # Bollinger Bands signals for short trading
        if current_price > bb_upper and bb_upper > 0:
            signals["short_signals"].append({
                "type": "PRICE_ABOVE_BB_UPPER",
                "strength": "strong",
                "reason": f"Price above upper Bollinger Band (${bb_upper:.4f})"
            })
        elif current_price < bb_lower and bb_lower > 0:
            signals["long_signals"].append({
                "type": "PRICE_BELOW_BB_LOWER",
                "strength": "strong",
                "reason": f"Price below lower Bollinger Band (${bb_lower:.4f})"
            })
        
        # Stochastic RSI signals for short trading
        if stoch_rsi["k"] > 80 and stoch_rsi["d"] > 80:
            signals["short_signals"].append({
                "type": "STOCH_RSI_OVERBOUGHT",
                "strength": "moderate",
                "reason": f"Stoch RSI overbought (K: {stoch_rsi['k']:.1f}, D: {stoch_rsi['d']:.1f})"
            })
        elif stoch_rsi["k"] < 20 and stoch_rsi["d"] < 20:
            signals["long_signals"].append({
                "type": "STOCH_RSI_OVERSOLD",
                "strength": "moderate",
                "reason": f"Stoch RSI oversold (K: {stoch_rsi['k']:.1f}, D: {stoch_rsi['d']:.1f})"
            })
        
        # Williams %R signals for short trading
        if williams_r < -80:
            signals["short_signals"].append({
                "type": "WILLIAMS_R_OVERBOUGHT",
                "strength": "strong",
                "reason": f"Williams %R overbought ({williams_r:.1f} below -80)"
            })
        elif williams_r > -20:
            signals["long_signals"].append({
                "type": "WILLIAMS_R_OVERSOLD",
                "strength": "strong",
                "reason": f"Williams %R oversold ({williams_r:.1f} above -20)"
            })
        
        # Volume confirmation
        if volume_ratio > 2.0:
            if signals["long_signals"]:
                for signal in signals["long_signals"]:
                    signal["strength"] = "very_strong"
                    signal["reason"] += f" with high volume confirmation ({volume_ratio:.1f}x)"
            elif signals["short_signals"]:
                for signal in signals["short_signals"]:
                    signal["strength"] = "very_strong"
                    signal["reason"] += f" with high volume confirmation ({volume_ratio:.1f}x)"
        
        # Calculate overall confidence
        long_count = len(signals["long_signals"])
        short_count = len(signals["short_signals"])
        
        if long_count > 0 and short_count == 0:
            signals["confidence"] = min(0.9, 0.5 + (long_count * 0.1))
            signals["summary"] = f"Bullish signals detected ({long_count} indicators)"
        elif short_count > 0 and long_count == 0:
            signals["confidence"] = min(0.9, 0.5 + (short_count * 0.1))
            signals["summary"] = f"Bearish signals detected ({short_count} indicators)"
        elif long_count > 0 and short_count > 0:
            signals["confidence"] = 0.3
            signals["summary"] = f"Mixed signals: {long_count} bullish vs {short_count} bearish"
            signals["neutral_signals"].append({
                "type": "MIXED_SIGNALS",
                "reason": "Conflicting technical indicators detected"
            })
        else:
            signals["confidence"] = 0.1
            signals["summary"] = "No strong technical signals detected"
            signals["neutral_signals"].append({
                "type": "NO_CLEAR_SIGNALS",
                "reason": "No clear technical signals present"
            })
        
        return signals

