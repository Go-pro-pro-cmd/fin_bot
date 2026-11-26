import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
import datetime, time
from datetime import timedelta
from db_finans import (down_spend, id_zapis, reg, my_spends, workers_names_list,
                        worker_spends, reg_chek, take_summ, take_last_name_TG)
from photo import save_photo
import os
from telebot import apihelper

import os
from dotenv import load_dotenv
load_dotenv()

# Основной бот
bot = telebot.TeleBot(str(os.getenv("TG_TOKEN")))


# Словарь для хранения состояний пользователей
user_states_money = {}
user_states_comment = {}
user_states_photo = {}
global user_states_reg
user_states_reg = {}
user_states_workers = {}
user_states_summ_money = {}
user_comment_money = {}
# all_users_id = [1651442458, 5680120051, 349976626, 488372479]


admis_id = [ 349976626 ]
main_admin = 5680120051


# Функции для обработки данных
try:

    # Обнуление переменных статуса
    def user_states_rest_func(user_id):
        user_states_money[user_id] = None
        user_states_comment[user_id] = None
        user_states_photo[user_id] = None
        user_states_reg[user_id] = None
        user_states_workers[user_id] = None
        user_states_summ_money[user_id] = None

    # MENU
    def menu(user_id):
        user_states_rest_func(user_id)
        # Создаем инлайн-клавиатуру
        keyboard = InlineKeyboardMarkup()
        
        keyboard.row(
            InlineKeyboardButton('Мои траты', callback_data=('my_spends')),
            InlineKeyboardButton('Внести траты', callback_data=('send_spends'))
        )
        
        # Отправляем сообщение с кнопкой
        bot.send_message(
            user_id,
            "Добрый день. Вас приветствует бот по сохранению трат \n\nВыберите один из представленных ниже вариантов:",
            reply_markup=keyboard
        )

    # ОТпроавляет exel файл при запросе на пользователя
    def send_exel_file(file_name, user_id, last_name, days):
        bot.send_document(user_id, document=open(file_name, 'rb'), caption=f"Траты {last_name} за {days} дней")
        remove_exel(file_name)

    # Удаление excel файла
    def remove_exel(file_n):
        if os.path.exists(file_n):
            os.remove(file_n)

    # Изменение статуса для принятия данных
    def user_states_comment_def(user_id):
        user_states_comment[user_id] = 'waiting_for_message'

    # Изменение статуса для принятия данных
    def user_states_photo_def(user_id):
        user_states_photo[user_id] = 'waiting_for_message'

    # Проверяет аднные на повтор
    def chek_again_info(user_id, info):
        if user_comment_money.get(user_id) != None:   
            if user_comment_money[user_id][0] == info and user_comment_money[user_id][1] > datetime.datetime.now():
                return False
            else: 
                return True
        else:
                return True
         



    # Спрашивает верны ли введённые данные о тратах
    def show_saved_message(chat_id, comment, money, file): 
        money_str = str(money)
        info = comment+money_str
        chek_info_1 = None
        try:
            chek_info_1 = chek_again_info(str(chat_id), info)
        except Exception as er:
            print(er)

        if chek_info_1 == False:
            bot.send_message(chat_id, "Данные введены повторно. Если это не ошибка, отправте из заново с любым изменением")
            menu(chat_id)
            return
        else:

        
            user_comment_money[str(chat_id)] =  [info, datetime.datetime.now() + timedelta(minutes=6)]



            keyboard = InlineKeyboardMarkup()
            keyboard.row(
                InlineKeyboardButton('Всё верно ✅', callback_data=('true_chek_save')),
                InlineKeyboardButton('Есть ошибка ❌', callback_data=('false_chek_save'))
            )
            
            bot.send_message(
                    chat_id,
                    f"""Проверьте ВНИМЕТЕЛЬНО на правильность введённые данные\n\nСохранённая сумма: {money}\nСохранённый комментарий: {comment} """,
                    reply_markup=keyboard)
            
            return
    
    #file = open("error_logs.txt", "w", encoding='utf-8')
    def error_logs(username, user_id, er, comnd):
        
        with open("error_logs.txt", "a", encoding='utf-8') as file:
            user_id = str(user_id)
            file.write(f"\n{datetime.datetime.now()} Ошибка у @{username} id {user_id} команда {comnd} текст ошибки: {er}")
            

except Exception as er:
    print('Ошибок быть не должно но мало ли. Чекай ниже:')
    print(er)

#==========================================================================================================================================================================================================================================
# Команды 

