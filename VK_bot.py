import vk_api
from vk_api.bot_longpoll import VkBotLongPoll, VkBotEventType
from vk_api.keyboard import VkKeyboard, VkKeyboardColor
from vk_api.utils import get_random_id
from vk_api import VkUpload
import datetime
import time
import requests
import os
import sys

# Импорт функций для работы с БД и фото
from db_finans import (
    reg_chek, reg, my_spends, take_summ, workers_names_list, worker_spends,
    get_my_user_id_by_vk, find_telegram_user_by_fio, link_vk_to_telegram,
    is_vk_linked, down_spend, id_zapis, my_spends_for_VK, take_last_name_VK, take_my_user_id_VK
)
from photo import save_photo
from io import BytesIO
from PIL import Image

# ---------- Настройки ----------
# for tests
# VK_TOKEN = 'vk1.a.GnuhVRbzJv8cgDSpTGiBiX9-aft10X4SkeAtAvRXnZk7j51DRp3sYaJIG_hLAKrFkDB61XV9Xfy8JlhramboZmd78goFwWQ0oOupGA7J2po7l9HBh-BGIsvSiuxq2zCKnGw7es3PogBafnTdjhtokmmq1dmHSI7DGenYlQi-F6bcQ8gERNzSVDqJwDIOkRYoyGrWhfuJEdWh66IL9fRNXA'        # Токен сообщества ВК
# GROUP_ID = 237084378

VK_TOKEN = 'vk1.a.uFpS2x2dXDr92vMIyoAIjHX7VxA1m5V8wrgzfm_hG_1DMgxU0c4yrcOy0xBVu3dKc0P912kcbevhtiDWWOQy33J5M1uqplL3mzjGJd1-lyoZrX6hm4zzazZer97kCLu7TkEgBNFJMEtclnXxqmV1s-8zHWWry0unlMw8RasqRmzYxya1DcTgJ30T04XgIU1xHVtCoASpZBnvM7nt7XsqsQ'                   # ID сообщества (без минуса)
GROUP_ID = 239658461
# ---------- Инициализация API ----------
vk_session = vk_api.VkApi(token=VK_TOKEN)
vk = vk_session.get_api()
longpoll = VkBotLongPoll(vk_session, GROUP_ID)
upload = VkUpload(vk_session)

# ID администраторов Telegram (для проверки прав в VK)
ADMIN_TELEGRAM_IDS = [5680120051, 349976626]

# ---------- Словари состояний ----------
user_states_money = {}         # 'waiting_for_amount'
user_states_comment = {}       # 'waiting_for_comment'
user_states_photo = {}         # 'waiting_for_photo'
user_states_workers = {}       # 'waiting_for_days' (для выбора периода)
user_states_summ_money = {}    # 'waiting_for_days' (для суммы)
user_states_reg = {}           # 'waiting_for_fio' (привязка)
user_states_confirmation = {}  # 'waiting_for_confirmation'
user_temp_money = {}           # временная сумма
user_temp_comment = {}         # временный комментарий
user_temp_photo = {}           # временный путь к фото (или None)

# ---------- Вспомогательные функции ----------
def is_admin_vk(vk_user_id):
    """Проверяет, является ли пользователь администратором."""
    # Ищем привязку vk_user_id к одному из админских Telegram ID
    with vk_api.VkApi(token=VK_TOKEN).get_api() as vk_check:
        pass  # не требуется, используем общее соединение
    from db_finans import connection
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT 1 FROM user_links WHERE vk_user_id = %s AND telegram_user_id IN %s",
            (vk_user_id, tuple(ADMIN_TELEGRAM_IDS))
        )
        return cursor.fetchone() is not None

def send_vk_message(peer_id, message, keyboard=None, attachment=None):
    """Отправка сообщения в VK."""
    vk.messages.send(
        peer_id=peer_id,
        message=message,
        random_id=get_random_id(),
        keyboard=keyboard,
        attachment=attachment
    )

