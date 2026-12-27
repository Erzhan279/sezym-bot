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
    BTN_DISLIKE,
    BTN_LIKE,
    BTN_LIKE_MSG,
    BTN_SLEEP,
    cancel_keyboard,
    feed_keyboard,
)
from bot.states.profile import FeedState
from bot.utils.formatters import format_profile_caption, send_profile_card
from bot.utils.i18n import all_texts, t

router = Router(name="feed")


async def show_next_candidate(
    message: Message,
    state: FSMContext,
    db: Database,
    user_id: int,
) -> None:
    me = await db.get_profile(user_id)
    if not me:
        lang = await db.get_lang(user_id)
        await state.clear()
        await message.answer(
            t(lang, "feed_need_reg"),
            reply_markup=start_registration_keyboard(lang=lang),
        )
        return

    lang = me.lang
    if not me.is_active:
        await db.update_field(user_id, "is_active", True)
        await message.answer(t(lang, "profile_activated"))

    candidate = await db.get_next_candidate(user_id)
    if not candidate:
        await state.clear()
        await message.answer(
            t(lang, "feed_empty"),
            reply_markup=empty_feed_keyboard(lang=lang),
        )
        return

    await state.set_state(FeedState.browsing)
    await state.update_data(current_candidate_id=candidate.user_id)
    await send_profile_card(
        message,
        candidate,
        caption=format_profile_caption(candidate, lang=lang),
        reply_markup=report_keyboard(candidate.user_id, lang=lang),
        lang=lang,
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

    lang = me.lang
    is_match = await db.add_reaction(user.id, partner.user_id, kind, message=note)
    if kind == "like":
        if is_match:
            await message.answer(t(lang, "match_banner"))
            await notify_mutual_match(bot, me, partner)
        else:
            confirm = t(lang, "like_msg_sent" if note else "like_sent")
            await message.answer(confirm)
            await notify_incoming_like(bot, db, partner.user_id, has_message=bool(note))

    await show_next_candidate(message, state, db, user.id)


@router.message(F.text.in_(all_texts("btn_browse")))
async def start_browse(message: Message, state: FSMContext, db: Database) -> None:
    if not message.from_user:
        return
    lang = await db.get_lang(message.from_user.id)
    await message.answer(t(lang, "feed_opened"), reply_markup=feed_keyboard())
    await show_next_candidate(message, state, db, message.from_user.id)


@router.message(FeedState.browsing, F.text == BTN_SLEEP)
async def feed_sleep(message: Message, state: FSMContext, db: Database) -> None:
    user_id = message.from_user.id if message.from_user else message.chat.id
    lang = await db.get_lang(user_id)
    await state.clear()
    await send_main_menu(message, db, t(lang, "feed_sleep"), user_id=user_id, lang=lang)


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
async def feed_like_with_message_start(
    message: Message,
    state: FSMContext,
    db: Database,
) -> None:
    data = await state.get_data()
    if not data.get("current_candidate_id"):
        return
    user_id = message.from_user.id if message.from_user else message.chat.id
    lang = await db.get_lang(user_id)
    await state.set_state(FeedState.waiting_like_message)
    await message.answer(
        t(lang, "like_msg_prompt"),
        reply_markup=cancel_keyboard(lang=lang),
    )


@router.message(FeedState.waiting_like_message, F.text.in_(all_texts("btn_cancel")))
async def cancel_like_message(
    message: Message, state: FSMContext, db: Database
) -> None:
    user_id = message.from_user.id if message.from_user else message.chat.id
    lang = await db.get_lang(user_id)
    await state.set_state(FeedState.browsing)
    await message.answer(t(lang, "like_msg_cancel"), reply_markup=feed_keyboard())
    await show_next_candidate(message, state, db, user_id)


@router.message(FeedState.waiting_like_message)
async def feed_like_with_message_submit(
    message: Message, bot: Bot, state: FSMContext, db: Database
) -> None:
    user_id = message.from_user.id if message.from_user else message.chat.id
    lang = await db.get_lang(user_id)
    text = (message.text or "").strip()
    if not text:
        await message.answer(t(lang, "like_msg_empty"))
        return
    if len(text) > 300:
        await message.answer(t(lang, "like_msg_too_long"))
        return

    await message.answer(t(lang, "like_msg_great"), reply_markup=feed_keyboard())
    await _handle_reaction(message, bot, state, db, kind="like", note=text)


@router.callback_query(F.data == "feed:reset_skips")
async def cb_reset_skips(
    callback: CallbackQuery, state: FSMContext, db: Database
) -> None:
    lang = await db.get_lang(callback.from_user.id)
    await callback.answer(t(lang, "skips_reset_toast"))
    if callback.message:
        await db.reset_skips(callback.from_user.id)
        await callback.message.answer(t(lang, "skips_reset_start"), reply_markup=feed_keyboard())
        await show_next_candidate(callback.message, state, db, callback.from_user.id)


@router.callback_query(F.data.startswith("report:"))
async def cb_report(
    callback: CallbackQuery, state: FSMContext, db: Database
) -> None:
    target_id_raw = (callback.data or "").split(":", 1)[1]
    if not target_id_raw.isdigit():
        await callback.answer()
        return

    lang = await db.get_lang(callback.from_user.id)
    target_id = int(target_id_raw)
    created, auto_hidden = await db.add_report(callback.from_user.id, target_id)
    if created:
        text = t(lang, "report_hidden" if auto_hidden else "report_ok")
    else:
        text = t(lang, "report_dup")

    await callback.answer(text, show_alert=True)
    current_state = await state.get_state()
    if callback.message and current_state == FeedState.browsing.state:
        await show_next_candidate(callback.message, state, db, callback.from_user.id)
