from __future__ import annotations

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup


def profile_actions_keyboard(is_active: bool) -> InlineKeyboardMarkup:
    toggle_text = "😴 Уақытша өшіру" if is_active else "🟢 Қайта қосу"
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="📸 Фото/видео", callback_data="edit:media"),
                InlineKeyboardButton(text="📝 Мәтін (bio)", callback_data="edit:bio"),
            ],
            [
                InlineKeyboardButton(text="👤 Аты", callback_data="edit:name"),
                InlineKeyboardButton(text="🎂 Жасы", callback_data="edit:age"),
            ],
            [
                InlineKeyboardButton(text="📍 Қала", callback_data="edit:city"),
                InlineKeyboardButton(text="💘 Кімді іздеймін", callback_data="edit:looking_for"),
            ],
            [InlineKeyboardButton(text=toggle_text, callback_data="profile:toggle_active")],
            [InlineKeyboardButton(text="♻️ Анкетаны қайта толтыру", callback_data="profile:restart")],
        ]
    )


def report_keyboard(target_user_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="⚠️ Шағымдану",
                    callback_data=f"report:{target_user_id}",
                )
            ]
        ]
    )


def incoming_like_keyboard(from_user_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="❤️ Ұнады", callback_data=f"inlike:accept:{from_user_id}"),
                InlineKeyboardButton(text="👎 Келесі", callback_data=f"inlike:skip:{from_user_id}"),
            ],
            [
                InlineKeyboardButton(text="⚠️ Шағымдану", callback_data=f"report:{from_user_id}"),
            ],
        ]
    )


def empty_feed_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🔄 Өткізіп жібергендерді қайта қарау", callback_data="feed:reset_skips")],
            [InlineKeyboardButton(text="🏠 Басты мәзір", callback_data="menu:home")],
        ]
    )


def match_open_profile_keyboard(user_id: int, username: str | None) -> InlineKeyboardMarkup:
    url = f"https://t.me/{username}" if username else f"tg://user?id={user_id}"
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="💬 Хабарлама жазу", url=url)]
        ]
    )


def start_registration_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="💘 Анкета толтыру", callback_data="profile:restart")]
        ]
    )


def incoming_like_notify_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="👀 Көру", callback_data="likes:open")]
        ]
    )