def menu_keyboard():
    """Основное меню."""
    kb = VkKeyboard(one_time=False)
    kb.add_button('Мои траты', VkKeyboardColor.PRIMARY)
    kb.add_button('Внести траты', VkKeyboardColor.POSITIVE)
    kb.add_line()
    kb.add_button('/reg', VkKeyboardColor.SECONDARY)  # для привязки
    return kb.get_keyboard()

def reset_user_state(user_id):
    """Сбрасывает все состояния пользователя."""
    for d in [user_states_money, user_states_comment, user_states_photo,
              user_states_workers, user_states_summ_money, user_states_reg,
              user_states_confirmation]:
        d.pop(user_id, None)
    user_temp_money.pop(user_id, None)
    user_temp_comment.pop(user_id, None)
    user_temp_photo.pop(user_id, None)

def download_vk_photo(attachment):
    """Скачивает фото максимального качества и возвращает bytes."""
    if not attachment or attachment[0]['type'] != 'photo':
        return None
    photo = attachment[0]['photo']
    # Выбираем самое большое изображение
    sizes = photo['sizes']
    max_size = max(sizes, key=lambda x: x['width'] * x['height'])
    url = max_size['url']
    response = requests.get(url)
    response.raise_for_status()
    return response.content

# ---------- Обработка сообщений ----------
def process_message(peer_id, vk_user_id, text, attachments):
    # Игнорируем сообщения из бесед (peer_id > 2e9)
    if peer_id > 2000000000:
        return

    # -------------------- Команды /reg (привязка) --------------------
    if text.lower() == '/reg' or text.lower() == '/start' or text.lower() == 'Начать':
        reset_user_state(vk_user_id)
        if is_vk_linked(vk_user_id):
            send_vk_message(peer_id, "✅ Ваш аккаунт уже привязан. Добро пожаловать!", menu_keyboard())
        else:
            user_states_reg[vk_user_id] = 'waiting_for_fio'
            send_vk_message(peer_id, "Для привязки к вашему аккаунту Telegram введите через пробел:\n"
                                    "Фамилия Имя Отчество\n"
                                    "Данные должны полностью совпадать с регистрацией в Telegram-боте (/reg).")
        return

    # Обработка ввода ФИО для привязки
    if user_states_reg.get(vk_user_id) == 'waiting_for_fio':
        user_states_reg.pop(vk_user_id, None)
        parts = text.strip().split()
        if len(parts) != 3:
            send_vk_message(peer_id, "❌ Ошибка. Введите ровно три слова: Фамилия Имя Отчество.")
            user_states_reg[vk_user_id] = 'waiting_for_fio'
            return
        last_name, first_name, patronymic_name = parts
        telegram_id = find_telegram_user_by_fio(last_name, first_name, patronymic_name)
        if telegram_id:
            if link_vk_to_telegram(vk_user_id, telegram_id):
                send_vk_message(peer_id, "🎉 Аккаунт успешно привязан! Теперь вы можете пользоваться ботом.", menu_keyboard())
            else:
                send_vk_message(peer_id, "⚠️ Не удалось привязать. Возможно, Telegram уже привязан к другому VK. Обратитесь к администратору.")
        else:
            send_vk_message(peer_id, "❌ Пользователь с такими ФИО не найден. Сначала зарегистрируйтесь в Telegram-боте командой /reg, затем повторите здесь.")
        return

    # -------------------- Команды администратора --------------------
    if text.lower() == '/workers' and is_admin_vk(vk_user_id):
        reset_user_state(vk_user_id)
        try:
            workers = workers_names_list()
            # workers – список кортежей (my_user_id, first_name, last_name)
            msg_lines = ["ID | Имя Фамилия"]
            for w in workers:
                msg_lines.append(f"{w[0]} | {w[1]} {w[2]}")
            send_vk_message(peer_id, "\n".join(msg_lines))
        except Exception as e:
            send_vk_message(peer_id, f"Ошибка получения списка: {e}")
        return

    if text.lower().startswith('/get_worker ') and is_admin_vk(vk_user_id):
        reset_user_state(vk_user_id)
        parts = text.split()
        if len(parts) != 3:
            send_vk_message(peer_id, "Используйте: /get_worker <ID_работника> <дни>")
            return
        try:
            worker_my_id = int(parts[1])
            days = int(parts[2])
            result = worker_spends(worker_my_id, days, None)  # worker_spends возвращает (file_name, user_id, last_name, days)
            file_name = result[0]
            last_name = result[2]
            doc = upload.document_message(file_name, peer_id=peer_id, title=f"Траты {last_name} за {days} дн.")
            send_vk_message(peer_id, "📄 Выписка готова:")
            os.remove(file_name)
        except Exception as e:
            send_vk_message(peer_id, f"Ошибка: {e}")
        return

    if text.lower().startswith('/get_worker_sum ') and is_admin_vk(vk_user_id):
        reset_user_state(vk_user_id)
        parts = text.split()
        if len(parts) != 3:
            send_vk_message(peer_id, "Используйте: /get_worker_sum <ID_работника> <дни>")
            return
        try:
            worker_my_id = int(parts[1])
            days = int(parts[2])
            total = take_summ(worker_my_id, 'admin', days)
            send_vk_message(peer_id, f"Сумма трат за {days} дн.: {total} руб.")
        except Exception as e:
            send_vk_message(peer_id, f"Ошибка: {e}")
        return

    # -------------------- Основное меню (кнопки) --------------------
    if text == 'Мои траты':
        if not is_vk_linked(vk_user_id):
            send_vk_message(peer_id, "Сначала привяжите аккаунт через /reg")
            return
        reset_user_state(vk_user_id)
        kb = VkKeyboard(one_time=True)
        kb.add_button('За 30 дней', VkKeyboardColor.SECONDARY)
        kb.add_button('Ваш период', VkKeyboardColor.SECONDARY)
        kb.add_button('Сумма за период', VkKeyboardColor.SECONDARY)
        kb.add_button('Назад', VkKeyboardColor.NEGATIVE)
        send_vk_message(peer_id, "Выберите вариант:", kb.get_keyboard())
        return

    if text == 'За 30 дней':
        if not is_vk_linked(vk_user_id):
            send_vk_message(peer_id, "Сначала привяжите аккаунт через /reg")
            return
        my_user_id = get_my_user_id_by_vk(vk_user_id)
        reset_user_state(vk_user_id)
        try:
            file_path = my_spends_for_VK(my_user_id, 30)
            doc = upload.document_message(file_path, peer_id=peer_id,  title="Траты за 30 дней")
            if not os.path.exists(file_path):
                raise FileNotFoundError(f"Файл {file_path} не найден")
        
            # 1) Получаем сервер загрузки для сообщений
            upload_server = vk.docs.getMessagesUploadServer(
                type='doc',
                peer_id=peer_id,
                group_id=GROUP_ID           # передаём ID группы
            )
            # 2) Загружаем файл на сервер
            with open(file_path, 'rb') as f:
                response = requests.post(upload_server['upload_url'], files={'file': f}).json()
            # 3) Сохраняем документ
            saved = vk.docs.save(file=response['file'], title="Траты за 30 дней")
            doc = saved['doc']
            # 4) Формируем attachment и отправляем сообщение
            attachment = f"doc{doc['owner_id']}_{doc['id']}"
            vk.messages.send(
                peer_id=peer_id,
                random_id=get_random_id(),
                message="📄 Ваши траты за последние 30 дней",
                attachment=attachment
            )
            os.remove(file_path)
        except Exception as e:
                send_vk_message(peer_id, f"Ошибка: {e}")
        return

    if text == 'Ваш период':
        if not is_vk_linked(vk_user_id):
            send_vk_message(peer_id, "Сначала привяжите аккаунт через /reg")
            return
        user_states_workers[vk_user_id] = 'waiting_for_days'
        send_vk_message(peer_id, "Введите количество дней:")
        return

    if text == 'Сумма за период':
        if not is_vk_linked(vk_user_id):
            send_vk_message(peer_id, "Сначала привяжите аккаунт через /reg")
            return
        user_states_summ_money[vk_user_id] = 'waiting_for_days'
        send_vk_message(peer_id, "Введите количество дней для расчёта суммы:")
        return

    if text == 'Внести траты':
        if not is_vk_linked(vk_user_id):
            send_vk_message(peer_id, "Сначала привяжите аккаунт через /reg")
            return
        reset_user_state(vk_user_id)
        user_states_money[vk_user_id] = 'waiting_for_amount'
        send_vk_message(peer_id, "Введите потраченную сумму (только число):")
        return

    if text == 'Назад':
        reset_user_state(vk_user_id)
        send_vk_message(peer_id, "Главное меню", menu_keyboard())
        return

    # -------------------- Обработка состояний --------------------
    # 1. Ввод количества дней для своего периода
    if user_states_workers.get(vk_user_id) == 'waiting_for_days':
        print(2)
        user_states_workers.pop(vk_user_id, None)
        if not is_vk_linked(vk_user_id):
            send_vk_message(peer_id, "Привяжите аккаунт через /reg"); return
        my_user_id = get_my_user_id_by_vk(vk_user_id)
        try:
            days = int(text)
            if days <= 0:
                raise ValueError
            file_path = my_spends_for_VK(my_user_id, days)
            doc = upload.document_message(file_path, peer_id=peer_id,  title=f"Траты за {days} дней")
            if not os.path.exists(file_path):
                raise FileNotFoundError(f"Файл {file_path} не найден")
            upload_server = vk.docs.getMessagesUploadServer(
                type='doc',
                peer_id=peer_id,
                group_id=GROUP_ID           # передаём ID группы
            )
          
            with open(file_path, 'rb') as f:
                response = requests.post(upload_server['upload_url'], files={'file': f}).json()
        
            saved = vk.docs.save(file=response['file'], title=f"Траты за {days} дней")
            doc = saved['doc']
        
            attachment = f"doc{doc['owner_id']}_{doc['id']}"
            vk.messages.send(
                peer_id=peer_id,
                random_id=get_random_id(),
                message="📄 Ваши траты за последние 30 дней",
                attachment=attachment
            )
            
            os.remove(file_path)
        except ValueError:
            send_vk_message(peer_id, "Ошибка: введите целое положительное число.")
        return

    # 2. Ввод дней для суммы
    if user_states_summ_money.get(vk_user_id) == 'waiting_for_days':
        user_states_summ_money.pop(vk_user_id, None)
        if not is_vk_linked(vk_user_id):
            send_vk_message(peer_id, "Привяжите аккаунт через /reg"); return
        my_user_id = get_my_user_id_by_vk(vk_user_id)
        try:
            days = int(text)
            if days <= 0:
                raise ValueError
            total = take_summ(my_user_id, 'user', days)
            send_vk_message(peer_id, f"💰 За {days} дней вы потратили: {total} руб.")
        except ValueError:
            send_vk_message(peer_id, "Ошибка: введите целое положительное число.")
        return

    # 3. Ввод суммы траты
    if user_states_money.get(vk_user_id) == 'waiting_for_amount':
        try:
            amount = int(text)
          
            user_temp_money[vk_user_id] = amount
            user_states_money.pop(vk_user_id, None)
            user_states_comment[vk_user_id] = 'waiting_for_comment'
            send_vk_message(peer_id, "Введите комментарий к трате:")
        except ValueError:
            send_vk_message(peer_id, "❌ Сумма должна быть положительным целым числом. Попробуйте снова.")
        return

    # 4. Ввод комментария
    if user_states_comment.get(vk_user_id) == 'waiting_for_comment':
        comment = text
        user_temp_comment[vk_user_id] = comment
        user_states_comment.pop(vk_user_id, None)
        user_states_photo[vk_user_id] = 'waiting_for_photo'
        kb = VkKeyboard(one_time=True)
        kb.add_button('Нет фото', VkKeyboardColor.NEGATIVE)
        send_vk_message(peer_id, "Прикрепите фото чека или нажмите «Нет фото».", kb.get_keyboard())
        return

    # 5. Получение фото (или отказ)
    if user_states_photo.get(vk_user_id) == 'waiting_for_photo':
        if text == 'Нет фото':
            user_temp_photo[vk_user_id] = None
        elif attachments and attachments[0]['type'] == 'photo':
            try:
                img_bytes = download_vk_photo(attachments)
                # Сохраняем во временный файл и получаем путь через save_photo
                send_time = datetime.datetime.now().strftime('%Y-%m-%d$%H№%M№%S')
                last_name = take_last_name_VK(vk_user_id)
                file_path = save_photo(img_bytes, last_name, send_time)  # адаптируем photo.py для приёма bytes
                user_temp_photo[vk_user_id] = file_path
            except Exception as e:
                send_vk_message(peer_id, f"Ошибка загрузки фото: {e}. Попробуйте ещё раз или нажмите «Нет фото».")
                return
        else:
            send_vk_message(peer_id, "Прикрепите фото или нажмите кнопку «Нет фото».")
            return

        # Переходим к подтверждению
        user_states_photo.pop(vk_user_id, None)
        amount = user_temp_money.get(vk_user_id, 0)
        comment = user_temp_comment.get(vk_user_id, '')
        photo_path = user_temp_photo.get(vk_user_id)
        user_states_confirmation[vk_user_id] = 'waiting_for_confirmation'

        msg = f"📋 Проверьте данные:\nСумма: {amount} руб.\nКомментарий: {comment}\nФото: {'есть' if photo_path else 'нет'}"
        kb = VkKeyboard(one_time=True)
        kb.add_button('Всё верно', VkKeyboardColor.POSITIVE)
        kb.add_button('Есть ошибка', VkKeyboardColor.NEGATIVE)
        send_vk_message(peer_id, msg, kb.get_keyboard())
        return

    # 6. Подтверждение сохранения
    if user_states_confirmation.get(vk_user_id) == 'waiting_for_confirmation':
        user_states_confirmation[vk_user_id]  = None
        if text == 'Всё верно':
            if not is_vk_linked(vk_user_id):
                send_vk_message(peer_id, "Привяжите аккаунт через /reg")
                return
            my_user_id = take_my_user_id_VK(vk_user_id)
            amount = user_temp_money.pop(vk_user_id, 0)
            comment = user_temp_comment.pop(vk_user_id, '')
            photo = user_temp_photo.pop(vk_user_id, None)
            try:
                send_time = datetime.datetime.now().strftime('%Y-%m-%d$%H№%M№%S')
                print(3)
                new_id = id_zapis() + 1
                print(2)
                down_spend(new_id, comment, amount, my_user_id, photo, send_time)
                send_vk_message(peer_id, "✅ Трата успешно сохранена!", menu_keyboard())
                if photo and os.path.exists(photo):
                    os.remove(photo)  # если нужно удалить после записи
            except Exception as e:
                send_vk_message(peer_id, f"Ошибка сохранения: {e}")
        else:
            # Ошибка – сброс
            user_temp_money.pop(vk_user_id, None)
            user_temp_comment.pop(vk_user_id, None)
            photo = user_temp_photo.pop(vk_user_id, None)
            if photo and os.path.exists(photo):
                os.remove(photo)
            send_vk_message(peer_id, "Ввод отменён. Начните заново.", menu_keyboard())
        return

    # Если ни одно условие не сработало
    send_vk_message(peer_id, "Неизвестная команда. Используйте кнопки меню.", menu_keyboard())

# ---------- Главный цикл ----------
def main():
    print(f"VK бот запущен в {datetime.datetime.now()}")
    while True:
        try:
            for event in longpoll.listen():
                if event.type == VkBotEventType.MESSAGE_NEW:
                    message = event.object.message
                    peer_id = message['peer_id']
                    vk_user_id = message['from_id']
                    text = message.get('text', '')
                    attachments = message.get('attachments', [])
                    process_message(peer_id, vk_user_id, text, attachments)
        except Exception as e:
            print(f"Ошибка в главном цикле: {e}")
            time.sleep(5)

if __name__ == '__main__':
    # Небольшая адаптация save_photo для работы с bytes, если нужно
    # Можно обернуть, но лучше модифицировать photo.py, чтобы он принимал bytes
    # Здесь для совместимости оставим как есть, предполагая, что photo.py изменён.
    main()