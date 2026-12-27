from __future__ import annotations

from aiogram.types import KeyboardButton, ReplyKeyboardMarkup

BTN_BROWSE = "🔥 Анкеталарды қарау"
BTN_MY_PROFILE = "👤 Менің анкетам"
BTN_LIKES = "💌 Лайктар"
BTN_MATCHES = "💕 Жұптарым"
BTN_HELP = "ℹ️ Ережелер"

BTN_GENDER_MALE = "👨 Ұл"
BTN_GENDER_FEMALE = "👩 Қыз"
BTN_LOOKING_MALE = "👨 Ұлдарды"
BTN_LOOKING_FEMALE = "👩 Қыздарды"
BTN_LOOKING_ANY = "✨ Бәрін"

BTN_SKIP = "⏭ Өткізіп жіберу"
BTN_CANCEL = "❌ Бас тарту"

BTN_LIKE = "❤️"
BTN_LIKE_MSG = "💌"
BTN_DISLIKE = "👎"
BTN_SLEEP = "💤"

POPULAR_CITIES = [
    ["Алматы", "Астана"],
    ["Шымкент", "Қарағанды"],
    ["Ақтөбе", "Атырау"],
    ["Тараз", "Павлодар"],
]


def main_menu_keyboard(incoming_likes_count: int = 0) -> ReplyKeyboardMarkup:
    likes_label = (
        f"{BTN_LIKES} ({incoming_likes_count})"
        if incoming_likes_count > 0
        else BTN_LIKES
    )
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=BTN_BROWSE)],
            [KeyboardButton(text=likes_label), KeyboardButton(text=BTN_MATCHES)],
            [KeyboardButton(text=BTN_MY_PROFILE), KeyboardButton(text=BTN_HELP)],
        ],
        resize_keyboard=True,
    )


def gender_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=BTN_GENDER_MALE), KeyboardButton(text=BTN_GENDER_FEMALE)]],
        resize_keyboard=True,
        one_time_keyboard=True,
    )


def looking_for_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=BTN_LOOKING_FEMALE), KeyboardButton(text=BTN_LOOKING_MALE)],
            [KeyboardButton(text=BTN_LOOKING_ANY)],
        ],
        resize_keyboard=True,
        one_time_keyboard=True,
    )


def city_keyboard() -> ReplyKeyboardMarkup:
    rows = [
        [KeyboardButton(text=city) for city in pair]
        for pair in POPULAR_CITIES
    ]
    rows.append([KeyboardButton(text=BTN_CANCEL)])
    return ReplyKeyboardMarkup(keyboard=rows, resize_keyboard=True)


def skip_or_cancel_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=BTN_SKIP)], [KeyboardButton(text=BTN_CANCEL)]],
        resize_keyboard=True,
    )


def cancel_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=BTN_CANCEL)]],
        resize_keyboard=True,
    )


def feed_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(text=BTN_LIKE),
                KeyboardButton(text=BTN_LIKE_MSG),
                KeyboardButton(text=BTN_DISLIKE),
                KeyboardButton(text=BTN_SLEEP),
            ]
        ],
        resize_keyboard=True,
    )


def use_telegram_name_keyboard(first_name: str | None) -> ReplyKeyboardMarkup:
    rows = []
    if first_name and first_name.strip():
        rows.append([KeyboardButton(text=first_name.strip()[:40])])
    rows.append([KeyboardButton(text=BTN_CANCEL)])
    return ReplyKeyboardMarkup(keyboard=rows, resize_keyboard=True, one_time_keyboard=True)
