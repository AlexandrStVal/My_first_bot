import random
import logging

from telegram import Update, InlineKeyboardMarkup, InlineKeyboardButton
from telegram import ReplyKeyboardMarkup, KeyboardButton
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    filters,  # ← это модуль, а не класс Filters!
    ContextTypes
)

import requests
import json

# Импорт локальных модулей
from clicks import get_holidays
from settings import valid_token_bs
from api import base_url, url_bs, url_ks, headers, condition
from files import facts, thinks, anecdote, ans_video

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)


# =============================================================================
# КОМАНДЫ И ОБРАБОТЧИКИ
# =============================================================================

# Кнопки *Погода *Факт *Поговорка *Праздники
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Обработчик команды /start"""
    keyboard_buttons = [
            [KeyboardButton(text='Погода'), KeyboardButton(text='Факт')],
            [KeyboardButton(text='Анекдот'), KeyboardButton(text='Поговорка'),
             KeyboardButton(text='Праздники')]
    ]
    reply_markup = ReplyKeyboardMarkup(
        keyboard_buttons,  # ← ✅ ОБЯЗАТЕЛЬНЫЙ параметр!
        resize_keyboard=True,
        one_time_keyboard=False,
        input_field_placeholder="Выберите действие 👇"
    )
    # resize_keyboard=True для нормальной работы кнопок, в некоторых случаях кнопки могут сильно растягиваться
    # эмодзи - '😘'
    emoji = "\U0001f618"
    events = get_holidays()
    # print(type(events), events)
    if events:
        for event in events:
            await update.message.reply_text(f'Cегодня {event[1]} у {event[0]}',
                                            reply_markup=reply_markup)
    else:
        # если нет события
        await update.message.reply_text(f'Я запустился и приступил к работе {emoji}!',
                                        reply_markup=reply_markup)


"""Обработчик текстовых сообщений"""
async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    # Получаем сообщение, отправленное пользователем
    message = update.effective_message
    user = update.effective_user
    text = message.text.strip() if message.text else ""

    # Если юзер нажал Факт, выдаем ему случайный факт
    if text == 'Факт':
        # strip() - функция используется для удаления символов или пробелов из начала и конца исходной строки.
        answer = random.choice(facts)
        # Отсылаем юзеру сообщение в чат
        await message.reply_text(answer)
    # Если юзер нажал Поговорка, выдаем умную мысль
    elif text == 'Поговорка':
        answer = random.choice(thinks)
        # Отсылаем юзеру сообщение в чат
        await message.reply_text(answer)
    # Если юзер нажал Погода, выдаем текст с предложением о выборе погоды и две кнопки: *погода в Бийске,
    # *погода в Краснообске
    # Если юзер нажал Анекдот, выдаем случайный анекдот
    elif text == 'Анекдот':
        answer_anecdote = random.choice(anecdote)
        # Отсылаем юзеру сообщение в чат
        await message.reply_text(answer_anecdote)
    elif text == 'Погода':
        keyboard_weather = InlineKeyboardMarkup([
            [
            InlineKeyboardButton(text='Бийск', callback_data='biysk'),
             InlineKeyboardButton(text='Краснообск', callback_data='krasnoobsk')
            ]
        ])
        # Отсылаем юзеру сообщение в чат
        await message.reply_text(
            f'{user.first_name},\nВыбери, где хочешь узнать погоду! 👇',
            reply_markup=keyboard_weather
        )
        keyboard_news = InlineKeyboardMarkup([
            [InlineKeyboardButton(text='Новости', url='https://nsk.rbc.ru/')]]
        )
        await message.reply_text(f'Ты можешь узнать последние новости на РБК- '
                                          f'Новосибирск', reply_markup=keyboard_news)
        """"""""""""""""""""""""""""""""""""""
        # Напоминание бота о важной дате (дни рождения или отсылка на сайт https://www.calend.ru/)
    elif text == 'Праздники':
        # connect_db.reconnect(attempts=1, delay=0)  # (attempts=1, delay=0) — метод пытается снова
        # # соединиться с сервером MySQL 1 раз и ждёт 0 секунд между попытками.
        events = get_holidays()
        print(type(events), events)
        # await context.bot.delete_message(chat_id=message.chat_id, message_id=message.message_id)
        if events:
            for event in events:
                await message.reply_text(f'Cегодня {event[1]} у {event[0]}')
        else:
            # если нет дня рождения
            # url = "https://www.calend.ru/"
            # response = requests.get(url)
            # html = response.text
            # print(html)
            #
            # # Найти первый элемент с тегом <title>
            # title = soup.find('title').text
            # print(title)
            #
            # # Найти все элементы с тегом <a>
            # links = soup.find_all('a')
            # for link in links:
            #     print(link.get('href'))
            await message.reply_text(f'Сегодня нет праздников!')

    else:
        pass


# Погода в двух населенных пунктам
# @callback_query_handler(func=lambda call: True)
async def callback_weather(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик inline-кнопок погоды"""
    query = update.callback_query
    await query.answer()  # ⚠️ Обязательно подтверждаем callback!
    # тернарный условный оператор
    city = 'Бийске' if 'biysk' in query.data else 'Краснообске'  # изменяемые данные
    url_loc = url_bs if 'biysk' in query.data else url_ks  # изменяемые данные

    # try:
    # ⚠️ В асинхронном коде лучше использовать aiohttp вместо requests
    response = requests.get(url=base_url + url_loc, headers=headers, timeout=600)

    # если запрос проходит с кодом 200, то бот показывает погоду
    if response.status_code == 200:
        data = json.loads(response.text)
        # data = response.json()
        fact = data["fact"]
        forecast = data["forecast"]
        url_info = data["info"]

        # Расшифровка погоды
        weather_description = data["fact"]["condition"]
        if weather_description in condition:
            wd = condition[weather_description]
        else:
            # если эмодзи для погоды нет, выводим другое сообщение
            wd = "Посмотри в окно, я не понимаю, что там за погода..."

        text = (
            f'🌡️ Температура в {city}: {fact["temp"]}°\n'
            f'🧊 Ощущается как: {fact["feels_like"]}°\n'
            f'☁️ Сейчас: {wd}\n'
            f'📊 Давление: {fact["pressure_mm"]} мм рт.ст.\n'
            f'💧 Влажность: {fact["humidity"]}%\n'
            f'🌬️ Ветер: {fact["wind_speed"]} м/с\n'
            f'🌅 Рассвет: {forecast["sunrise"]}\n'
            f'🌇 Закат: {forecast["sunset"]}\n'
            f'🔗 [Подробный прогноз]({url_info["url"]})'
        )
        await query.edit_message_text(text)
    else:
        await query.edit_message_text(text='Что-то на серваке сломалось')
    # except Exception as e:
    #     logger.error(f"Weather API error: {e}")
    #     await query.edit_message_text('⚠️ Произошла ошибка при получении погоды')


