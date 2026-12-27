from __future__ import annotations

from aiogram import F, Router
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from bot.database.db import Database
from bot.handlers.common import get_user_lang, send_main_menu
from bot.keyboards.reply import (
    city_keyboard,
    gender_keyboard,
    looking_for_keyboard,
    skip_or_cancel_keyboard,
    use_telegram_name_keyboard,
)
from bot.states.profile import RegistrationState
from bot.utils.formatters import format_profile_caption, send_profile_card
from bot.utils.i18n import all_texts, normalize_lang, t

router = Router(name="registration")

GENDER_MAP = {
    "👨 Ұл": "male",
    "👨 Парень": "male",
    "👩 Қыз": "female",
    "👩 Девушка": "female",
    "ұл": "male",
    "қыз": "female",
    "парень": "male",
    "девушка": "female",
}

LOOKING_MAP = {
    "👨 Ұлдарды": "male",
    "👨 Парней": "male",
    "👩 Қыздарды": "female",
    "👩 Девушек": "female",
    "✨ Бәрін": "any",
    "✨ Всех": "any",
}


async def start_registration(
    target: Message,
    state: FSMContext,
    db: Database,
    user_id: int,
) -> None:
    lang = await get_user_lang(db, user_id, state)
    await state.clear()
    await state.update_data(lang=lang)
    await state.set_state(RegistrationState.gender)
    await target.answer(
        t(lang, "reg_step_gender"),
        reply_markup=gender_keyboard(lang=lang),
    )


@router.callback_query(F.data == "profile:restart")
async def cb_restart_registration(
    callback: CallbackQuery,
    state: FSMContext,
    db: Database,
) -> None:
    await callback.answer()
    if callback.message:
        await start_registration(callback.message, state, db, callback.from_user.id)


@router.message(Command("register"))
async def cmd_register(message: Message, state: FSMContext, db: Database) -> None:
    if message.from_user:
        await start_registration(message, state, db, message.from_user.id)


@router.message(F.text.in_(all_texts("btn_cancel")), StateFilter(RegistrationState))
async def cancel_registration(
    message: Message,
    state: FSMContext,
    db: Database,
) -> None:
    user_id = message.from_user.id if message.from_user else message.chat.id
    lang = await get_user_lang(db, user_id, state)
    await state.clear()
    profile = await db.get_profile(user_id)
    if profile:
        await send_main_menu(
            message,
            db,
            t(lang, "reg_cancelled_has_profile"),
            user_id=user_id,
            lang=lang,
        )
    else:
        await message.answer(t(lang, "reg_cancelled_no_profile"))


@router.message(RegistrationState.gender)
async def reg_gender(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    lang = normalize_lang(data.get("lang"))
    text = (message.text or "").strip()
    gender = GENDER_MAP.get(text) or GENDER_MAP.get(text.lower())
    if not gender:
        await message.answer(
            t(lang, "pick_button"),
            reply_markup=gender_keyboard(lang=lang),
        )
        return

    await state.update_data(gender=gender)
    await state.set_state(RegistrationState.looking_for)
    await message.answer(
        t(lang, "reg_step_looking"),
        reply_markup=looking_for_keyboard(lang=lang),
    )


@router.message(RegistrationState.looking_for)
async def reg_looking_for(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    lang = normalize_lang(data.get("lang"))
    looking_for = LOOKING_MAP.get((message.text or "").strip())
    if not looking_for:
        await message.answer(
            t(lang, "pick_button"),
            reply_markup=looking_for_keyboard(lang=lang),
        )
        return

    await state.update_data(looking_for=looking_for)
    await state.set_state(RegistrationState.name)
    first_name = message.from_user.first_name if message.from_user else None
    await message.answer(
        t(lang, "reg_step_name"),
        reply_markup=use_telegram_name_keyboard(first_name, lang=lang),
    )


@router.message(RegistrationState.name)
async def reg_name(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    lang = normalize_lang(data.get("lang"))
    name = (message.text or "").strip()
    if len(name) < 2 or len(name) > 40:
        await message.answer(t(lang, "err_name"))
        return

    await state.update_data(name=name)
    await state.set_state(RegistrationState.age)
    await message.answer(t(lang, "reg_step_age"))


@router.message(RegistrationState.age)
async def reg_age(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    lang = normalize_lang(data.get("lang"))
    raw = (message.text or "").strip()
    if not raw.isdigit():
        await message.answer(t(lang, "err_age_digits"))
        return

    age = int(raw)
    if age < 16 or age > 99:
        await message.answer(t(lang, "err_age_range"))
        return

    await state.update_data(age=age)
    await state.set_state(RegistrationState.city)
    await message.answer(
        t(lang, "reg_step_city"),
        reply_markup=city_keyboard(lang=lang),
    )


@router.message(RegistrationState.city)
async def reg_city(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    lang = normalize_lang(data.get("lang"))
    city = (message.text or "").strip()
    if len(city) < 2 or len(city) > 50:
        await message.answer(t(lang, "err_city"))
        return

    await state.update_data(city=city)
    await state.set_state(RegistrationState.bio)
    await message.answer(
        t(lang, "reg_step_bio"),
        reply_markup=skip_or_cancel_keyboard(lang=lang),
    )


@router.message(RegistrationState.bio)
async def reg_bio(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    lang = normalize_lang(data.get("lang"))
    text = (message.text or "").strip()
    if text in all_texts("btn_skip"):
        bio = ""
    elif len(text) > 500:
        await message.answer(t(lang, "err_bio"))
        return
    else:
        bio = text

    await state.update_data(bio=bio)
    await state.set_state(RegistrationState.media)
    await message.answer(
        t(lang, "reg_step_media"),
        reply_markup=None,
    )


@router.message(RegistrationState.media)
async def reg_media(message: Message, state: FSMContext, db: Database) -> None:
    user = message.from_user
    if not user:
        return

    data = await state.get_data()
    lang = normalize_lang(data.get("lang"))

    if message.photo:
        media_type = "photo"
        media_file_id = message.photo[-1].file_id
    elif message.video:
        if message.video.duration and message.video.duration > 30:
            await message.answer(t(lang, "err_video_len"))
            return
        media_type = "video"
        media_file_id = message.video.file_id
    else:
        await message.answer(t(lang, "err_media"))
        return

    await db.upsert_profile(
        user_id=user.id,
        username=user.username,
        first_name=user.first_name or "",
        name=data["name"],
        age=data["age"],
        city=data["city"],
        gender=data["gender"],
        looking_for=data["looking_for"],
        bio=data.get("bio", ""),
        media_type=media_type,
        media_file_id=media_file_id,
        is_active=True,
        lang=lang,
    )
    await state.clear()

    profile = await db.get_profile(user.id)
    if profile:
        await send_profile_card(
            message,
            profile,
            caption=t(lang, "reg_done_caption") + format_profile_caption(profile, lang=lang),
            lang=lang,
        )
    await send_main_menu(
        message,
        db,
        t(lang, "reg_done_menu"),
        user_id=user.id,
        lang=lang,
    )
