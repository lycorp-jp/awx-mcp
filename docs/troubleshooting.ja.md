# トラブルシューティング

[インストールと設定](https://github.com/lycorp-jp/awx-mcp/blob/main/README.ja.md#設定)

## 接続チェック

`--check` を利用できるビルドで、問題が起きたクライアントと同じ環境から実行してください。認証情報は環境変数で渡します。診断が完了するとコマンドは終了します。

```bash
ANSIBLE_BASE_URL=https://awx.example.com/ awx-mcp --check
awx-mcp --check --remote https://awx-mcp.example.com/mcp
```

直接接続では AWX の ping と、認証されたユーザー名およびロールを確認します。ユーザー名とパスワードを使用する場合は AWX のセッションにログインし、トークンを作成せずに現在のアカウントを照会します。リモート接続では Streamable HTTP の MCP セッションを初期化し、対応する読み取り専用の一覧取得ツールがあれば最大 1 件の取得を試して AWX へのアクセスを確認します。`AWX authentication unverified` は MCP サーバーへの接続まで確認できたことを示します。

## 失敗したジョブの調査

1. `list_jobs(status="failed", limit=5)` で通常のジョブ ID を特定します。ワークフロージョブは `get_workflow_job(job_id=...)` と `list_workflow_job_nodes(job_id=...)` で失敗した子ジョブを確認します。
2. `get_job(job_id=...)` と `get_job_events(job_id=..., limit=20)` でステータスとタスクの実行順序を確認します。続きがある場合、次の `offset` にレスポンスの `offset + returned` を指定します。
3. `get_job_host_summaries(job_id=...)` で影響を受けたホストを調べ、詳しいエラーは `get_job_stdout(job_id=..., format="txt")` で確認します。再実行を検討する前に、ジョブとイベントの ID、最初に失敗したタスク、まだ揃っていない情報を記録します。

## 起動直後に終了する

- **AWX URL が必要というエラー。** ローカル stdio サーバーと中央サーバーには `ANSIBLE_BASE_URL` を設定します。プロキシは `--remote` または `AWX_MCP_REMOTE_URL` で指定した中央 MCP URL に接続します。
- **認証が必要というエラー。** プロキシには個人の `ANSIBLE_TOKEN` を設定します。ローカルサーバーでは `ANSIBLE_USERNAME` と `ANSIBLE_PASSWORD` も使用できます。中央サーバーに直接接続する場合は、呼び出し元のトークンを `Authorization` ヘッダーに設定します。
- **クライアントが `uvx` を見つけられない。** クライアントの `PATH` を確認し、必要に応じて `uvx` の絶対パスを指定します。

## 接続拒否またはタイムアウト

失敗したプロセスの接続先を確認します。プロキシは中央サーバーの `/mcp` に接続し、サーバーは `ANSIBLE_BASE_URL` に接続します。待受ポートとネットワーク経路を確認したうえで、AWX の応答が遅い場合は `AWX_HTTP_TIMEOUT_READ` を調整します。

## MCP クライアントの設定形式エラー

使用中のクライアントに対応する設定形式を確認します。JSON の `env` に設定する値は文字列です。真偽値の環境変数にも `"true"` または `"false"` を使用します。

## 403 Forbidden またはツールが見つからない

トークンのスコープと対象リソースの AWX 権限を確認します。ジョブの起動には Write スコープとテンプレートの実行権限が必要です。ツール一覧に表示されない場合は中央サーバーのプリセット、読み取り専用設定、custom の選択を確認します。

## 診断ログ

`ANSIBLE_LOG_LEVEL=DEBUG` で失敗したリクエストを調べられます。ログを共有する際はトークン、機密変数、ジョブデータを伏せてください。
