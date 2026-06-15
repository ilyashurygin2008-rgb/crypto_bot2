import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN", "YOUR_BOT_TOKEN_HERE")

# Валюты для отображения
FIAT_CURRENCIES = ["rub", "eur", "jpy"]  # Рубли, Евро, Иены

# Символы валют для красивого вывода
CURRENCY_SYMBOLS = {
    "rub": "₽",
    "eur": "€",
    "jpy": "¥"
}

# Криптовалюты для отслеживания (CoinGecko ID)
CRYPTO_IDS = {
    "bitcoin": "Биткоин (BTC)",
    "ethereum": "Эфир (ETH)",
    "sponge-bob": "SpongeBob"
}

# Настройки обновления
UPDATE_INTERVAL = 1  # секунд (ежесекундно)

# ID для команд
COMMANDS = {
    "price": "price_report",
    "chart": "chart",
    "forecast": "forecast"
}
