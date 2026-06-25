"""SQLite への接続と初期化を扱うモジュール。"""

import sqlite3

from app.config import DB_PATH

# wait_times テーブルの定義。初回起動時にテーブルがなければ作成する。
CREATE_WAIT_TIMES_TABLE = """
CREATE TABLE IF NOT EXISTS wait_times (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    park_code TEXT NOT NULL,
    park_name TEXT NOT NULL,
    land_name TEXT,
    ride_id INTEGER NOT NULL,
    ride_name TEXT NOT NULL,
    is_open INTEGER NOT NULL,
    wait_time INTEGER NOT NULL,
    source_updated_at TEXT,
    collected_at TEXT NOT NULL
)
"""

# よく使う検索を高速化するためのインデックス。
CREATE_INDEXES = [
    "CREATE INDEX IF NOT EXISTS idx_wait_times_park_ride "
    "ON wait_times (park_code, ride_id)",
    "CREATE INDEX IF NOT EXISTS idx_wait_times_collected_at "
    "ON wait_times (collected_at)",
]


def get_connection() -> sqlite3.Connection:
    """SQLite接続を返す。

    row_factory に sqlite3.Row を設定し、カラム名でアクセスできるようにする。
    """
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    """テーブルとインデックスを作成する（存在しない場合のみ）。"""
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(CREATE_WAIT_TIMES_TABLE)
        for index_sql in CREATE_INDEXES:
            cur.execute(index_sql)
        conn.commit()
    finally:
        conn.close()
