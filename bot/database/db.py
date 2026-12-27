from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import aiosqlite


CITY_ALIASES: dict[str, str] = {
    "караганда": "қарағанды",
    "актобе": "ақтөбе",
    "усть-каменогорск": "өскемен",
    "оскемен": "өскемен",
    "актау": "ақтау",
    "уральск": "орал",
    "костанай": "қостанай",
    "кызылорда": "қызылорда",
    "петропавловск": "петропавл",
    "туркестан": "түркістан",
    "талдыкорган": "талдықорған",
    "кокшетау": "көкшетау",
    "жезказган": "жезқазған",
    "конаев": "қонаев",
    "темиртау": "теміртау",
    "экибастуз": "екібастұз",
    "жанаозен": "жаңаөзен",
    "балхаш": "балқаш",
    "сатпаев": "сәтбаев",
    "кульсары": "құлсары",
    "байконур": "байқоңыр",
    "каскелен": "қаскелең",
    "талгар": "талғар",
    "есик": "есік",
    "чу": "шу",
    "арысь": "арыс",
    "аксу": "ақсу",
    "нур-султан": "астана",
    "нұр-сұлтан": "астана",
    "алма-ата": "алматы",
}


def normalize_city(city: str) -> str:
    cleaned = " ".join(city.strip().lower().split())
    return CITY_ALIASES.get(cleaned, cleaned)


@dataclass(frozen=True)
class Profile:
    user_id: int
    username: str | None
    first_name: str
    name: str
    age: int
    city: str
    gender: str
    looking_for: str
    bio: str
    media_type: str
    media_file_id: str
    is_active: bool
    reports_count: int = 0
    lang: str = "kk"

    @classmethod
    def from_row(cls, row: aiosqlite.Row) -> Profile:
        keys = row.keys()
        return cls(
            user_id=row["user_id"],
            username=row["username"],
            first_name=row["first_name"] or "",
            name=row["name"],
            age=row["age"],
            city=row["city"],
            gender=row["gender"],
            looking_for=row["looking_for"],
            bio=row["bio"] or "",
            media_type=row["media_type"] or "photo",
            media_file_id=row["media_file_id"],
            is_active=bool(row["is_active"]),
            reports_count=row["reports_count"] or 0,
            lang=row["lang"] if "lang" in keys and row["lang"] in ("kk", "ru") else "kk",
        )


@dataclass(frozen=True)
class IncomingLike:
    from_profile: Profile
    message: str | None
    created_at: str


