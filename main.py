import telebot
from telebot.types import ReplyKeyboardMarkup, KeyboardButton
import os
from datetime import datetime
import re

# ==================== КОНФИГУРАЦИЯ ====================
TOKEN = ""
ADMIN_IDS = ["732445437", "441783777"]  # ID администраторов
SECURITY_ADMIN_IDS = ["732445437", "441783777"]


MAIN_MENU_BUTTONS = ["Скарга на мешканця", "Скарга на працівника", "Пропозиція", "Заявка на роботу", "Інформація"]
VIOLATION_TYPES = ["Розпиття", "Кальян", "Шум", "Наркотики", "Нелегальна особа", "Інше"]


ROOM_NUMBER_PATTERN = r'^[0-9]{1,2}-[0-9]{2}$'
ROOM_NUMBER_FORMAT_EXAMPLE = "X-XX або XX-XX (наприклад, 1-01, 2-10, 12-24)"

# ==================== ИНИЦИАЛИЗАЦИЯ БОТА ====================
bot = telebot.TeleBot(TOKEN)


main_menu = ReplyKeyboardMarkup(resize_keyboard=True)
main_menu.add("Скарга на мешканця", "Скарга на працівника")
main_menu.add("Пропозиція", "Заявка на роботу", "Інформація")


@bot.message_handler(commands=['start'])
def start_message(message):
    welcome_text = ("Вітаю, це телеграм бот від Департаменту Безпеки КПІ. Завдяки ньому ти зможеш:\n"
                    "📌 Поскаржитись на турбуючих вас мешканця гуртожитку;\n"
                    "📌 Поскаржитись на працівників Департаменту Безпеки;\n"
                    "📌 Надати пропозиції щодо роботи;\n"
                    "📌 Подати заявку на роботу у Департаменті Безпеки")
    bot.send_message(message.chat.id, welcome_text, reply_markup=main_menu)


# ==================== ГЛОБАЛЬНЫЕ ПЕРЕМЕННЫЕ ====================
user_data = {}

# ==================== ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ ====================

def is_main_menu_button(message):
    """Проверяет, является ли сообщение кнопкой главного меню"""
    return message.text in MAIN_MENU_BUTTONS

def validate_room_number(room_number):
    """Валидирует формат номера комнаты"""
    return re.match(ROOM_NUMBER_PATTERN, room_number) is not None

def create_violation_keyboard():
    """Создает клавиатуру с типами нарушений"""
    markup = ReplyKeyboardMarkup(resize_keyboard=True)
    markup.add(*VIOLATION_TYPES)
    return markup

def create_no_info_keyboard():
    """Создает клавиатуру с кнопкой 'Немає'"""
    markup = ReplyKeyboardMarkup(resize_keyboard=True)
    markup.add("Немає")
    return markup

def send_report_to_admins(report, admin_ids):
    """Отправляет отчет администраторам"""
    for admin_id in admin_ids:
        bot.send_message(admin_id, report)

def create_report_text(report_type, user_id, **kwargs):
    """Создает текст отчета на основе типа и данных"""
    if report_type == "complaint_neighbor":
        return (f"Коїться правопорушення\n"
                f"Телеграм ID: {user_id}\n"
                f"Гуртожиток: {kwargs['dorm']}\n"
                f"Кімната: {kwargs['room']}\n"
                f"Тип: {kwargs['violation']}\n"
                f"Додаткова інформація: {kwargs['extra']}")
    
    elif report_type == "complaint_security":
        return (f"Скарга на працівників Департаменту Безпеки\n"
                f"Телеграм ID: {user_id}\n"
                f"Кімната: {kwargs['room']}\n"
                f"Гуртожиток: {kwargs['dorm']}\n"
                f"Ім'я та Прізвище працівника: {kwargs['employee']}\n"
                f"Додаткова інформація: {kwargs['extra']}")
    
    elif report_type == "proposal":
        return (f"Пропозиція\n"
                f"Телеграм ID: {user_id}\n"
                f"Текст пропозиції: {kwargs['text']}")

def handle_interruption(message):
    """Обрабатывает прерывание и переходит к новому действию"""
    if message.text == "Скарга на мешканця":
        complaint_neighbor(message)
    elif message.text == "Скарга на працівника":
        complaint_security(message)
    elif message.text == "Пропозиція":
        proposal_handler(message)
    elif message.text == "Заявка на роботу":
        requestforwork(message)
    elif message.text == "Інформація":
        info(message)

# ==================== ОБРАБОТЧИКИ СООБЩЕНИЙ ====================

# ==================== ЖАЛОБЫ НА МЕШКАНЦЕВ ====================
@bot.message_handler(func=lambda message: message.text == "Скарга на мешканця")
def complaint_neighbor(message):
    user_data[message.chat.id] = {}
    bot.send_message(message.chat.id, "Введіть номер гуртожитку:")
    bot.register_next_step_handler(message, get_dorm_number)


def get_dorm_number(message):
    
    if is_main_menu_button(message):
        handle_interruption(message)
        return
    
    user_data[message.chat.id]['dorm'] = message.text
    bot.send_message(message.chat.id, "Введіть номер кімнати у форматі X-XX або XX-XX (наприклад, 1-01, 2-10, 12-24):")
    bot.register_next_step_handler(message, get_room_number)


def get_room_number(message):
    
    if is_main_menu_button(message):
        handle_interruption(message)
        return
    
    if not validate_room_number(message.text):
        bot.send_message(message.chat.id,
                         f"Неправильний формат! Введіть номер кімнати у форматі {ROOM_NUMBER_FORMAT_EXAMPLE}:")
        bot.register_next_step_handler(message, get_room_number)
        return

    user_data[message.chat.id]['room'] = message.text
    markup = create_violation_keyboard()
    bot.send_message(message.chat.id, "Оберіть тип правопорушення:", reply_markup=markup)
    bot.register_next_step_handler(message, get_violation_type)


