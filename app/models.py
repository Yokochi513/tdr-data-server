"""DB操作用の関数をまとめたモジュール。

データのINSERTや、API向けのSELECTをここに集約する。
"""

from typing import Any, Dict, List, Optional

from app.database import get_connection


def insert_wait_times(records: List[Dict[str, Any]]) -> int:
    """待ち時間レコードをまとめてINSERTする。

    同じアトラクションでも取得時刻ごとに履歴として追加する（UPSERTしない）。

    :param records: 各レコードを表すdictのリスト
    :return: INSERTした件数
    """
    if not records:
        return 0

    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.executemany(
            """
            INSERT INTO wait_times (
                park_code, park_name, land_name, ride_id, ride_name,
                is_open, wait_time, source_updated_at, collected_at
            ) VALUES (
                :park_code, :park_name, :land_name, :ride_id, :ride_name,
                :is_open, :wait_time, :source_updated_at, :collected_at
            )
            """,
            records,
        )
        conn.commit()
        return cur.rowcount
    finally:
        conn.close()


def get_latest_wait_times(park_code: Optional[str] = None) -> List[Dict[str, Any]]:
    """各アトラクションの最新待ち時間のみを返す。

    park_code が指定された場合はそのパークのみに絞り込む。

    :param park_code: `tdl` / `tds` など。Noneなら全パーク
    :return: 最新レコードのリスト
    """
    conn = get_connection()
    try:
        cur = conn.cursor()
        # 各 (park_code, ride_id) ごとに最大 id（=最新INSERT）の行を取得する。
        sql = """
            SELECT w.*
            FROM wait_times w
            JOIN (
                SELECT park_code, ride_id, MAX(id) AS max_id
                FROM wait_times
                {where}
                GROUP BY park_code, ride_id
            ) latest
            ON w.id = latest.max_id
            ORDER BY w.park_code, w.land_name, w.ride_name
        """
        params: List[Any] = []
        where = ""
        if park_code:
            where = "WHERE park_code = ?"
            params.append(park_code)
        sql = sql.format(where=where)

        cur.execute(sql, params)
        return [dict(row) for row in cur.fetchall()]
    finally:
        conn.close()


def get_ride_history(
    park_code: str, ride_id: int, limit: int = 100
) -> List[Dict[str, Any]]:
    """指定アトラクションの履歴を新しい順に返す。

    :param park_code: 必須。`tdl` / `tds`
    :param ride_id: 必須。アトラクションID
    :param limit: 取得件数の上限
    :return: 履歴レコードのリスト（新しい順）
    """
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT *
            FROM wait_times
            WHERE park_code = ? AND ride_id = ?
            ORDER BY id DESC
            LIMIT ?
            """,
            (park_code, ride_id, limit),
        )
        return [dict(row) for row in cur.fetchall()]
    finally:
        conn.close()


def get_rides() -> List[Dict[str, Any]]:
    """DBに保存済みのアトラクション一覧（重複なし）を返す。"""
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT park_code,
                   park_name,
                   land_name,
                   ride_id,
                   ride_name
            FROM wait_times
            GROUP BY park_code, ride_id
            ORDER BY park_code, land_name, ride_name
            """
        )
        return [dict(row) for row in cur.fetchall()]
    finally:
        conn.close()
