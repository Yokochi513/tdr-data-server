# tdr-data-server

東京ディズニーランド / 東京ディズニーシーの待ち時間を [Queue-Times API](https://queue-times.com/) から定期取得し、Raspberry Pi 内の SQLite に保存。ローカルネットワークから FastAPI 経由で参照できるサーバです。

- 東京ディズニーランド: `park_id=274` (`park_code=tdl`)
- 東京ディズニーシー: `park_id=275` (`park_code=tds`)

## 構成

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

## 前提

- Raspberry Pi OS / Ubuntu 系 Linux
- Python 3.11 以上
- 配置先は `/opt/tdr-data-server` を想定（systemdファイルがこのパス前提）

---

## セットアップ手順

### 1. ソースを配置（GitHub からクローン）

`/opt` 配下は通常 root 所有のため、先にディレクトリを作って所有者を自分に変えてからクローンします。

```bash
# git が無ければインストール
sudo apt update && sudo apt install -y git

# 配置先を用意して所有者を自分に変更
sudo mkdir -p /opt/tdr-data-server
sudo chown "$USER":"$USER" /opt/tdr-data-server

# リポジトリの中身を /opt/tdr-data-server に直接クローン（末尾の "." がポイント）
git clone https://github.com/<ユーザ名>/tdr-data-server.git /opt/tdr-data-server

cd /opt/tdr-data-server
```

> `<ユーザ名>` は実際の GitHub アカウント名に置き換えてください。
> プライベートリポジトリの場合は SSH URL（`git@github.com:<ユーザ名>/tdr-data-server.git`）か Personal Access Token を使用します。

更新時は配置先で `git pull` するだけです。

```bash
cd /opt/tdr-data-server
git pull
# サービスを再起動して反映
sudo systemctl restart tdr-api.service
```

### 2. venv 作成

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. requirements インストール

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

### 4. collector 単体実行

待ち時間を1回取得してSQLiteへ保存します（初回実行時にDB・テーブルを自動作成）。

```bash
python -m app.collector
```

### 5. FastAPI 起動

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

ブラウザで `http://<ラズパイのIP>:8000/docs` を開くと Swagger UI を確認できます。

---

## systemd での常駐・定期実行

systemdファイルは `/opt/tdr-data-server` と `/opt/tdr-data-server/.venv` を前提としています。
配置パスが異なる場合は各 `.service` / `.timer` 内のパスを修正してください。
特定ユーザで動かす場合は各ファイルの `User=` / `Group=` のコメントを外して設定してください。

### service / timer の配置

```bash
sudo cp systemd/tdr-api.service       /etc/systemd/system/
sudo cp systemd/tdr-collector.service /etc/systemd/system/
sudo cp systemd/tdr-collector.timer   /etc/systemd/system/
```

### 有効化

```bash
# ユニット定義の再読み込み
sudo systemctl daemon-reload

# FastAPI サーバを起動 & 自動起動有効化
sudo systemctl enable --now tdr-api.service

# 5分ごとの収集タイマーを起動 & 自動起動有効化
sudo systemctl enable --now tdr-collector.timer
```

### status 確認

```bash
sudo systemctl status tdr-api.service
sudo systemctl status tdr-collector.timer

# 次回実行予定などタイマー一覧
systemctl list-timers | grep tdr
```

### ログ確認

```bash
# FastAPI サーバのログ
journalctl -u tdr-api.service -f

# collector（タイマー実行）のログ
journalctl -u tdr-collector.service -f
```

### 収集を手動で1回実行（systemd経由）

```bash
sudo systemctl start tdr-collector.service
```

---

## API 使用例

ヘルスチェック以外はローカルネットワーク内からアクセスする想定です。
以下の例では `localhost` を使用しています。

### ヘルスチェック

```bash
curl http://localhost:8000/health
# {"status":"ok"}
```

### 最新待ち時間一覧

```bash
# 全パーク
curl http://localhost:8000/wait-times/latest

# パーク絞り込み（tdl / tds）
curl "http://localhost:8000/wait-times/latest?park_code=tdl"
```

### アトラクション別履歴

```bash
# park_code と ride_id は必須、limit は任意（デフォルト100）
curl "http://localhost:8000/wait-times/history?park_code=tdl&ride_id=12345&limit=50"
```

### アトラクション一覧

```bash
curl http://localhost:8000/rides
```

---

## 設定値の変更

- DBファイルパスは環境変数 `TDR_DB_PATH` で上書きできます（未指定時はプロジェクト直下の `tdr_data.db`）。
- 収集間隔は `systemd/tdr-collector.timer` の `OnUnitActiveSec` を編集して変更します。
