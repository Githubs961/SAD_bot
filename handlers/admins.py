import asyncio
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
from aiogram.filters import BaseFilter, Command
from aiogram.types import Message, BufferedInputFile
import os
from database import get_db_connection
from handlers.user import router
import csv
import io
from datetime import datetime
from remnawave_api.api_remnavawe import remnawave
IDS = os.getenv('ADMINS_ID')

# Проверка на админку по ID
class AdminFilter(BaseFilter):
    """Фильтр для проверки, является ли пользователь админом"""
    async def __call__(self, message: Message) -> bool:
        return str(message.from_user.id) in IDS

# Объект фильтра
admin_filter = AdminFilter() #Проверка на Админа


#Функция для первевода на МСК время
def format_moscow_time(date_string):
    if not date_string:
        return ""

    try:
        # Читаем дату из SQLite
        dt = datetime.fromisoformat(date_string)

        # Если дата без часового пояса — считаем её UTC
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)

        # Переводим в московское время
        dt = dt.astimezone(ZoneInfo("Europe/Moscow"))

        return dt.strftime("%d.%m.%Y %H:%M:%S")

    except (ValueError, TypeError):
        return date_string




# Скачивание таблицы с платежами
@router.message(Command("db"), admin_filter)
async def db_check(message: Message):
    conn = get_db_connection()
    cursor = conn.cursor()

    # Получаем все платежи
    cursor.execute("""
        SELECT id, provider, status, user_id, transactionId, 
               plan_key, amount, currency, created_at, processed_at, redirect
        FROM payments 
        ORDER BY id DESC
    """)
    payments = cursor.fetchall()

    # Статистика по валютам
    cursor.execute("""
        SELECT currency, COUNT(*) as count, SUM(amount) as total
        FROM payments 
        WHERE status='CONFIRMED'
        GROUP BY currency
    """)
    stats_by_currency = cursor.fetchall()

    # Общая статистика
    cursor.execute("SELECT COUNT(*) as total FROM payments")
    total = cursor.fetchone()['total']

    cursor.execute("SELECT COUNT(*) as confirmed FROM payments WHERE status='CONFIRMED'")
    confirmed = cursor.fetchone()['confirmed']

    conn.close()

    # Формируем текст статистики для caption
    stats_text = f"📊 **Все платежи**\n\n"
    stats_text += f"💰 Всего платежей: {total}\n"
    stats_text += f"✅ Подтверждено: {confirmed}\n\n"

    if stats_by_currency:
        stats_text += f"💵 **Общая сумма по валютам:**\n"
        for stat in stats_by_currency:
            currency = stat['currency']
            amount = stat['total'] or 0
            count = stat['count']
            currency_name = "XTR" if currency == "XTR" else "₽" if currency == "RUB" else currency
            stats_text += f"└ {currency_name}: {amount} ({count} платежей)\n"

    stats_text += f"\n📅 Выгрузка: {datetime.now(ZoneInfo('Europe/Moscow')).strftime('%d.%m.%Y %H:%M:%S')}\n\n"
    stats_text += f"📁 Файл можно открыть в Excel или Google Sheets"

    # Создаем CSV файл
    output = io.StringIO()
    writer = csv.writer(output)

    # Заголовки
    writer.writerow([
        'ID', 'Provider', 'Status', 'User ID', 'Transaction ID',
        'Plan', 'Amount', 'Currency', 'Created At', 'Processed At', 'Redirect URL'
    ])

    # Данные
    for p in payments:
        writer.writerow([
            p['id'],
            p['provider'],
            p['status'],
            p['user_id'],
            p['transactionId'],
            p['plan_key'],
            p['amount'],
            p['currency'],
            format_moscow_time(p['created_at']),
            format_moscow_time(p['processed_at']),
            p['redirect'] or ''
        ])

    # Формируем файл
    timestamp = datetime.now(ZoneInfo("Europe/Moscow")).strftime("%Y%m%d_%H%M%S")
    csv_bytes = output.getvalue().encode('utf-8-sig')
    file = BufferedInputFile(csv_bytes, filename=f"payments_{timestamp}.csv")

    # Отправляем
    await message.answer_document(
        document=file,
        caption=stats_text,
        parse_mode='Markdown'
    )



# ====================== ВЫГРУЗКА РЕФЕРАЛОВ ======================