def get_violation_type(message):
   
    if is_main_menu_button(message):
        handle_interruption(message)
        return
    
    user_data[message.chat.id]['violation'] = message.text
    markup = create_no_info_keyboard()
    bot.send_message(message.chat.id, "Додаткова інформація (або натисніть 'Немає'):", reply_markup=markup)
    bot.register_next_step_handler(message, submit_complaint)


def submit_complaint(message):
   
    if is_main_menu_button(message):
        handle_interruption(message)
        return
    
    user_data[message.chat.id]['extra'] = message.text
    
    
    report = create_report_text("complaint_neighbor", message.chat.id, 
                               dorm=user_data[message.chat.id]['dorm'],
                               room=user_data[message.chat.id]['room'],
                               violation=user_data[message.chat.id]['violation'],
                               extra=user_data[message.chat.id]['extra'])

   
    send_report_to_admins(report, ADMIN_IDS)
    save_report(message.chat.id, "Скарга на мешканця", report)
    bot.send_message(message.chat.id, "Дякуємо! Ваша скарга зареєстрована.", reply_markup=main_menu)
# ==================== ЖАЛОБЫ НА РАБОТНИКОВ ====================
@bot.message_handler(func=lambda message: message.text == "Скарга на працівника")
def complaint_security(message):
    user_data[message.chat.id] = {}
    bot.send_message(message.chat.id, f"Введіть номер кімнати у форматі {ROOM_NUMBER_FORMAT_EXAMPLE}:")
    bot.register_next_step_handler(message, get_room_number_security)


def get_room_number_security(message):
   
    if is_main_menu_button(message):
        handle_interruption(message)
        return
    
    if not validate_room_number(message.text):
        bot.send_message(message.chat.id,
                         f"Неправильний формат! Введіть номер кімнати у форматі {ROOM_NUMBER_FORMAT_EXAMPLE}:")
        bot.register_next_step_handler(message, get_room_number_security)
        return

    user_data[message.chat.id]['room'] = message.text
    bot.send_message(message.chat.id, "Введіть номер вашого гуртожитку:")
    bot.register_next_step_handler(message, get_dorm_number_security)


def get_dorm_number_security(message):
    
    if is_main_menu_button(message):
        handle_interruption(message)
        return
    
    user_data[message.chat.id]['dorm'] = message.text
    bot.send_message(message.chat.id, "Введіть Ім'я та Прізвище працівника:")
    bot.register_next_step_handler(message, get_employee_name)


def get_employee_name(message):
    
    if is_main_menu_button(message):
        handle_interruption(message)
        return
    
    user_data[message.chat.id]['employee'] = message.text
    markup = create_no_info_keyboard()
    bot.send_message(message.chat.id,
                     "Додаткова інформація (або натисніть 'Немає'). Ви також можете надіслати фото чи відео:",
                     reply_markup=markup)
    bot.register_next_step_handler(message, submit_security_complaint)


def submit_security_complaint(message):
    
    if is_main_menu_button(message):
        handle_interruption(message)
        return
    
    user_data[message.chat.id]['extra'] = message.text
    
    
    report = create_report_text("complaint_security", message.chat.id,
                               room=user_data[message.chat.id]['room'],
                               dorm=user_data[message.chat.id]['dorm'],
                               employee=user_data[message.chat.id]['employee'],
                               extra=user_data[message.chat.id]['extra'])

    
    send_report_to_admins(report, SECURITY_ADMIN_IDS)
    save_report(message.chat.id, "Скарга на працівника", report)
    bot.send_message(message.chat.id, "Дякуємо! Ваша скарга зареєстрована.", reply_markup=main_menu)


def save_report(user_id, category, report):
    folder_name = f"reports/{category}/{user_id}"
    os.makedirs(folder_name, exist_ok=True)
    file_name = f"{folder_name}/{datetime.now().strftime('%Y-%m-%d_%H-%M-%S')}.txt"
    with open(file_name, "w", encoding="utf-8") as file:
        file.write(report)


# ==================== ПРЕДЛОЖЕНИЯ ====================
@bot.message_handler(func=lambda message: message.text == "Пропозиція")
def proposal_handler(message):
    user_data[message.chat.id] = {}
    bot.send_message(message.chat.id, "Введіть вашу пропозицію:")
    bot.register_next_step_handler(message, submit_proposal)


def submit_proposal(message):
    
    if is_main_menu_button(message):
        handle_interruption(message)
        return
    
    proposal_text = message.text
    
   
    report = create_report_text("proposal", message.chat.id, text=proposal_text)

    
    send_report_to_admins(report, ADMIN_IDS)
    save_report(message.chat.id, "Пропозиція", report)
    bot.send_message(message.chat.id, "Дякуємо! Ваша пропозиція збережена.", reply_markup=main_menu)

# ==================== ИНФОРМАЦИЯ ====================
@bot.message_handler(func=lambda message: message.text == "Інформація")
def info(message):
    bot.send_message(message.chat.id, "ИНФО")

# ==================== ЗАЯВКИ НА РАБОТУ ====================
@bot.message_handler(func=lambda message: message.text == "Заявка на роботу")
def requestforwork(message):
    bot.send_message(message.chat.id, "https://forms.gle/dDXZbzuU4dqBP6to6")

# ==================== ЗАПУСК БОТА ====================

if __name__ == "__main__":
    bot.polling(none_stop=True)
