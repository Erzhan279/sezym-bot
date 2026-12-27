from __future__ import annotations

from aiogram import F, Router
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from bot.config import Config
from bot.database.db import Database
from bot.handlers.common import send_main_menu
from bot.keyboards.inline import start_registration_keyboard
from bot.keyboards.reply import BTN_HELP

router = Router(name="start")

RULES_TEXT = (
    "ℹ️ <b>Sezym — танысу ботының ережелері</b>\n\n"
    "1. Басқа қатысушыларға құрметпен қараңыз.\n"
    "2. Шынайы фото мен ақпарат жүктеңіз.\n"
    "3. Спам, жарнама және бейәдеп контент жіберуге тыйым салынады.\n"
    "4. Өзара лайк (❤️) болғанда екі жаққа да профиль сілтемесі ашылады.\n"
    "5. Күмәнді анкета көрсеңіз — «⚠️ Шағымдану» батырмасын басыңыз.\n\n"
    "Сәтті танысу мен шынайы махаббат тілейміз! 💘"
)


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
            f"Қайта оралдыңыз, {profile.name}! 💘\nНе істейміз?",
        )
        return

    await message.answer(
        "Сәлем! 💘 <b>Sezym</b> — махаббат пен жаңа таныстықтар ботына қош келдіңіз!\n\n"
        "Мұнда өзіңізге сай жанды тауып, лайк басып, хат қалдыра аласыз.\n"
        "Бастау үшін қысқа анкета толтырайық 👇",
        parse_mode="HTML",
        reply_markup=start_registration_keyboard(),
    )


@router.message(Command("help"))
@router.message(F.text == BTN_HELP)
async def cmd_help(message: Message) -> None:
    await message.answer(RULES_TEXT, parse_mode="HTML")


@router.callback_query(F.data == "menu:home")
async def cb_home(callback: CallbackQuery, state: FSMContext, db: Database) -> None:
    await state.clear()
    await callback.answer()
    if callback.message:
        await send_main_menu(callback.message, db, "Басты мәзір 👇")


@router.message(Command("stats"))
async def cmd_stats(message: Message, db: Database, config: Config) -> None:
    user = message.from_user
    if not user or user.id not in config.admin_ids:
        return

    stats = await db.get_stats()
    await message.answer(
        "📊 <b>Бот статистикасы</b>\n\n"
        f"• Барлық анкеталар: <b>{stats['total_users']}</b>\n"
        f"• Белсенді анкеталар: <b>{stats['active_users']}</b>\n"
        f"• Ұлдар: <b>{stats['male_users']}</b> | Қыздар: <b>{stats['female_users']}</b>\n"
        f"• Барлық лайктар: <b>{stats['total_likes']}</b>\n"
        f"• Өзара жұптар (мэтч): <b>{stats['total_matches']}</b>\n"
        f"• Шағымдар: <b>{stats['total_reports']}</b>",
        parse_mode="HTML",
    )
