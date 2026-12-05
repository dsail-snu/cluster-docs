---
date: 2026-11-27
slug: home-maintenance
categories: [maintenance]
pin_until: date:home_downtime
---

# /home 점검에 따른 클러스터 일시 중단 안내

- **<!-- BEGIN GENERATED: day:home_downtime -->2026-12-09(수)<!-- END GENERATED: day:home_downtime --> 02:00부터 10:00까지**
  - 작업 내용: `/home`의 사용자별 사용량을 파일시스템이 직접 세도록 전환
    - <!-- BEGIN GENERATED: day:limits_from -->2026-12-09(수)<!-- END GENERATED: day:limits_from -->부터의 한도를 정확하게 세기 위한 작업
    - 데이터 이동이나 변경 없음
  - 점검 중 클러스터 전체(로그인 노드, 잡, `/home`, `/sw`) 사용 불가. 시작과 종료는 Slack <!-- BEGIN GENERATED: chat:status -->`#infra-status`<!-- END GENERATED: chat:status --> 채널에 안내
  - 실행 시간(`--time`)이 점검 시간과 겹치는 잡: 점검 종료 후 시작
    - `--time`을 점검 시작 전에 끝나도록 정한 잡: 점검 전에 평소대로 실행
  - 점검 중 남아 있는 세션과 프로세스: 끊길 수 있음. 하던 작업은 미리 저장
  - 점검 종료 후 로그인 노드의 `/tmp`와 `/var/tmp`: 사용자마다 분리. 다른 사용자의 파일은 서로 보이지 않음

<!-- more -->

지금은 사용량을 따로 만든 기록 파일로 세고 있어, 다시 세는 데 오래 걸리고 그사이의 기록이 빠질 수 있습니다. 파일
시스템이 직접 세면 늘 정확하므로, 한도가 시작되기 전에 바꿔 둡니다. 한도와 날짜는 [지난 공지](2026-11-25-rules-revised.md)에서
알려 드린 그대로입니다.

- 점검이 일찍 끝나면 그때부터 바로 다시 쓰실 수 있습니다.
- 점검이 길어지면 Slack <!-- BEGIN GENERATED: chat:status -->`#infra-status`<!-- END GENERATED: chat:status --> 채널에서 알려 드리겠습니다.
