import aiohttp
import asyncio
from datetime import datetime
from typing import Dict, List, Optional


class CryptoAPI:
    """Класс для работы с CoinGecko API"""

    BASE_URL = "https://api.coingecko.com/api/v3"

    def __init__(self):
        self.session = None
        self._last_request_time = 0
        self._min_interval = 1.0  # 1 секунда между запросами (rate limit)

    async def _get_session(self):
        if self.session is None:
            self.session = aiohttp.ClientSession()
        return self.session

    async def close(self):
        if self.session:
            await self.session.close()

    async def _rate_limit(self):
        """Ограничитель частоты запросов"""
        now = asyncio.get_event_loop().time()
        elapsed = now - self._last_request_time
        if elapsed < self._min_interval:
            await asyncio.sleep(self._min_interval - elapsed)
        self._last_request_time = asyncio.get_event_loop().time()

    async def get_current_prices(self, crypto_ids: List[str], vs_currencies: List[str]) -> Dict:
        """
        Получение текущих цен через /simple/price эндпоинт
        Самый быстрый способ получить актуальные цены [citation:1]
        """
        await self._rate_limit()

        ids = ",".join(crypto_ids)
        vs = ",".join(vs_currencies)
        url = f"{self.BASE_URL}/simple/price"
        params = {
            "ids": ids,
            "vs_currencies": vs,
            "include_last_updated_at": "true"
        }

        session = await self._get_session()

        try:
            async with session.get(url, params=params) as response:
                if response.status == 200:
                    data = await response.json()
                    return data
                else:
                    print(f"API Error: {response.status}")
                    return {}
        except Exception as e:
            print(f"Request error: {e}")
            return {}

    async def get_historical_prices(self, crypto_id: str, vs_currency: str, days: int = 7) -> Optional[List]:
        """
        Получение исторических цен для графика
        Использует market_chart эндпоинт [citation:3]
        """
        await self._rate_limit()

        url = f"{self.BASE_URL}/coins/{crypto_id}/market_chart"
        params = {
            "vs_currency": vs_currency,
            "days": days,
            "interval": "hourly" if days <= 7 else "daily"
        }

        session = await self._get_session()

        try:
            async with session.get(url, params=params) as response:
                if response.status == 200:
                    data = await response.json()
                    return data.get("prices", [])
                return None
        except Exception as e:
            print(f"Historical data error: {e}")
            return None

    async def get_ohlc_data(self, crypto_id: str, vs_currency: str, days: int = 7) -> Optional[List]:
        """
        Получение OHLC данных для более точного прогнозирования
        """
        await self._rate_limit()

        url = f"{self.BASE_URL}/coins/{crypto_id}/ohlc"
        params = {
            "vs_currency": vs_currency,
            "days": days
        }

        session = await self._get_session()

        try:
            async with session.get(url, params=params) as response:
                if response.status == 200:
                    return await response.json()
                return None
        except Exception as e:
            print(f"OHLC error: {e}")
            return None

    def calculate_trend(self, prices: List[List[float]]) -> Dict:
        """
        Анализ тренда на основе исторических данных
        Вычисляет направление и уверенность прогноза

        Returns:
            {
                "direction": "up" / "down" / "neutral",
                "confidence": float (0-1),
                "change_percent": float
            }
        """
        if not prices or len(prices) < 24:
            return {"direction": "neutral", "confidence": 0.0, "change_percent": 0.0}

        # Извлекаем только цены из массива [timestamp, price]
        price_values = [p[1] for p in prices]

        # Рассчитываем изменения за разные периоды
        current_price = price_values[-1]
        price_1h_ago = price_values[-2] if len(price_values) >= 2 else current_price
        price_6h_ago = price_values[-6] if len(price_values) >= 6 else price_values[0]
        price_24h_ago = price_values[0]

        # Вычисляем процентные изменения
        change_1h = ((current_price - price_1h_ago) / price_1h_ago) * 100 if price_1h_ago > 0 else 0
        change_6h = ((current_price - price_6h_ago) / price_6h_ago) * 100 if price_6h_ago > 0 else 0
        change_24h = ((current_price - price_24h_ago) / price_24h_ago) * 100 if price_24h_ago > 0 else 0

        # Простое скользящее среднее для сглаживания
        ma_short = sum(price_values[-6:]) / 6 if len(price_values) >= 6 else current_price
        ma_long = sum(price_values[-24:]) / 24 if len(price_values) >= 24 else current_price

        # Определяем направление тренда
        trend_score = 0

        if change_1h > 0.1:
            trend_score += 1
        elif change_1h < -0.1:
            trend_score -= 1

        if change_6h > 0.5:
            trend_score += 2
        elif change_6h < -0.5:
            trend_score -= 2

        if change_24h > 1:
            trend_score += 3
        elif change_24h < -1:
            trend_score -= 3

        if ma_short > ma_long:
            trend_score += 2
        elif ma_short < ma_long:
            trend_score -= 2

        # Определяем направление
        if trend_score > 0:
            direction = "up"
            confidence = min(0.95, 0.5 + abs(trend_score) / 20)
        elif trend_score < 0:
            direction = "down"
            confidence = min(0.95, 0.5 + abs(trend_score) / 20)
        else:
            direction = "neutral"
            confidence = 0.3

        return {
            "direction": direction,
            "confidence": round(confidence, 2),
            "change_1h": round(change_1h, 2),
            "change_6h": round(change_6h, 2),
            "change_24h": round(change_24h, 2)
        }

    def format_price(self, price: float, currency: str) -> str:
        """Форматирование цены с правильным количеством знаков"""
        symbols = {"rub": "₽", "eur": "€", "jpy": "¥"}
        symbol = symbols.get(currency, currency.upper())

        # Для иены не нужны десятичные знаки
        if currency == "jpy":
            return f"{symbol}{int(price):,}".replace(",", " ")
        else:
            # Для рубля и евро - до копеек
            return f"{symbol}{price:,.2f}".replace(",", " ")