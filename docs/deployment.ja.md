# デプロイガイド

[README](../README.ja.md) | [English](deployment.md) | [한국어](deployment.ko.md) | [日本語](deployment.ja.md)

ローカルクライアントには stdio、新しいリモートデプロイには Streamable HTTP を推奨します。SSE は既存クライアント向けの legacy 互換 transport として維持します（`--serve --sse`、`/sse`）。

## デプロイモード

ローカル stdio は個人 API トークン、またはユーザー名/パスワードをサポートします。中央サーバーは呼び出し元ごとに個人トークンを受け取り、プロキシも個人トークンのみ転送します。

### 1. ローカル（デフォルト）

各ユーザーが、自分のトークンで AWX と通信するローカル stdio サーバーを実行します。

```json
{
  "mcpServers": {
    "awx": {
      "command": "uvx",
      "args": ["--from", "git+https://github.com/lycorp-jp/awx-mcp", "awx-mcp"],
      "env": {
        "ANSIBLE_BASE_URL": "https://awx.example.com/",
        "ANSIBLE_TOKEN": "your_api_token"
      }
    }
  }
}
```

自分のツール呼び出しをローカルにも記録したい場合は `AWX_MCP_USAGE_LOG_FILE` を設定してください。

### 2. 中央サーバー - 管理者向け（`--serve`）

管理者が**1 つ**の共有サーバーを実行します。サーバー自体は AWX の資格情報を保持せず、各リクエストは**呼び出し元自身のトークン**で認証され、すべてのツール呼び出しは利用ログでその呼び出し元に帰属します。呼び出し元のトークンがリクエストヘッダーで送信されるため、TLS の利用を強く推奨します。

```bash
export ANSIBLE_BASE_URL=https://awx.example.com/
export AWX_MCP_USAGE_LOG_FILE=/var/log/awx-mcp/usage.jsonl   # ユーザーごとの帰属
export AWX_MCP_TLS_ENABLE=true
export AWX_MCP_TLS_CERT=/etc/awx-mcp/cert.pem
export AWX_MCP_TLS_KEY=/etc/awx-mcp/key.pem
uvx --from git+https://github.com/lycorp-jp/awx-mcp awx-mcp --serve --host 127.0.0.1 --port 8443        # sse トランスポートを使う場合は --sse を追加
```

上記のコマンドは `127.0.0.1` に bind し、同じホストからの接続のみを受け付けます。リモートユーザーが接続する場合は、同じホストに TLS reverse proxy を配置し、各呼び出し元の `Authorization` ヘッダーを変更せずに転送してください。

`--serve` モードでは `ANSIBLE_TOKEN` / `ANSIBLE_USERNAME` / `ANSIBLE_PASSWORD` は無視されます（設定されていると警告がログに出力されます）— サーバー自身は独自のアイデンティティを持ちません。

### 3. 中央サーバー - 利用者向け（`--remote`）

各ユーザーは、中央サーバーへリレーする stdio **プロキシ**を実行し、自分のトークンを `Authorization: Bearer` ヘッダーとして注入します。ローカルサーバーは起動されず、中央サーバーが稼働している必要があります。

```json
{
  "mcpServers": {
    "awx": {
      "command": "uvx",
      "args": ["--from", "git+https://github.com/lycorp-jp/awx-mcp",
               "awx-mcp", "--remote", "https://awx-mcp.example.com:8443/mcp"],
      "env": { "ANSIBLE_TOKEN": "your_api_token" }
    }
  }
}
```

`ANSIBLE_BASE_URL` は不要です（中央サーバーが AWX にアクセスします）。プロキシモードは**個人アクセストークン専用**です - `ANSIBLE_USERNAME`/`PASSWORD` は Bearer ヘッダーとして転送できません。ここでの `ANSIBLE_SSL_VERIFY`/`ANSIBLE_CA_BUNDLE` は AWX ではなく**中央サーバー**への接続を検証します。ローカルにも利用ログを残したい場合は `AWX_MCP_USAGE_LOG_FILE`（任意で `AWX_MCP_USAGE_USER`）を設定してください。

> `headers` ブロックで `${VAR}` 展開をサポートする MCP クライアントであれば、プロキシを介さず中央サーバーへ直接接続できます: `{ "type": "streamable-http", "url": "https://awx-mcp.example.com:8443/mcp", "headers": { "Authorization": "Bearer ${AWX_TOKEN}" } }`。