async def handle_media(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик медиа-сообщений"""
    message = update.message
    user = update.effective_user

    if message.voice:
        await message.reply_text(f"{user.first_name}, ну какой же у тебя шикарный голос")
    elif message.sticker:
        await message.reply_text(f"{user.first_name}, вау! Ты умеешь пользоваться стикерами?")
    elif message.photo:
        if user.first_name == 'Татьяна':
            await message.reply_text(f"{user.first_name}, какая милота!")
    elif message.video:
        if user.first_name != 'Захар':
            emoji = "\U0001f525"
            answer_video = random.choice(ans_video)
            await message.reply_text(f'{user.first_name}, {answer_video}{emoji}')


# =============================================================================
# ОБРАБОТЧИК ОШИБОК
# =============================================================================
async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Логирование ошибок"""
    logger.error(msg="Exception while handling an update:", exc_info=context.error)

# =============================================================================
# ЗАПУСК БОТА
# =============================================================================
def main() -> None:
    """Точка входа"""
    # Создаём приложение
    application = Application.builder().token(valid_token_bs).build()  # <-- токен, а не bot
    # Регистрируем обработчики
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CallbackQueryHandler(callback_weather))
    application.add_handler(MessageHandler(filters.VOICE | filters.PHOTO | filters.VIDEO,
                                           handle_media))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))
    application.run_polling()

    # # Регистрируем обработчик ошибок
    # application.add_error_handler(error_handler)

    # # Запускаем polling
    # logger.info("Bot started! Press Ctrl+C to stop.")
    # application.run_polling(allowed_updates=Update.ALL_TYPES)

# Запускаем бота
if __name__ == '__main__':  # если модуль запущен напрямую, не импортирован name равен "main"
    print('Bot started!')
    main()