@router.message(Command("ref"), admin_filter)
async def referrals_db(message: Message):

    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        # Получаем всех рефералов
        cursor.execute("""
            SELECT
                id,
                referred_id,
                referrer_id,
                created_at,
                rewarded
            FROM referrals
            ORDER BY created_at DESC
        """)
        referrals = cursor.fetchall()

        # Общая статистика
        cursor.execute("""
            SELECT
                COUNT(*) AS total,
                SUM(CASE WHEN rewarded = 1 THEN 1 ELSE 0 END) AS rewarded,
                SUM(CASE WHEN rewarded = 0 THEN 1 ELSE 0 END) AS pending
            FROM referrals
        """)
        stats = cursor.fetchone()

        # Статистика по каждому приглашающему
        cursor.execute("""
            SELECT
                referrer_id,
                COUNT(*) AS total,
                SUM(CASE WHEN rewarded = 1 THEN 1 ELSE 0 END) AS rewarded
            FROM referrals
            GROUP BY referrer_id
            ORDER BY total DESC
        """)
        referrer_stats = cursor.fetchall()

    finally:
        conn.close()

    # Общая статистика
    total = stats["total"] or 0
    rewarded = stats["rewarded"] or 0
    pending = stats["pending"] or 0

    stats_text = (
        "🎁 <b>Статистика реферальной программы SAD Network</b>\n\n"
        f"👥 Всего приглашено: <b>{total}</b>\n"
        f"✅ Наград начислено: <b>{rewarded}</b>\n"
        f"⏳ Ожидают оплаты: <b>{pending}</b>\n\n"
        "📊 <b>Топ приглашающих:</b>\n"
    )

    for stat in referrer_stats[:10]:
        stats_text += (
            f"\n👤 <code>{stat['referrer_id']}</code>\n"
            f"├ Приглашено: {stat['total']}\n"
            f"└ Наград: {stat['rewarded'] or 0}\n"
        )

    stats_text += (
        f"\n📅 Выгрузка: {datetime.now(ZoneInfo('Europe/Moscow')).strftime('%d.%m.%Y %H:%M:%S')}\n"
        "📁 Файл можно открыть в Excel или Google Sheets"
    )

    # Формируем CSV
    output = io.StringIO()
    writer = csv.writer(output, delimiter=";")

    writer.writerow([
        "ID записи",
        "ID приглашённого",
        "ID пригласившего",
        "Дата приглашения",
        "Статус награды"
    ])

    for ref in referrals:
        writer.writerow([
            ref["id"],
            ref["referred_id"],
            ref["referrer_id"],
            format_moscow_time(ref['created_at']),
            "Начислена" if ref["rewarded"] == 1 else "Ожидает"
        ])

    # Создаём файл
    timestamp = datetime.now(ZoneInfo("Europe/Moscow")).strftime("%Y%m%d_%H%M%S")

    csv_bytes = output.getvalue().encode("utf-8-sig")

    file = BufferedInputFile(
        csv_bytes,
        filename=f"referrals_{timestamp}.csv"
    )

    # Отправляем статистику и CSV администратору
    await message.answer_document(
        document=file,
        caption=stats_text,
        parse_mode="HTML"
    )




# Отправка сообщения всем пользователям
@router.message(Command("message"), admin_filter)
async def broadcast(message: Message):
    text = message.text.replace("/message", "").strip()

    if not text:
        await message.answer("❌ Укажите текст рассылки:\n\n`/message Ваш текст`", parse_mode="Markdown")
        return

    await message.answer("📨 Запускаю рассылку...")

    success = 0
    failed = 0
    blocked = 0
    total = 0

    try:
        # Получаем всех пользователей из Remnawave
        users_response = await remnawave.users.get_all_users()
        users = users_response.users  # это список UserResponseDto

        total = len(users)
        await message.answer(f"Найдено пользователей: {total}\nНачинаю отправку...")

        for user in users:
            if not user.telegram_id:
                continue

            try:
                await message.bot.send_message(
                    chat_id=int(user.telegram_id),
                    text=text,
                    parse_mode="HTML",
                    disable_web_page_preview=True
                )
                success += 1
                await asyncio.sleep(0.12)  # антифлуд

            except Exception as e:
                error_str = str(e).lower()
                if any(word in error_str for word in ["blocked", "forbidden", "chat not found", "deactivated"]):
                    blocked += 1
                else:
                    failed += 1
                print(f"Не отправлено {user.telegram_id}: {e}")

                if "flood" in error_str:
                    await asyncio.sleep(5)

        await message.answer(
            f"✅ <b>Рассылка завершена!</b>\n\n"
            f"Всего: {total}\n"
            f"✅ Доставлено: {success}\n"
            f"🚫 Заблокировали бота: {blocked}\n"
            f"❌ Другие ошибки: {failed}",
            parse_mode="HTML"
        )

    except Exception as e:
        await message.answer(f"❌ Критическая ошибка: {e}")
        print(f"Broadcast error: {e}")

