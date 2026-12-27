from __future__ import annotations

from pathlib import Path

import pytest

from bot.database.db import Database, normalize_city


async def _add_user(
    db: Database,
    user_id: int,
    name: str,
    age: int,
    city: str,
    gender: str,
    looking_for: str,
    *,
    bio: str = "Сәлем!",
    username: str | None = None,
    is_active: bool = True,
) -> None:
    await db.upsert_profile(
        user_id=user_id,
        username=username,
        first_name=name,
        name=name,
        age=age,
        city=city,
        gender=gender,
        looking_for=looking_for,
        bio=bio,
        media_type="photo",
        media_file_id=f"file_{user_id}",
        is_active=is_active,
    )


def test_normalize_city() -> None:
    from bot.keyboards.reply import POPULAR_CITIES_KK, POPULAR_CITIES_RU, city_keyboard

    assert normalize_city("  Алматы  ") == "алматы"
    assert normalize_city("Астана   қаласы") == "астана қаласы"
    assert normalize_city("Қарағанды") == normalize_city("Караганда")
    assert normalize_city("Өскемен") == normalize_city("Усть-Каменогорск")
    assert normalize_city("Петропавл") == normalize_city("Петропавловск")
    assert normalize_city("Алма-Ата") == "алматы"

    kk_count = sum(len(row) for row in POPULAR_CITIES_KK)
    ru_count = sum(len(row) for row in POPULAR_CITIES_RU)
    assert kk_count == ru_count >= 30
    assert len(city_keyboard("kk").keyboard) == len(POPULAR_CITIES_KK) + 1
    assert len(city_keyboard("ru").keyboard) == len(POPULAR_CITIES_RU) + 1


@pytest.mark.asyncio
async def test_candidate_priority_and_mutual_filter(tmp_path: Path) -> None:
    db = Database(tmp_path / "test.db")
    await db.connect()
    try:
        await _add_user(db, 1, "Айдос", 23, "Алматы", "male", "female")
        await _add_user(db, 2, "Аружан", 22, "алматы ", "female", "male")
        await _add_user(db, 3, "Мәдина", 24, "Астана", "female", "male")
        await _add_user(db, 4, "Дина", 22, "Алматы", "female", "female")  # incompatible
        await _add_user(db, 5, "Жасмин", 23, "Алматы", "female", "any", is_active=False)  # hidden

        first = await db.get_next_candidate(1)
        assert first is not None
        assert first.user_id == 2  # same city prioritized

        await db.add_reaction(1, 2, "skip")
        second = await db.get_next_candidate(1)
        assert second is not None
        assert second.user_id == 3  # next compatible user (other city)

        await db.add_reaction(1, 3, "skip")
        assert await db.get_next_candidate(1) is None

        # Reset skips brings them back
        assert await db.reset_skips(1) == 2
        again = await db.get_next_candidate(1)
        assert again is not None
        assert again.user_id == 2
    finally:
        await db.close()


@pytest.mark.asyncio
async def test_like_message_and_mutual_match(tmp_path: Path) -> None:
    db = Database(tmp_path / "test.db")
    await db.connect()
    try:
        await _add_user(db, 10, "Ерлан", 25, "Астана", "male", "female", username="erlan_kz")
        await _add_user(db, 20, "Әлия", 24, "Астана", "female", "male", username="aliya_kz")

        is_match = await db.add_reaction(10, 20, "like", message="Сәлем, танысайық!")
        assert is_match is False

        assert await db.count_incoming_likes(20) == 1
        incoming = await db.get_next_incoming_like(20)
        assert incoming is not None
        assert incoming.from_profile.user_id == 10
        assert incoming.message == "Сәлем, танысайық!"

        is_match = await db.add_reaction(20, 10, "like")
        assert is_match is True
        assert await db.count_incoming_likes(20) == 0

        matches_10 = await db.get_matches(10)
        matches_20 = await db.get_matches(20)
        assert [m.user_id for m in matches_10] == [20]
        assert [m.user_id for m in matches_20] == [10]

        stats = await db.get_stats()
        assert stats["total_users"] == 2
        assert stats["total_likes"] == 2
        assert stats["total_matches"] == 1
    finally:
        await db.close()


@pytest.mark.asyncio
async def test_reports_auto_hide_profile(tmp_path: Path) -> None:
    db = Database(tmp_path / "test.db", report_hide_threshold=2)
    await db.connect()
    try:
        await _add_user(db, 100, "Спамер", 30, "Шымкент", "male", "any")
        await _add_user(db, 101, "Қыз 1", 22, "Шымкент", "female", "male")
        await _add_user(db, 102, "Қыз 2", 23, "Шымкент", "female", "male")

        created, hidden = await db.add_report(101, 100, "fake")
        assert created is True
        assert hidden is False

        # Duplicate report from same user is ignored
        created_dup, hidden_dup = await db.add_report(101, 100, "fake")
        assert created_dup is False
        assert hidden_dup is False

        created_2, hidden_2 = await db.add_report(102, 100, "spam")
        assert created_2 is True
        assert hidden_2 is True

        spammer = await db.get_profile(100)
        assert spammer is not None
        assert spammer.is_active is False
        assert spammer.reports_count == 2
    finally:
        await db.close()


@pytest.mark.asyncio
async def test_language_persistence_and_i18n(tmp_path: Path) -> None:
    from bot.utils.i18n import TEXTS, all_texts, t

    for key, entry in TEXTS.items():
        assert "kk" in entry and entry["kk"], f"Missing kk text for {key}"
        assert "ru" in entry and entry["ru"], f"Missing ru text for {key}"

    assert t("kk", "btn_browse") == "🔥 Анкеталарды қарау"
    assert t("ru", "btn_browse") == "🔥 Смотреть анкеты"
    assert all_texts("btn_browse") == {"🔥 Анкеталарды қарау", "🔥 Смотреть анкеты"}

    db = Database(tmp_path / "lang.db")
    await db.connect()
    try:
        assert await db.get_lang(777) == "kk"
        await _add_user(db, 777, "Асқар", 24, "Алматы", "male", "female")
        assert await db.get_lang(777) == "kk"

        await db.update_field(777, "lang", "ru")
        assert await db.get_lang(777) == "ru"
        prof = await db.get_profile(777)
        assert prof is not None and prof.lang == "ru"
    finally:
        await db.close()

