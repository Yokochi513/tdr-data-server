"""アプリ全体で使用する設定値をまとめたモジュール。"""

import os

# DBファイルのパス。環境変数 TDR_DB_PATH があればそれを優先する。
# 指定がなければ、このリポジトリのルート直下に tdr_data.db を作成する。
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.environ.get("TDR_DB_PATH", os.path.join(BASE_DIR, "tdr_data.db"))

# Queue-Times API のエンドポイント。
QUEUE_TIMES_BASE_URL = "https://queue-times.com/parks"

# 収集対象パーク。park_id は Queue-Times の値、park_code は本サーバ内での識別子。
PARKS = [
    {"park_code": "tdl", "park_id": 274, "park_name": "Tokyo Disneyland"},
    {"park_code": "tds", "park_id": 275, "park_name": "Tokyo DisneySea"},
]

# API取得時のHTTPタイムアウト（秒）。
REQUEST_TIMEOUT = 10

# 履歴APIのデフォルト取得件数。
DEFAULT_HISTORY_LIMIT = 100
