from __future__ import annotations

from aiogram import F, Router
from aiogram.filters import StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from bot.database.db import Database
from bot.handlers.common import send_main_menu
from bot.keyboards.inline import (
    language_inline_keyboard,
    profile_actions_keyboard,
    start_registration_keyboard,
)
from bot.keyboards.reply import (
    cancel_keyboard,
    city_keyboard,
    looking_for_keyboard,
    skip_or_cancel_keyboard,
)
from bot.states.profile import EditProfileState
from bot.utils.formatters import format_profile_caption, send_profile_card
from bot.utils.i18n import all_texts, t

router = Router(name="profile")

LOOKING_MAP = {
    "👨 Ұлдарды": "male",
    "👨 Парней": "male",
    "👩 Қыздарды": "female",
    "👩 Девушек": "female",
    "✨ Бәрін": "any",
    "✨ Всех": "any",
}


async def show_my_profile(target: Message, db: Database, user_id: int) -> None:
    profile = await db.get_profile(user_id)
    if not profile:
        lang = await db.get_lang(user_id)
        await target.answer(
            t(lang, "no_profile"),
            reply_markup=start_registration_keyboard(lang=lang),
        )
        return

    await send_profile_card(
        target,
        profile,
        caption=format_profile_caption(profile, include_status=True, lang=profile.lang),
        reply_markup=profile_actions_keyboard(profile.is_active, lang=profile.lang),
        lang=profile.lang,
    )


@router.message(F.text.in_(all_texts("btn_my_profile")))
async def my_profile_btn(message: Message, state: FSMContext, db: Database) -> None:
    await state.clear()
    if message.from_user:
        await show_my_profile(message, db, message.from_user.id)


@router.callback_query(F.data == "profile:toggle_active")
async def cb_toggle_active(callback: CallbackQuery, db: Database) -> None:
    user_id = callback.from_user.id
    profile = await db.get_profile(user_id)
    if not profile:
        lang = await db.get_lang(user_id)
        await callback.answer(t(lang, "profile_not_found"), show_alert=True)
        return

    new_status = not profile.is_active
    await db.update_field(user_id, "is_active", new_status)
    updated = await db.get_profile(user_id)
    lang = updated.lang if updated else profile.lang
    msg = t(lang, "profile_activated" if new_status else "profile_hidden")
    await callback.answer(msg, show_alert=True)
    if callback.message and updated:
        try:
            await callback.message.edit_caption(
                caption=format_profile_caption(updated, include_status=True, lang=lang),
                parse_mode="HTML",
                reply_markup=profile_actions_keyboard(updated.is_active, lang=lang),
            )
        except Exception:
            await show_my_profile(callback.message, db, user_id)


@router.callback_query(F.data.startswith("edit:"))
async def cb_start_edit(
    callback: CallbackQuery,
    state: FSMContext,
    db: Database,
) -> None:
    field = (callback.data or "").split(":", 1)[1]
    lang = await db.get_lang(callback.from_user.id)
    await callback.answer()
    if not callback.message:
        return

    if field == "lang":
        await callback.message.answer(
            t(lang, "choose_lang"),
            reply_markup=language_inline_keyboard(),
        )
        return

    prompts = {
        "name": (EditProfileState.name, t(lang, "edit_name_prompt"), cancel_keyboard(lang=lang)),
        "age": (EditProfileState.age, t(lang, "edit_age_prompt"), cancel_keyboard(lang=lang)),
        "city": (EditProfileState.city, t(lang, "edit_city_prompt"), city_keyboard(lang=lang)),
        "bio": (EditProfileState.bio, t(lang, "edit_bio_prompt"), skip_or_cancel_keyboard(lang=lang)),
        "media": (EditProfileState.media, t(lang, "edit_media_prompt"), cancel_keyboard(lang=lang)),
        "looking_for": (EditProfileState.looking_for, t(lang, "edit_looking_prompt"), looking_for_keyboard(lang=lang)),
    }
    entry = prompts.get(field)
    if not entry:
        return

    next_state, text, kb = entry
    await state.set_state(next_state)
    await callback.message.answer(text, reply_markup=kb)


