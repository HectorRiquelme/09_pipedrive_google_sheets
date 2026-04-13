"""Gestion de base de datos SQLite."""

import aiosqlite
from config import DATABASE_PATH

DB_PATH = str(DATABASE_PATH)


async def get_db() -> aiosqlite.Connection:
    db = await aiosqlite.connect(DB_PATH)
    db.row_factory = aiosqlite.Row
    return db


async def init_db():
    """Crea las tablas necesarias."""
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS sync_state (
                deal_id INTEGER PRIMARY KEY,
                sheet_row INTEGER,
                last_modified_pipedrive TEXT,
                last_modified_sheet TEXT,
                hash_data TEXT
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS sync_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                direction TEXT NOT NULL,
                deal_id INTEGER,
                action TEXT NOT NULL,
                status TEXT NOT NULL,
                error TEXT,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS google_tokens (
                id INTEGER PRIMARY KEY DEFAULT 1,
                access_token TEXT,
                refresh_token TEXT,
                token_uri TEXT,
                client_id TEXT,
                client_secret TEXT,
                expiry TEXT
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS field_mapping (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                pipedrive_field TEXT NOT NULL,
                sheet_column TEXT NOT NULL,
                sheet_header TEXT NOT NULL,
                field_type TEXT DEFAULT 'string',
                read_only INTEGER DEFAULT 0
            )
        """)
        await db.commit()
