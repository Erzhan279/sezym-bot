from __future__ import annotations

from aiogram import F, Router
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from bot.database.db import Database
from bot.handlers.common import send_main_menu
from bot.keyboards.reply import (
    BTN_CANCEL,
    BTN_GENDER_FEMALE,
    BTN_GENDER_MALE,
    BTN_LOOKING_ANY,
    BTN_LOOKING_FEMALE,
    BTN_LOOKING_MALE,
    BTN_SKIP,
    city_keyboard,
    gender_keyboard,
    looking_for_keyboard,
    skip_or_cancel_keyboard,
    use_telegram_name_keyboard,
)
from bot.states.profile import RegistrationState
from bot.utils.formatters import format_profile_caption, send_profile_card

router = Router(name="registration")

GENDER_MAP = {
    BTN_GENDER_MALE: "male",
    BTN_GENDER_FEMALE: "female",
    "ұл": "male",
    "қыз": "female",
}

LOOKING_MAP = {
    BTN_LOOKING_MALE: "male",
    BTN_LOOKING_FEMALE: "female",
    BTN_LOOKING_ANY: "any",
}


async def start_registration(target: Message, state: FSMContext) -> None:
    await state.clear()
    await state.set_state(RegistrationState.gender)
    await target.answer(
        "1/7. Жынысыңызды таңдаңыз:",
        reply_markup=gender_keyboard(),
    )


@router.callback_query(F.data == "profile:restart")
async def cb_restart_registration(callback: CallbackQuery, state: FSMContext) -> None:
    await callback.answer()
    if callback.message:
        await start_registration(callback.message, state)


@router.message(Command("register"))
async def cmd_register(message: Message, state: FSMContext) -> None:
    await start_registration(message, state)


@router.message(F.text == BTN_CANCEL, StateFilter(RegistrationState))
async def cancel_registration(message: Message, state: FSMContext, db: Database) -> None:
    await state.clear()
    profile = await db.get_profile(message.from_user.id) if message.from_user else None
    if profile:
        await send_main_menu(message, db, "Анкета толтыру тоқтатылды.")
    else:
        await message.answer(
            "Анкета толтыру тоқтатылды. Қайта бастау үшін /start жазыңыз.",
        )


@router.message(RegistrationState.gender)
async def reg_gender(message: Message, state: FSMContext) -> None:
    text = (message.text or "").strip()
    gender = GENDER_MAP.get(text) or GENDER_MAP.get(text.lower())
    if not gender:
        await message.answer(
            "Төмендегі батырмалардан таңдаңыз 👇",
            reply_markup=gender_keyboard(),
        )
        return

    await state.update_data(gender=gender)
    await state.set_state(RegistrationState.looking_for)
    await message.answer(
        "2/7. Кімді іздейсіз?",
        reply_markup=looking_for_keyboard(),
    )


@router.message(RegistrationState.looking_for)
async def reg_looking_for(message: Message, state: FSMContext) -> None:
    looking_for = LOOKING_MAP.get((message.text or "").strip())
    if not looking_for:
        await message.answer(
            "Төмендегі батырмалардан таңдаңыз 👇",
            reply_markup=looking_for_keyboard(),
        )
        return

    await state.update_data(looking_for=looking_for)
    await state.set_state(RegistrationState.name)
    first_name = message.from_user.first_name if message.from_user else None
    await message.answer(
        "3/7. Атыңыз кім? (Қолмен жазыңыз немесе батырманы басыңыз)",
        reply_markup=use_telegram_name_keyboard(first_name),
    )


@router.message(RegistrationState.name)
async def reg_name(message: Message, state: FSMContext) -> None:
    name = (message.text or "").strip()
    if len(name) < 2 or len(name) > 40:
        await message.answer("Атыңыз 2–40 таңбадан тұруы керек. Қайта жазып көріңіз.")
        return

    await state.update_data(name=name)
    await state.set_state(RegistrationState.age)
    await message.answer("4/7. Жасыңыз нешеде? (16–99 аралығында сан жазыңыз)")


@router.message(RegistrationState.age)
async def reg_age(message: Message, state: FSMContext) -> None:
    raw = (message.text or "").strip()
    if not raw.isdigit():
        await message.answer("Тек санмен жазыңыз, мысалы: 21")
        return

    age = int(raw)
    if age < 16 or age > 99:
        await message.answer("Жасыңыз 16 мен 99 аралығында болуы керек.")
        return

    await state.update_data(age=age)
    await state.set_state(RegistrationState.city)
    await message.answer(
        "5/7. Қай қалада тұрасыз?\nТізімнен таңдаңыз немесе қолмен жазыңыз:",
        reply_markup=city_keyboard(),
    )


@router.message(RegistrationState.city)
async def reg_city(message: Message, state: FSMContext) -> None:
    city = (message.text or "").strip()
    if len(city) < 2 or len(city) > 50:
        await message.answer("Қала атауын дұрыс жазыңыз (2–50 таңба).")
        return

    await state.update_data(city=city)
    await state.set_state(RegistrationState.bio)
    await message.answer(
        "6/7. Өзіңіз туралы қысқаша жазыңыз (не қызықтырады, кімді іздейсіз):\n"
        "Немесе «⏭ Өткізіп жіберу» батырмасын басыңыз.",
        reply_markup=skip_or_cancel_keyboard(),
    )


@router.message(RegistrationState.bio)
async def reg_bio(message: Message, state: FSMContext) -> None:
    text = (message.text or "").strip()
    if text == BTN_SKIP:
        bio = ""
    elif len(text) > 500:
        await message.answer("Мәтін 500 таңбадан аспауы керек. Қысқартып жазып көріңіз.")
        return
    else:
        bio = text

    await state.update_data(bio=bio)
    await state.set_state(RegistrationState.media)
    await message.answer(
        "7/7. Анкетаға қойылатын фотосуретіңізді (немесе қысқа видеоны) жіберіңіз 📸",
        reply_markup=None,
    )


@router.message(RegistrationState.media)
async def reg_media(message: Message, state: FSMContext, db: Database) -> None:
    user = message.from_user
    if not user:
        return

    if message.photo:
        media_type = "photo"
        media_file_id = message.photo[-1].file_id
    elif message.video:
        if message.video.duration and message.video.duration > 30:
            await message.answer("Видео 30 секундтан қысқа болуы керек. Басқа видео немесе фото жіберіңіз.")
            return
        media_type = "video"
        media_file_id = message.video.file_id
    else:
        await message.answer("Өтініш, фотосурет немесе қысқа видео жіберіңіз 📸")
        return

    data = await state.get_data()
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
    )
    await state.clear()

    profile = await db.get_profile(user.id)
    if profile:
        await send_profile_card(
            message,
            profile,
            caption="✅ <b>Анкетаңыз дайын!</b>\n\n" + format_profile_caption(profile),
        )
    await send_main_menu(message, db, "Енді анкеталарды қарап, жаңа таныстық бастай аласыз 🔥")
