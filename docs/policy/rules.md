# 클러스터 사용 규정

!!! warning "모든 사용자가 반드시 숙지해야 합니다"
    규정을 몰라서 생긴 불이익은 구제해 드리기 어렵습니다.
    한 사람의 부주의가 다른 동료들의 연구 일정에 큰 지장을 줄 수 있습니다. 함께 쓰는 환경임을 배려해 주세요.

모든 사용자가 지켜야 하는 클러스터 사용 규정입니다. 지금 유효한 규정은 이 페이지에 있습니다. 공지는 무엇이 바뀌는지와 언제부터인지를 알려 드립니다.

## 핵심 요약

1. **GPU를 점유하는 세션**(인터랙티브 셸, 노트북, 대기 중인 추론 서버 등)은 **팀 QoS**로 실행하고, 다 쓰면 **즉시 반납**하세요.
2. **SSH 키를 반드시 등록**하세요. 비밀번호를 여러 번 틀리면 접속 IP가 차단됩니다.
3. **AI 에이전트(Claude Code, Codex CLI 등)는 쓸 수 있지만, 그 에이전트에 [AI 에이전트 규칙](ai-agents.md)을 반드시 넣어야 합니다.** 에이전트가 한 일의 책임은 그 에이전트를 실행한 사용자에게 있습니다.

## 잡 제출 규칙

모든 잡은 반드시 아래 규칙을 따라야 합니다.

--8<-- "job-rules.md"

### 제출 잡 한도 { #submit }

<!-- BEGIN GENERATED: rule:queued-jobs -->
대기 중인 잡과 실행 중인 잡을 합쳐 한 사람이 **500개**까지 제출해 둘 수 있습니다. 배열 잡은 작업 하나하나를 셉니다.
<!-- END GENERATED: rule:queued-jobs -->
앞의 잡이 끝나거나 필요 없는 잡을 취소하면 다시 제출할 수 있습니다. 내 잡 수와 남은 수는 <!-- BEGIN GENERATED: rule:queued-jobs:check -->`usage submit`<!-- END GENERATED: rule:queued-jobs:check -->으로 봅니다.

### 노드당 GPU 수 { #gpu-per-node }

잡 하나가 한 노드에서 쓰는 GPU 수는 <!-- BEGIN GENERATED: policy:gpus_per_node -->1, 2, 4, 8<!-- END GENERATED: policy:gpus_per_node --> 중 하나여야 합니다.

