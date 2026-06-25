あなたは優秀なPythonエンジニアです。

Raspberry Pi 上で動作する「東京ディズニーリゾート待ち時間・開園時間収集サーバ」を実装してください。

## 目的

東京ディズニーランド / 東京ディズニーシーの待ち時間情報を定期的に取得し、Raspberry Pi 内のSQLiteに保存する。
保存したデータは、ローカルネットワーク内からFastAPI経由で参照できるようにする。

## 前提

* OS: Raspberry Pi OS / Ubuntu系Linux
* Python 3.11 以上想定
* systemd で常駐・定期実行できる構成にする
* まずはDocker不要
* DBはSQLite
* 外部APIは Queue-Times API を使用する
* 東京ディズニーランド park_id: 274
* 東京ディズニーシー park_id: 275

## 使用API

待ち時間取得:

* https://queue-times.com/parks/274/queue_times.json
* https://queue-times.com/parks/275/queue_times.json

## 作ってほしいもの

以下の構成でプロジェクトを作成してください。

```text
tdr-data-server/
├─ app/
│  ├─ main.py              # FastAPIサーバ
│  ├─ collector.py         # 待ち時間取得処理
│  ├─ database.py          # SQLite接続・初期化
│  ├─ models.py            # DB操作用関数
│  └─ config.py            # 設定値
├─ systemd/
│  ├─ tdr-api.service
│  ├─ tdr-collector.service
│  └─ tdr-collector.timer
├─ requirements.txt
├─ README.md
└─ .gitignore
```

## 要件

### 1. 待ち時間収集

`collector.py` を実行すると、以下の2パークから待ち時間を取得してSQLiteへ保存する。

* Tokyo Disneyland
* Tokyo DisneySea

保存する項目:

* park_code: `tdl` or `tds`
* park_name
* land_name
* ride_id
* ride_name
* is_open
* wait_time
* source_updated_at
* collected_at

同じアトラクションでも、取得時刻ごとに履歴としてINSERTする。

### 2. SQLite

DBファイル名は `tdr_data.db`。

テーブル例:

```sql
wait_times (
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
```

初回起動時にテーブルがなければ自動作成する。

### 3. FastAPI

以下のAPIを実装する。

#### ヘルスチェック

```http
GET /health
```

レスポンス:

```json
{
  "status": "ok"
}
```

#### 最新待ち時間一覧

```http
GET /wait-times/latest
```

クエリパラメータ:

* `park_code`: 任意。`tdl` / `tds`

各アトラクションの最新データのみ返す。

#### アトラクション別履歴

```http
GET /wait-times/history
```

クエリパラメータ:

* `park_code`: 必須
* `ride_id`: 必須
* `limit`: 任意。デフォルト100

指定アトラクションの履歴を新しい順に返す。

#### アトラクション一覧

```http
GET /rides
```

DBに保存済みのアトラクション一覧を返す。

### 4. systemd

以下を作成する。

#### tdr-api.service

FastAPIを常時起動するsystemd service。

* uvicornで起動
* host: `0.0.0.0`
* port: `8000`
* WorkingDirectory: `/opt/tdr-data-server`
* Python仮想環境: `/opt/tdr-data-server/.venv`

#### tdr-collector.service

`collector.py` を1回実行するservice。

#### tdr-collector.timer

5分ごとに `tdr-collector.service` を実行するtimer。

### 5. README

READMEには以下を書いてください。

* セットアップ手順
* venv作成
* requirementsインストール
* collector単体実行
* FastAPI起動
* systemd service/timer の配置方法
* status確認コマンド
* ログ確認コマンド
* API使用例

## 実装方針

* `requests` を使用してAPI取得する
* `sqlite3` を使用する
* 例外処理を入れる
* API取得失敗時はクラッシュさせず、エラー内容を標準出力に出す
* FastAPI側はPydanticモデルを使ってレスポンスを整理する
* コードは読みやすく、コメントも適度に入れる
* ラズパイでそのまま動かせることを優先する

## 追加でやってほしいこと

* `python -m app.collector` で実行できるようにする
* `uvicorn app.main:app --host 0.0.0.0 --port 8000` で起動できるようにする
* systemdファイル内のExecStartも上記構成に合わせる
* READMEに `sudo systemctl daemon-reload` から `enable --now` までの手順を書く

完成後、全ファイルの内容を提示してください。
