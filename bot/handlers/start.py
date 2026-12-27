from __future__ import annotations

from aiogram import F, Router
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from bot.config import Config
from bot.database.db import Database
from bot.handlers.common import get_user_lang, send_main_menu
from bot.keyboards.inline import (
    language_inline_keyboard,
    start_registration_keyboard,
)
from bot.utils.i18n import all_texts, normalize_lang, t

router = Router(name="start")


@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext, db: Database) -> None:
    await state.clear()
    user = message.from_user
    if not user:
        return

    profile = await db.get_profile(user.id)
    if profile:
        await db.touch_user_meta(user.id, user.username, user.first_name or "")
        await send_main_menu(
            message,
            db,
            t(profile.lang, "welcome_back", name=profile.name),
            user_id=user.id,
            lang=profile.lang,
        )
        return

    await message.answer(
        t("kk", "choose_lang"),
        reply_markup=language_inline_keyboard(),
    )


@router.message(Command("lang"))
async def cmd_lang(message: Message) -> None:
    await message.answer(
        t("kk", "choose_lang"),
        reply_markup=language_inline_keyboard(),
    )


@router.callback_query(F.data.startswith("lang:"))
async def cb_choose_lang(
    callback: CallbackQuery,
    state: FSMContext,
    db: Database,
) -> None:
    lang = normalize_lang((callback.data or "").split(":", 1)[1])
    user_id = callback.from_user.id
    profile = await db.get_profile(user_id)

    await callback.answer(t(lang, "lang_changed"))
    if profile:
        await db.update_field(user_id, "lang", lang)
        if callback.message:
            try:
                await callback.message.edit_reply_markup(reply_markup=None)
            except Exception:
                pass
            await send_main_menu(
                callback.message,
                db,
                t(lang, "lang_changed"),
                user_id=user_id,
                lang=lang,
            )
        return

    await state.update_data(lang=lang)
    if callback.message:
        try:
            await callback.message.edit_text(
                t(lang, "welcome_new"),
                parse_mode="HTML",
                reply_markup=start_registration_keyboard(lang=lang),
            )
        except Exception:
            await callback.message.answer(
                t(lang, "welcome_new"),
                parse_mode="HTML",
                reply_markup=start_registration_keyboard(lang=lang),
            )


@router.message(Command("help"))
@router.message(F.text.in_(all_texts("btn_help")))
async def cmd_help(message: Message, state: FSMContext, db: Database) -> None:
    user_id = message.from_user.id if message.from_user else message.chat.id
    lang = await get_user_lang(db, user_id, state)
    await message.answer(t(lang, "rules"), parse_mode="HTML")


@router.callback_query(F.data == "menu:home")
async def cb_home(callback: CallbackQuery, state: FSMContext, db: Database) -> None:
    await state.clear()
    await callback.answer()
    if callback.message:
        lang = await db.get_lang(callback.from_user.id)
        await send_main_menu(
            callback.message,
            db,
            t(lang, "main_menu"),
            user_id=callback.from_user.id,
            lang=lang,
        )


@router.message(Command("stats"))
async def cmd_stats(message: Message, db: Database, config: Config) -> None:
    user = message.from_user
    if not user or user.id not in config.admin_ids:
        return

    lang = await db.get_lang(user.id)
    stats = await db.get_stats()
    await message.answer(t(lang, "stats", **stats), parse_mode="HTML")
