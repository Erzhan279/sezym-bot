from __future__ import annotations

from aiogram.types import KeyboardButton, ReplyKeyboardMarkup

from bot.utils.i18n import t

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

POPULAR_CITIES_KK = [
    ["Алматы", "Астана", "Шымкент"],
    ["Қарағанды", "Ақтөбе", "Атырау"],
    ["Тараз", "Павлодар", "Өскемен"],
    ["Семей", "Ақтау", "Орал"],
    ["Қостанай", "Қызылорда", "Петропавл"],
    ["Түркістан", "Талдықорған", "Көкшетау"],
    ["Жезқазған", "Қонаев", "Теміртау"],
    ["Екібастұз", "Рудный", "Жаңаөзен"],
    ["Балқаш", "Сәтбаев", "Кентау"],
    ["Құлсары", "Байқоңыр", "Қаскелең"],
    ["Талғар", "Есік", "Шу"],
    ["Арыс", "Ақсу", "Степногорск"],
]

POPULAR_CITIES_RU = [
    ["Алматы", "Астана", "Шымкент"],
    ["Караганда", "Актобе", "Атырау"],
    ["Тараз", "Павлодар", "Усть-Каменогорск"],
    ["Семей", "Актау", "Уральск"],
    ["Костанай", "Кызылорда", "Петропавловск"],
    ["Туркестан", "Талдыкорган", "Кокшетау"],
    ["Жезказган", "Конаев", "Темиртау"],
    ["Экибастуз", "Рудный", "Жанаозен"],
    ["Балхаш", "Сатпаев", "Кентау"],
    ["Кульсары", "Байконур", "Каскелен"],
    ["Талгар", "Есик", "Шу"],
    ["Арысь", "Аксу", "Степногорск"],
]

POPULAR_CITIES = POPULAR_CITIES_KK


def main_menu_keyboard(incoming_likes_count: int = 0, lang: str = "kk") -> ReplyKeyboardMarkup:
    base_likes = t(lang, "btn_likes")
    likes_label = (
        f"{base_likes} ({incoming_likes_count})"
        if incoming_likes_count > 0
        else base_likes
    )
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=t(lang, "btn_browse"))],
            [KeyboardButton(text=likes_label), KeyboardButton(text=t(lang, "btn_matches"))],
            [KeyboardButton(text=t(lang, "btn_my_profile")), KeyboardButton(text=t(lang, "btn_help"))],
        ],
        resize_keyboard=True,
    )


def gender_keyboard(lang: str = "kk") -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(text=t(lang, "btn_gender_male")),
                KeyboardButton(text=t(lang, "btn_gender_female")),
            ]
        ],
        resize_keyboard=True,
        one_time_keyboard=True,
    )


def looking_for_keyboard(lang: str = "kk") -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(text=t(lang, "btn_looking_female")),
                KeyboardButton(text=t(lang, "btn_looking_male")),
            ],
            [KeyboardButton(text=t(lang, "btn_looking_any"))],
        ],
        resize_keyboard=True,
        one_time_keyboard=True,
    )


def city_keyboard(lang: str = "kk") -> ReplyKeyboardMarkup:
    cities = POPULAR_CITIES_RU if lang == "ru" else POPULAR_CITIES_KK
    rows = [
        [KeyboardButton(text=city) for city in row]
        for row in cities
    ]
    rows.append([KeyboardButton(text=t(lang, "btn_cancel"))])
    return ReplyKeyboardMarkup(keyboard=rows, resize_keyboard=True)


def skip_or_cancel_keyboard(lang: str = "kk") -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=t(lang, "btn_skip"))],
            [KeyboardButton(text=t(lang, "btn_cancel"))],
        ],
        resize_keyboard=True,
    )


def cancel_keyboard(lang: str = "kk") -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=t(lang, "btn_cancel"))]],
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


def use_telegram_name_keyboard(first_name: str | None, lang: str = "kk") -> ReplyKeyboardMarkup:
    rows = []
    if first_name and first_name.strip():
        rows.append([KeyboardButton(text=first_name.strip()[:40])])
    rows.append([KeyboardButton(text=t(lang, "btn_cancel"))])
    return ReplyKeyboardMarkup(keyboard=rows, resize_keyboard=True, one_time_keyboard=True)