### 中央サーバーへの接続

管理者が中央の `awx-mcp --serve` インスタンスを運用している場合、ユーザーは 2 通りの方法で接続できます。どちらもユーザー自身の AWX トークンを送信しますが、推奨されるプロキシ方式ではトークンを環境変数に保持でき、あらゆる MCP クライアントで動作します。

**プロキシ（推奨）** - ローカル stdio プロセス。トークンは `ANSIBLE_TOKEN` に保持されます:

```json
{
  "mcpServers": {
    "awx": {
      "command": "uvx",
      "args": ["--from", "git+https://github.com/lycorp-jp/awx-mcp",
               "awx-mcp", "--remote", "https://awx-mcp.example.com:8443/mcp"],
      "env": { "ANSIBLE_TOKEN": "your_api_token" }
    }
  }
}
```

**Direct HTTP** - `headers` ブロックで `${VAR}` 展開をサポートする MCP クライアント向け（ローカルプロセスなし）:

```json
{
  "mcpServers": {
    "awx": {
      "type": "streamable-http",
      "url": "https://awx-mcp.example.com:8443/mcp",
      "headers": { "Authorization": "Bearer ${AWX_TOKEN}" }
    }
  }
}
```

sse トランスポート（`awx-mcp --serve --sse`）の場合は `"type": "sse"` と `/sse` エンドポイントを使用してください。

> **セキュリティ（重要）:** `--serve` モードでは各リクエストが呼び出し元自身の AWX トークンで認証され、AWX の RBAC がユーザーごとに適用されます。そのトークンはリクエストヘッダーで送信されるため、トランスポートを保護してください: プロセス内 TLS（`AWX_MCP_TLS_ENABLE`）を有効にするか、認証機能を持つ TLS リバースプロキシの背後に配置し、ファイアウォールでポートアクセスを制限してください。サーバーはデフォルトで `127.0.0.1` にバインドされ、TLS なしでループバック以外にバインドすると警告をログに出力します。

## 複数の AWX 環境

MCP クライアントの設定では中央サーバーごとに別の名前を付けます。次は Claude Code の `.mcp.json` の例です。クライアントを起動する前に環境変数 `AWX_STAGING_TOKEN` と `AWX_PRODUCTION_TOKEN` を設定します。各エンドポイントはそれぞれの AWX インスタンスに接続します。

```json
{
  "mcpServers": {
    "awx-staging": {
      "command": "uvx",
      "args": ["awx-mcp", "--remote", "https://mcp-staging.example.com/mcp", "--read-only"],
      "env": {"ANSIBLE_TOKEN": "${AWX_STAGING_TOKEN}"}
    },
    "awx-production": {
      "command": "uvx",
      "args": ["awx-mcp", "--remote", "https://mcp-production.example.com/mcp", "--read-only"],
      "env": {"ANSIBLE_TOKEN": "${AWX_PRODUCTION_TOKEN}"}
    }
  }
}
```

## 中央サーバーのデプロイ例

以下の例では、リスナーを TLS リバースプロキシの背後に配置します。プロキシは `/mcp` を転送し、呼び出し元の `Authorization` ヘッダーを保持します。プロキシからサーバーまでの経路も保護して、アクセスを制限してください。プライベート証明書には対応する CA バンドルを設定します。

### Docker Compose

ソースリポジトリのルートに `compose.yaml` として保存して、`docker compose up -d --build` を実行します。同じホスト上のリバースプロキシから、ループバック経由でポート 8000 に接続できます。

```yaml
services:
  awx-mcp:
    build: .
    environment:
      ANSIBLE_BASE_URL: https://awx.example.com/
      AWX_MCP_READ_ONLY: "true"
    ports:
      - "127.0.0.1:8000:8000"
```

### Kubernetes

