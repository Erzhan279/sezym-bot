from __future__ import annotations

from aiogram import F, Router
from aiogram.filters import StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from bot.database.db import Database
from bot.handlers.common import send_main_menu
from bot.keyboards.inline import profile_actions_keyboard, start_registration_keyboard
from bot.keyboards.reply import (
    BTN_CANCEL,
    BTN_LOOKING_ANY,
    BTN_LOOKING_FEMALE,
    BTN_LOOKING_MALE,
    BTN_MY_PROFILE,
    BTN_SKIP,
    cancel_keyboard,
    city_keyboard,
    looking_for_keyboard,
    skip_or_cancel_keyboard,
)
from bot.states.profile import EditProfileState
from bot.utils.formatters import format_profile_caption, send_profile_card

router = Router(name="profile")

LOOKING_MAP = {
    BTN_LOOKING_MALE: "male",
    BTN_LOOKING_FEMALE: "female",
    BTN_LOOKING_ANY: "any",
}


async def show_my_profile(target: Message, db: Database, user_id: int) -> None:
    profile = await db.get_profile(user_id)
    if not profile:
        await target.answer(
            "Сізде әлі анкета жоқ. Қазір толтырайық 👇",
            reply_markup=start_registration_keyboard(),
        )
        return

    await send_profile_card(
        target,
        profile,
        caption=format_profile_caption(profile, include_status=True),
        reply_markup=profile_actions_keyboard(profile.is_active),
    )


@router.message(F.text == BTN_MY_PROFILE)
async def my_profile_btn(message: Message, state: FSMContext, db: Database) -> None:
    await state.clear()
    if message.from_user:
        await show_my_profile(message, db, message.from_user.id)


@router.callback_query(F.data == "profile:toggle_active")
async def cb_toggle_active(callback: CallbackQuery, db: Database) -> None:
    user_id = callback.from_user.id
    profile = await db.get_profile(user_id)
    if not profile:
        await callback.answer("Анкета табылмады.", show_alert=True)
        return

    new_status = not profile.is_active
    await db.update_field(user_id, "is_active", new_status)
    updated = await db.get_profile(user_id)
    msg = (
        "Анкетаңыз қайта қосылды! 🟢"
        if new_status
        else "Анкетаңыз уақытша жасырылды 😴"
    )
    await callback.answer(msg, show_alert=True)
    if callback.message and updated:
        try:
            await callback.message.edit_caption(
                caption=format_profile_caption(updated, include_status=True),
                parse_mode="HTML",
                reply_markup=profile_actions_keyboard(updated.is_active),
            )
        except Exception:
            await show_my_profile(callback.message, db, user_id)


@router.callback_query(F.data.startswith("edit:"))
async def cb_start_edit(callback: CallbackQuery, state: FSMContext) -> None:
    field = (callback.data or "").split(":", 1)[1]
    await callback.answer()
    if not callback.message:
        return

    prompts = {
        "name": (EditProfileState.name, "Жаңа атыңызды жазыңыз (2–40 таңба):", cancel_keyboard()),
        "age": (EditProfileState.age, "Жаңа жасыңызды жазыңыз (16–99):", cancel_keyboard()),
        "city": (EditProfileState.city, "Жаңа қалаңызды таңдаңыз немесе жазыңыз:", city_keyboard()),
        "bio": (EditProfileState.bio, "Өзіңіз туралы жаңа мәтін жазыңыз:", skip_or_cancel_keyboard()),
        "media": (EditProfileState.media, "Жаңа фотосурет немесе қысқа видео жіберіңіз 📸", cancel_keyboard()),
        "looking_for": (EditProfileState.looking_for, "Кімді іздейсіз?", looking_for_keyboard()),
    }
    entry = prompts.get(field)
    if not entry:
        return

    next_state, text, kb = entry
    await state.set_state(next_state)
    await callback.message.answer(text, reply_markup=kb)


@router.message(F.text == BTN_CANCEL, StateFilter(EditProfileState))
async def cancel_edit(message: Message, state: FSMContext, db: Database) -> None:
    await state.clear()
    await send_main_menu(message, db, "Өзгерту тоқтатылды.")


@router.message(EditProfileState.name)
async def edit_name(message: Message, state: FSMContext, db: Database) -> None:
    name = (message.text or "").strip()
    if len(name) < 2 or len(name) > 40:
        await message.answer("Атыңыз 2–40 таңбадан тұруы керек.")
        return
    await db.update_field(message.from_user.id, "name", name)
    await state.clear()
    await send_main_menu(message, db, "✅ Атыңыз жаңартылды!")
    await show_my_profile(message, db, message.from_user.id)


@router.message(EditProfileState.age)
async def edit_age(message: Message, state: FSMContext, db: Database) -> None:
    raw = (message.text or "").strip()
    if not raw.isdigit() or not (16 <= int(raw) <= 99):
        await message.answer("Жасыңызды 16–99 аралығында санмен жазыңыз.")
        return
    await db.update_field(message.from_user.id, "age", int(raw))
    await state.clear()
    await send_main_menu(message, db, "✅ Жасыңыз жаңартылды!")
    await show_my_profile(message, db, message.from_user.id)


@router.message(EditProfileState.city)
async def edit_city(message: Message, state: FSMContext, db: Database) -> None:
    city = (message.text or "").strip()
    if len(city) < 2 or len(city) > 50:
        await message.answer("Қала атауын дұрыс жазыңыз (2–50 таңба).")
        return
    await db.update_field(message.from_user.id, "city", city)
    await state.clear()
    await send_main_menu(message, db, "✅ Қалаңыз жаңартылды!")
    await show_my_profile(message, db, message.from_user.id)


@router.message(EditProfileState.bio)
async def edit_bio(message: Message, state: FSMContext, db: Database) -> None:
    text = (message.text or "").strip()
    if text == BTN_SKIP:
        bio = ""
    elif len(text) > 500:
        await message.answer("Мәтін 500 таңбадан аспауы керек.")
        return
    else:
        bio = text
    await db.update_field(message.from_user.id, "bio", bio)
    await state.clear()
    await send_main_menu(message, db, "✅ Мәтін жаңартылды!")
    await show_my_profile(message, db, message.from_user.id)


@router.message(EditProfileState.looking_for)
async def edit_looking_for(message: Message, state: FSMContext, db: Database) -> None:
    value = LOOKING_MAP.get((message.text or "").strip())
    if not value:
        await message.answer("Батырмалардан таңдаңыз 👇", reply_markup=looking_for_keyboard())
        return
    await db.update_field(message.from_user.id, "looking_for", value)
    await state.clear()
    await send_main_menu(message, db, "✅ Іздеу параметрі жаңартылды!")
    await show_my_profile(message, db, message.from_user.id)


@router.message(EditProfileState.media)
async def edit_media(message: Message, state: FSMContext, db: Database) -> None:
    if message.photo:
        media_type = "photo"
        file_id = message.photo[-1].file_id
    elif message.video:
        if message.video.duration and message.video.duration > 30:
            await message.answer("Видео 30 секундтан қысқа болуы керек.")
            return
        media_type = "video"
        file_id = message.video.file_id
    else:
        await message.answer("Фотосурет немесе қысқа видео жіберіңіз 📸")
        return

    await db.update_media(message.from_user.id, media_type, file_id)
    await state.clear()
    await send_main_menu(message, db, "✅ Фото/видео жаңартылды!")
    await show_my_profile(message, db, message.from_user.id)
