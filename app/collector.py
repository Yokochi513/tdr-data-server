"""Queue-Times API から待ち時間を取得し、SQLiteへ保存するモジュール。

`python -m app.collector` で実行できる。
"""

from datetime import datetime, timezone
from typing import Any, Dict, List

import requests

from app.config import PARKS, QUEUE_TIMES_BASE_URL, REQUEST_TIMEOUT
from app.database import init_db
from app.models import insert_wait_times


def _now_iso() -> str:
    """現在時刻をUTCのISO8601文字列で返す。"""
    return datetime.now(timezone.utc).isoformat()


def fetch_park_queue_times(park_id: int) -> Dict[str, Any]:
    """指定パークの待ち時間JSONを取得する。

    :param park_id: Queue-Times の park_id
    :return: APIのレスポンス（JSONをdict化したもの）
    :raises requests.RequestException: 取得失敗時
    """
    url = f"{QUEUE_TIMES_BASE_URL}/{park_id}/queue_times.json"
    response = requests.get(url, timeout=REQUEST_TIMEOUT)
    response.raise_for_status()
    return response.json()


def parse_queue_times(
    data: Dict[str, Any], park_code: str, park_name: str, collected_at: str
) -> List[Dict[str, Any]]:
    """Queue-Times のレスポンスを wait_times テーブル用のレコードに変換する。

    Queue-Times のJSONは以下の形:
      {
        "lands": [
          {"name": "...", "rides": [{"id":..., "name":..., "is_open":..., "wait_time":..., "last_updated":...}]}
        ],
        "rides": [ ... ]   # landに属さないライド
      }
    """
    records: List[Dict[str, Any]] = []

    def build_record(ride: Dict[str, Any], land_name: str) -> Dict[str, Any]:
        return {
            "park_code": park_code,
            "park_name": park_name,
            "land_name": land_name,
            "ride_id": ride.get("id"),
            "ride_name": ride.get("name", ""),
            # is_open は True/False で来るので 1/0 に変換して保存する。
            "is_open": 1 if ride.get("is_open") else 0,
            "wait_time": ride.get("wait_time") or 0,
            "source_updated_at": ride.get("last_updated"),
            "collected_at": collected_at,
        }

    # land配下のライド
    for land in data.get("lands", []):
        land_name = land.get("name")
        for ride in land.get("rides", []):
            records.append(build_record(ride, land_name))

    # landに属さないライド（トップレベルの rides）
    for ride in data.get("rides", []):
        records.append(build_record(ride, None))

    return records


def collect_once() -> int:
    """全パークの待ち時間を1回取得してDBへ保存する。

    取得失敗してもクラッシュせず、エラー内容を標準出力に出して次のパークへ進む。

    :return: 保存できた合計レコード数
    """
    # テーブルが無ければ作成する。
    init_db()

    collected_at = _now_iso()
    total_inserted = 0

    for park in PARKS:
        park_code = park["park_code"]
        park_name = park["park_name"]
        park_id = park["park_id"]
        try:
            print(f"[{collected_at}] {park_name} (park_id={park_id}) 取得開始")
            data = fetch_park_queue_times(park_id)
            records = parse_queue_times(data, park_code, park_name, collected_at)
            inserted = insert_wait_times(records)
            total_inserted += inserted
            print(f"  -> {inserted} 件保存しました")
        except requests.RequestException as exc:
            # ネットワーク/HTTPエラー
            print(f"  !! API取得に失敗しました ({park_name}): {exc}")
        except Exception as exc:  # noqa: BLE001 - 想定外でもクラッシュさせない
            print(f"  !! 予期しないエラー ({park_name}): {exc}")

    print(f"合計 {total_inserted} 件を保存しました")
    return total_inserted


def main() -> None:
    """エントリポイント。"""
    collect_once()


if __name__ == "__main__":
    main()