@router.message(F.text.in_(all_texts("btn_cancel")), StateFilter(EditProfileState))
async def cancel_edit(message: Message, state: FSMContext, db: Database) -> None:
    user_id = message.from_user.id if message.from_user else message.chat.id
    lang = await db.get_lang(user_id)
    await state.clear()
    await send_main_menu(message, db, t(lang, "edit_cancelled"), user_id=user_id, lang=lang)


@router.message(EditProfileState.name)
async def edit_name(message: Message, state: FSMContext, db: Database) -> None:
    user_id = message.from_user.id
    lang = await db.get_lang(user_id)
    name = (message.text or "").strip()
    if len(name) < 2 or len(name) > 40:
        await message.answer(t(lang, "err_name"))
        return
    await db.update_field(user_id, "name", name)
    await state.clear()
    await send_main_menu(message, db, t(lang, "edit_name_done"), user_id=user_id, lang=lang)
    await show_my_profile(message, db, user_id)


@router.message(EditProfileState.age)
async def edit_age(message: Message, state: FSMContext, db: Database) -> None:
    user_id = message.from_user.id
    lang = await db.get_lang(user_id)
    raw = (message.text or "").strip()
    if not raw.isdigit() or not (16 <= int(raw) <= 99):
        await message.answer(t(lang, "err_age_range"))
        return
    await db.update_field(user_id, "age", int(raw))
    await state.clear()
    await send_main_menu(message, db, t(lang, "edit_age_done"), user_id=user_id, lang=lang)
    await show_my_profile(message, db, user_id)


@router.message(EditProfileState.city)
async def edit_city(message: Message, state: FSMContext, db: Database) -> None:
    user_id = message.from_user.id
    lang = await db.get_lang(user_id)
    city = (message.text or "").strip()
    if len(city) < 2 or len(city) > 50:
        await message.answer(t(lang, "err_city"))
        return
    await db.update_field(user_id, "city", city)
    await state.clear()
    await send_main_menu(message, db, t(lang, "edit_city_done"), user_id=user_id, lang=lang)
    await show_my_profile(message, db, user_id)


@router.message(EditProfileState.bio)
async def edit_bio(message: Message, state: FSMContext, db: Database) -> None:
    user_id = message.from_user.id
    lang = await db.get_lang(user_id)
    text = (message.text or "").strip()
    if text in all_texts("btn_skip"):
        bio = ""
    elif len(text) > 500:
        await message.answer(t(lang, "err_bio"))
        return
    else:
        bio = text
    await db.update_field(user_id, "bio", bio)
    await state.clear()
    await send_main_menu(message, db, t(lang, "edit_bio_done"), user_id=user_id, lang=lang)
    await show_my_profile(message, db, user_id)


@router.message(EditProfileState.looking_for)
async def edit_looking_for(message: Message, state: FSMContext, db: Database) -> None:
    user_id = message.from_user.id
    lang = await db.get_lang(user_id)
    value = LOOKING_MAP.get((message.text or "").strip())
    if not value:
        await message.answer(
            t(lang, "pick_button"),
            reply_markup=looking_for_keyboard(lang=lang),
        )
        return
    await db.update_field(user_id, "looking_for", value)
    await state.clear()
    await send_main_menu(message, db, t(lang, "edit_looking_done"), user_id=user_id, lang=lang)
    await show_my_profile(message, db, user_id)


@router.message(EditProfileState.media)
async def edit_media(message: Message, state: FSMContext, db: Database) -> None:
    user_id = message.from_user.id
    lang = await db.get_lang(user_id)
    if message.photo:
        media_type = "photo"
        file_id = message.photo[-1].file_id
    elif message.video:
        if message.video.duration and message.video.duration > 30:
            await message.answer(t(lang, "err_video_len"))
            return
        media_type = "video"
        file_id = message.video.file_id
    else:
        await message.answer(t(lang, "err_media"))
        return

    await db.update_media(user_id, media_type, file_id)
    await state.clear()
    await send_main_menu(message, db, t(lang, "edit_media_done"), user_id=user_id, lang=lang)
    await show_my_profile(message, db, user_id)
