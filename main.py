import requests
import telebot
from telebot import TeleBot
from telebot.types import KeyboardButton, ReplyKeyboardMarkup

from users_data import load_data, save_user_preferences

BOT_TOKEN = "8542372849:AAHVtJVYWEafIpH5xIyvnRXUA32zk5i8LPU"
POISKKINO_API_TOKEN = "WGRPYQE-REXMZW7-HGBJJ2N-VWQ2DPJ"
API_SEARCH_URL = "https://api.poiskkino.dev/v1.4/movie/search"
API_MOVIE_URL = "https://api.poiskkino.dev/v1.4/movie"
STATE_WAITING_FOR_GENRE = 1
STATE_WAITING_FOR_MOVIE = 2
STATE_WAITING_FOR_ADDITIONAL = 3
user_states = {}
bot = TeleBot(BOT_TOKEN)


@bot.message_handler(commands=["start"])
def start_command(message):
    """
    Обработчик команды /start.
    """
    markup = create_main_menu()
    bot.send_message(
        message.chat.id,
        "👋 Добро пожаловать! Я ваш бот для подбора фильмов. Выберите команду из меню ниже:",
        reply_markup=markup,
    )
    print("Ответил на /start")


@bot.message_handler(commands=["help"])
def info_command(message):
    info_text = (
        "Я бот, созданный для помощи в выборе фильмов. 🎬\n\n"
        "Основные функции:\n"
        "- Рекомендации по жанрам\n"
        "- Описание фильмов\n"
        "- Помощь в выборе, что посмотреть сегодня.\n\n"
        "Используйте кнопки внизу или команды:\n"
        "/set_preferences — установить ваши предпочтения\n"
        "/recommend_movie — подобрать фильм по вашим интересам\n"
    )
    bot.send_message(message.chat.id, info_text)
    print("Ответил на /help")


@bot.message_handler(commands=["set_preferences"])
def set_preferences_command(message):
    bot.send_message(
        message.chat.id,
        "📝 Давайте заполним ваши предпочтения! Какой ваш любимый жанр? 🎭",
    )
    user_states[message.chat.id] = STATE_WAITING_FOR_GENRE


@bot.message_handler(func=lambda message: message.chat.id in user_states)
def handle_preferences(message):
    """
    Пошаговое заполнение предпочтений.
    """
    state = user_states.get(message.chat.id)

    try:
        if state == STATE_WAITING_FOR_GENRE:
            favorite_genre = message.text.strip().lower()

            bot.send_message(message.chat.id, "Какой ваш любимый фильм? 🎥")
            user_states[message.chat.id] = {
                "state": STATE_WAITING_FOR_MOVIE,
                "favorite_genre": favorite_genre,
            }

        elif isinstance(state, dict) and state.get("state") == STATE_WAITING_FOR_MOVIE:
            favorite_movie = message.text.strip().lower()

            bot.send_message(
                message.chat.id,
                "Есть ли дополнительные пожелания? Например, актеры, эпоха или что-то другое. 📝",
            )
            user_states[message.chat.id] = {
                "state": STATE_WAITING_FOR_ADDITIONAL,
                "favorite_genre": state["favorite_genre"],
                "favorite_movie": favorite_movie,
            }

        elif (
            isinstance(state, dict)
            and state.get("state") == STATE_WAITING_FOR_ADDITIONAL
        ):
            favorite_genre = state["favorite_genre"]
            favorite_movie = state["favorite_movie"]
            preferences = message.text.strip().lower()

            save_user_preferences(
                message.chat.id, favorite_genre, favorite_movie, preferences
            )
            bot.send_message(
                message.chat.id,
                "✅ Ваши предпочтения сохранены! Спасибо, что заполнили их. 🎉",
            )
            del user_states[message.chat.id]

        else:
            del user_states[message.chat.id]
            bot.send_message(
                message.chat.id,
                "⚠️ Что-то пошло не так с состоянием. Попробуйте снова командой /set_preferences.",
            )

    except Exception as e:
        bot.send_message(
            message.chat.id,
            "⚠️ Произошла ошибка при обработке вашего ввода. Попробуйте еще раз. "
            "Если ошибка повторяется, обратитесь к администратору.",
        )
        print(f"Error in handle_preferences: {e}")


