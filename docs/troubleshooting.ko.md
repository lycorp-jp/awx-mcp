# 문제 해결

[설치와 설정](https://github.com/lycorp-jp/awx-mcp/blob/main/README.ko.md#설정)

## 연결 진단

`--check`를 지원하는 빌드에서 문제가 난 클라이언트와 같은 환경으로 실행하세요. 자격 증명은 환경 변수로 전달합니다. 명령은 진단을 끝내고 종료합니다.

```bash
ANSIBLE_BASE_URL=https://awx.example.com/ awx-mcp --check
awx-mcp --check --remote https://awx-mcp.example.com/mcp
```

직접 연결에서는 AWX ping과 인증된 계정의 사용자명 및 역할을 확인합니다. 사용자명과 비밀번호로 인증할 때는 AWX 세션에 로그인한 뒤 토큰을 발급받지 않고 현재 계정을 조회합니다. 원격 연결에서는 Streamable HTTP MCP 세션을 초기화하고, 지원하는 읽기 전용 목록 Tool이 있으면 최대 한 건만 요청해 AWX 접근을 확인합니다. `AWX authentication unverified`가 표시되면 MCP 서버에 연결되는 것까지 확인한 상태입니다.

## 실패한 Job 조사

1. `list_jobs(status="failed", limit=5)`로 일반 Job ID를 찾으세요. Workflow에서는 `get_workflow_job(job_id=...)`과 `list_workflow_job_nodes(job_id=...)`로 실패한 하위 Job을 확인합니다.
2. `get_job(job_id=...)`과 `get_job_events(job_id=..., limit=20)`로 상태와 Task 실행 순서를 확인합니다. 이벤트가 더 있으면 다음 조회의 `offset`에 응답의 `offset + returned`를 넣으세요.
3. `get_job_host_summaries(job_id=...)`로 영향을 받은 Host를 확인하고, 자세한 오류 맥락은 `get_job_stdout(job_id=..., format="txt")`으로 조회합니다. 재실행을 검토하기 전에 Job과 Event ID, 가장 먼저 실패한 Task, 아직 확보하지 못한 근거를 기록하세요.

## 실행 직후 종료되는 경우

- **AWX URL이 필요하다는 오류.** 로컬 stdio 서버와 중앙 서버에는 `ANSIBLE_BASE_URL`을 설정하세요. 프록시는 `--remote` 또는 `AWX_MCP_REMOTE_URL`에 지정한 중앙 MCP URL에 연결합니다.
- **인증이 필요하다는 오류.** 프록시에는 개인 `ANSIBLE_TOKEN`을 설정하세요. 로컬 서버는 `ANSIBLE_USERNAME`과 `ANSIBLE_PASSWORD`를 함께 사용할 수도 있습니다. 중앙 서버에 직접 연결할 때는 호출자의 토큰을 `Authorization` header로 보냅니다.
- **클라이언트가 `uvx`를 찾지 못하는 경우.** 클라이언트를 실행한 프로세스의 `PATH`를 확인하고, 필요하면 `uvx`의 절대 경로를 설정하세요.

## 연결 거부 또는 timeout

오류가 난 프로세스의 연결 대상을 확인하세요. 프록시는 중앙 서버의 `/mcp`에 연결하고 서버는 `ANSIBLE_BASE_URL`에 연결합니다. 수신 포트와 네트워크 경로를 먼저 확인하세요. AWX 응답 자체가 느리면 `AWX_HTTP_TIMEOUT_READ`를 조정할 수 있습니다.

## MCP 클라이언트 설정 형식 오류

사용 중인 클라이언트의 설정 형식을 확인하세요. JSON `env`의 값은 문자열로 전달합니다. Boolean 환경변수도 `"true"` 또는 `"false"`로 입력하세요.

## 403 Forbidden 또는 목록에 없는 도구

토큰 Scope와 대상 리소스의 AWX 권한을 확인하세요. Job 실행에는 Write scope와 템플릿 실행 권한이 필요합니다. 목록에서 도구를 찾을 수 없으면 중앙 서버의 프리셋, 읽기 전용 설정, custom 목록을 확인하세요.

## 진단 로그

`ANSIBLE_LOG_LEVEL=DEBUG`를 설정해 실패 요청을 확인할 수 있습니다. 로그를 공유할 때는 토큰, 민감한 변수, Job 데이터를 가리세요.
