import asyncio
import logging
from datetime import datetime
from typing import Dict

from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery, BufferedInputFile

from config import BOT_TOKEN, FIAT_CURRENCIES, CURRENCY_SYMBOLS, CRYPTO_IDS
from crypto_api import CryptoAPI
from keyboards import get_main_keyboard, get_currency_keyboard  # ← Импорт из keyboards

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Инициализация бота
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

# Инициализация API клиента
crypto_api = CryptoAPI()

# Хранилище последних цен для быстрого доступа
current_prices: Dict = {}
selected_currency = "rub"  # Валюта по умолчанию


async def fetch_and_update_prices():
    """Фоновый процесс для обновления цен каждую секунду"""
    global current_prices

    crypto_ids = list(CRYPTO_IDS.keys())

    while True:
        try:
            # Получаем актуальные цены через /simple/price
            prices = await crypto_api.get_current_prices(
                crypto_ids=crypto_ids,
                vs_currencies=FIAT_CURRENCIES
            )

            if prices:
                current_prices = prices
                logger.debug(f"Prices updated at {datetime.now()}")

        except Exception as e:
            logger.error(f"Error updating prices: {e}")

        # Ждем 1 секунду перед следующим обновлением
        await asyncio.sleep(1)


def format_price_message(currency: str = None) -> str:
    """Форматирование сообщения с текущими ценами"""
    if currency is None:
        currency = selected_currency

    symbol = CURRENCY_SYMBOLS.get(currency, currency.upper())
    lines = []
    lines.append(f"🪙 <b>Актуальные цены криптовалют</b>\n")
    lines.append(f"<i>Валюта отображения: {symbol}</i>\n")

    for crypto_id, crypto_name in CRYPTO_IDS.items():
        if crypto_id in current_prices:
            price_data = current_prices[crypto_id]

            if currency in price_data:
                price = price_data[currency]
                formatted_price = crypto_api.format_price(price, currency)
                lines.append(f"<b>{crypto_name}</b>: {formatted_price} {symbol}")

            # Добавляем время последнего обновления если есть
            if "last_updated_at" in price_data:
                timestamp = price_data["last_updated_at"]
                update_time = datetime.fromtimestamp(timestamp).strftime("%H:%M:%S")
        else:
            lines.append(f"<b>{crypto_name}</b>: ⏳ Загрузка...")

    lines.append(f"\n🕐 Обновлено: {datetime.now().strftime('%H:%M:%S')}")
    lines.append(f"🔄 Данные обновляются каждую секунду")

    return "\n".join(lines)


