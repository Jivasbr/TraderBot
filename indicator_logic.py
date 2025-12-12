
from collections import Counter
from typing import List, Dict, Optional


Candle = Dict[str, float]


def sma(candles: List[Candle], length: int, key: str = "close") -> Optional[float]:
    """Simple Moving Average."""
    if len(candles) < length:
        return None
    vals = [c[key] for c in candles[-length:]]
    return sum(vals) / len(vals)


def is_downtrend(candles: List[Candle]) -> bool:
    """
    Tendência de baixa com base em SMA 20 e 50:
      - SMA20 < SMA50
      - SMA20 e SMA50 caindo
    """
    if len(candles) < 60:
        return False

    sma20_now = sma(candles, 20)
    sma50_now = sma(candles, 50)
    sma20_prev = sma(candles[:-1], 20)
    sma50_prev = sma(candles[:-1], 50)

    if None in (sma20_now, sma50_now, sma20_prev, sma50_prev):
        return False

    cond1 = sma20_now < sma50_now
    cond2 = sma20_now < sma20_prev
    cond3 = sma50_now < sma50_prev

    return cond1 and cond2 and cond3


def find_resistance_level(
    candles: List[Candle],
    lookback: int = 40,
    precision: int = 4
) -> Optional[float]:
    """
    Encontra uma região de resistência aproximando as máximas (high)
    e contando quantos toques existem naquela região.
    """
    if len(candles) < lookback:
        return None

    recent = candles[-lookback:]
    highs = [round(c["high"], precision) for c in recent]
    counts = Counter(highs)
    if not counts:
        return None

    level, touches = max(counts.items(), key=lambda kv: kv[1])

    # Exigir pelo menos 2 toques
    if touches < 2:
        return None

    return float(level)


def is_pullback_rejection_short(
    candles: List[Candle],
    resistance: float,
    tolerance_factor: float = 0.0007
) -> bool:
    """
    Confirma padrão:
      - Vela verde (pullback contra a tendência de baixa)
      - Máxima encostando ou passando levemente da resistência
      - Fechamento abaixo da resistência (rejeição)
    """
    if not candles or resistance is None:
        return False

    last = candles[-1]
    open_ = last["open"]
    close = last["close"]
    high = last["high"]

    # vela verde
    if close <= open_:
        return False

    tolerance = resistance * tolerance_factor

    touched_resist = abs(high - resistance) <= tolerance or high >= resistance
    closed_below = close < resistance

    return touched_resist and closed_below