# Команда /start
@bot.message_handler(commands=['start'])
def start_command(message):
    user_id = message.from_user.id
    username = message.from_user.username

    user_states_rest_func(user_id)

    keyboard = InlineKeyboardMarkup()    
    keyboard.row(
        InlineKeyboardButton('Мои траты', callback_data=('my_spends')),
        InlineKeyboardButton('Внести траты', callback_data=('send_spends'))
    )

    try:
        reg_prov = reg_chek(user_id)
        if reg_prov == None:
            bot.send_message(user_id, "Пройдите регестрацию по команде /reg для доступа к боту")
        else:
             bot.send_message(
        message.chat.id,
        "Добрый день. Вас приветствует бот по сохранению трат \n\nВыберите один из представленных ниже вариантов:",
        reply_markup=keyboard
    )
    except Exception as er:
            bot.send_message(user_id, 'Произошла ошибка при получении данных о вас. Попробуйте снова, если не получится напишите @georgy_banka')
            bot.send_message(main_admin, f'Произошла ошибка при получении данных о регистрации команда /start у @{username}\nТекст Ошибки: {er}')
            print(f'{datetime.datetime.now()} Ошибка у @{username} текст ошибки: {er}') 
            error_logs(username, user_id, er, '/start')

    
    
    # Отправляем сообщение с кнопкой
    # bot.send_message(
    #     message.chat.id,
    #     "Добрый день. Вас приветствует бот по сохранению трат \n\nВыберите один из представленных ниже вариантов:",
    #     reply_markup=keyboard
    # )


# Отправляет список работников с id
@bot.message_handler(commands=['workers'])
def workers_list(message):
    user_id = message.from_user.id
    username = message.from_user.username
    if user_id in admis_id:
        try:
         
            workers = workers_names_list()
            workers = '\n'.join(map(str, workers))
            workers = workers.replace('(', '')
            workers = workers.replace(')', '')
            workers = workers.replace("'", '')
            workers = workers.replace(',', '')
            workers = workers.replace(' ', '  ')
            bot.send_message(user_id, workers)
        except Exception as er:
                bot.send_message(user_id, 'Произошла ошибка при получении списка работников. Попробуйте снова, если не получится напишите @georgy_banka')
                bot.send_message(main_admin, f'Произошла ошибка при получении списка работников у @{username}\nТекст Ошибки: {er}')
                print(f'{datetime.datetime.now()} Ошибка у @{username} текст ошибки: {er}') 
                error_logs(username, user_id, er, '/workers')
    else:
        bot.send_message(user_id, 'У вас нет доступа к это информации. Вы можете запросить его у @georgy_banka или @Vadimbest83')

    
# Даёт возможность получить информацию о работника, выписку
@bot.message_handler(commands=['get_worker'])
def get_worker(message):
    user_id = message.from_user.id
    username = message.from_user.username

    user_states_rest_func(user_id)

    global user_states_workers
    user_states_workers[user_id] = 'waiting_for_message'
    
    if user_id in admis_id:
                try:
                    workers = workers_names_list()
                    workers = '\n'.join(map(str, workers))
                    workers = workers.replace('(', '')
                    workers = workers.replace(')', '')
                    workers = workers.replace("'", '')
                    workers = workers.replace(',', '')
                    workers = workers.replace(' ', '  ')
                except Exception as er:
                    bot.send_message(user_id, 'Произошла ошибка при получении информации о работике. Попробуйте снова, если не получится напишите @georgy_banka')
                    bot.send_message(main_admin, f'Произошла ошибка при получении информации о работике у @{username}\nТекст Ошибки: {er}')
                    print(f'{datetime.datetime.now()} Ошибка у @{username} текст ошибки: {er}')
                    error_logs(username, user_id, er, '/get_worker')
                    workers = 'Рабочих ещё нет или произошла ошибка'

                bot.send_message(user_id, workers)
                bot.send_message(user_id, 'Введите id работника а через пробел колличество дней за который срок нужна выписка')

    else:
        bot.send_message(user_id, 'У вас нет доступа к это информации. Вы можете запросить его у @georgy_banka или @Vadimbest83')

                
@bot.message_handler(commands=['menu'])
def menu_span(message):
    user_id = message.from_user.id
    username = message.from_user.username


    user_states_rest_func(user_id)
    try:
        menu(user_id)
    except Exception as er:
            bot.send_message(user_id, 'Произошла ошибка при входе в меню. Попробуйте снова, если не получится напишите @georgy_banka')
            bot.send_message(main_admin, f'Произошла ошибка при входе в меню у @{username}\nТекст Ошибки: {er}')
            print(f'{datetime.datetime.now()} Ошибка у @{username} текст ошибки: {er}')
            error_logs(username, user_id, er, '/menu')


