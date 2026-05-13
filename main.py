import telebot
from telebot import types
import datetime
import os
import time

# --- НАСТРОЙКА ДАННЫХ ---
# Токен, полученный от @BotFather
TOKEN = "ййййййййййййй"
# Создаем объект бота для взаимодействия с API Telegram
bot = telebot.TeleBot(TOKEN)
# Имя файла, в котором будут храниться наши записи
DATA_FILE = "expenses.txt"

# Список категорий для трат (можно легко дополнить)
CATEGORIES = ["Еда", "Транспорт", "Развлечения", "Другое"]

# --- ЛОГИКА РАБОТЫ С ФАЙЛОМ ---

def save_to_file(category, amount):
    """Функция для записи новой траты в текстовый файл."""
    # Получаем текущую дату и время в читаемом формате
    date = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    # Открываем файл в режиме 'a' (append) — добавление в конец файла
    # encoding='utf-8' нужен, чтобы корректно отображался русский язык
    with open(DATA_FILE, "a", encoding="utf-8") as f:
        f.write(f"{date} | {category} | {amount}\n")

# --- ОБРАБОТКА КОМАНД И КНОПОК ---

@bot.message_handler(commands=['start'])
def start(message):
    """Обработка команды /start — создание главного меню."""
    # Создаем клавиатуру с кнопками внизу экрана
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    btn1 = types.KeyboardButton("Добавить расход")
    btn2 = types.KeyboardButton("Статистика")
    markup.add(btn1, btn2)
    # Отправляем приветствие и прикрепляем кнопки
    bot.send_message(message.chat.id, "Привет! Я помогу тебе вести учет финансов.", reply_markup=markup)

@bot.message_handler(content_types=['text'])
def handle_text(message):
    """Главный обработчик текстовых сообщений из меню."""
    if message.text == "Добавить расход":
        bot.send_message(message.chat.id, "Введите сумму расхода (только число):")
        # register_next_step_handler говорит боту: "Жди следующее сообщение и отправь его в get_amount"
        bot.register_next_step_handler(message, get_amount)
    
    elif message.text == "Статистика":
        # Вызываем функцию подсчета данных
        show_stats(message)

def get_amount(message):
    """Этап получения суммы от пользователя."""
    # Проверяем, что пользователь ввел именно цифры
    if not message.text.isdigit():
        bot.send_message(message.chat.id, "Ошибка! Пожалуйста, введите число цифрами.")
        return
    
    amount = message.text
    # Создаем Inline-кнопки (под сообщением) для выбора категории
    markup = types.InlineKeyboardMarkup()
    for cat in CATEGORIES:
        # В callback_data зашиваем и категорию, и сумму, чтобы не потерять их
        button = types.InlineKeyboardButton(cat, callback_data=f"{cat}:{amount}")
        markup.add(button)
    
    bot.send_message(message.chat.id, f"Вы ввели {amount}. Выберите категорию:", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: True)
def callback_inline(call):
    """Обработчик нажатий на Inline-кнопки категорий."""
    # Разрезаем строку из callback_data обратно на Категорию и Сумму
    category, amount = call.data.split(":")
    # Сохраняем данные в файл
    save_to_file(category, amount)
    
    # Редактируем старое сообщение, чтобы подтвердить запись
    bot.edit_message_text(chat_id=call.message.chat.id, 
                          message_id=call.message.message_id, 
                          text=f"✅ Записано: {amount} руб. в категорию '{category}'")

def show_stats(message):
    """Чтение файла, расчет и вывод детальной статистики."""
    # Проверяем, существует ли файл вообще
    if not os.path.exists(DATA_FILE):
        bot.send_message(message.chat.id, "📊 Данных пока нет. Начните добавлять расходы!")
        return

    category_totals = {} # Словарь для хранения сумм по категориям
    total_sum = 0        # Переменная для общего итога

    # Читаем файл построчно
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        for line in f:
            parts = line.split("|")
            # Если в строке есть все три части (дата, категория, сумма)
            if len(parts) == 3:
                category = parts[1].strip()
                amount = int(parts[2].strip())
                
                total_sum += amount
                # Добавляем сумму к соответствующей категории в словаре
                category_totals[category] = category_totals.get(category, 0) + amount

    # Формируем текст отчета с использованием Markdown
    report = "📊 *Ваша статистика расходов:*\n\n"
    for cat, sum_val in category_totals.items():
        report += f"• {cat}: {sum_val} руб.\n"
    
    report += f"\n💰 *Итого: {total_sum} руб.*"
    
    bot.send_message(message.chat.id, report, parse_mode="Markdown")

# --- ЗАПУСК С БЕСКОНЕЧНЫМ ПЕРЕПОДКЛЮЧЕНИЕМ ---

if __name__ == "__main__":
    # Используем бесконечный цикл для попыток соединения
    while True:
        try:
            print("Попытка подключения к серверам Telegram...")
            # get_me() — это проверочный запрос к API. Если он прошел, значит связь есть.
            bot_info = bot.get_me()
            print(f"Готово! Бот @{bot_info.username} успешно запущен через VPN.")
            
            # Запускаем постоянный опрос серверов
            # none_stop=True заставляет бота игнорировать мелкие ошибки сети
            bot.polling(none_stop=True)
            
        except Exception as e:
            # Если возникла ошибка (например, не включен VPN или нет интернета)
            print(f"Ошибка соединения: {e}")
            print("Повторная попытка через 5 секунд...")
            # Ждем 5 секунд перед следующей попыткой, чтобы не спамить запросами
            time.sleep(5)