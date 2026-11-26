import pandas
import csv
import time, datetime
from datetime import date
import psycopg2
import os
from dotenv import load_dotenv
load_dotenv()

#connection = sqlite3.connect('main_db.db')


connection = psycopg2.connect(
        host = os.getenv("DB_host"),
        user = os.getenv("DB_user"),
        password = os.getenv("DB_password"),
        database = os.getenv("DB_database"))


def create_table():
    connection.autocommit = True
    with connection.cursor() as cursor:
            cursor.execute("""CREATE TABLE  IF NOT EXISTS spends(
                           id_zapis INT PRIMARY KEY, 
                           my_user_id INT NOT NULL,
                           send_time_date_bd VARCHAR(128) NOT NULL, 
                           send_time_date_user VARCHAR(128) NOT NULL, 
                           date_form DATE NOT NULL,
                           money BIGINT NOT NULL, 
                           comment VARCHAR(256) NOT NULL, 
                           files VARCHAR(128) )""")
    
    with connection.cursor() as cursor:
        cursor.execute("""CREATE TABLE IF NOT EXISTS users (
                            user_id BIGINT NOT NULL, 
                            my_user_id INT NOT NULL PRIMARY KEY,
                            first_name VARCHAR(128), 
                            last_name VARCHAR(128),
                             patronymic_name VARCHAR(128))""")
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS user_links (
                user_id INT,
                telegram_user_id BIGINT,
                vk_user_id BIGINT,
                max_user_id BIGINT,
                linked_at TIMESTAMP DEFAULT NOW()
            );
        """)     
        
 
create_table()

def take_last_name_TG(user_id):
        with connection.cursor() as cursor:
                cursor.execute("SELECT last_name FROM users WHERE user_id = %s", (int(user_id),))
                last_name = cursor.fetchone()
                return last_name[0]
        
def take_last_name_VK(user_id):
        with connection.cursor() as cursor:
                cursor.execute("SELECT telegram_user_id FROM user_links WHERE user_id = %s", (int(user_id),))
                user_id = cursor.fetchone()

                cursor.execute("SELECT last_name FROM users WHERE user_id = %s", (int(user_id),))
                last_name = cursor.fetchone()
               
                return last_name[0]
      

def link_telegram_to_vk(telegram_user_id, vk_user_id):
    """Привязывает VK ID к существующему Telegram ID."""
    with connection.cursor() as cursor:
        # Проверяем, существует ли Telegram ID в users
        cursor.execute("SELECT my_user_id FROM users WHERE user_id = %s", (telegram_user_id,))
        if not cursor.fetchone():
            return False  # Telegram-пользователь не зарегистрирован
        # Добавляем связь
        cursor.execute(
            "INSERT INTO user_links (telegram_user_id, vk_user_id) VALUES (%s, %s) ON CONFLICT (telegram_user_id) DO UPDATE SET vk_user_id = %s",
            (telegram_user_id, vk_user_id, vk_user_id)
        )
    connection.commit()
    return True

def my_spends_by_my_user(my_user_id, days):
    """Получить траты по внутреннему ID пользователя, возвращает путь к Excel-файлу."""
    with connection.cursor() as cursor:
        date_form = date.today()
        cursor.execute(f"""SELECT id_zapis, comment, money, send_time_date_user 
                           FROM spends WHERE my_user_id = {my_user_id} 
                           AND date_form > '{date_form}'::date - {days}""")
        spends = cursor.fetchall()
        column_names = ['id записи', 'Комментарий', 'Сумма', 'Дата ввода данных']
        tabl = pandas.DataFrame(spends, columns=column_names)
        file_name = f'spends_{my_user_id}.xlsx'
        tabl.to_excel(file_name, index=False)
    return file_name

def take_my_user_id_VK(vk_user_id):
      with connection.cursor() as cursor:
        cursor.execute("SELECT telegram_user_id FROM user_links WHERE vk_user_id = %s", (int(vk_user_id),))
        user_id =  cursor.fetchone()
        return user_id[0]
        # cursor.execute("SELECT my_user_id FROM users WHERE user_id = %s", (user_id,))
        # my_user_id = cursor.fetchone()
        # return my_user_id[0]




def get_vk_id_by_my_user(my_user_id):
    """Получает VK ID по внутреннему my_user_id."""
    with connection.cursor() as cursor:
        cursor.execute("""
            SELECT l.vk_user_id FROM user_links l
            JOIN users u ON u.user_id = l.telegram_user_id
            WHERE u.my_user_id = %s
        """, (my_user_id,))
        result = cursor.fetchone()
        return result[0] if result else None  

def find_telegram_user_by_fio(last_name, first_name, patronymic_name):
    """Ищет пользователя по фамилии, имени, отчеству. Возвращает user_id (Telegram ID) или None."""
    with connection.cursor() as cursor:
        cursor.execute("""
            SELECT user_id FROM users
            WHERE last_name = %s AND first_name = %s AND patronymic_name = %s
        """, (last_name, first_name, patronymic_name))
        result = cursor.fetchone()
        return result[0] if result else None

def link_vk_to_telegram(vk_user_id, telegram_user_id):
    """Привязывает VK ID к существующему Telegram ID."""
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                "INSERT INTO user_links (telegram_user_id, vk_user_id) VALUES (%s, %s) ",
                (telegram_user_id, vk_user_id)
            )
        connection.commit()
        return True
    except Exception as e:
        print(f"Ошибка привязки: {e}")
        return False
    
def get_my_user_id_by_vk(vk_user_id):
    with connection.cursor() as cursor:
        cursor.execute("""
            SELECT u.my_user_id FROM users u
            JOIN user_links l ON u.user_id = l.telegram_user_id
            WHERE l.vk_user_id = %s
        """, (vk_user_id,))
        row = cursor.fetchone()
        return row[0] if row else None
    
def is_vk_linked(vk_user_id):
    return get_my_user_id_by_vk(vk_user_id) is not None

def take_summ(user_id, method, days):
        if method == 'user':
              my_user_id = reg_chek(user_id)
              with connection.cursor() as cursor:
                        date_form = date.today()
                        cursor.execute(f""" SELECT SUM(money) FROM spends WHERE my_user_id = {my_user_id[0]} AND date_form > '{date_form}'::date - {days} """)
                        summ = cursor.fetchone()
                        return summ[0]
        elif method == 'admin':
               with connection.cursor() as cursor:
                        date_form = date.today()
                        cursor.execute(f""" SELECT SUM(money) FROM spends WHERE my_user_id = {user_id} AND date_form > '{date_form}'::date - {days} """)
                        summ = cursor.fetchone()
                        return summ[0]
               

              


# Проверка регистрации
def reg_chek(user_id):
        connection.autocommit = True
        with connection.cursor() as cursor:
              cursor.execute(f""" SELECT my_user_id FROM users WHERE user_id = {user_id}""")
              reg_chek_last = cursor.fetchone()

        return  reg_chek_last       

# Регистрация
def reg(user_id, first_name, last_name, patronymic_name):
       connection.autocommit = True
       with connection.cursor() as cursor:

                cursor.execute(f""" SELECT  MAX(my_user_id) 
                           FROM users""")
                my_user_id = cursor.fetchone()
                print(my_user_id)
                if my_user_id[0] == None:
                        my_user_id = 0
                else:
                        my_user_id = my_user_id[0] + 1 
                cursor.execute(f""" INSERT INTO users (user_id, my_user_id, first_name, last_name, patronymic_name)
                             VALUES({user_id}, {my_user_id}, '{first_name}', '{last_name}', '{patronymic_name}')""")

# Возвращает работников с id списком 
# Переделать в выдачу exel файла              
def workers_names_list():
        workers_names = None
        connection.autocommit = True
        with connection.cursor() as cursor:
               cursor.execute(f""" SELECT  my_user_id, first_name, last_name FROM users""")
               workers_names = cursor.fetchall()
               print(workers_names)
        return workers_names

# Внести трату
def down_spend(id_zapis, comment, money, user_id, file, send_time):
    
    connection.autocommit = True
    time_user = datetime.datetime.now()
    date_form = date.today()
    with connection.cursor() as cursor:
            cursor.execute(f""" SELECT my_user_id FROM users WHERE user_id = {user_id}""")
            my_user_id = cursor.fetchone()


            cursor.execute(f""" INSERT INTO spends(id_zapis, my_user_id, comment, money, send_time_date_bd, send_time_date_user, date_form, files)
                           VALUES({id_zapis}, {my_user_id[0]}, '{comment}', {money}, '{send_time}', '{time_user}', '{date_form}','{file}')""")   
    return 0


def id_zapis():
    connection.autocommit = True
    with connection.cursor() as cursor:
                cursor.execute(f""" SELECT  MAX(id_zapis) 
                                FROM spends""")
                global id_zap
                id_zap = cursor.fetchone() 
                if id_zap[0] == None:
                       return 0
                else:
                       return id_zap[0] 
            


def worker_spends(my_user_id, days, user_id):
    connection.autocommit = True
    with connection.cursor() as cursor:
            cursor.execute(f""" SELECT first_name FROM users WHERE my_user_id = {my_user_id}""")
            last_name = cursor.fetchone()

            date_form = date.today()
            cursor.execute(f""" SELECT id_zapis, comment, money, send_time_date_user, files FROM spends WHERE my_user_id = {my_user_id} AND date_form > '{date_form}'::date - {days} """)
            global spends
            spends = cursor.fetchall()
            column_names = ['id записи', 'Комментарий', 'Сумма', 'Дата ввода данных', 'Путь к файлу']

            tabl = pandas.DataFrame(spends, columns=column_names)
            file_name = f'spends_{last_name}.xlsx'
             
            tabl.to_excel(file_name, index=False)

            ret = [file_name, user_id, last_name[0], days]
    return ret

def my_spends_for_VK(my_user_id, days):
        connection.autocommit = True
        with connection.cursor() as cursor:

            date_form = date.today()
            cursor.execute(f""" SELECT id_zapis, comment, money, send_time_date_user FROM spends WHERE my_user_id = {my_user_id} AND date_form > '{date_form}'::date - {days} """)
            global spends
            spends = cursor.fetchall()
            column_names = ['id записи', 'Комментарий', 'Сумма', 'Дата ввода данных']

            tabl = pandas.DataFrame(spends, columns=column_names)
            file_name = f'copy/spends_{my_user_id}.xlsx'
             
            tabl.to_excel(file_name, index=False)
            # with open(file_name, 'rb') as f:
            #         global byte_array
            #         byte_array = f.read()
        return file_name
      

def my_spends(user_id, days):
    connection.autocommit = True
    with connection.cursor() as cursor:
            
            cursor.execute(f""" SELECT my_user_id FROM users WHERE user_id = {user_id}""")
            my_user_id = cursor.fetchone()


            date_form = date.today()
            cursor.execute(f""" SELECT id_zapis, comment, money, send_time_date_user FROM spends WHERE my_user_id = {my_user_id[0]} AND date_form > '{date_form}'::date - {days} """)
            global spends
            spends = cursor.fetchall()
            column_names = ['id записи', 'Комментарий', 'Сумма', 'Дата ввода данных']

            tabl = pandas.DataFrame(spends, columns=column_names)
            file_name = f'spends_{user_id}.xlsx'
             
            tabl.to_excel(file_name, index=False)
            # with open(file_name, 'rb') as f:
            #         global byte_array
            #         byte_array = f.read()
    return 
    
    
    
