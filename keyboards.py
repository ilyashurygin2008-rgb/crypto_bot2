#print([True if len(set(y)) == 5 and len([n for n in y if n%2 != 0]) > 3 and sum([n for n in y if n%2 != 0]) < sum([n for n in y if n%2 == 0]) else False for y in tuple(map(lambda x: sorted(tuple(map(int, x.split(';')))), open('09.csv').read().splitlines()))].count(True))\
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder


def get_main_keyboard() -> InlineKeyboardMarkup:
    """
    Создание основной клавиатуры с тремя кнопками
    Использует InlineKeyboardBuilder для гибкой настройки [citation:4]
    """
    builder = InlineKeyboardBuilder()

    # Три кнопки в один ряд
    builder.button(text="📈 График всех валют", callback_data="chart")
    builder.button(text="💰 Текущие цены", callback_data="price_report")
    builder.button(text="🔮 Прогноз", callback_data="forecast")

    # Настраиваем расположение: 3 кнопки в ряд
    builder.adjust(1, 1, 1)  # Каждая на новой строке для лучшего вида

    return builder.as_markup()


def get_currency_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура для выбора валюты отображения"""
    builder = InlineKeyboardBuilder()

    builder.button(text="🇷🇺 Рубли (₽)", callback_data="cur_rub")
    builder.button(text="🇪🇺 Евро (€)", callback_data="cur_eur")
    builder.button(text="🇯🇵 Иена (¥)", callback_data="cur_jpy")

    builder.button(text="🔄 Обновить", callback_data="refresh")

    builder.adjust(3, 1)
    return builder.as_markup()