!!! tip "QoS가 무엇인지, 내 팀 QoS가 무엇인지 모르겠다면"
    `qos` 를 실행하세요. 쓸 수 있는 QoS, 선점 관계(무엇을 선점하고 무엇에 선점당하는지), 팀 몫 사용량이 한 번에 나옵니다.
    배경 설명은 [Slurm 레퍼런스: QoS](../reference/slurm.md#qos)를 보세요.

## 디버깅

디버깅을 위해 **GPU를 점유**해야 하는 경우가 있습니다.

--8<-- "gpu-session-rules.md"

### GPU 유휴 잡 { #gpu-idle }

--8<-- "gpu-idle.md"

<!-- BEGIN GENERATED: rule:gpu-idle:criterion -->GPU 사용률이 **0%**이면 쓰지 않는 것으로 셉니다.<!-- END GENERATED: rule:gpu-idle:criterion --> 내 잡의 GPU 사용률은 <!-- BEGIN GENERATED: rule:gpu-idle:check -->`usage gpu`<!-- END GENERATED: rule:gpu-idle:check -->로 봅니다.

!!! note "인터랙티브 잡은 선점되면 취소됩니다"
    `srun --pty`, `salloc` 잡은 선점되면 취소되고 다시 실행되지 않습니다. 잃으면 곤란한 작업은 배치 잡으로 돌리세요.

!!! danger "위반 시"
    규칙을 지키지 않은 GPU 점유 잡은 **관리자 판단으로 강제 종료**될 수 있고, 누적되면 **제재 대상**이 됩니다.
    GPU를 **연달아 오래 점유해 다른 사람이 차례를 얻지 못한다고 관리자가 판단하면** 같은 조치를 합니다.

### Slurm 잡 밖 GPU 프로세스 { #gpu-outside-job }

GPU를 쓰는 프로세스는 Slurm 잡 안에서만 실행하세요.

<!-- BEGIN GENERATED: rule:gpu-outside-job -->
Slurm 잡 밖에서 GPU를 쓰는 프로세스는 **금지**입니다. 15분 넘게 이어지면 본인과 관리자에게 알리고, 계속되면 1시간마다 다시 알려 드립니다.
<!-- END GENERATED: rule:gpu-outside-job -->

### 실행 중인 잡의 노드에 들어가야 할 때

작업 현황 확인이나 디버깅을 위해 잡이 실행 중인 노드에 들어가야 한다면, 아래 명령으로 그 잡 안에 셸을 여세요.

```bash
srun --jobid=<JOBID> --overlap --pty bash -i
```

이 밖에 **시스템 감시를 우회**해 자원을 점유하거나 **할당받지 않은 자원을 비정상적으로 쓰면**, 예외 없이(**무관용 원칙**) 엄중히 조치합니다.

## 접속 보안

보안을 위해 **모든 노드의 방화벽이 켜져 있고**, 외부에서 접속하는 로그인 노드에는 **무차별 대입 방어**가 상시 동작합니다.

- 일정 기간 안에 **비밀번호를 여러 번 틀리면 접속 IP가 차단**됩니다. 차단 기준은 공개하지 않습니다.
- 차단되었다면 <!-- BEGIN GENERATED: bot:unban -->`/cluster unban`으로 해제를 신청해 주세요.<!-- END GENERATED: bot:unban --> -> [도움 받기](../help.md)
- 웹 포털에서 비밀번호를 여러 번 틀려도 SSH와 같은 기준으로 접속 IP가 차단됩니다. 똑같이 <!-- BEGIN GENERATED: bot:unban -->`/cluster unban`으로 해제를 신청해 주세요.<!-- END GENERATED: bot:unban -->
- 클러스터 계정의 새 비밀번호는 **8자 이상**이어야 합니다.
- 비밀번호를 **연달아 10번** 틀리면 그 계정의 비밀번호 로그인이 **15분 동안 잠깁니다**. 잠긴 동안에는 맞는 비밀번호로도 로그인할 수 없고, 15분이 지나면 풀립니다. SSH 키 로그인은 잠기지 않습니다.
- **반드시 SSH 키를 등록**해 비밀번호 없이 접속하세요. -> [SSH 키 등록 방법](../start/connect.md)
- 접속 주소와 포트는 계정을 발급할 때 관리자가 알려 줍니다 (`<로그인 주소>`, `<SSH 포트>`).

### SSH 접속 빈도 { #ssh-rate }

명령 하나마다 SSH 접속을 새로 열면 로그인 노드의 모든 사용자가 느려집니다. 여러 명령은 한 접속에서 실행하고, 같은 서버에 자주 접속해야 하면 연결을 다시 쓰세요(`ControlMaster`). -> [접속하기](../start/connect.md)

<!-- BEGIN GENERATED: rule:ssh-rate -->
한 사람이 **10분 동안 새 SSH 접속을 100번** 넘게 열면 새 접속이 **10분 동안 차단**됩니다. 차단 중에 계속 시도하면 최대 60분까지 늘어납니다. 열려 있는 접속은 유지됩니다. 90번이 되면 DM으로 미리 알려 드립니다.
<!-- END GENERATED: rule:ssh-rate -->
내 접속 수는 <!-- BEGIN GENERATED: rule:ssh-rate:check -->`usage login-node`<!-- END GENERATED: rule:ssh-rate:check -->로 봅니다.

### 외부 SSH 접속 빈도 { #outbound-ssh }

클러스터에서 밖의 서버로 SSH 접속을 짧은 시간에 여러 번 새로 열지 마세요. 여러 명령은 한 접속에서 실행하고, 같은 서버에 자주 접속해야 하면 연결을 다시 쓰세요(`ControlMaster`).

<!-- BEGIN GENERATED: rule:outbound-ssh -->
한 사람이 클러스터에서 밖의 같은 주소로 새 SSH 접속을 **1분에 20번** 넘게 열면, 넘는 접속은 거부되고 DM으로 알려 드립니다.
<!-- END GENERATED: rule:outbound-ssh -->

### 터널 프로그램 { #tunnel }

내 PC에서 클러스터의 서비스에 접속할 때는 클러스터 밖의 서비스로 통로를 여는 터널 프로그램 대신 SSH 포트 포워딩을 쓰세요. -> [잡 레시피](../guide/job-recipes.md)

<!-- BEGIN GENERATED: rule:tunnel -->
cloudflared, ngrok, VS Code Tunnel 같은 터널 프로그램은 **금지**이며 차단됩니다. 실행하면 본인과 관리자에게 알립니다. Tailscale은 사용할 수 있습니다.
<!-- END GENERATED: rule:tunnel -->

### 외부 접속 { #exposed-port }

<!-- BEGIN GENERATED: policy:ports -->
클러스터에서 연 포트는 외부에서 접속할 수 없습니다. 노트북이나 추론 서버에는 **SSH 포트 포워딩**으로 접속하세요. 혼자 쓰는 서버는 `127.0.0.1`로 여세요. 다른 주소로 열면 클러스터의 다른 사용자가 접속할 수 있습니다.
<!-- END GENERATED: policy:ports -->

### BMC 네트워크 { #bmc }

사용자는 노드에서 BMC 네트워크에 접속할 수 없습니다.

## 로그인 노드 한도 { #login }

로그인 노드는 모두가 함께 쓰는 접속 지점입니다. 안정성을 위해 **사용자별 자원 한도**가 걸려 있습니다. <!-- BEGIN GENERATED: login:limits -->로그인 노드에서는 한 사람이 CPU 12개, 메모리 64 GiB, 프로세스 4,096개까지 쓸 수 있습니다.<!-- END GENERATED: login:limits -->

- VSCode 접속, 코드 편집, 가벼운 작업에는 지장이 없는 수준입니다.
- **무거운 연산은 반드시 Slurm으로 컴퓨팅 노드에 제출**하세요. -> [첫 잡 실행하기](../start/first-job.md)
- 원격 편집은 **VSCode Remote-SSH**를 쓰세요. VS Code Tunnel은 [터널 프로그램](#tunnel)이라 금지입니다.

<!-- BEGIN GENERATED: login:private_dirs -->
**2026-12-09(수) 02:00부터** 로그인 노드의 `/tmp`, `/var/tmp`는 사용자마다 따로 있습니다. 서로의 파일은 보이지 않습니다.
<!-- END GENERATED: login:private_dirs -->

## 스토리지 한도 { #disk }

<!-- BEGIN GENERATED: quota:section -->
사람마다 아래 스토리지 한도(용량과 파일 수)가 있습니다. **2026-12-09(수) 10:00부터** 한도에 도달하면 그 공간에 더 쓸 수 없고, 새 잡 제출도 보류됩니다. 사용량이 한도 아래로 내려가면 바로 풀립니다. 한도의 90%에 이르면 Slack으로 미리 알려 드립니다.

| 공간 | 용량 한도 | 파일 수 한도 |
|---|---|---|
| 로그인 노드의 `/` | 50 GiB | 25만 개 |
| `/home` | 10 TiB | 5,000만 개 |
| `/scratch` | 5 TiB | 2,500만 개 |

- 파일 수 한도는 용량에 비례합니다(1 TiB당 약 500만 개). 작은 파일 수천만 개는 파일 서버의 모든 사용자를 느리게 하니 묶음 포맷(tar, WebDataset, HDF5, Arrow 등)을 써 주세요.
<!-- END GENERATED: quota:section -->

내 사용량과 한도는 <!-- BEGIN GENERATED: rule:disk:check -->`usage storage`<!-- END GENERATED: rule:disk:check -->로 봅니다. -> [스토리지: 용량 한도와 정리](../guide/storage.md#용량-한도와-정리)

## `/scratch` 정리 { #scratch }

`/scratch`에서 <!-- BEGIN GENERATED: rule:scratch-purge -->사용률이 **80%**를 넘으면 **60일 동안 아무도 읽거나 쓰지 않은 파일**을 오래 쓰지 않은 것부터 DM으로 알려 드리고 **3일 뒤**에 정리합니다. 그사이 읽거나 쓴 파일은 남습니다.<!-- END GENERATED: rule:scratch-purge -->
정리될 내 파일과 날짜는 <!-- BEGIN GENERATED: rule:scratch-purge:check -->`usage storage`<!-- END GENERATED: rule:scratch-purge:check -->로 봅니다. -> [스토리지: `/scratch`](../guide/storage.md#scratch-빠른-작업-공간)

## 공유 스토리지 I/O 과다 점유 { #io }

공유 스토리지는 모두가 함께 씁니다. 한 사람이 공유 스토리지의 I/O를 과다 점유하면 그 사람의 잡과 로그인 노드 프로세스가 자동으로 취소됩니다.

<!-- BEGIN GENERATED: rule:io-heavy -->
**I/O 점유율**은 `/home` 디스크를 쓴 시간 가운데 내 잡과 로그인 노드 프로세스가 차지한 비율입니다. 최근 15분 평균 점유율이 **33% 이상**이고 `/home` 응답이 **0.1초**보다 느린 컴퓨팅 노드가 **3대 이상**이면 **과다 점유**입니다. 과다 점유 시간은 최근 **3시간**을 합산합니다.

- 누적 **30분**: DM으로 알려 드립니다.
- 누적 **1시간**: 점유율이 큰 잡과 프로세스부터, 내 점유율이 33% 미만이 될 때까지 자동으로 취소합니다. 로그인 셸과 `tmux`처럼 접속을 유지하는 프로세스는 제외합니다.
<!-- END GENERATED: rule:io-heavy -->

내 I/O는 <!-- BEGIN GENERATED: rule:io-heavy:check -->`usage io`<!-- END GENERATED: rule:io-heavy:check -->로 봅니다. I/O를 줄이는 방법은 [스토리지: 공유 스토리지를 느리게 만들지 않는 법](../guide/storage.md#공유-스토리지를-느리게-만들지-않는-법)에 있습니다.

## 소속 기간 종료 { #leave }

계정에 종료일이 정해져 있으면, 그다음 날부터 새 잡을 제출하실 수 없고 실행 중인 잡은 계속됩니다.
로그인은 종료일의 <!-- BEGIN GENERATED: policy:leave_grace_days -->60<!-- END GENERATED: policy:leave_grace_days -->일 뒤부터 막히니, 그 전에 파일을 옮겨 주세요.
<!-- BEGIN GENERATED: bot:leave -->졸업 등으로 계정을 정리하실 때는 `/cluster leave`로 신청해 주세요.<!-- END GENERATED: bot:leave -->

## 컨테이너

컨테이너 사용법은 [컨테이너 가이드](../guide/containers.md)를 보세요.

### <!-- BEGIN GENERATED: rule:container-outside-slurm:title -->컴퓨팅 노드의 Slurm 잡 밖 컨테이너<!-- END GENERATED: rule:container-outside-slurm:title --> { #containers }

<!-- BEGIN GENERATED: rule:container-outside-slurm -->
컨테이너는 Slurm 잡 안에서 실행하세요. 잡 밖의 컨테이너는 **금지**이며, 본인과 관리자에게 알립니다.
<!-- END GENERATED: rule:container-outside-slurm -->

### 로그인 노드의 컨테이너 { #containers-login }

로그인 노드에서는 Enroot로 이미지를 받고 시험할 수 있습니다. 이미지 빌드는 CPU 잡에서 Podman으로 하세요. -> [컨테이너: Podman으로 이미지 빌드](../guide/containers.md#podman-build)

## 대시보드

노드와 GPU 상태 확인은 [모니터링 가이드](../guide/monitoring.md)를 보세요.

## AI 사용 규정

AI 코딩 에이전트(Claude Code, Codex CLI 등)는 쓸 수 있습니다. 다만 에이전트는 사람보다 훨씬 빠르게, 지치지 않고 명령을 반복합니다.
실제로 AI 도구가 SSH 접속을 끝없이 재시도하다가 **기관 네트워크에서 클러스터 전체의 IP가 차단된** 사고가 있었습니다.
또 에이전트가 잡을 마구 내면 빈 GPU가 여러 노드에 조금씩 흩어져, 큰 잡이 들어갈 노드가 없어집니다(**GPU 자원 파편화**).

그래서 사용하는 모든 에이전트에 **[AI 에이전트 규칙](ai-agents.md)을 반드시 넣어야** 합니다. 넣는 방법은 그 페이지 첫머리에 있습니다.
에이전트가 규칙을 어겨도 **책임은 그 에이전트를 실행한 사용자**에게 있습니다.

## 위반 시 조치

| 행위 | 결과 |
|---|---|
| 규칙을 지키지 않은 GPU 점유 잡 | 관리자 판단으로 강제 종료, 누적 시 제재 |
| GPU를 연달아 오래 점유해 다른 사람의 차례를 막음 | 위와 같음 |
| 시스템 감시 우회, 비정상 자원 점유 | 무관용 원칙, 엄중 조치 |
| 비밀번호 반복 오류 | 접속 IP 차단 |
| AI 에이전트 규칙 위반 (재시도 루프, 무분별한 제출 등) | 해당 잡 종료, 클러스터 이용 제한 가능 |

## 제출 전 체크리스트

- [ ] GPU 타입을 명시했나요? (`--gres=gpu:<GPU 타입>:N`)
- [ ] 노드당 GPU 수가 <!-- BEGIN GENERATED: policy:gpus_per_node -->1, 2, 4, 8<!-- END GENERATED: policy:gpus_per_node --> 중 하나인가요?
- [ ] GPU를 점유하는 세션이라면 팀 QoS인가요? (`qos` 로 본인 QoS 확인)
- [ ] 기본 QoS로 실행하는 긴 잡이라면 선점에 대비해 체크포인트를 남기나요?
- [ ] GPU 잡이라면 파티션, CPU, 메모리를 직접 지정하지 않았나요? (메모리를 적으면 제출이 거부됩니다)
- [ ] AI 에이전트가 제출한다면 그 에이전트에 [AI 에이전트 규칙](ai-agents.md)을 넣었나요?

실제 명령 예시는 [잡 레시피](../guide/job-recipes.md)를 보세요.
