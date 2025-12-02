import json

DATA_FILE = "user_data.json"


def load_data():
    """
    Загружаем данные из файла.
    Всегда возвращаем словарь вида:
    {
        "users": {
            "<user_id>": {
                "favorite_genre": "...",
                "favorite_movie": "...",
                "preferences": "..."
            }
        }
    }
    """
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as file:
            data = json.load(file)

        if not isinstance(data, dict):
            return {"users": {}}

        if "users" not in data or not isinstance(data["users"], dict):
            data["users"] = {}

        return data

    except (FileNotFoundError, json.JSONDecodeError):
        return {"users": {}}


def save_data(data):
    """
    Сохраняем словарь в файл.
    """
    with open(DATA_FILE, "w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=4)


def save_user_preferences(user_id, favorite_genre, favorite_movie, preferences):
    """
    Сохраняем (либо обновляем) предпочтения пользователя.
    """
    data = load_data()

    if "users" not in data or not isinstance(data["users"], dict):
        data["users"] = {}

    data["users"][str(user_id)] = {
        "favorite_genre": favorite_genre,
        "favorite_movie": favorite_movie,
        "preferences": preferences,
    }

    save_data(data)