リポジトリの `Dockerfile` からイメージをビルドし、クラスタがアクセスできるレジストリにプッシュしてください。イメージと AWX URL を差し替えてからマニフェストを適用します。ClusterIP Service は信頼できる TLS プロキシにだけ公開してください。TCP readiness probe はリスナーを確認します。AWX へのアクセスはクライアントから接続チェックを別途実行して確認します。

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: awx-mcp
spec:
  replicas: 2
  selector:
    matchLabels:
      app: awx-mcp
  template:
    metadata:
      labels:
        app: awx-mcp
    spec:
      containers:
        - name: awx-mcp
          image: registry.example.com/awx-mcp:your-version
          env:
            - name: ANSIBLE_BASE_URL
              value: https://awx.example.com/
            - name: AWX_MCP_READ_ONLY
              value: "true"
            - name: AWX_MCP_STATELESS_HTTP
              value: "true"
          ports:
            - name: mcp
              containerPort: 8000
          readinessProbe:
            tcpSocket:
              port: mcp
---
apiVersion: v1
kind: Service
metadata:
  name: awx-mcp
spec:
  type: ClusterIP
  selector:
    app: awx-mcp
  ports:
    - name: mcp
      port: 8000
      targetPort: mcp
```

### systemd

`/opt/awx-mcp` の仮想環境に `awx-mcp` をインストールし、ユニットを `/etc/systemd/system/awx-mcp.service` に保存します。AWX URL を変更し、systemd に設定を再読み込みさせてから `sudo systemctl enable --now awx-mcp.service` を実行します。同じホストの TLS プロキシからポート 8000 に接続します。

```ini
[Unit]
Description=AWX MCP server
After=network-online.target
Wants=network-online.target

[Service]
Type=exec
DynamicUser=yes
Environment=ANSIBLE_BASE_URL=https://awx.example.com/
Environment=AWX_MCP_READ_ONLY=true
ExecStart=/opt/awx-mcp/bin/awx-mcp --serve --host 127.0.0.1 --port 8000
Restart=on-failure

[Install]
WantedBy=multi-user.target
```

## AWX ロールプリセット

ローカルサーバーまたは中央サーバーで `--preset normal`、`--preset auditor`、`--preset administrator` を指定します。既定は `--access read` です。`--access write` では選択したプリセットの読み取りツールと書き込みツールが利用できます。アクセスモードだけを指定すると `normal` を使用します。環境変数は `AWX_MCP_PRESET` と `AWX_MCP_ACCESS` です。

| プリセット | Read | Write | 対象 |
|---|---:|---:|---|
| `normal` | 30 | 36 | 日常的な参照、ジョブとワークフローの起動・キャンセル・再起動 |
| `auditor` | 69 | 利用不可 | システム監査者またはシステム管理者による参照 |
| `administrator` | 69 | 141 | システム管理者による参照と変更。認証情報管理の明示的な有効化で 4 つの書き込みツールを追加可能 |

ツールの対象は AWX 24.6.1 の URL、HTTP メソッド、権限コードを基準に確認しています。MCP サーバーは、監査および管理者プリセットの一覧取得と実行の前に `/api/v2/me/` でロールを確認します。トークンスコープと対象リソースの権限は AWX が適用します。Toolset の選択とサーバーの読み取り専用設定は、プリセットの範囲をさらに絞ります。リモート利用者は、プリセットを設定した中央サーバーのエンドポイントを選択します。詳しくは[英語のデプロイガイド](deployment.md#awx-role-presets)を参照してください。

`--preset custom --tools list_jobs,get_job_stdout` で normal プリセットから必要なツールを選べます。`--remote` でも同じオプションを使用でき、中央サーバーのツール制限と AWX の権限が適用されます。

## 読み取り専用の境界と replica

中央サーバーで `AWX_MCP_READ_ONLY=true` を設定すると、書き込み/破壊的ツールをグローバルに除外します。プロキシ側の設定は `X-AWX-Read-Only` を送信し、その呼び出し元だけを制限します。クライアントを制御する呼び出し元はヘッダーを省略できるため、プロキシ設定は自主的な制限です。認可は AWX RBAC とサーバー側の方針で強制してください。

複数の Streamable HTTP replica を round-robin load balancer の背後で実行する場合は `AWX_MCP_STATELESS_HTTP=true` を設定します。stateful MCP session を使う場合は同じ replica にリクエストを送り続ける必要があります。ログパスは process または Pod ごとに分けてください。`TimedRotatingFileHandler` は複数 process による同時ローテーションに対応しません。

[TLS とログ](security.ja.md)