@bot.message_handler(commands=["recommend_movie"])
def recommend_movie(message):
    """
    Подбор фильмов по сохранённым предпочтениям пользователя.
    Использует PoiskKino API: GET https://api.poiskkino.dev/v1.4/movie
    с параметрами rating.kp и genres.name.
    """
    data = load_data()
    user_id = message.chat.id

    users_dict = data.get("users", {})

    user_data = users_dict.get(str(user_id))
    if not user_data:
        bot.send_message(
            message.chat.id,
            "У вас пока нет сохранённых предпочтений.\n"
            "Сначала заполните их командой /set_preferences 🙂",
        )
        return

    film_genre = user_data.get("favorite_genre")
    if not film_genre:
        bot.send_message(
            message.chat.id,
            "В ваших настройках не найден жанр. Заполните предпочтения заново командой /set_preferences.",
        )
        return

    headers = {"X-API-KEY": POISKKINO_API_TOKEN}
    params = {
        "page": 1,
        "limit": 10,
        "rating.kp": "7-10",
        "genres.name": film_genre,
    }

    try:
        response = requests.get(
            API_MOVIE_URL,
            headers=headers,
            params=params,
            timeout=10,
        )
    except requests.RequestException as e:
        bot.send_message(
            message.chat.id,
            "⚠️ Не удалось связаться с сервисом PoiskKino. Попробуйте позже.",
        )
        print(f"Request error: {e}")
        return

    if response.status_code != 200:
        bot.send_message(
            message.chat.id,
            f"⚠️ Ошибка при запросе к PoiskKino: код {response.status_code}",
        )
        print(f"PoiskKino status code: {response.status_code}, body: {response.text}")
        return

    try:
        resp_data = response.json()
    except ValueError as e:
        bot.send_message(
            message.chat.id,
            "⚠️ Не удалось прочитать ответ от PoiskKino.",
        )
        print(f"JSON parse error: {e}, body: {response.text}")
        return
    docs = resp_data.get("docs", [])
    if not docs:
        bot.send_message(
            message.chat.id,
            "😔 По вашему жанру сейчас не найдено подходящих фильмов. Попробуйте другой жанр.",
        )
        return
    film_blocks = []
    for film in docs:
        name = film.get("name") or "Без названия"
        year = film.get("year") or "Неизвестен"
        rating_kp = film.get("rating", {}).get("kp") or "—"
        description = film.get("description") or "Описание отсутствует"
        genres_list = (
            ", ".join(genre.get("name", "") for genre in film.get("genres", []))
            or "Не указаны"
        )
        countries_list = (
            ", ".join(country.get("name", "") for country in film.get("countries", []))
            or "Не указаны"
        )
        block = (
            f"{name}\n"
            f"📅 Год: {year}\n"
            f"🌟 Рейтинг: {rating_kp}\n"
            f"📖 Описание: {description}\n"
            f"🎭 Жанр: {genres_list}\n"
            f"🌎 Страна: {countries_list}\n\n"
        )
        film_blocks.append(block)
    MAX_MSG_LEN = 4000
    current_chunk = ""
    for block in film_blocks:
        if len(current_chunk) + len(block) > MAX_MSG_LEN:
            bot.send_message(message.chat.id, current_chunk)
            current_chunk = block
        else:
            current_chunk += block
    if current_chunk:
        bot.send_message(message.chat.id, current_chunk)


@bot.message_handler(func=lambda message: message.text == "🎬 Подобрать фильм")
def recommend_movie_button(message):
    """
    Обработчик кнопки "🎬 Подобрать фильм".
    """
    recommend_movie(message)


@bot.message_handler(func=lambda message: message.text == "📋 Список команд")
def help_button(message):
    """
    Обработчик кнопки "📋 Список команд".
    """
    info_command(message)


@bot.message_handler(func=lambda message: message.text == "⚙️ Установить интересы")
def set_preferences_button(message):
    """
    Обработчик кнопки "⚙️ Установить интересы".
    """
    set_preferences_command(message)


def create_main_menu():
    """
    Создает главное меню с кнопками.
    """
    markup = ReplyKeyboardMarkup(resize_keyboard=True, one_time_keyboard=False)
    btn1 = KeyboardButton("📋 Список команд")
    btn2 = KeyboardButton("🎬 Подобрать фильм")
    btn3 = KeyboardButton("⚙️ Установить интересы")
    markup.add(btn1, btn2, btn3)
    return markup


if __name__ == "__main__":
    bot.polling()