@bot.message_handler(commands=['get_worker_sum'])
def get_worker_sum(message):
    user_id = message.from_user.id
    username = message.from_user.username
    
    if user_id in admis_id:
                try:
                    user_states_summ_money[user_id] = 'waiting_for_message'
                    workers = workers_names_list()
                    workers = '\n'.join(map(str, workers))
                    workers = workers.replace('(', '')
                    workers = workers.replace(')', '')
                    workers = workers.replace("'", '')
                    workers = workers.replace(',', '')
                    workers = workers.replace(' ', '  ')
                except Exception as er:
                    bot.send_message(user_id, 'Произошла ошибка при получении информации о работике. Попробуйте снова, если не получится напишите @georgy_banka')
                    bot.send_message(main_admin, f'Произошла ошибка при получении информации о работике у @{username}\nТекст Ошибки: {er}')
                    print(f'{datetime.datetime.now()} Ошибка у @{username} текст ошибки: {er}')
                    error_logs(username, user_id, er, '/get_worker')
                    workers = 'Рабочих ещё нет или произошла ошибка'

                bot.send_message(user_id, workers)
                bot.send_message(user_id, 'Введите id работника а через пробел колличество дней за который срок нужна сумма')

    else:
        bot.send_message(user_id, 'У вас нет доступа к это информации. Вы можете запросить его у @georgy_banka или @Vadimbest83')


# Команда /reg
@bot.message_handler(commands=['reg'])
def reg_command(message):
    user_id = message.from_user.id
    username = message.from_user.username
    user_states_rest_func(user_id)
    try:
        user_chek_reg = reg_chek(user_id)
        if user_chek_reg == None:
            user_states_reg[user_id] = 'waiting_for_message'
            bot.send_message(user_id, 'Введите черз пробел введите: фамилия имя отчество ')
        else:
            bot.send_message(user_id, "Вы уже зарегестрировались")
            menu(user_id)
    except Exception as er:
        bot.send_message(user_id, 'Произошла ошибка при получении информации о вашей регистрации. Попробуйте снова, если не получится напишите @georgy_banka')
        bot.send_message(main_admin, f'Произошла ошибка при получении информации о регистрации команда /reg @{username}\nТекст Ошибки: {er}')
        print(f'{datetime.datetime.now()} Ошибка у @{username} текст ошибки: {er}')
        error_logs(username, user_id, er, '/reg')
    
    
#==============================================================================================================================================================================================================================================
# Нажата кнопка

# Нажата кнопка получить данные. Вылетает соо с промежутками времени
@bot.callback_query_handler(func=lambda call: call.data == 'my_spends')
def handle_button_click(call):
    user_id = call.from_user.id
    keyboard = InlineKeyboardMarkup()
    
    keyboard.add(InlineKeyboardButton('За последние 30 дней', callback_data=('my_spends_month')))
    keyboard.add(InlineKeyboardButton('Ваш период', callback_data=('my_spends_my_time'))   )
    keyboard.add( InlineKeyboardButton('Сумма за ваш период', callback_data=('summ_my_time')))
    keyboard.add(InlineKeyboardButton('Меню', callback_data=('menu')))

    bot.send_message(user_id, 'Пожалуйста, выберите один из вариантов:', reply_markup=keyboard)

# Кнопка меню
@bot.callback_query_handler(func=lambda call: call.data == 'menu')
def handle_button_click(call):
    user_id = call.from_user.id
    user_states_rest_func(user_id)
    menu(user_id)

# За месяц
@bot.callback_query_handler(func=lambda call: call.data == 'my_spends_month')
def handle_button_click(call):
    user_id = call.from_user.id
    try:
        my_spends(user_id, 30)
        file_name = f'spends_{user_id}.xlsx'
        bot.send_document(user_id, document=open(file_name, 'rb'), caption='Ваши траты за последние 30 дней')
        remove_exel(file_name)
    except Exception as er:
        bot.send_message(user_id, "Произошла ошибка. Попробуйте снова, после напишите @georgy_banka")
        print(user_id, er)

# За год
@bot.callback_query_handler(func=lambda call: call.data == 'my_spends_my_time')
def handle_button_click(call):
    user_id = call.from_user.id
    try:
        user_states_workers[user_id] = "waiting_for_message"
        bot.send_message(user_id, "Введите ниже без пробелов колличество дней, за которые нужна информация: ")
    except Exception as er:
        bot.send_message(user_id, "Произошла ошибка. Попробуйте снова, после напишите @georgy_banka")
        print(user_id, er)

   