async def generate_chart_image(crypto_ids: list, vs_currency: str):
    """
    Генерация графика цен с использованием matplotlib
    """
    try:
        import matplotlib.pyplot as plt
        import io
        from datetime import datetime

        plt.figure(figsize=(12, 6))

        colors = ['#F7931A', '#627EEA', '#FF6B6B']
        names = ['Bitcoin (BTC)', 'Ethereum (ETH)', 'SpongeBob']

        for idx, crypto_id in enumerate(crypto_ids):
            # Получаем исторические данные
            prices = await crypto_api.get_historical_prices(crypto_id, vs_currency, days=7)

            if prices and len(prices) > 1:
                # Берем каждые 6 часов для читаемости графика
                step = max(1, len(prices) // 50)
                plot_prices = prices[::step]

                timestamps = [datetime.fromtimestamp(p[0] / 1000) for p in plot_prices]
                price_values = [p[1] for p in plot_prices]

                plt.plot(timestamps, price_values, label=names[idx], color=colors[idx], linewidth=2)

        currency_symbols = {"rub": "₽", "eur": "€", "jpy": "¥"}
        symbol = currency_symbols.get(vs_currency, vs_currency.upper())

        plt.title(f'Динамика цен криптовалют за 7 дней ({symbol})', fontsize=14)
        plt.xlabel('Дата')
        plt.ylabel(f'Цена, {symbol}')
        plt.legend()
        plt.grid(True, alpha=0.3)
        plt.xticks(rotation=45)
        plt.tight_layout()

        # Сохраняем в буфер
        buf = io.BytesIO()
        plt.savefig(buf, format='png', dpi=100)
        buf.seek(0)
        plt.close()

        return buf

    except ImportError:
        logger.warning("matplotlib not installed")
        return None


def format_forecast_message(crypto_id: str, crypto_name: str, trend_data: Dict) -> str:
    """Форматирование прогноза для одной криптовалюты"""
    direction = trend_data["direction"]
    confidence = trend_data["confidence"]

    if direction == "up":
        emoji = "🟢"
        direction_text = "ВВЕРХ 📈"
    elif direction == "down":
        emoji = "🔴"
        direction_text = "ВНИЗ 📉"
    else:
        emoji = "⚪"
        direction_text = "БОКОВОЙ ↔️"

    confidence_percent = int(confidence * 100)

    # Создаем визуальную шкалу уверенности
    confidence_bar = "█" * (confidence_percent // 10) + "░" * (10 - confidence_percent // 10)

    lines = [
        f"{emoji} <b>{crypto_name}</b>",
        f"┌─────────────┐",
        f"│ Прогноз: {direction_text}",
        f"│",
        f"│ Уверенность: {confidence_percent}%",
        f"│ [{confidence_bar}]",
        f"│",
        f"│ Изменения за период:",
        f"│  • за 1 час: {trend_data['change_1h']:+.2f}%",
        f"│  • за 6 часов: {trend_data['change_6h']:+.2f}%",
        f"│  • за 24 часа: {trend_data['change_24h']:+.2f}%",
        f"└─────────────┘"
    ]

    return "\n".join(lines)


@dp.message(Command("start"))
async def cmd_start(message: Message):
    """Обработчик команды /start"""
    welcome_text = (
        "🚀 <b>Добро пожаловать в CryptoMonitor Bot!</b>\n\n"
        "Я отслеживаю цены криптовалют в реальном времени:\n"
        "• Биткоин (BTC)\n"
        "• Эфир (ETH)\n"
        "• SpongeBob\n\n"
        "📊 <b>Мои возможности:</b>\n"
        "• Ежесекундное обновление цен\n"
        "• Отображение в ₽, €, ¥\n"
        "• Графики динамики цен\n"
        "• Прогноз движения цены\n\n"
        "👇 <b>Выберите действие:</b>"
    )

    await message.answer(welcome_text, reply_markup=get_main_keyboard(), parse_mode="HTML")


@dp.message(Command("price"))
async def cmd_price(message: Message):
    """Обработчик команды /price - показать текущие цены"""
    if current_prices:
        await message.answer(
            format_price_message(),
            reply_markup=get_currency_keyboard(),
            parse_mode="HTML"
        )
    else:
        await message.answer("⏳ Загрузка данных о ценах... Подождите секунду.")


@dp.callback_query(lambda c: c.data == "price_report")
async def process_price_report(callback: CallbackQuery):
    """Обработчик кнопки 'Текущие цены'"""
    if current_prices:
        await callback.message.edit_text(
            format_price_message(),
            reply_markup=get_currency_keyboard(),
            parse_mode="HTML"
        )
    else:
        await callback.answer("⏳ Данные загружаются, попробуйте через секунду", show_alert=True)
    await callback.answer()


@dp.callback_query(lambda c: c.data.startswith("cur_"))
async def process_currency_change(callback: CallbackQuery):
    """Обработчик смены валюты"""
    global selected_currency

    currency_map = {
        "cur_rub": "rub",
        "cur_eur": "eur",
        "cur_jpy": "jpy"
    }

    selected_currency = currency_map.get(callback.data, "rub")
    await callback.message.edit_text(
        format_price_message(selected_currency),
        reply_markup=get_currency_keyboard(),
        parse_mode="HTML"
    )
    await callback.answer(f"Валюта изменена на {CURRENCY_SYMBOLS[selected_currency]}")


@dp.callback_query(lambda c: c.data == "refresh")
async def process_refresh(callback: CallbackQuery):
    """Обновление текущих цен"""
    await callback.message.edit_text(
        format_price_message(selected_currency),
        reply_markup=get_currency_keyboard(),
        parse_mode="HTML"
    )
    await callback.answer("✅ Цены обновлены")


@dp.callback_query(lambda c: c.data == "chart")
async def process_chart(callback: CallbackQuery):
    """Обработчик кнопки 'График'"""
    await callback.answer("🔄 Генерация графика...")

    try:
        # Генерируем график
        crypto_ids = list(CRYPTO_IDS.keys())
        chart_image = await generate_chart_image(crypto_ids, selected_currency)

        if chart_image:
            # Отправляем изображение
            await callback.message.delete()
            await callback.message.answer_photo(
                photo=BufferedInputFile(chart_image.getvalue(), filename="chart.png"),
                caption=f"📈 График динамики цен за 7 дней\n"
                        f"Валюта: {CURRENCY_SYMBOLS[selected_currency]}\n"
                        f"Данные обновляются каждую секунду",
                reply_markup=get_main_keyboard()
            )
        else:
            await callback.message.edit_text(
                "⚠️ Для генерации графиков требуется установить библиотеку matplotlib.\n\n"
                "Выполните команду:\n"
                "pip install matplotlib\n\n"
                "После установки перезапустите бота.",
                reply_markup=get_main_keyboard()
            )

    except Exception as e:
        logger.error(f"Chart generation error: {e}")
        await callback.message.edit_text(
            "❌ Ошибка при генерации графика. Попробуйте позже.",
            reply_markup=get_main_keyboard()
        )

    await callback.answer()


@dp.callback_query(lambda c: c.data == "forecast")
async def process_forecast(callback: CallbackQuery):
    """Обработчик кнопки 'Прогноз'"""
    await callback.answer("🔮 Анализируем рыночные данные...")

    forecast_lines = []
    forecast_lines.append("🔮 <b>КРАТКОСРОЧНЫЙ ПРОГНОЗ</b> 🔮\n")
    forecast_lines.append("<i>Анализ основан на движении цены за последние 24 часа</i>\n")

    for crypto_id, crypto_name in CRYPTO_IDS.items():
        # Получаем исторические данные для анализа
        historical_prices = await crypto_api.get_historical_prices(
            crypto_id,
            selected_currency,
            days=1  # Последние 24 часа
        )

        if historical_prices and len(historical_prices) > 1:
            trend_data = crypto_api.calculate_trend(historical_prices)
            forecast_lines.append(format_forecast_message(crypto_id, crypto_name, trend_data))
            forecast_lines.append("")
        else:
            forecast_lines.append(f"⚠️ Недостаточно данных для прогноза по {crypto_name}")
            forecast_lines.append("")

    forecast_lines.append(
        "\n💡 <i>Прогноз основан на техническом анализе и может не совпадать с реальным движением рынка.</i>")

    await callback.message.edit_text(
        "\n".join(forecast_lines),
        reply_markup=get_main_keyboard(),
        parse_mode="HTML"
    )
    await callback.answer()


@dp.message(Command("help"))
async def cmd_help(message: Message):
    """Обработчик команды /help"""
    help_text = (
        "📖 <b>Справка по командам:</b>\n\n"
        "/start - Начать работу с ботом\n"
        "/price - Показать текущие цены\n"
        "/help - Показать эту справку\n\n"
        "<b>💰 Функции:</b>\n"
        "• Цены обновляются автоматически каждую секунду\n"
        "• Можно переключать валюту: ₽ / € / ¥\n"
        "• График показывает динамику за 7 дней\n"
        "• Прогноз основан на техническом анализе\n\n"
        "📌 <b>Примечание:</b>\n"
        "Данные предоставлены CoinGecko API."
    )

    await message.answer(help_text, parse_mode="HTML")


async def on_startup():
    """Действия при запуске бота"""
    logger.info("Бот запущен!")
    logger.info("Начинаю фоновый сбор данных о ценах...")

    # Запускаем фоновое обновление цен
    asyncio.create_task(fetch_and_update_prices())


async def on_shutdown():
    """Действия при остановке бота"""
    logger.info("Бот останавливается...")
    await crypto_api.close()


async def main():
    """Главная функция запуска бота"""
    # Регистрируем обработчики событий
    dp.startup.register(on_startup)
    dp.shutdown.register(on_shutdown)

    # Запускаем бота
    try:
        await dp.start_polling(bot)
    finally:
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())


