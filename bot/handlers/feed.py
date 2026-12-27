from __future__ import annotations

from aiogram import Bot, F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from bot.database.db import Database
from bot.handlers.common import (
    notify_incoming_like,
    notify_mutual_match,
    send_main_menu,
)
from bot.keyboards.inline import (
    empty_feed_keyboard,
    report_keyboard,
    start_registration_keyboard,
)
from bot.keyboards.reply import (
    BTN_BROWSE,
    BTN_CANCEL,
    BTN_DISLIKE,
    BTN_LIKE,
    BTN_LIKE_MSG,
    BTN_SLEEP,
    cancel_keyboard,
    feed_keyboard,
)
from bot.states.profile import FeedState
from bot.utils.formatters import format_profile_caption, send_profile_card

router = Router(name="feed")


async def show_next_candidate(
    message: Message,
    state: FSMContext,
    db: Database,
    user_id: int,
) -> None:
    me = await db.get_profile(user_id)
    if not me:
        await state.clear()
        await message.answer(
            "Алдымен анкета толтырыңыз 👇",
            reply_markup=start_registration_keyboard(),
        )
        return

    if not me.is_active:
        await db.update_field(user_id, "is_active", True)
        await message.answer("Анкетаңыз қайта белсенді етілді! 🟢")

    candidate = await db.get_next_candidate(user_id)
    if not candidate:
        await state.clear()
        await message.answer(
            "Әзірге жаңа анкеталар бітті 😔\n"
            "Өткізіп жіберген анкеталарды қайта қарап көріңіз немесе сәл кейінірек кіріңіз!",
            reply_markup=empty_feed_keyboard(),
        )
        return

    await state.set_state(FeedState.browsing)
    await state.update_data(current_candidate_id=candidate.user_id)
    await send_profile_card(
        message,
        candidate,
        caption=format_profile_caption(candidate),
        reply_markup=report_keyboard(candidate.user_id),
    )


async def _handle_reaction(
    message: Message,
    bot: Bot,
    state: FSMContext,
    db: Database,
    *,
    kind: str,
    note: str | None = None,
) -> None:
    user = message.from_user
    if not user:
        return

    data = await state.get_data()
    candidate_id = data.get("current_candidate_id")
    if not candidate_id:
        await show_next_candidate(message, state, db, user.id)
        return

    me = await db.get_profile(user.id)
    partner = await db.get_profile(candidate_id)
    if not me or not partner:
        await show_next_candidate(message, state, db, user.id)
        return

    is_match = await db.add_reaction(user.id, partner.user_id, kind, message=note)
    if kind == "like":
        if is_match:
            await message.answer("🎉 Өзара лайк! Профиль төменде 👇")
            await notify_mutual_match(bot, me, partner)
        else:
            confirm = "💌 Хатпен лайк жіберілді!" if note else "❤️ Лайк жіберілді!"
            await message.answer(confirm)
            await notify_incoming_like(bot, partner.user_id, has_message=bool(note))

    await show_next_candidate(message, state, db, user.id)


@router.message(F.text == BTN_BROWSE)
async def start_browse(message: Message, state: FSMContext, db: Database) -> None:
    if not message.from_user:
        return
    await message.answer("Лента ашылды 👇", reply_markup=feed_keyboard())
    await show_next_candidate(message, state, db, message.from_user.id)


@router.message(FeedState.browsing, F.text == BTN_SLEEP)
async def feed_sleep(message: Message, state: FSMContext, db: Database) -> None:
    await state.clear()
    await send_main_menu(message, db, "Сәл демалайық 💤 Қайта оралсаңыз — күтемін!")


@router.message(FeedState.browsing, F.text == BTN_LIKE)
async def feed_like(
    message: Message, bot: Bot, state: FSMContext, db: Database
) -> None:
    await _handle_reaction(message, bot, state, db, kind="like")


@router.message(FeedState.browsing, F.text == BTN_DISLIKE)
async def feed_dislike(
    message: Message, bot: Bot, state: FSMContext, db: Database
) -> None:
    await _handle_reaction(message, bot, state, db, kind="skip")


@router.message(FeedState.browsing, F.text == BTN_LIKE_MSG)
async def feed_like_with_message_start(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    if not data.get("current_candidate_id"):
        return
    await state.set_state(FeedState.waiting_like_message)
    await message.answer(
        "💌 Осы адамға қалдыратын хатыңызды жазыңыз (ең көбі 300 таңба):",
        reply_markup=cancel_keyboard(),
    )


@router.message(FeedState.waiting_like_message, F.text == BTN_CANCEL)
async def cancel_like_message(
    message: Message, state: FSMContext, db: Database
) -> None:
    await state.set_state(FeedState.browsing)
    await message.answer("Хат жазу тоқтатылды.", reply_markup=feed_keyboard())
    if message.from_user:
        await show_next_candidate(message, state, db, message.from_user.id)


@router.message(FeedState.waiting_like_message)
async def feed_like_with_message_submit(
    message: Message, bot: Bot, state: FSMContext, db: Database
) -> None:
    text = (message.text or "").strip()
    if not text:
        await message.answer("Мәтіндік хат жазыңыз немесе «❌ Бас тарту» басыңыз.")
        return
    if len(text) > 300:
        await message.answer("Хат 300 таңбадан аспауы керек.")
        return

    await message.answer("Керемет хат! 🔥", reply_markup=feed_keyboard())
    await _handle_reaction(message, bot, state, db, kind="like", note=text)


@router.callback_query(F.data == "feed:reset_skips")
async def cb_reset_skips(
    callback: CallbackQuery, state: FSMContext, db: Database
) -> None:
    await callback.answer("Өткізіп жіберілген анкеталар қалпына келтірілді!")
    if callback.message:
        await db.reset_skips(callback.from_user.id)
        await callback.message.answer("Қайта қарау басталды 👇", reply_markup=feed_keyboard())
        await show_next_candidate(callback.message, state, db, callback.from_user.id)


@router.callback_query(F.data.startswith("report:"))
async def cb_report(
    callback: CallbackQuery, state: FSMContext, db: Database
) -> None:
    target_id_raw = (callback.data or "").split(":", 1)[1]
    if not target_id_raw.isdigit():
        await callback.answer()
        return

    target_id = int(target_id_raw)
    created, auto_hidden = await db.add_report(callback.from_user.id, target_id)
    if created:
        text = "Шағымыңыз қабылданды. Анкета тексеріске жіберілді ✅"
        if auto_hidden:
            text = "Шағымыңыз қабылданды. Анкета уақытша жасырылды ✅"
    else:
        text = "Бұл анкетаға бұрын шағым қалдырғансыз."

    await callback.answer(text, show_alert=True)
    current_state = await state.get_state()
    if callback.message and current_state == FeedState.browsing.state:
        await show_next_candidate(callback.message, state, db, callback.from_user.id)
