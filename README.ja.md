# AWX MCP Server

MCP クライアントから AWX を操作できます。ローカル stdio サーバーと共有 Streamable HTTP サーバーは、どちらも呼び出し元の AWX 権限で動作します。

[![CI](https://github.com/lycorp-jp/awx-mcp/actions/workflows/ci.yml/badge.svg)](https://github.com/lycorp-jp/awx-mcp/actions/workflows/ci.yml)
[![CodeQL](https://img.shields.io/github/actions/workflow/status/lycorp-jp/awx-mcp/codeql.yml?branch=main&label=CodeQL)](https://github.com/lycorp-jp/awx-mcp/actions/workflows/codeql.yml)
[![OpenSSF Scorecard](https://img.shields.io/github/actions/workflow/status/lycorp-jp/awx-mcp/scorecard.yml?branch=main&label=OpenSSF%20Scorecard)](https://github.com/lycorp-jp/awx-mcp/actions/workflows/scorecard.yml)
[![Release](https://img.shields.io/github/v/release/lycorp-jp/awx-mcp)](https://github.com/lycorp-jp/awx-mcp/releases)
![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![License](https://img.shields.io/badge/License-Apache_2.0-blue)
![MCP Tools](https://img.shields.io/badge/MCP_Tools-145-blue)
![AWX API v2 / 24.6.1 reference](https://img.shields.io/badge/AWX_API_v2-24.6.1_reference-EE0000?logo=redhat&logoColor=white)

[English](https://github.com/lycorp-jp/awx-mcp/blob/main/README.md) | [한국어](https://github.com/lycorp-jp/awx-mcp/blob/main/README.ko.md)

## クイックスタート

クイックスタートでは [uv](https://docs.astral.sh/uv/) を使用します。実行ファイルをインストールする場合は [uv tool install](#uv-tool-install) または [pip](#pip) を参照してください。

### For Admin (awx-mcp server)

`normal` プリセットの読み取りモードで共有サーバーを起動します。既定の待受先は `127.0.0.1:8000` です。

```bash
ANSIBLE_BASE_URL=https://awx.example.com/ \
  uvx awx-mcp --serve --preset normal --access read
```

公開した `/mcp` エンドポイントを利用者に共有します。各リクエストは呼び出し元の AWX トークンを使用します。

### For User (awx-mcp Client)

クライアントの環境変数 `ANSIBLE_TOKEN` に個人の AWX トークンを設定し、例の URL を管理者から案内されたエンドポイントに置き換えます。

- [Codex](#codex) は TOML 設定を読み込みます。
- [Claude Code](#claude-code) はプロジェクトの `.mcp.json` を読み込みます。

クライアントを起動し、最近失敗した AWX ジョブの一覧を取得してください。

## 互換性

| コンポーネント | 基準 |
|----------------|------|
| AWX REST API v2 | [AWX 24.6.1](https://github.com/ansible/awx/releases/tag/24.6.1) のソースタグを基に、プリセットの API ルートと権限を確認しています。CI では AWX の模擬 HTTP 応答を使って連携を検証します。 |
| Python | 3.10 以降。CI は 3.10 から 3.13 で実行します。 |
| MCP トランスポート | stdio と Streamable HTTP。従来の SSE には `--serve --sse` と `/sse` を使用します。 |

## 機能

| 機能 | 説明 |
|------|------|
| AWX REST API v2 向け MCP ツール 145 個 | ジョブ、インベントリー、ワークフロー、プロジェクトなどを確認、管理できます。 |
| 利用者向けプリセット | `normal`、`auditor`、`administrator`、`custom` を選択できます。 |
| stdio と Streamable HTTP | ローカルプロセスまたは共有エンドポイントに接続します。 |
| 読み取り専用 | `AWX_MCP_READ_ONLY=true` でサーバーまたはプロキシのセッションを読み取り専用にします。 |
| サーバーとクライアントを一つのパッケージで提供 | `--serve` は中央サーバー、`--remote` はクライアント側の stdio プロキシを起動します。 |
| サーバーの利用状況 | 中央サーバーは利用者ごとのツール利用記録と HTTP アクセスログを JSONL で標準出力に出します。 |

## インストール

### For Admin (awx-mcp server)

`uvx awx-mcp` は [PyPI](https://pypi.org/project/awx-mcp/) のパッケージを実行し、キャッシュまたはインストール済みのバージョンを再利用することがあります。最新バージョンを確認するには `uvx awx-mcp@latest --version` を実行します。

公式 Git ソースから実行する場合は、次のコマンドに同じ起動オプションを付けます。

```bash
uvx --from 'git+https://github.com/lycorp-jp/awx-mcp@main' awx-mcp
```

HTTP での直接接続、レプリカ、サーバー運用については[デプロイガイド](https://github.com/lycorp-jp/awx-mcp/blob/main/docs/deployment.ja.md)を参照してください。ローカルイメージは `docker build -t awx-mcp:local .` で作成できます。

#### uv tool install

uv で `awx-mcp` の実行ファイルをインストールします。新しいバージョンに更新するには `uv tool upgrade awx-mcp` を実行します。

```bash
uv tool install awx-mcp
awx-mcp --version
```

`ANSIBLE_BASE_URL` を設定し、`awx-mcp --serve --preset normal --access read` を実行して共有サーバーを起動します。

#### pip

サーバーまたはクライアントを実行するホストの仮想環境に、[PyPI](https://pypi.org/project/awx-mcp/) から `awx-mcp` をインストールします。

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install awx-mcp
awx-mcp --version
```

仮想環境を有効にして `ANSIBLE_BASE_URL` を設定し、`awx-mcp --serve --preset normal` を実行します。Windows では `py -3 -m venv .venv` で仮想環境を作成し、`.\.venv\Scripts\python.exe -m pip install awx-mcp` でインストールします。

### For User (awx-mcp Client)

以下の例は共有サーバーに読み取り専用で接続します。ローカル stdio を使う場合は `ANSIBLE_BASE_URL` を設定し、`--remote <URL>` を `--stdio --preset normal` に変更します。

クライアントの起動時に毎回最新バージョンを確認するには、`uvx` の最初の引数を `awx-mcp@latest` に変更します。

[uv tool install](#uv-tool-install) または [pip](#pip) でインストールした場合は、クライアント設定の `uvx awx-mcp` を実行ファイルの絶対パスに置き換えます。`uv tool dir --bin` で uv ツールのディレクトリを確認できます。pip の仮想環境では macOS と Linux の `.venv/bin/`、Windows の `.venv\Scripts\` に実行ファイルがあります。`--remote <URL> --read-only` と `ANSIBLE_TOKEN` の設定も使用します。

<a name="codex"></a>

<details open>
<summary>Codex</summary>

`~/.codex/config.toml`

```toml
[mcp_servers.awx]
command = "uvx"
args = ["awx-mcp", "--remote", "https://awx-mcp.example.com/mcp", "--read-only"]
env_vars = ["ANSIBLE_TOKEN"]
```

</details>

<a name="claude-code"></a>

<details>
<summary>Claude Code</summary>

`.mcp.json`

```json
{
  "mcpServers": {
    "awx": {
      "command": "uvx",
      "args": ["awx-mcp", "--remote", "https://awx-mcp.example.com/mcp", "--read-only"],
      "env": {"ANSIBLE_TOKEN": "${ANSIBLE_TOKEN}"}
    }
  }
}
```

</details>

<details>
<summary>GitHub Copilot</summary>

`~/.copilot/mcp-config.json`

```json
{
  "mcpServers": {
    "awx": {
      "type": "stdio",
      "tools": ["*"],
      "command": "uvx",
      "args": ["awx-mcp", "--remote", "https://awx-mcp.example.com/mcp", "--read-only"],
      "env": {"ANSIBLE_TOKEN": "${ANSIBLE_TOKEN}"}
    }
  }
}
```

</details>

<details>
<summary>OpenCode</summary>

`opencode.jsonc`

```json
{
  "mcp": {
    "servers": {
      "awx": {
        "type": "local",
        "command": ["uvx", "awx-mcp", "--remote", "https://awx-mcp.example.com/mcp", "--read-only"],
        "environment": {"ANSIBLE_TOKEN": "{env:ANSIBLE_TOKEN}"}
      }
    }
  }
}
```

</details>

<details>
<summary>Cline</summary>

`cline_mcp_settings.json`

```json
{
  "mcpServers": {
    "awx": {
      "command": "uvx",
      "args": ["awx-mcp", "--remote", "https://awx-mcp.example.com/mcp", "--read-only"],
      "env": {"ANSIBLE_TOKEN": "${env:ANSIBLE_TOKEN}"}
    }
  }
}
```

</details>

<details>
<summary>Cursor</summary>

`.cursor/mcp.json`

```json
{
  "mcpServers": {
    "awx": {
      "command": "uvx",
      "args": ["awx-mcp", "--remote", "https://awx-mcp.example.com/mcp", "--read-only"],
      "env": {"ANSIBLE_TOKEN": "${env:ANSIBLE_TOKEN}"}
    }
  }
}
```

</details>

<details>
<summary>agy cli (Gemini)</summary>

`ANSIBLE_TOKEN` を設定した環境で `agy` を起動します。

```bash
agy mcp add awx -- uvx awx-mcp \
  --remote https://awx-mcp.example.com/mcp --read-only
```

</details>

## 設定

環境変数は値を使用するプロセスに設定します。AWX の **User Profile** > **Tokens** > **Add** で個人トークンを発行します。参照には Read スコープを、書き込みには Write スコープと対象の AWX 権限を使用します。

| Settings | Description | Example |
|----------|-------------|---------|
| `ANSIBLE_BASE_URL` (required) | ローカルサーバーと中央サーバーが使用する AWX のベース URL です。 | `https://awx.example.com/`<ul><li><code>https://awx.example.com/</code> は HTTPS URL。</li><li><code>http://127.0.0.1:8052/</code> はローカル HTTP インスタンス。</li><li><code>awx.example.com</code> のようにホスト名だけを指定すると HTTPS URL になります。</li></ul> |
| `ANSIBLE_TOKEN` (required for proxy) | プロキシまたはローカル認証に使用する個人の AWX API トークンです。 | `your-awx-token`<ul><li>参照用の Read スコープ。</li><li>AWX 権限で許可された書き込み用の Write スコープ。</li></ul> |
| `ANSIBLE_USERNAME` (required for local password auth) | ローカルのパスワード認証に使用する AWX ユーザー名です。 | `awx-operator`<ul><li><code>ANSIBLE_PASSWORD</code> と組み合わせる AWX アカウント名。</li></ul> |
| `ANSIBLE_PASSWORD` (required for local password auth) | ローカル認証に使用する AWX アカウントのパスワードです。 | `your-awx-password`<ul><li><code>ANSIBLE_USERNAME</code> で指定したアカウントのパスワード。</li></ul> |
| `AWX_MCP_REMOTE_URL` (required for proxy if `--remote` is omitted) | プロキシが接続する中央サーバーの Streamable HTTP エンドポイントです。 | `https://awx-mcp.example.com/mcp`<ul><li><code>https://awx-mcp.example.com/mcp</code> は共有サーバー。</li><li><code>http://127.0.0.1:8000/mcp</code> はローカルサーバー。</li></ul> |
| `AWX_MCP_PRESET` (optional) | AWX のロールやカスタムのツールプリセットを選びます。 | `normal`<ul><li><code>normal</code> は日常の運用。</li><li><code>auditor</code> はシステム全体の読み取り監査。</li><li><code>administrator</code> はシステム管理。</li><li><code>custom</code> はツールの個別選択。</li></ul> |
| `AWX_MCP_ACCESS` (optional) | 選択したプリセットのアクセスモードを指定します。 | `read`<ul><li><code>read</code> は既定値で、<code>auditor</code> が使用できるモードです。</li><li><code>write</code> は <code>normal</code>、<code>custom</code>、<code>administrator</code> の許可された書き込みも含めます。</li></ul> |
| `AWX_MCP_TOOLS` (required for `custom` if `--tools` is omitted) | カスタムプリセットで使用するツール名をカンマ区切りで指定します。 | `list_jobs,get_job,get_job_events,get_job_stdout`<details><summary>選択できるツール</summary><ul><li><strong>読み取り</strong> <ul><li><code>groups</code>: <code>get_group</code>, <code>list_groups</code></li><li><code>hosts</code>: <code>get_host</code>, <code>list_hosts</code></li><li><code>inventories</code>: <code>get_inventory</code>, <code>list_inventories</code></li><li><code>job_templates</code>: <code>get_job_template</code>, <code>get_job_template_survey</code>, <code>list_job_templates</code></li><li><code>jobs</code>: <code>get_job</code>, <code>get_job_events</code>, <code>get_job_host_summaries</code>, <code>get_job_stdout</code>, <code>list_jobs</code></li><li><code>projects</code>: <code>get_project</code>, <code>list_project_playbooks</code>, <code>list_projects</code></li><li><code>schedules</code>: <code>get_schedule</code>, <code>list_schedules</code></li><li><code>system</code>: <code>get_ansible_version</code></li><li><code>workflow_jobs</code>: <code>get_workflow_approval</code>, <code>get_workflow_job</code>, <code>list_workflow_approvals</code>, <code>list_workflow_job_nodes</code>, <code>list_workflow_jobs</code></li><li><code>workflow_templates</code>: <code>get_workflow_template</code>, <code>get_workflow_template_node</code>, <code>get_workflow_template_survey</code>, <code>list_workflow_template_nodes</code>, <code>list_workflow_templates</code></li></ul></li><li><strong>書き込み</strong> <ul><li><code>job_templates</code>: <code>launch_job</code></li><li><code>jobs</code>: <code>cancel_job</code>, <code>relaunch_job</code></li><li><code>workflow_jobs</code>: <code>cancel_workflow_job</code>, <code>relaunch_workflow_job</code></li><li><code>workflow_templates</code>: <code>launch_workflow</code></li></ul></li></ul></details> |
| `AWX_MCP_TOOLSETS` (optional) | ローカルサーバーや中央サーバーに登録するモジュールを絞ります。 | `jobs,job_templates`<details><summary>選択できるモジュール</summary><ul><li><code>all</code> (既定値)</li><li><code>ad_hoc</code></li><li><code>credentials</code></li><li><code>execution_environments</code></li><li><code>groups</code></li><li><code>hosts</code></li><li><code>instances</code></li><li><code>inventories</code></li><li><code>job_templates</code></li><li><code>jobs</code></li><li><code>labels</code></li><li><code>notifications</code></li><li><code>organizations</code></li><li><code>projects</code></li><li><code>rbac</code></li><li><code>schedules</code></li><li><code>system</code></li><li><code>teams</code></li><li><code>users</code></li><li><code>workflow_jobs</code></li><li><code>workflow_templates</code></li></ul></details> |
| `AWX_MCP_READ_ONLY` (optional) | サーバーの書き込みツールを除外するか、プロキシセッションを読み取り専用にします。 | `true`<ul><li><code>true</code>, <code>1</code>, <code>yes</code>, <code>on</code> は読み取り専用を有効にします。</li><li><code>false</code>, <code>0</code>, <code>no</code>, <code>off</code> または空文字列は、選択したプリセットとサーバー側の権限に従います。既定値は <code>false</code> です。</li></ul> |
| `AWX_MCP_ALLOWED_JOB_TEMPLATE_IDS` (optional) | ローカルまたは中央サーバーで通常のジョブの起動と再起動を指定したテンプレートに制限します。 | `12,48`<ul><li>正の整数のテンプレート ID をカンマで区切ります。</li><li>未設定の場合は AWX の権限のみを適用します。</li></ul> |
| `AWX_MCP_HOST` (optional) | 中央サーバーの待受アドレスです。 | `127.0.0.1`<ul><li><code>127.0.0.1</code> は既定の IPv4 ループバックアドレス。</li><li><code>::1</code> は IPv6 ループバックアドレス。</li><li>サーバーが待ち受け可能な IP アドレスまたはホスト名。</li></ul> |
| `AWX_MCP_PORT` (optional) | 中央サーバーの待受ポートです。 | `8000`<ul><li><code>8000</code> が既定値。</li><li><code>1</code> から <code>65535</code> までの整数。例は <code>8443</code>。</li></ul> |
| `AWX_MCP_STATELESS_HTTP` (optional) | 中央サーバーでステートレスな Streamable HTTP を有効にします。 | `false`<ul><li><code>true</code>, <code>1</code>, <code>yes</code>, <code>on</code> はステートレス HTTP。</li><li><code>false</code>, <code>0</code>, <code>no</code>, <code>off</code> または空文字列はステートフル HTTP。既定値は <code>false</code> です。</li></ul> |
| `AWX_HTTP_TIMEOUT_READ` (optional) | AWX の HTTP 応答を読み取るタイムアウトを秒で指定します。 | `90`<ul><li><code>90</code> 秒が既定値。</li><li><code>30</code> や <code>120</code> などの正の整数。</li></ul> |
| `ANSIBLE_LOG_LEVEL` (optional) | 診断ログのレベルを指定します。 | `INFO`<ul><li><code>NOTSET</code></li><li><code>DEBUG</code></li><li><code>INFO</code>（既定値）</li><li><code>WARNING</code> または <code>WARN</code></li><li><code>ERROR</code></li><li><code>CRITICAL</code> または <code>FATAL</code></li></ul> |
| `AWX_MCP_USAGE_LOG_FILE` (optional) | ツール利用記録を JSONL ファイルにも出力します。 | `/var/log/awx-mcp/usage.jsonl`<ul><li>書き込み可能な絶対パス、または <code>./usage.jsonl</code> のような相対パス。</li></ul> |
| `AWX_MCP_USAGE_USER` (optional) | プロキシのローカルツール利用記録にラベルを付けます。 | `operator`<ul><li><code>on-call</code> などの文字列。既定値は <code>local</code> です。</li></ul> |
| `AWX_MCP_ACCESS_LOG_FILE` (optional) | 中央サーバーの HTTP アクセスログを JSONL ファイルにも出力します。 | `/var/log/awx-mcp/access.jsonl`<ul><li>書き込み可能な絶対パス、または <code>./access.jsonl</code> のような相対パス。</li></ul> |
| `AWX_MCP_SERVER_LOG_FILE` (optional) | 診断ログをファイルにも出力します。 | `/var/log/awx-mcp/server.log`<ul><li>書き込み可能な絶対パス、または <code>./server.log</code> のような相対パス。</li></ul> |
| `AWX_MCP_SERVER_LOG_FORMAT` (optional) | 診断ログファイルの形式を指定します。 | `json`<ul><li><code>plain</code> は既定のテキスト形式。</li><li><code>json</code> は構造化ログ形式。</li></ul> |
| `AWX_MCP_LOG_BACKUP_COUNT` (optional) | 日次ローテーションしたログファイルの保持数を指定します。 | `7`<ul><li><code>7</code> が既定値。</li><li><code>0</code> はローテーション済みの全ファイルを保持します。</li><li><code>14</code> などの正の整数は保持するファイル数です。</li></ul> |

## TLS

- **中央サーバーへの接続。** 認証を行う TLS リバースプロキシ、またはプロセス内 TLS で呼び出し元のトークンを保護します。プロセス内 TLS は `AWX_MCP_TLS_ENABLE` を `true` に設定し、`AWX_MCP_TLS_CERT` と `AWX_MCP_TLS_KEY` に PEM ファイルのパスを指定します。暗号化された鍵には `AWX_MCP_TLS_KEY_PASSWORD` を使用します。
- **サーバーまたはプロキシからの接続。** `ANSIBLE_SSL_VERIFY` の既定値は `true` です。プライベート CA や証明書の検証エラーには、`ANSIBLE_CA_BUNDLE` に CA の PEM ファイルを指定します。サーバーは AWX、プロキシは中央エンドポイントの証明書を検証します。

## Credential Management (opt-in)

既定のカタログには 141 個のツールが登録されます。ツールの選択と AWX 権限が許可する環境で `AWX_MCP_ENABLE_CREDENTIAL_MANAGEMENT` を `true` に設定すると、`create_credential`、`update_credential`、`create_user`、`update_user` を使用できます。

これらのツールは Form-mode elicitation で機密情報を入力します。入力内容がクライアントやログに残る可能性があるため、信頼できる隔離されたローカル環境でのみ有効にしてください。[セキュリティポリシー](https://github.com/lycorp-jp/awx-mcp/blob/main/SECURITY.md)

<details>
<summary>モジュール別のツール数</summary>

<!-- TOOLSET_SUMMARY:BEGIN -->
<!-- Generated by scripts/gen_tool_docs.py. Do not edit by hand. -->

| Toolset | Default tools | With credential opt-in |
|---------|---------------|------------------------|
| `ad_hoc` | 3 | 3 |
| `credentials` | 5 | 7 |
| `execution_environments` | 5 | 5 |
| `groups` | 7 | 7 |
| `hosts` | 5 | 5 |
| `instances` | 4 | 4 |
| `inventories` | 14 | 14 |
| `job_templates` | 13 | 13 |
| `jobs` | 7 | 7 |
| `labels` | 2 | 2 |
| `notifications` | 3 | 3 |
| `organizations` | 5 | 5 |
| `projects` | 11 | 11 |
| `rbac` | 7 | 7 |
| `schedules` | 5 | 5 |
| `system` | 9 | 9 |
| `teams` | 5 | 5 |
| `users` | 3 | 5 |
| `workflow_jobs` | 11 | 11 |
| `workflow_templates` | 17 | 17 |
<!-- TOOLSET_SUMMARY:END -->

</details>

## プリセット

ローカルサーバーまたは中央サーバーで `--preset` を指定します。既定値は `--access read` です。プリセットと呼び出し元の AWX 権限が書き込みを許可する場合は、サーバーで `--access write` を指定できます。

| プリセット | アクセス | 対象 |
|------------|----------|------|
| `normal` | 読み取り、書き込み | ジョブ、ワークフロー、インベントリー、プロジェクトを参照します。書き込みモードでは、既存テンプレートの起動やジョブのキャンセル、再起動もできます。 |
| `auditor` | 読み取り | AWX の System Auditor または System Administrator が監査ログとシステム情報を参照します。 |
| `administrator` | 読み取り、書き込み | AWX の System Administrator がコントローラーを管理します。 |
| `custom` | 読み取り、書き込み | normal カタログから個別のツールを選びます。プロキシ接続では中央サーバーのツールとアクセス制限が適用されます。 |

### custom

`custom` を選択し、有効にするツール名をカンマ区切りで `AWX_MCP_TOOLS` または `--tools` に指定します。以下はジョブの参照、イベント、標準出力に使うツールです。

`list_jobs,get_job,get_job_events,get_job_stdout`

## 使用例

### normal

起動の例には書き込みモードと対象のジョブテンプレートに対する実行権限が必要です。

```text
### 例 1
ジョブ 42 の状態、最初の失敗イベント 5 件、標準出力の末尾 30 行を表示してください。標準出力が 404 の場合はジョブイベントから出力を取得し、部分的なログであることを示してください。

### 例 2
実行権限のある Daily Inventory Check ジョブテンプレートを探し、起動時の入力項目を表示してください。私が確認したら起動してジョブ ID を知らせてください。
```

### auditor

```text
### 例 1
AWX のアクティビティストリームから最新のインベントリー変更 20 件を確認し、変更者、時刻、変更内容をまとめてください。

### 例 2
AWX ダッシュボードからコントローラー全体のジョブとインベントリーの集計を表示してください。
```

### administrator

どちらの例も AWX の System Administrator 権限と書き込みモードが必要です。

```text
### 例 1
Platform Sandbox 組織が存在するか確認してください。存在しない場合は設定案を表示し、私が確認したら作成してください。

### 例 2
Shared Automation 実行環境が存在するか確認してください。私が確認したら registry.example.com/awx/ee:1.1.0 をグローバルな実行環境として登録し、ID を知らせてください。
```

## リソースと運用プロンプト

`resources/templates/list` で読み取り専用のリソーステンプレートを取得できます。`prompts/list` から失敗ジョブの調査、変更前のインベントリー確認、プロジェクト同期の点検に使うプロンプトを探せます。custom プロキシは選択したツールを公開します。

## ツール

利用できるツールは、プリセット、Toolset、AWX 権限によって決まります。

<details>
<summary><strong>145個すべてのツールを表示</strong></summary>

<!-- TOOL_TABLES:BEGIN -->
<!-- Generated by scripts/gen_tool_docs.py. Do not edit by hand. -->

### `ad_hoc` (3 tools)

| Tool | Access | Summary |
|------|--------|---------|
| `cancel_ad_hoc_command` | Write | Cancel a running AWX ad hoc command. |
| `get_ad_hoc_command` | Read | Get details for one AWX ad hoc command. |
| `run_ad_hoc_command` | Write | Run an AWX ad hoc command. |

### `credentials` (7 tools)

| Tool | Access | Summary |
|------|--------|---------|
| `copy_credential` | Write | Copy an AWX credential. |
| `create_credential` | Write | Create an AWX credential. |
| `delete_credential` | Write | Delete an AWX credential. |
| `get_credential` | Read | Inspect credential metadata and input structure before assignment or updates. |
| `list_credential_types` | Read | List AWX credential types. |
| `list_credentials` | Read | List AWX credentials. |
| `update_credential` | Write | Update AWX credential metadata or inputs. |

### `execution_environments` (5 tools)

| Tool | Access | Summary |
|------|--------|---------|
| `create_execution_environment` | Write | Create an AWX execution environment. |
| `delete_execution_environment` | Write | Delete an AWX execution environment. |
| `get_execution_environment` | Read | Get details for one AWX execution environment. |
| `list_execution_environments` | Read | List AWX execution environments. |
| `update_execution_environment` | Write | Update an AWX execution environment. |

### `groups` (7 tools)

| Tool | Access | Summary |
|------|--------|---------|
| `add_host_to_group` | Write | Add an existing inventory host to a group. |
| `create_group` | Write | Create an AWX group inside an inventory. |
| `delete_group` | Write | Delete an AWX group. |
| `get_group` | Read | Get details for one AWX group. |
| `list_groups` | Read | List AWX inventory groups. |
| `remove_host_from_group` | Write | Remove AWX host membership from a group. |
| `update_group` | Write | Update AWX group metadata and variables. |

### `hosts` (5 tools)

| Tool | Access | Summary |
|------|--------|---------|
| `create_host` | Write | Create a machine record by name or IP in an inventory. |
| `delete_host` | Write | Permanently delete the AWX host record and detach all group memberships. |
| `get_host` | Read | Inspect host variables, inventory and state before changes. |
| `list_hosts` | Read | List AWX hosts. |
| `update_host` | Write | Update AWX host metadata and variables. |

### `instances` (4 tools)

| Tool | Access | Summary |
|------|--------|---------|
| `get_instance` | Read | Get details for one AWX cluster instance. |
| `get_instance_group` | Read | Get details for one AWX instance group. |
| `list_instance_groups` | Read | List AWX instance groups. |
| `list_instances` | Read | List AWX cluster instances. |

### `inventories` (14 tools)

| Tool | Access | Summary |
|------|--------|---------|
| `cancel_inventory_update` | Write | Cancel a running AWX inventory update. |
| `create_inventory` | Write | Create an AWX inventory in an organization. |
| `create_inventory_source` | Write | Create an AWX inventory source for dynamic host sync. |
| `delete_inventory` | Write | Delete an AWX inventory. |
| `delete_inventory_source` | Write | Delete an AWX inventory source. |
| `get_inventory` | Read | Read inventory metadata, variables and related URLs before changes. |
| `get_inventory_source` | Read | Get details for one AWX inventory source. |
| `get_inventory_update` | Read | Get details for one AWX inventory update. |
| `list_inventories` | Read | List AWX inventories. |
| `list_inventory_sources` | Read | List AWX inventory sources. |
| `list_inventory_updates` | Read | List AWX inventory source sync history. |
| `sync_inventory_source` | Write | Start an AWX inventory source sync. |
| `update_inventory` | Write | Update AWX inventory metadata. |
| `update_inventory_source` | Write | Update an existing AWX inventory source. |

### `job_templates` (13 tools)

| Tool | Access | Summary |
|------|--------|---------|
| `associate_credential_with_template` | Write | Associate a credential with an AWX job template. |
| `copy_job_template` | Write | Create a copy of an AWX job template. |
| `create_job_template` | Write | Create an AWX job template for single playbook execution. |
| `delete_job_template` | Write | Delete an AWX job template. |
| `delete_job_template_survey` | Write | Delete the survey spec from an AWX job template. |
| `disassociate_credential_from_template` | Write | Disassociate a credential from an AWX job template. |
| `get_job_template` | Read | Inspect playbook, inventory and launch settings before launch_job. |
| `get_job_template_survey` | Read | Get the survey spec for an AWX job template. |
| `launch_job` | Write | Launch a single AWX playbook execution from a job template. |
| `list_job_templates` | Read | List AWX job templates for single playbook executions. |
| `list_template_credentials` | Read | List credentials attached to an AWX job template. |
| `set_job_template_survey` | Write | Set the survey spec for an AWX job template. |
| `update_job_template` | Write | Update an existing AWX job template. |

### `jobs` (7 tools)

| Tool | Access | Summary |
|------|--------|---------|
| `cancel_job` | Write | Stop a running playbook job. |
| `get_job` | Read | Track a playbook run by job_id from list_jobs, launch_job or relaunch_job. |
| `get_job_events` | Read | Read task history for a regular job. |
| `get_job_host_summaries` | Read | Read per-host successes, changes and failures for a regular job. |
| `get_job_stdout` | Read | Read rendered output of a regular playbook job. |
| `list_jobs` | Read | List regular playbook runs, newest first. |
| `relaunch_job` | Write | Relaunch a completed or failed AWX regular playbook job. |

### `labels` (2 tools)

| Tool | Access | Summary |
|------|--------|---------|
| `create_label` | Write | Create an AWX label in an organization. |
| `list_labels` | Read | List AWX labels. |

### `notifications` (3 tools)

| Tool | Access | Summary |
|------|--------|---------|
| `get_notification_template` | Read | Get details for one AWX notification template. |
| `list_notification_templates` | Read | List AWX notification templates. |
| `test_notification_template` | Write | Send a test event through an AWX notification template. |

### `organizations` (5 tools)

| Tool | Access | Summary |
|------|--------|---------|
| `create_organization` | Write | Create an AWX organization. |
| `delete_organization` | Write | Delete an AWX organization. |
| `get_organization` | Read | Get details for one AWX organization. |
| `list_organizations` | Read | List AWX organizations. |
| `update_organization` | Write | Update an AWX organization. |

### `projects` (11 tools)

| Tool | Access | Summary |
|------|--------|---------|
| `cancel_project_update` | Write | Cancel a running AWX project update. |
| `create_project` | Write | Create an AWX project for playbook content. |
| `delete_project` | Write | Delete an AWX project. |
| `get_project` | Read | Inspect SCM settings, organization and update status. |
| `get_project_update` | Read | Get details for one AWX project update. |
| `get_project_update_stdout` | Read | Get AWX stdout logs for a project update. |
| `list_project_playbooks` | Read | List AWX playbooks discovered in a project. |
| `list_project_updates` | Read | List AWX project SCM sync history. |
| `list_projects` | Read | List AWX projects. |
| `sync_project` | Write | Start an AWX project SCM sync. |
| `update_project` | Write | Update AWX project metadata and SCM settings. |

### `rbac` (7 tools)

| Tool | Access | Summary |
|------|--------|---------|
| `get_role` | Read | Get details for one AWX RBAC role. |
| `grant_role_to_team` | Write | Grant an AWX role to a team. |
| `grant_role_to_user` | Write | Grant an AWX role to a user. |
| `list_object_roles` | Read | List AWX RBAC roles for one specific resource. |
| `list_roles` | Read | List all AWX RBAC roles. |
| `revoke_role_from_team` | Write | Revoke an AWX role from a team. |
| `revoke_role_from_user` | Write | Revoke an AWX role from a user. |

### `schedules` (5 tools)

| Tool | Access | Summary |
|------|--------|---------|
| `create_schedule` | Write | Create an AWX schedule for recurring launches. |
| `delete_schedule` | Write | Delete an AWX schedule. |
| `get_schedule` | Read | Get details for one AWX schedule. |
| `list_schedules` | Read | List AWX schedules, optionally filtered by template. |
| `update_schedule` | Write | Update an AWX schedule. |

### `system` (9 tools)

| Tool | Access | Summary |
|------|--------|---------|
| `get_ansible_version` | Read | Get AWX/Ansible controller version and health information. |
| `get_config` | Read | Get AWX instance configuration metadata. |
| `get_dashboard_stats` | Read | Get AWX dashboard summary statistics. |
| `get_system_job` | Read | Track maintenance status, result and timing by job_id. |
| `get_system_job_template` | Read | Get details for a specific AWX system job template. |
| `launch_system_job` | Write | Launch an AWX maintenance system job from a system job template. |
| `list_activity_stream` | Read | List AWX activity stream audit entries. |
| `list_system_job_templates` | Read | List AWX system job templates for maintenance operations. |
| `list_system_jobs` | Read | List AWX system job executions. |

### `teams` (5 tools)

| Tool | Access | Summary |
|------|--------|---------|
| `create_team` | Write | Create an AWX team within an organization. |
| `delete_team` | Write | Delete an AWX team. |
| `get_team` | Read | Get details for one AWX team. |
| `list_teams` | Read | List AWX teams, optionally scoped to an organization. |
| `update_team` | Write | Update an AWX team. |

### `users` (5 tools)

| Tool | Access | Summary |
|------|--------|---------|
| `create_user` | Write | Create an AWX user account. |
| `delete_user` | Write | Delete an AWX user account. |
| `get_user` | Read | Get details for one AWX user. |
| `list_users` | Read | List AWX users. |
| `update_user` | Write | Update an AWX user account. |

### `workflow_jobs` (11 tools)

| Tool | Access | Summary |
|------|--------|---------|
| `approve_workflow` | Write | Approve a pending AWX workflow approval request. |
| `cancel_workflow_job` | Write | Cancel a running AWX workflow orchestration run. |
| `deny_workflow` | Write | Deny a pending AWX workflow approval request. |
| `get_workflow_approval` | Read | Get details for a specific AWX workflow approval request. |
| `get_workflow_approval_template` | Read | Get a workflow job template node by ID (may or may not be an approval node). |
| `get_workflow_job` | Read | Track workflow status and node progress by job_id. |
| `list_workflow_approval_templates` | Read | List AWX workflow approval template nodes. |
| `list_workflow_approvals` | Read | List AWX workflow approval requests, optionally filtered by status. |
| `list_workflow_job_nodes` | Read | List node outcomes for an executed AWX workflow job. |
| `list_workflow_jobs` | Read | List AWX workflow orchestration runs, optionally filtered by status. |
| `relaunch_workflow_job` | Write | Relaunch a completed or failed AWX workflow orchestration run. |

### `workflow_templates` (17 tools)

| Tool | Access | Summary |
|------|--------|---------|
| `add_workflow_node_always_link` | Write | Add an AWX workflow always-run edge between template nodes. |
| `add_workflow_node_failure_link` | Write | Add an AWX workflow failure edge between template nodes. |
| `add_workflow_node_success_link` | Write | Add an AWX workflow success edge between template nodes. |
| `copy_workflow_template` | Write | Create a copy of an AWX workflow template. |
| `create_workflow_template` | Write | Create an AWX workflow template for multi-step orchestration. |
| `create_workflow_template_node` | Write | Create a node in an AWX workflow template. |
| `delete_workflow_template` | Write | Delete an AWX workflow template. |
| `delete_workflow_template_node` | Write | Delete an AWX workflow template node. |
| `delete_workflow_template_survey` | Write | Delete the survey spec from an AWX workflow template. |
| `get_workflow_template` | Read | Inspect orchestration and readiness before launch_workflow. |
| `get_workflow_template_node` | Read | Get details for a specific AWX workflow template node. |
| `get_workflow_template_survey` | Read | Get the survey spec for an AWX workflow template. |
| `launch_workflow` | Write | Launch an AWX multi-step workflow from a workflow template. |
| `list_workflow_template_nodes` | Read | List nodes defined in an AWX workflow template. |
| `list_workflow_templates` | Read | List AWX workflow templates for multi-step orchestration. |
| `set_workflow_template_survey` | Write | Set the survey spec for an AWX workflow template. |
| `update_workflow_template` | Write | Update an existing AWX workflow template. |
<!-- TOOL_TABLES:END -->

</details>

## トラブルシューティング

[トラブルシューティングガイド](https://github.com/lycorp-jp/awx-mcp/blob/main/docs/troubleshooting.ja.md)

## コントリビューション

コントリビューションを歓迎します。Issue の提出、変更の提案、PR のオープン方法については [CONTRIBUTING.md](https://github.com/lycorp-jp/awx-mcp/blob/main/CONTRIBUTING.md) を参照してください。

## 行動規範

このプロジェクトは[行動規範](https://github.com/lycorp-jp/awx-mcp/blob/main/CODE_OF_CONDUCT.md)に従います。参加することで、その条項に同意したものとみなされます。

## 変更履歴

主な変更の履歴は [CHANGELOG.md](https://github.com/lycorp-jp/awx-mcp/blob/main/CHANGELOG.md) を参照してください。

## セキュリティポリシー

脆弱性の開示、脅威モデル、セキュリティ履歴については [SECURITY.md](https://github.com/lycorp-jp/awx-mcp/blob/main/SECURITY.md) を参照してください。

---

## ライセンス

Apache License 2.0 - 詳細は [LICENSE](https://github.com/lycorp-jp/awx-mcp/blob/main/LICENSE) を参照してください。