# За всё время
@bot.callback_query_handler(func=lambda call: call.data == 'summ_my_time')
def handle_button_click(call):
    user_id = call.from_user.id
    try:
        user_states_summ_money[user_id] = 'waiting_for_message'
        bot.send_message(user_id, "Ниже отправьте колличество дней за которое хотите узнать сумму трат: ")
    except Exception as er:
        bot.send_message(user_id, "Произошла ошибка. Попробуйте снова, после напишите @georgy_banka")
        print(user_id, er)


# Нажата кнопка Внести траты
@bot.callback_query_handler(func=lambda call: call.data == 'send_spends')
def handle_button_click(call):
    user_id = call.from_user.id
    user_states_money[user_id] = 'waiting_for_message'
    bot.send_message(
        call.message.chat.id,
        "Пожалуйста, введите потраченную сумму без копеек:"
    )
    bot.answer_callback_query(call.id)

# данные ввели правильно
@bot.callback_query_handler(func=lambda call: call.data == 'true_chek_save')
def handle_button_click(call):
    user_id = call.message.chat.id
    user_name = call.message.chat.username
    try:
        # Отправка в БД
        send_time = str(datetime.datetime.now())
        send_time = send_time.replace(' ', '$')
        send_time = send_time.replace('.', ',')
        send_time = send_time.replace(':', '№')
        if downloaded_file != None:
            last_name = take_last_name_TG(user_id)
            file_way = save_photo(downloaded_file, last_name, send_time)
        else:
            file_way = None
        id_zap = id_zapis()
        
        id_zap = int(id_zap)
        id_zap += 1
        
        down_spend(id_zap, user_message_comment, user_message_money, user_id, file_way, send_time)

        bot.send_message(user_id,"Отлично, ваш ответ сохранён в базу!")
        
    except Exception as e:
        bot.send_message(user_id, "Ошибка сохранения в базу данных. Попробуйте снова, после напишите @georgy_banka")
        bot.send_message(5680120051,f"Ошибка сохранение в БД у @{user_name} {e}" )
        print(datetime.datetime.now(), "Ошибка у", user_name, e)
        error_logs(user_name, user_id, e, 'ошибка на этапе сохранения тарт')
    bot.answer_callback_query(call.id)
    menu(user_id)

# Данные о тратах ввели неправильно
@bot.callback_query_handler(func=lambda call: call.data == 'false_chek_save')
def handle_button_click(call):
    bot.send_message(call.message.chat.id,"Введите всё заново!")
    bot.send_message(call.message.chat.id,"Пожалуйста, введите потраченную сумму (вводить только числа):")
    user_id = call.from_user.id
    user_states_money[user_id] = 'waiting_for_message'
    bot.answer_callback_query(call.id)


# Фото нет идет к функции на проверку данных на правиьность 
@bot.callback_query_handler(func=lambda call: call.data == 'photo_false')
def handle_button_click(call):
    user_id = call.message.chat.id
    global downloaded_file
    user_states_photo[user_id] = None
    downloaded_file = None
    try:
        show_saved_message(user_id, user_message_comment, user_message_money, downloaded_file)
    except Exception as er:
        print(er)

#===============================================================================================================================================================================================================================================
# Принимает все сообщения пользователя 

