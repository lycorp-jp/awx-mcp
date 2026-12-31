# AWX MCP Server

MCP 클라이언트에서 AWX를 사용하세요. 로컬 stdio 서버와 공유 Streamable HTTP 서버 모두 호출자의 AWX 권한으로 동작합니다.

[![CI](https://github.com/lycorp-jp/awx-mcp/actions/workflows/ci.yml/badge.svg)](https://github.com/lycorp-jp/awx-mcp/actions/workflows/ci.yml)
[![CodeQL](https://img.shields.io/github/actions/workflow/status/lycorp-jp/awx-mcp/codeql.yml?branch=main&label=CodeQL)](https://github.com/lycorp-jp/awx-mcp/actions/workflows/codeql.yml)
[![OpenSSF Scorecard](https://img.shields.io/github/actions/workflow/status/lycorp-jp/awx-mcp/scorecard.yml?branch=main&label=OpenSSF%20Scorecard)](https://github.com/lycorp-jp/awx-mcp/actions/workflows/scorecard.yml)
[![Release](https://img.shields.io/github/v/release/lycorp-jp/awx-mcp)](https://github.com/lycorp-jp/awx-mcp/releases)
![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![License](https://img.shields.io/badge/License-Apache_2.0-blue)
![MCP Tools](https://img.shields.io/badge/MCP_Tools-145-blue)
![AWX API v2 / 24.6.1 reference](https://img.shields.io/badge/AWX_API_v2-24.6.1_reference-EE0000?logo=redhat&logoColor=white)

[English](https://github.com/lycorp-jp/awx-mcp/blob/main/README.md) | [日本語](https://github.com/lycorp-jp/awx-mcp/blob/main/README.ja.md)

## 빠른 시작

명령을 실행할 호스트에 [uv](https://docs.astral.sh/uv/)를 설치하세요.

### For Admin (awx-mcp server)

`normal` 프리셋의 읽기 모드로 공유 서버를 시작합니다. 기본 수신 주소는 `127.0.0.1:8000`입니다.

```bash
ANSIBLE_BASE_URL=https://awx.example.com/ \
  uvx --from awx-mcp==1.1.0 awx-mcp --serve --preset normal
```

사용자에게 공개한 `/mcp` endpoint를 전달하세요. 각 요청은 호출자의 AWX 토큰을 사용합니다.

### For User (awx-mcp Client)

클라이언트 환경의 `ANSIBLE_TOKEN`에 개인 AWX 토큰을 설정하고, 예시 URL을 관리자가 알려준 endpoint로 바꾸세요.

- [Codex](#codex)는 TOML 설정을 읽습니다.
- [Claude Code](#claude-code)는 프로젝트의 `.mcp.json`을 읽습니다.

클라이언트를 시작한 뒤 최근 실패한 AWX Job 목록을 요청해 보세요.

## 호환성

| 구성 요소 | 기준 |
|-----------|------|
| AWX REST API v2 | [AWX 24.6.1](https://github.com/ansible/awx/releases/tag/24.6.1) 소스 태그를 기준으로 프리셋의 API 경로와 권한을 검토했습니다. CI는 mock AWX HTTP 응답으로 연동을 검증합니다. |
| Python | 3.10 이상. CI는 3.10부터 3.13까지 실행합니다. |
| MCP 전송 | stdio와 Streamable HTTP. 기존 SSE는 `--serve --sse`와 `/sse`를 사용합니다. |

## 기능

| 기능 | 설명 |
|------|------|
| AWX REST API v2용 MCP 도구 145개 | Job, Inventory, Workflow, Project 등 AWX 리소스를 조회하고 관리합니다. |
| 사용자 프리셋 | `normal`, `auditor`, `administrator`, `custom`을 선택할 수 있습니다. |
| stdio와 Streamable HTTP | 로컬 프로세스나 공유 endpoint에 연결합니다. |
| 읽기 전용 | `AWX_MCP_READ_ONLY=true`로 서버 또는 프록시 세션을 읽기 전용으로 설정합니다. |
| 패키지 하나로 서버와 클라이언트 지원 | `--serve`는 중앙 서버, `--remote`는 클라이언트의 stdio 프록시를 실행합니다. |
| 서버 사용 통계 | 중앙 서버는 사용자별 도구 사용 기록과 HTTP access log를 JSONL로 stdout에 출력합니다. |

## 설치

### For Admin (awx-mcp server)

위 명령은 [PyPI](https://pypi.org/project/awx-mcp/)에서 지정 버전을 설치합니다. 패키지가 게시되기 전에 공식 Git 저장소로 실행하려면 아래 명령에 동일한 실행 옵션을 붙이세요.

```bash
uvx --from 'git+https://github.com/lycorp-jp/awx-mcp@main' awx-mcp
```

직접 HTTP 연결, replica, 서버 운영은 [배포 가이드](https://github.com/lycorp-jp/awx-mcp/blob/main/docs/deployment.ko.md)를 참고하세요. 로컬 이미지는 `docker build -t awx-mcp:local .`로 만들 수 있습니다.

### For User (awx-mcp Client)

아래 예시는 공유 서버에 읽기 전용으로 연결합니다. 로컬 stdio를 쓰려면 `ANSIBLE_BASE_URL`을 설정하고 `--remote <URL>`을 `--stdio --preset normal`로 바꾸세요.

<a name="codex"></a>

<details open>
<summary>Codex</summary>

`~/.codex/config.toml`

```toml
[mcp_servers.awx]
command = "uvx"
args = ["--from", "awx-mcp==1.1.0", "awx-mcp", "--remote", "https://awx-mcp.example.com/mcp", "--read-only"]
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
      "args": ["--from", "awx-mcp==1.1.0", "awx-mcp", "--remote", "https://awx-mcp.example.com/mcp", "--read-only"],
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
      "args": ["--from", "awx-mcp==1.1.0", "awx-mcp", "--remote", "https://awx-mcp.example.com/mcp", "--read-only"],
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
        "command": ["uvx", "--from", "awx-mcp==1.1.0", "awx-mcp", "--remote", "https://awx-mcp.example.com/mcp", "--read-only"],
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
      "args": ["--from", "awx-mcp==1.1.0", "awx-mcp", "--remote", "https://awx-mcp.example.com/mcp", "--read-only"],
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
      "args": ["--from", "awx-mcp==1.1.0", "awx-mcp", "--remote", "https://awx-mcp.example.com/mcp", "--read-only"],
      "env": {"ANSIBLE_TOKEN": "${env:ANSIBLE_TOKEN}"}
    }
  }
}
```

</details>

<details>
<summary>agy cli (Gemini)</summary>

`ANSIBLE_TOKEN`을 설정한 환경에서 `agy`를 실행하세요.

```bash
agy mcp add awx -- uvx --from awx-mcp==1.1.0 awx-mcp \
  --remote https://awx-mcp.example.com/mcp --read-only
```

</details>

## 설정

환경변수는 해당 값을 사용하는 프로세스에 설정합니다. AWX의 **User Profile** > **Tokens** > **Add**에서 개인 토큰을 발급하세요. 조회에는 Read scope를, 쓰기 작업에는 Write scope와 해당 AWX 권한을 사용합니다.

| 설정 | Required | Optional | 설명 |
|------|----------|----------|------|
| `ANSIBLE_BASE_URL` | 로컬, 중앙 서버 | | AWX 기본 URL.<br>예 `https://awx.example.com/`. |
| `ANSIBLE_TOKEN` | 프록시 | 로컬 인증 | 개인 AWX API 토큰.<br>Read 또는 Write scope. |
| `ANSIBLE_USERNAME` | 로컬 비밀번호 인증 시 | | AWX 사용자 이름.<br>`ANSIBLE_PASSWORD`와 함께 설정. |
| `ANSIBLE_PASSWORD` | 로컬 비밀번호 인증 시 | | AWX 비밀번호.<br>`ANSIBLE_USERNAME`과 함께 설정. |
| `AWX_MCP_REMOTE_URL` | `--remote`를 생략한 프록시 | | 프록시가 연결할 중앙 MCP endpoint.<br>예 `https://awx-mcp.example.com/mcp`. |
| `AWX_MCP_PRESET` | | 사용 가능 | 도구 프리셋 선택.<br>`normal`, `auditor`, `administrator`, `custom`. |
| `AWX_MCP_ACCESS` | | 사용 가능 | 선택한 프리셋의 접근 모드.<br>기본 `read` 또는 `write`. `auditor`는 읽기 전용. |
| `AWX_MCP_TOOLS` | `--tools`를 생략한 `custom` | | normal 카탈로그의 개별 도구 선택.<br>쉼표로 구분한 이름. |
| `AWX_MCP_TOOLSETS` | | 로컬, 중앙 서버 | 서버에 등록할 모듈 범위.<br>기본 `all` 또는 쉼표로 구분한 모듈 이름. |
| `AWX_MCP_READ_ONLY` | | 사용 가능 | 서버의 쓰기 도구를 제거하거나 프록시 세션을 좁힘.<br>`true` 또는 `false`. 읽기 프리셋을 선택하지 않으면 기본 `false`. |
| `AWX_MCP_HOST` | | 중앙 서버 | 서버 수신 주소.<br>기본 `127.0.0.1`. |
| `AWX_MCP_PORT` | | 중앙 서버 | 서버 수신 포트.<br>기본 `8000`. |
| `AWX_MCP_STATELESS_HTTP` | | 중앙 서버 | Replica용 무상태 Streamable HTTP 설정.<br>`true` 또는 `false`. 기본 `false`. |
| `AWX_HTTP_TIMEOUT_READ` | | 로컬, 중앙 서버 | AWX 응답을 읽는 제한 시간(초).<br>기본 `90`. |
| `ANSIBLE_LOG_LEVEL` | | 사용 가능 | 진단 로그 수준.<br>`DEBUG`, `INFO`(기본), `WARNING`, `ERROR`, `CRITICAL`. |
| `AWX_MCP_USAGE_LOG_FILE` | | 사용 가능 | 도구 사용 기록을 JSONL 파일에 추가로 저장.<br>쓰기 가능한 파일 경로. |
| `AWX_MCP_USAGE_USER` | | 프록시 | 프록시의 로컬 사용 기록에 표시할 이름.<br>선택 문자열. |
| `AWX_MCP_ACCESS_LOG_FILE` | | 중앙 서버 | HTTP access log를 JSONL 파일에 추가로 저장.<br>쓰기 가능한 파일 경로. |
| `AWX_MCP_SERVER_LOG_FILE` | | 사용 가능 | 진단 로그를 파일에 추가로 저장.<br>쓰기 가능한 파일 경로. |
| `AWX_MCP_SERVER_LOG_FORMAT` | | 사용 가능 | 진단 로그 파일 형식.<br>기본 `plain` 또는 `json`. |
| `AWX_MCP_LOG_BACKUP_COUNT` | | 사용 가능 | 일 단위로 순환한 로그의 보관 개수.<br>기본 `7`, 0 이상의 정수. |

## TLS

- **중앙 서버로 들어오는 연결.** 인증을 처리하는 TLS reverse proxy를 사용하거나 `AWX_MCP_TLS_ENABLE`을 `true`로 설정해 토큰을 보호하세요. `AWX_MCP_TLS_CERT`와 `AWX_MCP_TLS_KEY`에 PEM 경로를 지정합니다. 암호화된 키에는 `AWX_MCP_TLS_KEY_PASSWORD`를 사용하세요.
- **서버나 프록시에서 나가는 연결.** `ANSIBLE_SSL_VERIFY`의 기본값은 `true`입니다. 사설 CA를 사용하거나 검증 오류가 나면 `ANSIBLE_CA_BUNDLE`에 CA의 PEM 파일을 지정하세요. 서버는 AWX를 검증하고 프록시는 중앙 endpoint를 검증합니다.

## Credential Management (opt-in)

기본 카탈로그에는 도구 141개가 등록됩니다. 도구 선택과 AWX 권한이 허용하는 환경에서 `AWX_MCP_ENABLE_CREDENTIAL_MANAGEMENT`를 `true`로 설정하면 `create_credential`, `update_credential`, `create_user`, `update_user`를 활성화할 수 있습니다.

이 도구들은 Form-mode elicitation으로 민감한 입력을 받습니다. 입력이 클라이언트나 로그에 남을 수 있으므로 신뢰할 수 있는 격리된 로컬 환경에서만 활성화하세요. [보안 정책](https://github.com/lycorp-jp/awx-mcp/blob/main/SECURITY.md)

<details>
<summary>모듈별 도구 수</summary>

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

## 프리셋

로컬 서버 또는 중앙 서버에서 `--preset`을 지정합니다. 기본값은 `--access read`입니다. 프리셋이 쓰기 모드를 지원하고 호출자의 AWX 권한이 허용할 때 서버에서 `--access write`를 지정할 수 있습니다.

| 프리셋 | 접근 모드 | 범위 |
|--------|-----------|------|
| `normal` | 읽기, 쓰기 | Job, Workflow, Inventory, Project를 조회합니다. 쓰기 모드에서는 기존 템플릿 실행과 Job 취소, 재실행을 할 수 있습니다. |
| `auditor` | 읽기 | AWX System Auditor 또는 System Administrator가 감사 이력과 시스템 정보를 조회합니다. |
| `administrator` | 읽기, 쓰기 | AWX System Administrator가 Controller를 관리합니다. |
| `custom` | 읽기, 쓰기 | normal 카탈로그에서 도구를 개별 선택합니다. 프록시에서는 중앙 서버가 허용한 도구와 접근 범위가 적용됩니다. |

### custom

`custom`을 선택하고, 활성화할 도구 이름을 쉼표로 구분해 `AWX_MCP_TOOLS` 또는 `--tools`에 지정하세요. 아래 목록은 Job 조회, 이벤트 확인, stdout 확인에 필요한 도구입니다.

`list_jobs,get_job,get_job_events,get_job_stdout`

## 사용 예시

### normal

Job 실행 예시에는 쓰기 모드와 해당 Job Template의 Execute 권한이 필요합니다.

```text
### 예시 1
Job 42의 상태와 최근 이벤트 5개를 보여줘.

### 예시 2
내게 실행 권한이 있는 Daily Inventory Check Job Template을 찾아서 입력값을 보여줘. 내가 확인하면 실행하고 Job ID를 알려줘.
```

### auditor

```text
### 예시 1
AWX Activity Stream의 최근 Inventory 변경 20건에서 누가 언제 무엇을 변경했는지 정리해 줘.

### 예시 2
AWX Dashboard에서 Controller 전체의 Job과 Inventory 집계를 보여줘.
```

### administrator

두 예시 모두 AWX System Administrator 권한과 쓰기 모드가 필요합니다.

```text
### 예시 1
Platform Sandbox Organization이 이미 있는지 확인해 줘. 없으면 생성할 설정을 보여주고, 내가 확인하면 만들어 줘.

### 예시 2
Shared Automation Execution Environment가 있는지 확인해 줘. 내가 확인하면 registry.example.com/awx/ee:1.1.0을 전역 Execution Environment로 등록하고 ID를 알려줘.
```

## 리소스와 운영 프롬프트

`resources/templates/list`로 읽기 전용 리소스 템플릿을 확인하세요. `prompts/list`에서는 실패 Job 분석, 변경 전 Inventory 점검, Project 동기화 확인 프롬프트를 찾을 수 있습니다. custom 프록시는 선택한 도구를 제공합니다.

## 도구

호출자가 쓸 수 있는 도구는 프리셋, Toolset, AWX 권한에 따라 정해집니다.

<details>
<summary><strong>전체 145개 도구 보기</strong></summary>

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
| `get_credential` | Read | Get details for one AWX credential. |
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
| `add_host_to_group` | Write | Associate an existing AWX host with a group. |
| `create_group` | Write | Create an AWX group inside an inventory. |
| `delete_group` | Write | Delete an AWX group. |
| `get_group` | Read | Get details for one AWX group. |
| `list_groups` | Read | List AWX inventory groups. |
| `remove_host_from_group` | Write | Remove AWX host membership from a group. |
| `update_group` | Write | Update AWX group metadata and variables. |

### `hosts` (5 tools)

| Tool | Access | Summary |
|------|--------|---------|
| `create_host` | Write | Create an AWX host in an inventory. |
| `delete_host` | Write | Delete an AWX host. |
| `get_host` | Read | Get details for one AWX host. |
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
| `get_inventory` | Read | Get details for one AWX inventory. |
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
| `get_job_template` | Read | Get details for a specific AWX job template. |
| `get_job_template_survey` | Read | Get the survey spec for an AWX job template. |
| `launch_job` | Write | Launch a single AWX playbook execution from a job template. |
| `list_job_templates` | Read | List AWX job templates for single playbook executions. |
| `list_template_credentials` | Read | List credentials attached to an AWX job template. |
| `set_job_template_survey` | Write | Set the survey spec for an AWX job template. |
| `update_job_template` | Write | Update an existing AWX job template. |

### `jobs` (7 tools)

| Tool | Access | Summary |
|------|--------|---------|
| `cancel_job` | Write | Cancel a running AWX regular playbook job. |
| `get_job` | Read | Get details for a single AWX playbook execution job. |
| `get_job_events` | Read | Get event stream records for a specific AWX regular job. |
| `get_job_host_summaries` | Read | Get AWX per-host result summaries for a regular playbook job. |
| `get_job_stdout` | Read | Get stdout logs for a specific AWX regular playbook job. |
| `list_jobs` | Read | List AWX regular playbook jobs, optionally filtered by status. |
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
| `get_project` | Read | Get details for one AWX project. |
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
| `get_system_job` | Read | Get details for a specific AWX maintenance system job run. |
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
| `get_workflow_job` | Read | Get details for a single AWX workflow orchestration run. |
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
| `get_workflow_template` | Read | Get details for a specific AWX workflow template. |
| `get_workflow_template_node` | Read | Get details for a specific AWX workflow template node. |
| `get_workflow_template_survey` | Read | Get the survey spec for an AWX workflow template. |
| `launch_workflow` | Write | Launch an AWX multi-step workflow from a workflow template. |
| `list_workflow_template_nodes` | Read | List nodes defined in an AWX workflow template. |
| `list_workflow_templates` | Read | List AWX workflow templates for multi-step orchestration. |
| `set_workflow_template_survey` | Write | Set the survey spec for an AWX workflow template. |
| `update_workflow_template` | Write | Update an existing AWX workflow template. |
<!-- TOOL_TABLES:END -->

</details>

## 문제 해결

[문제 해결 가이드](https://github.com/lycorp-jp/awx-mcp/blob/main/docs/troubleshooting.ko.md)

## 기여하기

기여를 환영합니다. 이슈 제출, 변경 제안, PR 오픈 방법은 [CONTRIBUTING.md](https://github.com/lycorp-jp/awx-mcp/blob/main/CONTRIBUTING.md)를 참고하세요.

## 행동 강령

이 프로젝트는 [행동 강령](https://github.com/lycorp-jp/awx-mcp/blob/main/CODE_OF_CONDUCT.md)을 따릅니다. 참여 시 해당 조항을 준수해야 합니다.

## 변경 이력

주요 변경 사항의 이력은 [CHANGELOG.md](https://github.com/lycorp-jp/awx-mcp/blob/main/CHANGELOG.md)를 참조하세요.

## 보안 정책

취약점 공개, 위협 모델, 보안 이력은 [SECURITY.md](https://github.com/lycorp-jp/awx-mcp/blob/main/SECURITY.md)를 참조하세요.

---

## 라이선스

Apache License 2.0 - 자세한 내용은 [LICENSE](https://github.com/lycorp-jp/awx-mcp/blob/main/LICENSE) 파일을 참조하세요.
