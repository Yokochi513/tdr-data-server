"""FastAPIサーバ本体。

`uvicorn app.main:app --host 0.0.0.0 --port 8000` で起動できる。
"""

from typing import List, Optional

from fastapi import FastAPI, Query
from pydantic import BaseModel

from app.config import DEFAULT_HISTORY_LIMIT
from app.database import init_db
from app.models import (
    get_latest_wait_times,
    get_ride_history,
    get_rides,
)

app = FastAPI(
    title="TDR Data Server",
    description="東京ディズニーリゾートの待ち時間収集サーバ",
    version="1.0.0",
)


# ---- Pydanticモデル（レスポンス整形用） -------------------------------------


class HealthResponse(BaseModel):
    status: str


class WaitTime(BaseModel):
    id: int
    park_code: str
    park_name: str
    land_name: Optional[str] = None
    ride_id: int
    ride_name: str
    is_open: bool
    wait_time: int
    source_updated_at: Optional[str] = None
    collected_at: str


class Ride(BaseModel):
    park_code: str
    park_name: str
    land_name: Optional[str] = None
    ride_id: int
    ride_name: str


# ---- 起動処理 ---------------------------------------------------------------


@app.on_event("startup")
def on_startup() -> None:
    """起動時にDB（テーブル）を初期化する。"""
    init_db()


# ---- エンドポイント ---------------------------------------------------------


@app.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    """ヘルスチェック。"""
    return HealthResponse(status="ok")


@app.get("/wait-times/latest", response_model=List[WaitTime])
def wait_times_latest(
    park_code: Optional[str] = Query(
        None, description="任意。`tdl` / `tds` で絞り込み"
    )
) -> List[WaitTime]:
    """各アトラクションの最新待ち時間のみを返す。"""
    rows = get_latest_wait_times(park_code)
    return [WaitTime(**row) for row in rows]


@app.get("/wait-times/history", response_model=List[WaitTime])
def wait_times_history(
    park_code: str = Query(..., description="必須。`tdl` / `tds`"),
    ride_id: int = Query(..., description="必須。アトラクションID"),
    limit: int = Query(
        DEFAULT_HISTORY_LIMIT, ge=1, le=1000, description="取得件数。デフォルト100"
    ),
) -> List[WaitTime]:
    """指定アトラクションの履歴を新しい順に返す。"""
    rows = get_ride_history(park_code, ride_id, limit)
    return [WaitTime(**row) for row in rows]


@app.get("/rides", response_model=List[Ride])
def rides() -> List[Ride]:
    """DBに保存済みのアトラクション一覧を返す。"""
    rows = get_rides()
    return [Ride(**row) for row in rows]
