---
date: 2026-12-06
slug: rules-and-maintenance
categories: [policy, maintenance]
pin_until: 2027-02-04
---

# 사용 규정 변경과 <!-- BEGIN GENERATED: date:maintenance -->2026-12-09<!-- END GENERATED: date:maintenance --> 점검 안내

- **<!-- BEGIN GENERATED: day:rules_from -->2026-12-06(일)<!-- END GENERATED: day:rules_from -->부터**
  - <!-- BEGIN GENERATED: rule:io-heavy:title -->공유 스토리지 I/O 과다 점유<!-- END GENERATED: rule:io-heavy:title -->: 자동 취소
    - 과다 점유: 내 `/home` I/O 점유율 <!-- BEGIN GENERATED: rule:io-heavy:share -->30%<!-- END GENERATED: rule:io-heavy:share --> 이상(최근 <!-- BEGIN GENERATED: rule:io-heavy:over -->15분<!-- END GENERATED: rule:io-heavy:over --> 평균)이고, `/home` 응답 시간이 <!-- BEGIN GENERATED: rule:io-heavy:slow -->0.1초<!-- END GENERATED: rule:io-heavy:slow -->를 넘는 컴퓨팅 노드 <!-- BEGIN GENERATED: rule:io-heavy:nodes -->3대<!-- END GENERATED: rule:io-heavy:nodes --> 이상인 상태
    - 누적 <!-- BEGIN GENERATED: rule:io-heavy:notice -->30분<!-- END GENERATED: rule:io-heavy:notice -->: DM 알림
    - 누적 <!-- BEGIN GENERATED: rule:io-heavy:cancel -->1시간<!-- END GENERATED: rule:io-heavy:cancel -->: 자동 취소. <!-- BEGIN GENERATED: rule:io-heavy:targets -->내 잡<!-- END GENERATED: rule:io-heavy:targets --> 가운데 `/home` I/O 점유율이 큰 것부터, 내 점유율이 <!-- BEGIN GENERATED: rule:io-heavy:share -->30%<!-- END GENERATED: rule:io-heavy:share --> 미만이 될 때까지
    - 누적: 최근 <!-- BEGIN GENERATED: rule:io-heavy:window -->3시간<!-- END GENERATED: rule:io-heavy:window --> 안의 과다 점유 시간 합
    - 내 점유율과 누적 시간: <!-- BEGIN GENERATED: command:usage:io -->`usage io`<!-- END GENERATED: command:usage:io -->
  - <!-- BEGIN GENERATED: rule:gpu-outside-job:title -->Slurm 잡 밖 GPU 프로세스<!-- END GENERATED: rule:gpu-outside-job:title -->: <!-- BEGIN GENERATED: rule:gpu-outside-job:forbids -->금지<!-- END GENERATED: rule:gpu-outside-job:forbids -->
  - <!-- BEGIN GENERATED: rule:container-outside-slurm:title -->컴퓨팅 노드의 Slurm 잡 밖 컨테이너<!-- END GENERATED: rule:container-outside-slurm:title -->: <!-- BEGIN GENERATED: rule:container-outside-slurm:forbids -->금지<!-- END GENERATED: rule:container-outside-slurm:forbids -->
- **<!-- BEGIN GENERATED: window:maintenance -->2026-12-09(수) 02:00부터 03:00까지<!-- END GENERATED: window:maintenance -->**: 로그인 노드 점검
  - 로그인 노드의 세션: 종료. 시작과 종료는 <!-- BEGIN GENERATED: chat:status -->`#infra-status`<!-- END GENERATED: chat:status --> 채널에 안내
  - `/home/data`의 폴더: 소유자의 홈 `/home/<아이디>/from-data/<폴더>`로 이동. 옛 경로는 없어짐
    - 작업 폴더, 스크립트, 출력 경로가 `/home/data` 아래인 잡: 취소
    - 여럿이 함께 쓰는 데이터: 공동작업 폴더 신청 (`<!-- BEGIN GENERATED: bot:command -->/cluster<!-- END GENERATED: bot:command --> project`)
  - 로그인 노드의 `/tmp`, `/var/tmp`: 사용자마다 분리. 기존 파일은 각자의 새 공간으로 이동
  - `/home/data`를 쓰지 않는 잡: 영향 없음
  - 2026-12-05(토)로 알린 `/home` 점검과 클러스터 일시 중단: 취소
- **<!-- BEGIN GENERATED: time:limits_from -->2026-12-09(수) 10:00<!-- END GENERATED: time:limits_from -->부터**
  - 스토리지 한도 시행: `/home` <!-- BEGIN GENERATED: quota:/home:block_hard -->10 TiB<!-- END GENERATED: quota:/home:block_hard -->(파일 <!-- BEGIN GENERATED: quota:/home:inode_hard -->5,000만 개<!-- END GENERATED: quota:/home:inode_hard -->), `/scratch` <!-- BEGIN GENERATED: quota:/scratch:block_hard -->5 TiB<!-- END GENERATED: quota:/scratch:block_hard -->(파일 <!-- BEGIN GENERATED: quota:/scratch:inode_hard -->2,500만 개<!-- END GENERATED: quota:/scratch:inode_hard -->), 로그인 노드 `/` <!-- BEGIN GENERATED: quota:/:block_hard -->50 GiB<!-- END GENERATED: quota:/:block_hard -->(파일 <!-- BEGIN GENERATED: quota:/:inode_hard -->25만 개<!-- END GENERATED: quota:/:inode_hard -->)
  - 한도에 이른 사용자: 쓰기 거부, 새 잡 제출 보류 (한도 아래로 내려가면 해제)
  - 내 사용량: <!-- BEGIN GENERATED: command:usage:storage -->`usage storage`<!-- END GENERATED: command:usage:storage -->

<!-- more -->

- I/O 과다 점유의 자세한 기준은
  [사용 규정: 공유 스토리지 I/O 과다 점유](../../policy/rules.md#io)에 있습니다. I/O를 줄이는 방법은
  [스토리지 안내](../../guide/storage.md#공유-스토리지를-느리게-만들지-않는-법)에 있습니다.
- Slurm 잡 밖 GPU 프로세스와 컴퓨팅 노드의 Slurm 잡 밖 컨테이너는 그 사용자에게 DM으로 알려 드립니다.
  터널 프로그램도 금지이며 차단됩니다. 로그인 노드의 컨테이너는 사용할 수 있고, 클러스터에서 연 포트는 외부에서 접속할 수 없습니다.
  자세한 내용은 [사용 규정](../../policy/rules.md)에 있습니다.
- 2026-12-05(토)로 알려 드렸던 `/home` 점검은 취소되었습니다.
- 스토리지 한도의 용량은 `usage storage`가 쓰는 단위(1 TiB = 1,024 GiB)입니다.
