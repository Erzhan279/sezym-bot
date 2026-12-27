from __future__ import annotations

import html

from aiogram.types import Message

from bot.database.db import Profile
from bot.utils.i18n import t

GENDER_LABELS = {
    "male": "Ұл",
    "female": "Қыз",
}

LOOKING_FOR_LABELS = {
    "male": "Ұл",
    "female": "Қыз",
    "any": "Бәрібір",
}


def format_profile_caption(
    profile: Profile,
    *,
    like_message: str | None = None,
    include_status: bool = False,
    lang: str = "kk",
) -> str:
    name = html.escape(profile.name)
    city = html.escape(profile.city)
    lines = [f"<b>{name}, {profile.age}</b> — 📍 {city}"]

    if profile.bio:
        lines.append(f"\n{html.escape(profile.bio)}")

    if like_message:
        lines.append(t(lang, "like_letter", msg=html.escape(like_message)))

    if include_status:
        status = t(lang, "status_active") if profile.is_active else t(lang, "status_hidden")
        looking_key = f"looking_{profile.looking_for}"
        looking = t(lang, looking_key) if profile.looking_for in ("male", "female", "any") else profile.looking_for
        lines.append(t(lang, "profile_meta", looking=looking, status=status))

    return "\n".join(lines)


def format_user_link(profile: Profile) -> str:
    name = html.escape(profile.name)
    if profile.username:
        return f"@{html.escape(profile.username)} ({name})"
    return f'<a href="tg://user?id={profile.user_id}">{name}</a>'


async def send_profile_card(
    target_message: Message,
    profile: Profile,
    *,
    caption: str | None = None,
    reply_markup=None,
    lang: str = "kk",
) -> Message:
    text = caption if caption is not None else format_profile_caption(profile, lang=lang)
    if profile.media_type == "video":
        return await target_message.answer_video(
            video=profile.media_file_id,
            caption=text,
            parse_mode="HTML",
            reply_markup=reply_markup,
        )
    return await target_message.answer_photo(
        photo=profile.media_file_id,
        caption=text,
        parse_mode="HTML",
        reply_markup=reply_markup,
    )
