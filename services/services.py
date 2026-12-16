import asyncio
from datetime import datetime, timedelta, timezone

from aiogram import Bot

from database import get_db_connection, db_lock
from lexicon.lexicon import TRAFFIC_SEC, SQUAD_ID, LTE_NODE_UUID, LIMIT_GB
from remnawave_api.api_remnavawe import get_node_user_stats, remnawave
from database import get_db_connection
from remnawave.models import UpdateUserRequestDto




# Обновление статистики трафика
async def update_traffic(bot: Bot):

    # собираем статистику со всех LTE нод
    all_stats = {}

    for node_uuid in LTE_NODE_UUID:
        users_stats = await get_node_user_stats(node_uuid)

        for stat in users_stats:
            username = stat["username"]
            total = stat["total"]

            # суммируем трафик пользователя со всех нод
            all_stats[username] = all_stats.get(username, 0) + total

    to_disable = set()
    now = datetime.utcnow()

    async with db_lock:
        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute("SELECT user_id, username FROM users")
        users_map = {
            row["username"]: row["user_id"]
            for row in cursor.fetchall()
        }

        for username, total in all_stats.items():

            user_id = users_map.get(username)

            if not user_id:
                continue

            cursor.execute("""
                SELECT *
                FROM user_traffic
                WHERE user_id = ?
                AND is_active = 1
            """, (user_id,))

            traffic = cursor.fetchone()

            if not traffic:
                continue

            # новый период
            period_end = datetime.fromisoformat(
                traffic["period_end"]
            )

            if now >= period_end:

                print(f"🔄 Новый период для {user_id}")

                new_end = now + timedelta(days=30)

                cursor.execute("""
                    UPDATE user_traffic
                    SET used_bytes = 0,
                        period_start = ?,
                        period_end = ?,
                        last_total_bytes = ?,
                        updated_at = ?,
                        is_active = 1
                    WHERE user_id = ?
                """, (
                    now.isoformat(),
                    new_end.isoformat(),
                    total,
                    now.isoformat(),
                    user_id
                ))

                continue

            # считаем дельту
            last_total = traffic["last_total_bytes"]

            delta = total - last_total

            if delta < 0:
                delta = 0

            new_used = traffic["used_bytes"] + delta

            cursor.execute("""
                UPDATE user_traffic
                SET used_bytes = ?,
                    last_total_bytes = ?,
                    updated_at = ?
                WHERE user_id = ?
            """, (
                new_used,
                total,
                now.isoformat(),
                user_id
            ))

            # превышен лимит
            if new_used >= traffic["traffic_limit"]:

                print(
                    f"🚫 Пользователь {user_id} превысил лимит"
                )

                to_disable.add(user_id)

                cursor.execute("""
                    UPDATE user_traffic
                    SET is_active = 0
                    WHERE user_id = ?
                """, (user_id,))

        conn.commit()
        conn.close()

    # отключаем после закрытия БД
    for user_id in to_disable:
        await disable_user_squad(user_id)
        await notify_traffic_limit(bot, user_id)





# Автопроверка трафика в фоне
async def traffic_worker(bot: Bot):
    while True:
        try:
            await update_traffic(bot)
            print("📊 Трафик обновлён")
        except Exception as e:
            print(f"❌ Ошибка update_traffic: {e}")

        await asyncio.sleep(TRAFFIC_SEC) # (в сек)



# Сброс трафика(при оплате)
async def reset_traffic(user_id: int):
    conn = get_db_connection()
    cursor = conn.cursor()

    now = datetime.utcnow()
    end = now + timedelta(days=30)

    # 🔥 ВАЖНО: берем текущий total из БД
    cursor.execute("""
        SELECT last_total_bytes FROM user_traffic WHERE user_id = ?
    """, (user_id,))
    row = cursor.fetchone()

    last_total = row["last_total_bytes"] if row else 0

    cursor.execute("""
        UPDATE user_traffic
        SET used_bytes = 0,
            last_total_bytes = ?,
            period_start = ?,
            period_end = ?,
            updated_at = ?,
            is_active = 1
        WHERE user_id = ?
    """, (
        last_total,  # сохраняем текущее значение
        now.isoformat(),
        end.isoformat(),
        now.isoformat(),
        user_id
    ))

    conn.commit()
    conn.close()




# Лимит трафика для ноды при создании пользователя заносим в БД
async def init_traffic(user_id: int):
    traffic_limit_bytes = LIMIT_GB * 1024 ** 3 # ГБ
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT 1 FROM user_traffic WHERE user_id = ?", (user_id,))
    if cursor.fetchone():
        conn.close()
        return

    now = datetime.utcnow()
    end = now + timedelta(days=30)

    cursor.execute('''
        INSERT INTO user_traffic (
            user_id, node_id, used_bytes,
            traffic_limit, period_start, period_end,
            last_total_bytes, updated_at
        )
        VALUES (?, ?, 0, ?, ?, ?, 0, ?)
    ''', (
        user_id,
        "LTE_NODE",
        traffic_limit_bytes,
        now.isoformat(),
        end.isoformat(),
        now.isoformat()
    ))

    conn.commit()
    conn.close()





