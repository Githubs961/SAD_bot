from typing import Dict

from aiogram.utils.markdown import hlink

IOS = 'https://apps.apple.com/ru/app/happ-proxy-utility-plus/id6746188973' #Ссылка на HAPP
ANDROID = 'https://play.google.com/store/apps/details?id=com.happproxy' #Ссылка на HAPP

KONF = 'https://telegra.ph/Politika-konfidencialnosti-04-01-26'
SOGL = 'https://telegra.ph/Polzovatelskoe-soglashenie-04-01-19'


#Ограничние трафика для LTE ГБ
LIMIT_GB = 100
#Автопроверка трафика в фоне в сек
TRAFFIC_SEC: int = 1800 # 30 мин
# ЧАСТОТА ПРОВЕРКИ ПЛАТЕЖА в сек
PAYMENT_SEC: int = 600  #10 мин
# Хранится кэш (данные пользователя)
TTL_SECONDS = 300 # 5 минут


# id НОДЫ и id СКВАДЫ для подсчета трафика LTE
LTE_NODE_UUID = ["a6379337-64fd-4699-91b6-bef0c1e68402",  #xorek fin
                 "a2fcefb8-ee25-484a-8fb9-89ef8f1145ec",  #xorek ger
                 "f4984d2b-c77d-4da5-8b0e-baea0d6a0fea"]  # servhost neth

SQUAD_ID = "27577928-dd80-4491-b109-880cdc1ecb4f"

# Сквады которые подключаются пользователю
SQUADS : list = [
      "ae22bca6-fe11-463c-bec3-8f0eca68140d",#Автовыбор
      "31aaa6c2-fffa-4213-aa18-9deaeb5c1a97", # Финляндия U1
      "6002d566-a23d-40d4-82c7-624c2a7777b0", #Default
      "3f692e36-2db6-4e97-9905-36e171e62c65", #FDC
      "a431433a-cee8-47fc-bbb6-33c419331a94", #Нидерланды  Германия Xorek
      "27577928-dd80-4491-b109-880cdc1ecb4f", #LTE
      "9a6ff00b-eb24-4444-abdd-2e969d8241ef", #SERVHOST Латвия
      "903b1447-2b8a-4103-be33-daeee9cb6809",
      "3ee4e0ba-5dcb-45f2-bcff-2a8a84032226"] #Akenai



LEXICON_COMMANDS: dict[str, str] = {
    '/start': 'Начало работы с ботом',
    '/access': 'Получить доступ',
    '/profile': 'Личный кабинет',
    '/help': 'Инструкция'
}


LEXICON_RU: dict[str, str] = {
    '/start': f'<b>Добро пожаловать в SAD Network</b>\n\n'
              f'Ваш надёжный доступ к приватной сети. \n\n'
              f'<b>Преимущества:</b>\n\n'
              f'⛔️ Без рекламы\n'
              f'♾️ Безлимитный трафик \n'
              f'🏳️ Обход LTE\n'
              f'🔒 Защищённое соединение\n'
              f'📱 Поддержка всех устройств\n\n',

    'subscription': '<b>Что входит:</b>\n'
                    '✅ Безлимит на обычные локации\n'
                    '✅ LTE: 100 ГБ/месяц\n'
                    '✅ Устройств в подписке: 3\n\n'
                    '⏳ Сроки подписки суммируются при продлении\n\n'
                    '<b>Выберите тариф для подключения</b>'
}

PLANS = {
    "sub_1w": "🗓 7 дней",
    "sub_1m": "🗓 1 месяц",
    "sub_2m": "🗓 2 месяца",
}

PAY_STARS = {
    "pay_1w": 50,
    "pay_1m": 100,
    "pay_2m": 150,
}

PAY_SBP = {
    "paysbp_1w": 49,
    "paysbp_1m": 149,
    "paysbp_2m": 249,
}

DAYS = {
    "pay_1w": 7,
    "pay_1m": 30,
    "pay_2m": 60,
    "paysbp_1w": 7,
    "paysbp_1m": 30,
    "paysbp_2m": 60
}

PAYMENT_STATUS_MESSAGES = {
    "CONFIRMED": "✅ Оплата прошла! Подписка активирована",
    "PENDING": "⏳ Платёж ещё не завершён.",
    "CANCELED": "❌ Платёж отменён",
    "CHARGEBACKED": "⚠️ Платёж отозван (chargeback)",
}



INSTRUCTION: dict[str, str] = \
    {
    "step_1":
        "🔗 <b>Шаг 1. Скопируйте ссылку</b>\n\n"
        "Откройте <b>Личный кабинет</b> в боте и нажмите "
        "<b>«Скопировать ссылку»</b>.\n\n"

        "➕ <b>Шаг 2. Добавьте подписку</b>\n\n"
        "Откройте VPN-клиент (HAPP, INCY или иной),\n"
        "выберите <b>«Добавить подписку»</b> "
        "и вставьте скопированную ссылку.\n\n"

        "✅ <b>Готово!</b>\n\n"
        "После импорта выберите сервер и подключитесь.\n\n"
        
        "⚠️ Для стабильной работы рекомендуется обновлять приложения-клиенты до последней версии(HAPP, INCY).\n"
        "Обновление Happ на IOS требует смены региона в App Store.\n\n"

        "💬 <b>Возникли сложности?</b>\n\n"
        "Напишите в поддержку — мы поможем с настройкой."
        

}
#     {
#     "step_1":
#         "🔗 <b>Шаг 1. Скопируйте ссылку</b>\n\n"
#         "Откройте <b>Личный кабинет</b> в боте и нажмите "
#         "<b>«Скопировать ссылку»</b>.",
#
#     "step_2":
#         "➕ <b>Шаг 2. Добавьте подписку</b>\n\n"
#         "Откройте VPN-клиент (HAPP, INCY или иной),\n"
#         "выберите <b>«Добавить подписку»</b> "
#         "и вставьте скопированную ссылку.",
#
#     "step_3":
#         "✅ <b>Готово!</b>\n\n"
#         "После импорта выберите сервер и подключитесь.",
#
#     "step_4":
#         "💬 <b>Возникли сложности?</b>\n\n"
#         "Напишите в поддержку — мы поможем с настройкой."
# }