class Database:
    def __init__(self, db_path: Path | str, report_hide_threshold: int = 3) -> None:
        self.db_path = Path(db_path)
        self.report_hide_threshold = report_hide_threshold
        self._conn: aiosqlite.Connection | None = None

    async def connect(self) -> None:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = await aiosqlite.connect(self.db_path)
        self._conn.row_factory = aiosqlite.Row
        await self._conn.execute("PRAGMA journal_mode=WAL;")
        await self._conn.execute("PRAGMA foreign_keys=ON;")
        await self._init_schema()

    async def close(self) -> None:
        if self._conn is not None:
            await self._conn.close()
            self._conn = None

    @property
    def conn(self) -> aiosqlite.Connection:
        if self._conn is None:
            raise RuntimeError("Database is not connected. Call connect() first.")
        return self._conn

    async def _init_schema(self) -> None:
        await self.conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT,
                first_name TEXT NOT NULL DEFAULT '',
                name TEXT NOT NULL,
                age INTEGER NOT NULL,
                city TEXT NOT NULL,
                city_normalized TEXT NOT NULL,
                gender TEXT NOT NULL CHECK(gender IN ('male', 'female')),
                looking_for TEXT NOT NULL CHECK(looking_for IN ('male', 'female', 'any')),
                bio TEXT NOT NULL DEFAULT '',
                media_type TEXT NOT NULL DEFAULT 'photo' CHECK(media_type IN ('photo', 'video')),
                media_file_id TEXT NOT NULL,
                is_active INTEGER NOT NULL DEFAULT 1,
                reports_count INTEGER NOT NULL DEFAULT 0,
                lang TEXT NOT NULL DEFAULT 'kk' CHECK(lang IN ('kk', 'ru')),
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS reactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                from_user_id INTEGER NOT NULL,
                to_user_id INTEGER NOT NULL,
                kind TEXT NOT NULL CHECK(kind IN ('like', 'skip')),
                message TEXT,
                seen_by_recipient INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(from_user_id, to_user_id),
                FOREIGN KEY(from_user_id) REFERENCES users(user_id) ON DELETE CASCADE,
                FOREIGN KEY(to_user_id) REFERENCES users(user_id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS matches (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user1_id INTEGER NOT NULL,
                user2_id INTEGER NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(user1_id, user2_id),
                FOREIGN KEY(user1_id) REFERENCES users(user_id) ON DELETE CASCADE,
                FOREIGN KEY(user2_id) REFERENCES users(user_id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS reports (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                reporter_id INTEGER NOT NULL,
                reported_id INTEGER NOT NULL,
                reason TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(reporter_id, reported_id),
                FOREIGN KEY(reporter_id) REFERENCES users(user_id) ON DELETE CASCADE,
                FOREIGN KEY(reported_id) REFERENCES users(user_id) ON DELETE CASCADE
            );

            CREATE INDEX IF NOT EXISTS idx_users_feed
                ON users(is_active, gender, looking_for, city_normalized);
            CREATE INDEX IF NOT EXISTS idx_reactions_to_kind
                ON reactions(to_user_id, kind, seen_by_recipient);
            CREATE INDEX IF NOT EXISTS idx_reactions_from
                ON reactions(from_user_id);
            """
        )
        cursor = await self.conn.execute("PRAGMA table_info(users)")
        cols = {row["name"] for row in await cursor.fetchall()}
        if "lang" not in cols:
            await self.conn.execute(
                "ALTER TABLE users ADD COLUMN lang TEXT NOT NULL DEFAULT 'kk'"
            )
        await self.conn.commit()

    async def upsert_profile(
        self,
        *,
        user_id: int,
        username: str | None,
        first_name: str,
        name: str,
        age: int,
        city: str,
        gender: str,
        looking_for: str,
        bio: str,
        media_type: str,
        media_file_id: str,
        is_active: bool = True,
        lang: str = "kk",
    ) -> None:
        clean_city = city.strip()
        clean_lang = lang if lang in ("kk", "ru") else "kk"
        await self.conn.execute(
            """
            INSERT INTO users (
                user_id, username, first_name, name, age, city, city_normalized,
                gender, looking_for, bio, media_type, media_file_id, is_active, lang, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(user_id) DO UPDATE SET
                username = excluded.username,
                first_name = excluded.first_name,
                name = excluded.name,
                age = excluded.age,
                city = excluded.city,
                city_normalized = excluded.city_normalized,
                gender = excluded.gender,
                looking_for = excluded.looking_for,
                bio = excluded.bio,
                media_type = excluded.media_type,
                media_file_id = excluded.media_file_id,
                is_active = excluded.is_active,
                lang = excluded.lang,
                updated_at = CURRENT_TIMESTAMP
            """,
            (
                user_id,
                username,
                first_name,
                name.strip(),
                age,
                clean_city,
                normalize_city(clean_city),
                gender,
                looking_for,
                bio.strip(),
                media_type,
                media_file_id,
                int(is_active),
                clean_lang,
            ),
        )
        await self.conn.commit()

    async def get_profile(self, user_id: int) -> Profile | None:
        cursor = await self.conn.execute(
            "SELECT * FROM users WHERE user_id = ?",
            (user_id,),
        )
        row = await cursor.fetchone()
        return Profile.from_row(row) if row else None

    async def get_lang(self, user_id: int, default: str = "kk") -> str:
        cursor = await self.conn.execute(
            "SELECT lang FROM users WHERE user_id = ?",
            (user_id,),
        )
        row = await cursor.fetchone()
        if row and row["lang"] in ("kk", "ru"):
            return str(row["lang"])
        return default

    async def touch_user_meta(
        self, user_id: int, username: str | None, first_name: str
    ) -> None:
        await self.conn.execute(
            """
            UPDATE users
            SET username = ?, first_name = ?
            WHERE user_id = ?
            """,
            (username, first_name, user_id),
        )
        await self.conn.commit()

    async def update_field(self, user_id: int, field: str, value: Any) -> None:
        allowed = {"name", "age", "city", "bio", "gender", "looking_for", "is_active", "lang"}
        if field not in allowed:
            raise ValueError(f"Unsupported field update: {field}")

        if field == "lang":
            value = value if value in ("kk", "ru") else "kk"

        if field == "city":
            clean_city = str(value).strip()
            await self.conn.execute(
                """
                UPDATE users
                SET city = ?, city_normalized = ?, updated_at = CURRENT_TIMESTAMP
                WHERE user_id = ?
                """,
                (clean_city, normalize_city(clean_city), user_id),
            )
        elif field == "is_active":
            await self.conn.execute(
                """
                UPDATE users
                SET is_active = ?, updated_at = CURRENT_TIMESTAMP
                WHERE user_id = ?
                """,
                (int(bool(value)), user_id),
            )
        else:
            await self.conn.execute(
                f"UPDATE users SET {field} = ?, updated_at = CURRENT_TIMESTAMP WHERE user_id = ?",
                (value, user_id),
            )
        await self.conn.commit()

    async def update_media(
        self, user_id: int, media_type: str, media_file_id: str
    ) -> None:
        await self.conn.execute(
            """
            UPDATE users
            SET media_type = ?, media_file_id = ?, updated_at = CURRENT_TIMESTAMP
            WHERE user_id = ?
            """,
            (media_type, media_file_id, user_id),
        )
        await self.conn.commit()

    async def get_next_candidate(self, user_id: int) -> Profile | None:
        me = await self.get_profile(user_id)
        if not me:
            return None

        my_city_norm = normalize_city(me.city)
        cursor = await self.conn.execute(
            """
            SELECT u.*
            FROM users u
            WHERE u.user_id != ?
              AND u.is_active = 1
              AND (? = 'any' OR u.gender = ?)
              AND (u.looking_for = 'any' OR u.looking_for = ?)
              AND NOT EXISTS (
                  SELECT 1 FROM reactions r
                  WHERE r.from_user_id = ? AND r.to_user_id = u.user_id
              )
            ORDER BY
                CASE WHEN u.city_normalized = ? THEN 0 ELSE 1 END ASC,
                ABS(u.age - ?) ASC,
                u.updated_at DESC
            LIMIT 1
            """,
            (
                user_id,
                me.looking_for,
                me.looking_for,
                me.gender,
                user_id,
                my_city_norm,
                me.age,
            ),
        )
        row = await cursor.fetchone()
        return Profile.from_row(row) if row else None

    async def reset_skips(self, user_id: int) -> int:
        cursor = await self.conn.execute(
            """
            DELETE FROM reactions
            WHERE from_user_id = ? AND kind = 'skip'
            """,
            (user_id,),
        )
        await self.conn.commit()
        return cursor.rowcount

    async def add_reaction(
        self,
        from_user_id: int,
        to_user_id: int,
        kind: str,
        message: str | None = None,
    ) -> bool:
        """Store reaction and return True if it creates a mutual match."""
        if kind not in ("like", "skip"):
            raise ValueError(f"Invalid reaction kind: {kind}")

        clean_msg = message.strip() if message else None

        await self.conn.execute(
            """
            INSERT INTO reactions (from_user_id, to_user_id, kind, message, seen_by_recipient)
            VALUES (?, ?, ?, ?, 0)
            ON CONFLICT(from_user_id, to_user_id) DO UPDATE SET
                kind = excluded.kind,
                message = COALESCE(excluded.message, reactions.message),
                seen_by_recipient = 0,
                created_at = CURRENT_TIMESTAMP
            """,
            (from_user_id, to_user_id, kind, clean_msg),
        )

        is_match = False
        if kind == "like":
            cursor = await self.conn.execute(
                """
                SELECT 1 FROM reactions
                WHERE from_user_id = ? AND to_user_id = ? AND kind = 'like'
                """,
                (to_user_id, from_user_id),
            )
            mutual = await cursor.fetchone()
            if mutual:
                u1, u2 = sorted((from_user_id, to_user_id))
                await self.conn.execute(
                    """
                    INSERT OR IGNORE INTO matches (user1_id, user2_id)
                    VALUES (?, ?)
                    """,
                    (u1, u2),
                )
                await self.conn.execute(
                    """
                    UPDATE reactions
                    SET seen_by_recipient = 1
                    WHERE (from_user_id = ? AND to_user_id = ?)
                       OR (from_user_id = ? AND to_user_id = ?)
                    """,
                    (from_user_id, to_user_id, to_user_id, from_user_id),
                )
                is_match = True
        else:
            # Skipping an admirer also marks their incoming like as handled.
            await self.conn.execute(
                """
                UPDATE reactions
                SET seen_by_recipient = 1
                WHERE from_user_id = ? AND to_user_id = ? AND kind = 'like'
                """,
                (to_user_id, from_user_id),
            )

        await self.conn.commit()
        return is_match

    async def count_incoming_likes(self, user_id: int) -> int:
        cursor = await self.conn.execute(
            """
            SELECT COUNT(*) AS cnt
            FROM reactions r
            JOIN users u ON u.user_id = r.from_user_id
            WHERE r.to_user_id = ?
              AND r.kind = 'like'
              AND r.seen_by_recipient = 0
              AND u.is_active = 1
            """,
            (user_id,),
        )
        row = await cursor.fetchone()
        return int(row["cnt"]) if row else 0

    async def get_next_incoming_like(self, user_id: int) -> IncomingLike | None:
        cursor = await self.conn.execute(
            """
            SELECT u.*, r.message AS like_message, r.created_at AS like_created_at
            FROM reactions r
            JOIN users u ON u.user_id = r.from_user_id
            WHERE r.to_user_id = ?
              AND r.kind = 'like'
              AND r.seen_by_recipient = 0
              AND u.is_active = 1
            ORDER BY r.created_at ASC
            LIMIT 1
            """,
            (user_id,),
        )
        row = await cursor.fetchone()
        if not row:
            return None
        return IncomingLike(
            from_profile=Profile.from_row(row),
            message=row["like_message"],
            created_at=row["like_created_at"],
        )

    async def get_matches(self, user_id: int, limit: int = 20) -> list[Profile]:
        cursor = await self.conn.execute(
            """
            SELECT u.*
            FROM matches m
            JOIN users u
              ON u.user_id = CASE WHEN m.user1_id = ? THEN m.user2_id ELSE m.user1_id END
            WHERE m.user1_id = ? OR m.user2_id = ?
            ORDER BY m.created_at DESC
            LIMIT ?
            """,
            (user_id, user_id, user_id, limit),
        )
        rows = await cursor.fetchall()
        return [Profile.from_row(row) for row in rows]

    async def add_report(
        self, reporter_id: int, reported_id: int, reason: str = ""
    ) -> tuple[bool, bool]:
        """Add report. Returns (created_new_report, was_auto_hidden)."""
        if reporter_id == reported_id:
            return False, False

        cursor = await self.conn.execute(
            """
            INSERT OR IGNORE INTO reports (reporter_id, reported_id, reason)
            VALUES (?, ?, ?)
            """,
            (reporter_id, reported_id, reason.strip()),
        )
        created = cursor.rowcount > 0
        auto_hidden = False

        if created:
            await self.conn.execute(
                """
                UPDATE users
                SET reports_count = reports_count + 1
                WHERE user_id = ?
                """,
                (reported_id,),
            )
            cur = await self.conn.execute(
                "SELECT reports_count, is_active FROM users WHERE user_id = ?",
                (reported_id,),
            )
            row = await cur.fetchone()
            if row and row["reports_count"] >= self.report_hide_threshold and row["is_active"]:
                await self.conn.execute(
                    "UPDATE users SET is_active = 0 WHERE user_id = ?",
                    (reported_id,),
                )
                auto_hidden = True

        # Skip the reported profile so it stops appearing in reporter's feed.
        await self.conn.execute(
            """
            INSERT INTO reactions (from_user_id, to_user_id, kind, seen_by_recipient)
            VALUES (?, ?, 'skip', 1)
            ON CONFLICT(from_user_id, to_user_id) DO UPDATE SET
                kind = 'skip',
                seen_by_recipient = 1
            """,
            (reporter_id, reported_id),
        )
        await self.conn.commit()
        return created, auto_hidden

    async def get_stats(self) -> dict[str, int]:
        stats: dict[str, int] = {}
        queries = {
            "total_users": "SELECT COUNT(*) FROM users",
            "active_users": "SELECT COUNT(*) FROM users WHERE is_active = 1",
            "male_users": "SELECT COUNT(*) FROM users WHERE gender = 'male'",
            "female_users": "SELECT COUNT(*) FROM users WHERE gender = 'female'",
            "total_likes": "SELECT COUNT(*) FROM reactions WHERE kind = 'like'",
            "total_matches": "SELECT COUNT(*) FROM matches",
            "total_reports": "SELECT COUNT(*) FROM reports",
        }
        for key, sql in queries.items():
            cur = await self.conn.execute(sql)
            row = await cur.fetchone()
            stats[key] = int(row[0]) if row else 0
        return stats
