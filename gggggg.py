
from itertools import product
from currency_converter import CurrencyConverter
import telebot
values2 = []
bot = telebot.TeleBot('7461645384:AAHwdcv-VaJD6GhRwxiXY8XC2UX_v-oJ380')
currency = CurrencyConverter()


CURRENCIES = {
    'USD': 'Доллар США',
    'EUR': 'Евро',
    'RUB': 'Российский рубль',
    'GBP': 'Британский фунт',
    'JPY': 'Японская иена',
    'CNY': 'Китайский юань',
    'CAD': 'Канадский доллар',
    'CHF': 'Швейцарский франк',
    'TRY': 'Турецкая лира',
    'KZT': 'Казахстанский тенге'
}

@bot.message_handler(commands=['start'])
def start(message):
     bot.send_message(message.chat.id,'''USD': 'Доллар США'\n'EUR': 'Евро',\n'RUB': 'Российский рубль',\n'GBP': 'Британский фунт',
    \n'JPY': 'Японская иена',\n'CNY': 'Китайский юань',
    \n'CAD': 'Канадский доллар',\n'CHF': 'Швейцарский франк',
    \n'TRY': 'Турецкая лира',
    \n'KZT': 'Казахстанский тенге''', 'напишите валюты которые хотите конвертировать'
    '\nпример: USD/RUS (перевод из долларов в рубли)')
     bot.register_next_step_handler(message, on_click)



def on_click(message):
    global values2
    curs = ['USD','EUR','RUB','GBP','JPY','CNY','CAD','CHF','TRY','KZT']
    values = list(product(curs, repeat = 2))
    for i in range(len(values)):
        for j in range(len(values[i])):
            r = values[i][j] + '/' + values[i][j]
            values2.append(r)
    bot.register_next_step_handler(message, checker)


def checker(message):
    global values2
    val = message.text
    val2 = message.text
    for i in range(len(values2)):
        if val == values2[i]:
           res = values2[i].split('/')
           if isinstance(val2, int):
               resul = currency.convert(val2, res[0], res[1])
               bot.send_message(message.chat.id,f"{res[0]} в {res[1]} = {resul}")

bot.polling(non_stop=True)





