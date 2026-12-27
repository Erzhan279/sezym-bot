from __future__ import annotations

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from bot.utils.i18n import t


def language_inline_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="🇰🇿 Қазақша", callback_data="lang:kk"),
                InlineKeyboardButton(text="🇷🇺 Русский", callback_data="lang:ru"),
            ]
        ]
    )


def profile_actions_keyboard(is_active: bool, lang: str = "kk") -> InlineKeyboardMarkup:
    toggle_text = t(lang, "btn_hide_profile") if is_active else t(lang, "btn_show_profile")
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text=t(lang, "btn_edit_media"), callback_data="edit:media"),
                InlineKeyboardButton(text=t(lang, "btn_edit_bio"), callback_data="edit:bio"),
            ],
            [
                InlineKeyboardButton(text=t(lang, "btn_edit_name"), callback_data="edit:name"),
                InlineKeyboardButton(text=t(lang, "btn_edit_age"), callback_data="edit:age"),
            ],
            [
                InlineKeyboardButton(text=t(lang, "btn_edit_city"), callback_data="edit:city"),
                InlineKeyboardButton(text=t(lang, "btn_edit_looking"), callback_data="edit:looking_for"),
            ],
            [
                InlineKeyboardButton(text=t(lang, "btn_edit_lang"), callback_data="edit:lang"),
            ],
            [InlineKeyboardButton(text=toggle_text, callback_data="profile:toggle_active")],
            [InlineKeyboardButton(text=t(lang, "btn_restart_profile"), callback_data="profile:restart")],
        ]
    )


def report_keyboard(target_user_id: int, lang: str = "kk") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=t(lang, "btn_report"),
                    callback_data=f"report:{target_user_id}",
                )
            ]
        ]
    )


def incoming_like_keyboard(from_user_id: int, lang: str = "kk") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=t(lang, "btn_inlike_accept"),
                    callback_data=f"inlike:accept:{from_user_id}",
                ),
                InlineKeyboardButton(
                    text=t(lang, "btn_inlike_skip"),
                    callback_data=f"inlike:skip:{from_user_id}",
                ),
            ],
            [
                InlineKeyboardButton(
                    text=t(lang, "btn_report"),
                    callback_data=f"report:{from_user_id}",
                ),
            ],
        ]
    )


def empty_feed_keyboard(lang: str = "kk") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=t(lang, "btn_reset_skips"),
                    callback_data="feed:reset_skips",
                )
            ],
            [
                InlineKeyboardButton(
                    text=t(lang, "btn_home"),
                    callback_data="menu:home",
                )
            ],
        ]
    )


def match_open_profile_keyboard(
    user_id: int,
    username: str | None,
    lang: str = "kk",
) -> InlineKeyboardMarkup:
    url = f"https://t.me/{username}" if username else f"tg://user?id={user_id}"
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=t(lang, "btn_write_msg"), url=url)]
        ]
    )


def start_registration_keyboard(lang: str = "kk") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=t(lang, "btn_start_reg"),
                    callback_data="profile:restart",
                )
            ]
        ]
    )


def incoming_like_notify_keyboard(lang: str = "kk") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=t(lang, "btn_view_likes"),
                    callback_data="likes:open",
                )
            ]
        ]
    )