@bot.message_handler(func=lambda message: True)
def handle_user_message(message):
    user_id = message.from_user.id
    username = message.from_user.username
    global user_states_reg



    # Получение суммы трат
    if user_states_summ_money.get(user_id) == 'waiting_for_message':
        if user_id in admis_id:
                try:
                    message_worker_sum_org = str(message.text)
                    message_worker_sum = message_worker_sum_org.split()
                    summ = take_summ(int(message_worker_sum[0]), 'admin', int(message_worker_sum[1]))
                    if summ == None:
                        summ = 0
                    bot.send_message(user_id, f"Потратили {summ} за {int(message_worker_sum[1])} дней")
                except Exception as er:
                    bot.send_message(user_id, "Произошла ошибка. Попробуйте снова, после напишите @georgy_banka")

                    print(datetime.datetime.now(), er, user_id, 'user_states_summ_money')

        else:
            try:
                days = int(message.text)
                sum = take_summ(user_id, 'user', days)
                if sum == None:
                    sum = 0
                bot.send_message(user_id, f"Вы потратили {sum} за {days} дней")
            except Exception as er:
                    bot.send_message(user_id, "Произошла ошибка. Попробуйте снова, после напишите @georgy_banka")

                    print(datetime.datetime.now(), er, user_id, 'user_states_summ_money')
                



    # Получение работника по id или получение трат самого работника
    if user_states_workers.get(user_id) == 'waiting_for_message':
        user_states_workers[user_id] = None
        try:

            if user_id in admis_id:
                message_worker_org = str(message.text)
                message_worker = message_worker_org.split()
                ret_my_spends = worker_spends(int(message_worker[0]), int(message_worker[1]), user_id)
               
                send_exel_file(ret_my_spends[0], ret_my_spends[1], ret_my_spends[2], ret_my_spends[3])
            else:
                
                my_spends(user_id, int(message.text))
                file_name = f'spends_{user_id}.xlsx'
                bot.send_document(user_id, document=open(file_name, 'rb'), caption=f"Ваши траты за последние {int(message.text)} дней")
                remove_exel(file_name)
                


        except Exception as er:
            bot.send_message(user_id, 'Произошла ошибка при получении информации о работике. Попробуйте снова, если не получится напишите @georgy_banka')
            bot.send_message(main_admin, f'Произошла ошибка при получении информации о работике у @{username}\nТекст Ошибки: {er}')
            print(f'{datetime.datetime.now()} Ошибка у @{username} текст ошибки: {er}')
            error_logs(username, user_id, er, '/get_worker Ввели id работника для полшучения выписки')


    # Обработка регистрации, принимает ФИО
    if user_states_reg.get(user_id) == 'waiting_for_message':
        global user_message_reg
        try:
           
            user_message_reg = str(message.text)
            user_message_reg = user_message_reg.split()
            last_name = user_message_reg[0]
            first_name = user_message_reg[1]
            patronymic_name = user_message_reg[2]
            reg(user_id, first_name, last_name, patronymic_name)
            user_states_reg[user_id] = None
            bot.send_message(user_id, 'Вы успешно зарегестрировались. Удачного пользования!')
        except Exception as er:
            bot.send_message(user_id, 'Произошла ошибка при регистрации. Попробуйте снова, если не получится напишите @georgy_banka')
            bot.send_message(main_admin, f'Произошла ошибка при регистрации у @{username}\nТекст Ошибки: {er}')
            print(f'{datetime.datetime.now()} Ошибка у @{username} текст ошибки: {er}')
            error_logs(username, user_id, er, '/reg приняли ФИО')


    # Мани сохран и дальше 
    if user_states_money.get(user_id) == 'waiting_for_message':
        global user_message_money
        try:
            user_message_money = int(message.text)
        except:
            bot.send_message(message.chat.id, "Неверый формат сообщения, попробуйте снова (кроме цифр ничего вводить нельзя! Всё остельное можете написать в комментарии)")
            user_states_money[user_id] = 'waiting_for_message'
            return
  
        # Сбрасываем состояние пользователя
        user_states_money[user_id] = None
        
        bot.send_message(
            message.chat.id,
        "Пожалуйста, введите комментарий:"
         )
        
        user_states_comment_def(user_id)
        return 
                
    # Коммент сохран и дальше + кнопки на фото
    if user_states_comment.get(user_id) == 'waiting_for_message':
        # Сохраняем текст сообщения в переменную
        global user_message_comment
        user_message_comment = message.text
        # Сбрасываем состояние пользователя
        user_states_comment[user_id] = None
        
       
        user_states_photo_def(user_id)
        but =  InlineKeyboardMarkup()
        but.row(InlineKeyboardButton("Нет фото ❌", callback_data="photo_false"))
        bot.send_message(
            message.chat.id, 
        "Если есть фото, отправьте его ниже. Если нет, нажмите на кнопку", reply_markup=but)
        return


#==========================================================================================================================================================================================================================================
# Обрабатывает фото, оно сохранено на жёсткий диск. Идет к функции на проверку данных на правиьность 

@bot.message_handler(content_types=['photo'])
def handle_photo(message):
    user_id = message.from_user.id
    if user_states_photo.get(user_id) == 'waiting_for_message':
        file_id = message.photo[-1].file_id
        file_info = bot.get_file(file_id)
        global downloaded_file
        downloaded_file = bot.download_file(file_info.file_path)

       
        show_saved_message(message.chat.id, user_message_comment, user_message_money, downloaded_file)
        user_states_photo[user_id] = None


#==========================================================================================================================================================================================================================================

def main_def():
    if __name__ == "__main__":
        print(f"Бот запущен, время: {datetime.datetime.now()}")
        apihelper.proxy = {'http': 'socks5://127.0.0.1:10808', 'https': 'socks5://127.0.0.1:10808'}

        bot.polling(none_stop=True)
        # bot.infinity_polling(timeout=25, long_polling_timeout = 5)
        
# def work():
main_def()
                        
# def work_2():
     
#     try:
#         work()
#     except Exception as er: 
#         print(datetime.datetime.now(), ' --Error-- ', er )
#         work_2()
# work_2()