# Отключнние сквады Яндекс при превышении лимита трафика
async def disable_user_squad(user_id: int):
    conn = get_db_connection()
    cursor = conn.cursor()

    # 👉 проверяем статус
    cursor.execute("""
        SELECT uuid, is_active 
        FROM user_traffic 
        JOIN users USING(user_id)
        WHERE user_id = ?
    """, (user_id,))

    row = cursor.fetchone()
    conn.close()

    if not row:
        return

    uuid = row["uuid"]

    user = await remnawave.users.get_user_by_uuid(uuid)

    squads = [str(s.uuid) for s in user.active_internal_squads]


    # ❗ если уже нет ноды — НЕ трогаем
    if SQUAD_ID not in squads:
        return

    new_squads = [s for s in squads if s != SQUAD_ID]

    await remnawave.users.update_user(UpdateUserRequestDto(
        uuid=uuid,
        active_internal_squads=new_squads
    ))

    # 👉 фиксируем в БД
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        UPDATE user_traffic
        SET is_active = 0
        WHERE user_id = ?
    """, (user_id,))

    conn.commit()
    conn.close()

    print(f"🚫 Пользователь {user_id} отключен от Yandex ноды")




# Включение сквады Яндекс при обновлении подписки(если был превышен трафик и она отключалась)
async def enable_user_squad(user_id: int):

    try:
        response = await remnawave.users.get_users_by_telegram_id(
            str(user_id)
        )

        if not response or not response.root:
            print(f"❌ Пользователь {user_id} не найден")
            return False

        user = response.root[0]

        uuid = str(user.uuid)

        active_squads = user.active_internal_squads or []

        squads = []

        for s in active_squads:

            if hasattr(s, "uuid"):
                squads.append(str(s.uuid))

            elif isinstance(s, str):
                squads.append(s)


        if SQUAD_ID not in squads:
            squads.append(SQUAD_ID)

            await remnawave.users.update_user(
                UpdateUserRequestDto(
                    uuid=uuid,
                    active_internal_squads=list(set(squads))
                )
            )

        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute("""
            UPDATE user_traffic
            SET is_active = 1
            WHERE user_id = ?
        """, (user_id,))

        conn.commit()
        conn.close()

        print(f"✅ Squad включен {user_id}")

        return True

    except Exception as e:
        print(f"❌ enable_user_squad error {user_id}: {e}")
        return False



#Уведомление пользователя о скором окончании подписки
async def subscription_notify_worker(bot: Bot):
    while True:
        try:
            print("📨 Проверка подписок...")
            users_response = await remnawave.users.get_all_users()
            users = getattr(users_response, "users", []) or []
            print(f"Всего пользователей: {len(users)}")

            now = datetime.now(timezone.utc)
            matched = 0

            for i, user in enumerate(users):
                try:
                    telegram_id = getattr(user, "telegram_id", None)
                    expire_at = getattr(user, "expire_at", None)
                    status = getattr(user, "status", None)

                    if not telegram_id or not expire_at or status != "ACTIVE":
                        continue

                    # Приводим expire_at к UTC aware
                    if expire_at.tzinfo is None:
                        expire_at = expire_at.replace(tzinfo=timezone.utc)
                    else:
                        expire_at = expire_at.astimezone(timezone.utc)

                    remaining = expire_at - now

                    # Логируем первых 5 подходящих по статусу для отладки
                    if i < 5 or (timedelta(hours=0) < remaining <= timedelta(days=3)):
                        print(f"[DEBUG] tg={telegram_id} status={status} expire={expire_at} remaining={remaining}")

                    if timedelta(0) < remaining <= timedelta(days=2):
                        matched += 1
                        days_left = remaining.days
                        hours_left = remaining.seconds // 3600

                        await bot.send_message(
                            chat_id=int(telegram_id),
                            text=(
                                "⚠️ Ваша подписка скоро закончится\n\n"
                                f"⏳ Осталось: {days_left} дн. {hours_left} ч.\n\n"
                                "Продлите доступ заранее и оставайтесь на связи."
                            )
                        )
                        print(f"📨 Уведомление отправлено → {telegram_id}")

                except Exception as e:
                    print(f"❌ Ошибка по пользователю {getattr(user, 'telegram_id', '?')}: {type(e).__name__}: {e}")

            print(f"✅ Проверка завершена. Подходящих: {matched}")

        except Exception as e:
            print(f"💥 Ошибка воркера: {type(e).__name__}: {e}")

        await asyncio.sleep(86400)


#Уведомление пользователя о лимите LTE-трафика
async def notify_traffic_limit(bot: Bot, user_id: int):
    try:
        await bot.send_message(
            chat_id=user_id,
            text=(
                "⚠️ <b>LTE-трафик исчерпан</b>\n\n"
                "Доступ к LTE временно отключён.\n\n"
                "🔄 Чтобы обновить трафик, продлите подписку.\n"
                "После оплаты лимит LTE будет обновлён.\n"
            ),
            parse_mode="HTML"
        )

        print(f"📨 Уведомление об окончании трафика отправлено {user_id}")

    except Exception as e:
        print(f"❌ Ошибка уведомления о трафике {user_id}: {e}")