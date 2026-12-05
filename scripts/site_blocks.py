#!/usr/bin/env python3
"""Fill the generated blocks in the pages from data/site.json, the facts the cluster's
code and config hold (written there by deepops scripts/docs/site_facts.py).

A page marks a block

    <!-- BEGIN GENERATED: options:sq -->
    <!-- END GENERATED: options:sq -->

and this script writes its body; a hand edit inside a block is overwritten. A single
value sits inline, both markers on its line, so it reads inside a sentence or a list item
(a marker on a line of its own would end a list item):

    유예 시간은 <!-- BEGIN GENERATED: slurm:preempt_grace_seconds -->120<!-- END GENERATED: slurm:preempt_grace_seconds -->초입니다.

CI runs it with --check, so a page whose block no longer matches the data fails the build.

Generators:
  options:CMD     the options of the cluster command CMD (CMD:SUB of its subcommand SUB), as a table
  options:all     every cluster command's options, and each subcommand's, under a heading each
  command:CMD     the cluster command CMD (CMD:SUB: its subcommand, `usage disk`), as code: a
                  page names one only through this, so it never names a command the cluster
                  does not have
  command:CMD:what, command:CMD:SUB:what  what it shows, its Korean summary
  policy:FIELD    one value of site.json policy; warn_percent is warn_fraction as a percent;
                  gpus_per_node the allowed GPUs per node as a list (1, 2, 4, 8)
  storage:M:seq, storage:M:random
                  how fast the filesystem at M reads and writes (site.json storage, its
                  measured model): sequential in GB/s, random in operations a second
  submit:refusals the refusals of a submission the cluster's own limits give (the cap on
                  queued jobs, the submit holds), each a section with what to do
  date:NAME       one announced date (the site's schedule); in notices only (docs/news/)
  day:NAME        the same with its weekday, as the notices write it: 2026-11-25(수)
  time:NAME       a day and an hour of the schedule (site.json times): 2026-12-09(수) 10:00
  window:NAME     a window of the schedule (site.json windows): 2026-12-09(수) 02:00부터
                  03:00까지; window:NAME:start, :end one edge of it: 2026-12-09(수) 02:00
  quota:MOUNT:F   a limit of the filesystem at MOUNT: block_hard, block_warn (TB),
                  inode_hard, inode_warn (a count); quota:ratio, files per TB
  term:ID         the glossary's one word for the entry ID (site.json terms, deepops'
                  terms_ko.yml): term:idle_job, a job whose allocated GPUs all sat idle
  rule:ID         the rule ID of the cluster's rule register (site.json rules, deepops'
                  cluster_tools.rules: what `usage` and the DMs act on) as a sentence, its
                  values the register's: gpu-idle (told from the idle hours, the cancel with
                  its warning, or that no cancel is active), scratch-purge, ssh-rate,
                  queued-jobs, io-heavy (the share while the storage is slow, the time
                  added up, the DM and the cancel), container-outside-slurm, tunnel,
                  exposed-port (that the person is told); a rule the cluster does not
                  run says so, or nothing
  rule:io-heavy:share, :over, :slow, :mean, :spared, :window, :notice, :cancel, :lead
                  one figure of the I/O rule as a notice lists it: 25%, 15분, 0.1초, 5분, 5%,
                  3시간, 30분, 1시간, 30분
  rule:gpu-idle:told, :cancel, :warn
                  one figure of the rule on jobs leaving their GPUs idle: 2시간, 6시간, 1시간
  rule:gpu-idle:criterion
                  what counts as not using a GPU (the register's threshold)
  rule:outbound-ssh
                  the limit on new SSH connections to one outside address
  rule:gpu-outside-job, rule:container-outside-slurm, rule:container-login-node,
  rule:tunnel, rule:exposed-port
                  whether the thing is forbidden (the register's forbids), from when its
                  person is told and how often again
  rule:ID:forbids 금지 when the register forbids the thing, as a notice lists it
  rule:ID:title, rule:ID:check
                  the rule's title, and the command that shows a person where they stand
  env:table       the users' environment variables: each with its value in a login and
                  in a job (the cluster's one list, user_environment)
  env:NAME        the login value of the variable NAME, inline
  threads:section the variables the cluster sets to a login's or a job's share of CPUs
                  (site.json threads, deepops' one knob table), as a section with a
                  table, or nothing when it sets none
  models          the shared model cache as a sentence: where it is (SHARED_HF_HUB_CACHE,
                  read by naming it; each person's own HF_HUB_CACHE stays theirs), or
                  that there is none
  chat:channels   the Slack channels people use, as a table: each name (the cluster's)
                  and its line (slack/<role>.md table:, scripts/channels.py)
  service:overview, service:dashboard
                  where the portal's overview page and the monitoring dashboard are, as the
                  cluster runs them (site.json services), or that they are not; no address
  service:job_notices
                  what --mail-type does: a Slack DM to the job's owner (services.job_notices),
                  muted from the bot's Home tab when the bot runs, or nothing
  paths:shared_data the shared data folders, as paths
  chat:ROLE       the Slack channel of ROLE (announce, help, status, admin), as code
  rule:sessions   whether srun and salloc GPU sessions must name a team QoS, checked at
                  submit (policy.interactive_team_qos), or only asked to
  quota:section   the per-person disk limits (what happens at one, the warning, a table),
                  or that there are none: it appears when the cluster sets limits
  quota:each:M    "한 사람에 5 TB까지 쓰실 수 있고, " for mount M, or nothing
  bot:section, bot:unban, bot:leave, bot:data, bot:project, bot:join, bot:unban_agents
                  the /cluster command's requests, or whom to ask while the cluster runs
                  no bot (site.json services.bot)
  login:limits    the login nodes' per-person limits as a sentence (CPUs, memory,
                  processes), or that none is set
  login:private_dirs
                  that each person has their own /tmp and /var/tmp on a login node, from
                  the maintenance window that turns them on, or nothing
  login:limits:parts
                  the same limits alone, as a notice lists them: CPU 8개, 메모리 64 GB
  bot:command     the cluster bot's slash command
  bot:subcommands the cluster bot's slash command and subcommands as a table, with their
                  Korean help
  commands:table  the cluster's own commands (sq, qos, ...) as a table, with their Korean
                  summaries (site.json commands)
  slurm:FIELD     one value of site.json slurm
  reports:NAME    when the status channel's report NAME runs (site.json reports), as
                  the channels' guides say it (scripts/channels.py when): 매일 09:00

Usage: site_blocks.py [--check]
Standard library only.
"""

import json
import re
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "site.json"
# A block may sit indented in a list item: its body takes the BEGIN marker's indent.
BLOCK = re.compile(r"^([ ]*)(<!-- BEGIN GENERATED: (\S+) -->\n)(.*?)([ ]*<!-- END GENERATED: \3 -->)", re.S | re.M)


def term(data, term_id):
    """The glossary's one word for the entry TERM_ID (site.json terms): a page writes a
    name the glossary owns through term:ID, so it changes with the glossary."""
    for entry in data.get("terms", []):
        if entry.get("id") == term_id:
            return entry["use"]
    raise SystemExit(f"term:{term_id}: the glossary has no such entry (site.json terms)")


def _command(data, name):
    """(entry, shown) of the cluster command NAME ("sq", or "usage:disk" for a
    subcommand, shown as "usage disk"), refused when the cluster has none of that name."""
    cmd, _, sub = name.partition(":")
    entry = data["commands"].get(cmd)
    if entry and sub:
        entry = next((s for s in entry.get("subcommands", []) if s["name"] == sub), None)
    if not entry:
        raise SystemExit(f"command:{name}: the cluster has no such command (site.json commands)")
    return entry, f"{cmd} {sub}".strip()


def options(data, command):
    rows = ["| 옵션 | 설명 |", "|---|---|"]
    for o in _command(data, command)[0]["options"]:
        flags = ", ".join(f"`{f}`" + (f" `{o['metavar']}`" if o["metavar"] and f.startswith("--") else "") for f in o["flags"])
        rows.append(f"| {flags} | {o['help'].replace('|', '\\|')} |")
    return "\n".join(rows) + "\n"


def policy(data, field):
    p = data["policy"]
    if field == "gpus_per_node":
        return gpus_per_node(data) + "\n"
    if field == "warn_percent":
        return f"{round(p['warn_fraction'] * 100)}%\n"
    return f"{p[field]}\n"


def gpus_per_node(data):
    """The allowed GPUs per node as the job rules list them: 1, 2, 4, 8. The rules explain
    them by each dividing the largest, so a list where one does not is refused."""
    counts = data["policy"]["gpus_per_node"]
    if not counts or any(max(counts) % n for n in counts):
        raise ValueError(f"policy.gpus_per_node {counts!r}: teach snippets/job-rules.md and scripts/site_blocks.py")
    return ", ".join(str(n) for n in counts)


def command(data, name):
    """The cluster command NAME as code, refused when the cluster has none of that name."""
    return f"`{_command(data, name)[1]}`"


def command_names(data):
    """Every cluster command and subcommand, as _command names them, in order."""
    return [n for c in sorted(data["commands"])
            for n in [c, *(f"{c}:{s['name']}" for s in data["commands"][c].get("subcommands", []))]]  # fmt: skip


def options_all(data):
    """Every cluster command's options, and each subcommand's, under a heading of its own."""
    return "\n".join(f"#### {command(data, n)}의 옵션\n\n" + options(data, n) for n in command_names(data))


def _about(n):
    """N to two significant figures, as a page says 'about': 1587 -> 1,600, 483 -> 480."""
    digits = len(str(int(n)))
    return f"{int(round(n, 2 - digits)) if digits > 2 else int(n):,}"


def storage(data, mount, kind):
    """How fast the filesystem at MOUNT reads and writes (site.json storage): KIND seq in
    GB/s, random in operations a second, both rounded as 'about'."""
    s = data["storage"][mount]
    if kind == "seq":
        return f"대략 읽기 {s['read_bps'] / 1e9:.1f} GB/s, 쓰기 {s['write_bps'] / 1e9:.1f} GB/s"
    if kind == "random":
        return f"대략 초당 {_about(s['read_iops'])}번 읽기, {_about(s['write_iops'])}번 쓰기"
    raise SystemExit(f"unknown generated block: storage:{mount}:{kind}")


def submit_refusals(data):
    """The refusals the cluster's own limits give a submission, each a section: the cap on
    queued and running jobs (policy.max_submit_jobs), and with the submit holds the end of
    a membership and a disk hard limit, each quoted as it begins (site.json messages)."""
    p, m = data["policy"], data.get("messages", {})
    out = []
    if p.get("max_submit_jobs"):
        out.append("### `Job violates accounting/QOS policy`\n\n"
                   f"대기 중인 잡과 실행 중인 잡을 합쳐 한 사람이 **{p['max_submit_jobs']:,}개**까지 제출해 둘 수 있습니다. "
                   "배열 잡은 작업 하나하나를 셉니다. 앞의 잡이 끝나거나 필요 없는 잡을 취소하면 다시 제출할 수 있습니다. "
                   "내 잡 수는 `squeue --me -h -r | wc -l`로 봅니다.\n")  # fmt: skip
    if p.get("submit_holds"):
        out.append(f"### `{m['hold_ended']}`\n\n"
                   "소속 기간이 끝나 새 잡을 낼 수 없습니다. 실행 중인 잡은 계속 실행되고, 로그인은 메시지에 적힌 날까지 남아 있으니 "
                   "그 전에 파일을 옮겨 주세요. 기간이 잘못되었다면 관리자에게 알려 주세요.\n")  # fmt: skip
        if p.get("submit_holds_disk"):
            out.append(f"### `{m['hold_disk']}`\n\n"
                       "메시지에 적힌 곳에서 용량이나 파일 수가 한도에 도달해, 공간을 비울 때까지 새 잡을 낼 수 없습니다. 그곳에는 쓰기도 실패합니다. "
                       f"{command(data, 'usage:disk')}로 어디에 얼마나 쓰는지와 정리 후보 폴더를 보고 공간을 비우면, "
                       "곧 다시 제출할 수 있습니다. 실행 중인 잡은 계속 실행됩니다.\n")  # fmt: skip
    return "\n".join(out) or "\n"


def rule(data, rule_id):
    """The entry RULE_ID of the cluster's rule register (site.json rules)."""
    for entry in data.get("rules", []):
        if entry["id"] == rule_id:
            return entry
    raise SystemExit(f"rule:{rule_id}: the cluster has no such rule (site.json rules)")


def _hours(hours):
    """HOURS as the pages say a span: 2 -> 2시간, 0.5 -> 30분, 1.5 -> 1시간 30분."""
    minutes = round(hours * 60)
    h, m = divmod(minutes, 60)
    return " ".join(part for part in (f"{h}시간" if h else "", f"{m}분" if m else "") if part)


def idle_rule(data):
    """The rule on jobs leaving their GPUs idle: told from the idle hours (the register's
    action names a notice), and the cancel with its warning, or that none is active."""
    r = rule(data, "gpu-idle")
    v = r["values"]
    if not r["active"]:
        return f"{term(data, 'idle_job')}을 따로 알리거나 취소하지 않습니다.\n"
    told = "알려 드립니다" if "notice" in r["action"] else "사용 현황 리포트에 표시됩니다"
    text = f"Slurm 잡이 할당받은 GPU를 **{_hours(v['slurm_usage_report_idle_hours'])} 넘게 쓰지 않으면** {told}."
    if v.get("slurm_usage_report_cancel_after_hours"):
        text += (f" 할당받은 GPU를 **{_hours(v['slurm_usage_report_cancel_after_hours'])}** 동안 쓰지 않은 잡은 자동으로 취소되며, "
                 f"취소 **{_hours(v['slurm_usage_report_cancel_warn_hours'])} 전**에 미리 알려 드립니다.")
    else:
        text += f" {term(data, 'idle_job')}을 자동으로 취소하지는 않습니다."
    return text + "\n"


def scratch_rule(data):
    """The purge of the scratch space: unused for the stale days, told, removed after the grace days."""
    r = rule(data, "scratch-purge")
    if not r["active"]:
        return "오래 쓰지 않은 파일을 자동으로 정리하지는 않습니다.\n"
    v = r["values"]
    return (f"**{v['scratch_space_stale_days']}일 동안 아무도 읽거나 쓰지 않은 파일**은 DM으로 먼저 알려 드린 뒤, "
            f"그로부터 **{v['scratch_space_grace_days']}일 뒤**까지도 아무도 읽거나 쓰지 않으면 정리합니다.\n")


def ssh_rate_rule(data):
    """The rule on how often one person opens new SSH sessions (ssh_rate_mode: refuse,
    or warn, which only counts and tells)."""
    r = rule(data, "ssh-rate")
    if not r["active"]:
        return "새 SSH 접속의 빈도를 따로 제한하지는 않습니다.\n"
    v = r["values"]
    warn = round(v["cluster_user_warn_fraction"] * 100)
    text = (f"한 사람이 **{v['ssh_rate_window_minutes']}분 동안 새 SSH 접속을 {count(v['ssh_rate_refuse_sessions'])}번** "
            "넘게 열면")
    if v["ssh_rate_mode"] != "refuse":
        return text + " DM으로 알려 드립니다.\n"
    return (text + f" 그 사람의 새 접속이 **{v['ssh_rate_block_minutes']}분 동안 차단**됩니다. 차단된 동안에도 접속을 계속 "
            f"시도하면 차단이 이어지고(처음부터 최대 {v['ssh_rate_block_max_minutes']}분), 시도를 멈추면 그 시간이 지난 뒤 풀립니다. "
            f"이미 열려 있는 접속은 끊기지 않습니다. 차단 기준의 {warn}%에 이르면 DM으로 미리 알려 드립니다.\n")


def queued_rule(data):
    """The cap on one person's queued and running jobs (policy.max_submit_jobs)."""
    cap = data["policy"].get("max_submit_jobs")
    if not rule(data, "queued-jobs")["active"] or not cap:
        return "한 사람이 제출해 둘 수 있는 잡 수에 따로 한도는 없습니다.\n"
    return (f"대기 중인 잡과 실행 중인 잡을 합쳐 한 사람이 **{cap:,}개**까지 제출해 둘 수 있습니다. "
            "배열 잡은 작업 하나하나를 셉니다.\n")


def _percent(fraction):
    return f"{round(fraction * 100)}%"


def idle_figures(data):
    """The figures of the rule on jobs leaving their GPUs idle, as a notice's noun phrases say them (the register's
    values): told, the idle hours that tell; with a cancel, cancel and warn (how long
    before it the person is told)."""
    v = rule(data, "gpu-idle")["values"]
    out = {"told": _hours(v["slurm_usage_report_idle_hours"])}
    if v.get("slurm_usage_report_cancel_after_hours"):
        out.update(cancel=_hours(v["slurm_usage_report_cancel_after_hours"]), warn=_hours(v["slurm_usage_report_cancel_warn_hours"]))
    return out


def _seconds(seconds):
    """SECONDS as the pages say a response time: 0.1 -> 0.1초."""
    return f"{seconds:g}초"


def io_figures(data):
    """The I/O rule's figures as the pages say them (the register's values): share, over
    (how long the share and the slow nodes are looked at), slow (the response time over
    which a node counts as slow, when every measured filesystem has the same), mean (how
    long that response time is averaged) and spared (the share under which a job or a
    process is never cancelled); with a cancel the window the time is added up over, the
    time that sends the DM (the cancel's warning step), the cancel's, and the least time
    between the two (lead); without one, notice is the minutes that tell."""
    v = rule(data, "io-heavy")["values"]
    out = {"share": _percent(v["slurm_usage_report_io_share"])}
    for name, key in (("over", "io_over_minutes"), ("mean", "io_slow_minutes")):
        if v.get(key):
            out[name] = _hours(v[key] / 60)
    slow = set((v.get("io_slow_seconds") or {}).values())
    if len(slow) == 1:
        out["slow"] = _seconds(slow.pop())
    if v.get("io_cancel_spared_share"):
        out["spared"] = _percent(v["io_cancel_spared_share"])
    after, warn = v.get("slurm_usage_report_io_cancel_after_hours", 0), v.get("slurm_usage_report_io_cancel_warn_hours", 0)
    if after:
        out.update(window=_hours(v["slurm_usage_report_io_cancel_window_hours"]), notice=_hours(after - warn),
                   cancel=_hours(after), lead=_hours(warn))  # fmt: skip
    else:
        out["notice"] = _hours(v["slurm_usage_report_io_minutes"] / 60)
    return out


def io_kept(values):
    """The processes the cancel never ends, as the rules page lists them: a session's
    leader on a terminal (a login shell, a multiplexer's pane), and the programs a
    session stands on, by the names the register gives (io_kept_processes, deepops
    cluster_tools login_procs)."""
    kept = "터미널에서 연 세션의 첫 프로세스(로그인 셸, `tmux`나 `screen` 창의 셸)"
    names = ", ".join(f"`{n}`" for n in values.get("io_kept_processes") or ())
    return f"{kept}와 {names}" if names else kept


def io_rule(data):
    """The rule on one person's share of a shared filesystem's I/O while its clients are
    slow, in the notice's terms: what 과다 점유 is (the share, the slow response), the
    time added up, the DM, and with a cancel what is cancelled, in which order, and what
    the notice leaves out: the cases nothing is cancelled, the processes never ended, and
    that a process's share is an estimate."""
    r = rule(data, "io-heavy")
    if not r["active"]:
        return "공유 스토리지의 I/O를 사용자별로 따로 알리거나 제한하지는 않습니다.\n"
    f = io_figures(data)
    mounts = ", ".join(f"`{m}`" for m in r["values"].get("io_mounts") or data.get("storage", {})) or "공유 스토리지"
    over = f"최근 {f['over']} 평균 " if "over" in f else ""
    within = f"같은 {f['over']} 안에 " if "over" in f else ""
    mean = f"({f['mean']} 평균)" if "mean" in f else ""
    slow = f"**{f['slow']}**를 넘는" if "slow" in f else "느린"
    head = (f"**I/O 점유율**은 한 사람의 모든 잡과 로그인 노드 프로세스가 {mounts} 디스크를 쓴 시간을 모든 사용자가 쓴 시간으로 나눈 값입니다. "
            f"{over}I/O 점유율이 **{f['share']} 이상**이고, {within}{mounts} 읽기나 쓰기 응답 시간{mean}이 {slow} "
            "컴퓨팅 노드가 1대 이상이면 **과다 점유**입니다.")
    if "cancel" not in f:
        return f"{head} 과다 점유가 **{f['notice']}** 이어지면 DM으로 알려 드립니다. 잡을 자동으로 취소하지는 않습니다.\n"
    spared = f"- I/O 점유율이 **{f['spared']}** 미만인 잡과 프로세스는 취소하지 않습니다.\n" if "spared" in f else ""
    return (f"{head} 과다 점유 시간은 최근 **{f['window']}** 안에서 합산합니다.\n\n"
            f"- 누적 **{f['notice']}**: DM으로 한 번 알려 드립니다. 내 점유율, 누적 시간, 자동 취소될 잡과 프로세스가 적힙니다.\n"
            f"- 누적 **{f['cancel']}**: 내 잡과 로그인 노드 프로세스를 I/O 점유율이 큰 것부터, 내 점유율이 {f['share']} 미만이 될 때까지 자동으로 취소합니다.\n\n"
            "자동 취소하지 않는 경우:\n\n"
            "- 누적 시간이 찼어도 그 시점에 과다 점유가 아니면 취소하지 않습니다.\n"
            f"- DM이 전달되고 **{f['lead']}**이 지나기 전에는 취소하지 않습니다.\n"
            f"{spared}"
            f"- 로그인 세션이 서 있는 프로세스는 종료하지 않습니다: {io_kept(r['values'])}.\n\n"
            "로그인 노드 프로세스 하나하나의 I/O 점유율은 그 프로세스가 읽고 쓴 바이트로 나눈 추정값입니다.\n")


SSH_UNITS = {"second": "1초", "minute": "1분", "hour": "1시간"}


def outbound_ssh_rule(data):
    """The limit on new SSH connections from the cluster to one outside address: the rate
    and the burst the register gives, that the excess is refused and the person told."""
    r = rule(data, "outbound-ssh")
    if not r["active"]:
        return "\n"
    v = r["values"]
    count_, _, unit = str(v["egress_policy_ssh_rate"]).partition("/")
    told = f" 그 사용자에게 DM으로 알려 드립니다.{admins(r)}" if "notice" in r["action"] else ""
    return (f"한 사람이 클러스터에서 밖의 같은 주소로 여는 새 SSH 접속이 **{SSH_UNITS[unit]}에 {count_}번**을 넘으면"
            f"(짧은 순간에는 {v['egress_policy_ssh_burst']}번까지) 넘는 접속은 거부됩니다.{told}\n")


def idle_criterion(data):
    """What counts as not using a GPU, as the register's threshold gives it."""
    r = rule(data, "gpu-idle")
    if not r["active"]:
        return "\n"
    level = r["values"].get("slurm_usage_report_idle_util_threshold", 0)
    return f"GPU가 쉬었다는 것은 그 GPU의 사용률이 **{level:g}%{'' if level == 0 else ' 이하'}**였다는 뜻입니다.\n"


def _topic(text):
    """TEXT with the topic particle its last syllable takes: 프로세스는, 잡은."""
    last = text.rstrip("`")[-1:]
    closed = "\uac00" <= last <= "\ud7a3" and (ord(last) - 0xAC00) % 28
    return f"{text}{'은' if closed else '는'}"


def admins(entry):
    """What the administrators hear of the matter a person is told of, as the register
    reads the alert rules: the person's own alert passed on (admins_after_seconds: at
    once, or after it has stood that long), and the administrators' alerts with a
    condition of their own (admins_alerts: what each is about, after how long, and what
    it leaves to the person alone); that they hear nothing when the register gives
    neither; nothing while the register does not say."""
    if "admins_after_seconds" not in entry and "admins_alerts" not in entry:
        return ""
    out = []
    after = entry.get("admins_after_seconds")
    if after is not None:
        out.append(f"알려 드린 뒤 {'하루' if after == 86400 else _hours(after / 3600)} 넘게 그대로이면 관리자에게도 알립니다."
                   if after else "관리자에게도 함께 알립니다.")
    for alert in entry.get("admins_alerts") or ():
        span = alert.get("after_seconds") or 0
        when = f"{_hours(span / 3600)} 넘게 이어지면" if span else "바로"
        out.append(f"관리자에게는 {alert['about']}에 대해 {when} 알립니다.")
        if alert.get("person_only"):
            out.append(f"{_topic(alert['person_only'])} 본인에게만 알립니다.")
    return " " + " ".join(out or ["관리자에게는 따로 알리지 않습니다."])


def told_rule(rule_id, what, who):
    """A rule that tells the person (the register's person alerts), each part the
    register's: whether WHAT is forbidden (forbids), from when WHO is told (after_seconds,
    said with the span, or at once), how often again while it lasts (repeat_hours), when
    the administrators hear (admins()), and that nothing is stopped by itself. Nothing while the cluster does not run the rule."""

    def sentence(data):
        r = rule(data, rule_id)
        if not r["active"]:
            return "\n"
        law = f"{what} **금지**입니다." if r.get("forbids") else f"{what} 금지가 아니며, 사실만 알려 드립니다."
        span = r.get("after_seconds") or 0
        when = f"{_hours(span / 3600)} 넘게 이어지면" if span else "발견되면"
        again = r.get("repeat_hours")
        again = f" 계속되는 동안 {'하루' if again == 24 else _hours(again)}마다 다시 알려 드립니다." if again else ""
        return f"{law} {when} {who} DM으로 알려 드립니다.{again}{admins(r)} 자동으로 종료하지는 않습니다.\n"

    return sentence


# The rules a page states as a sentence, each from the register's own values. A rule
# without one here is stated by another block (disk: quota:section, login-limits:
# login:limits, membership-end: policy:leave_grace_days and bot:leave).
RULE_SENTENCES = {
    "gpu-idle": idle_rule, "scratch-purge": scratch_rule, "ssh-rate": ssh_rate_rule, "queued-jobs": queued_rule,
    "io-heavy": io_rule, "outbound-ssh": outbound_ssh_rule,
    "gpu-outside-job": told_rule("gpu-outside-job", "Slurm 잡 밖에서 GPU를 쓰는 프로세스는", "그 프로세스를 실행한 사용자에게"),
    "container-outside-slurm": told_rule(
        "container-outside-slurm", "컴퓨팅 노드의 Slurm 잡 밖에서 실행 중인 컨테이너는", "그 컨테이너를 실행한 사용자에게"),
    "container-login-node": told_rule(
        "container-login-node", "로그인 노드의 Slurm 잡 밖에서 실행 중인 컨테이너는", "그 컨테이너를 실행한 사용자에게"),
    "tunnel": told_rule("tunnel", "터널 프로그램은", "그 프로그램을 실행한 사용자에게"),
    "exposed-port": told_rule("exposed-port", "다른 컴퓨터에서 접속할 수 있는 주소로 연 포트는", "그 프로그램을 실행한 사용자에게"),
}  # fmt: skip


def rule_block(data, arg):
    rule_id, _, what = arg.partition(":")
    entry = rule(data, rule_id)
    if what == "title":
        return entry["title"] + "\n"
    if what == "check":
        return f"`{entry['check']}`\n"
    if what == "forbids":  # as a notice lists a thing: 금지, or nothing to list
        return "금지\n" if entry.get("forbids") else "\n"
    if arg == "gpu-idle:criterion":
        return idle_criterion(data)
    figures = {"io-heavy": io_figures, "gpu-idle": idle_figures}.get(rule_id)
    if figures and what in figures(data):
        return figures(data)[what] + "\n"
    if what or rule_id not in RULE_SENTENCES:
        raise SystemExit(f"unknown generated block: rule:{arg}")
    return RULE_SENTENCES[rule_id](data)


WEEKDAYS = "월화수목금토일"


def day(iso):
    """A date with its Korean weekday: 2026-11-25 -> 2026-11-25(수)."""
    return f"{iso}({WEEKDAYS[date.fromisoformat(iso).weekday()]})"


def moment(iso):
    """A day and an hour as the notices write it: 2026-12-09T10:00 -> 2026-12-09(수) 10:00."""
    d, _, hour = iso.partition("T")
    return f"{day(d)} {hour}"


def window(span):
    """A window as the notices write it: 2026-12-09(수) 02:00부터 03:00까지, the end with
    its day when it is another."""
    (d1, _, h1), (d2, _, h2) = span["start"].partition("T"), span["end"].partition("T")
    return f"{day(d1)} {h1}부터 {h2 if d1 == d2 else moment(span['end'])}까지"


def count(n):
    """A file count as Korean writes it: 30000000 -> 3,000만."""
    return f"{n // 10000:,}만" if n % 10000 == 0 and n >= 10000 else f"{n:,}"


PORTAL_ADDRESS = "포털 주소는 계정을 받을 때 함께 알려 드립니다."


# What each portal menu group (OOD's names, site.json services.portal_groups) gives a
# person; {files} is the folders its file browser opens. A group without a line here
# (apps: the role installs no interactive app) is not shown.
PORTAL_GROUPS = {
    "files": "**Files**: 브라우저에서 {files} 아래의 파일을 보고, 올리고, 내려받습니다.",
    "jobs": "**Jobs**: 내 잡을 보고(Active Jobs), 잡 스크립트를 만들어 제출합니다(Job Composer).",
    "clusters": "**Clusters**: 브라우저에서 로그인 노드의 터미널을 엽니다.",
}
# What each dashboard (site.json services.dashboards, by uid) shows, for a person looking
# at their own jobs and nodes ({usage_disk}: the command, as the cluster names it).
# tests/test_site_blocks.py holds every exported uid to a line.
DASHBOARDS = {
    "slurm-gpu-allocation": "지금 GPU마다 누가 어떤 잡으로 쓰는지(**Allocations now**), 잡별 GPU 사용률과 메모리, "
                            "사용자별, 팀별 할당. 내 잡이 실행 중인 노드와 GPU를 여기서 찾습니다.",
    "gpu-nodes": "GPU 노드 한 대의 GPU(사용률, 메모리, 온도, 전력)와 CPU, 메모리, 디스크, 네트워크. "
                 "위쪽의 **hostname**에서 노드를 고릅니다.",
    "slurm-scheduler": "클러스터 전체의 노드 상태, 쓰고 있는 CPU와 GPU, 실행 중인 잡과 대기 중인 잡.",
    "storage-person": "한 사람의 파일시스템별 사용량과 파일 수(경고 수준과 한도), 정리 후보 폴더, 내 잡과 로그인의 I/O를 "
                      "시간에 따라 봅니다. {usage_disk}가 보여 주는 값입니다. 위쪽의 **user**에서 사람을 고릅니다.",
    "storage-io": "공유 스토리지(NFS)와 디스크를 누가 얼마나 읽고 쓰는지: 노드별, 잡별(**Top jobs by I/O**).",
    "node-exporter-hosts": "모든 호스트의 자세한 수치(CPU, 메모리, 디스크, 네트워크). 위쪽의 **nodename**에서 "
                           "호스트를 고릅니다.",
}


def portal(data):
    """What the web portal offers (site.json services), as a list; never its address."""
    svc = data["services"]
    if not svc["portal"]:
        return "웹 포털은 운영하지 않습니다.\n"
    files = ", ".join(f"`{p}`" for p in svc["portal_files"])
    lines = [PORTAL_GROUPS[g].format(files=files) for g in svc["portal_groups"] if g in PORTAL_GROUPS]
    if svc["overview"]:
        lines.append(f"**{svc['overview']}**: 노드와 파티션의 구성을 한눈에 봅니다.")
    lines += [f"**{title}**: 모니터링 대시보드입니다." for title in svc["menu"]]
    head = f"웹 포털에 클러스터 계정으로 로그인하면 상단 메뉴에서 다음을 쓰실 수 있습니다. {PORTAL_ADDRESS}\n\n"
    return head + "".join(f"- {line}\n" for line in lines)


def dashboards(data):
    """The dashboards Grafana shows (site.json services.dashboards), each with what it is for."""
    boards = data["services"]["dashboards"]
    if not data["services"]["dashboard"] or not boards:
        return "웹 대시보드는 운영하지 않습니다.\n"
    names = {"usage_disk": command(data, "usage:disk")}
    return "".join(f"- **{b['title']}**: {DASHBOARDS.get(b['uid'], '').format(**names)}".rstrip(": ") + "\n"
                   for b in boards)  # fmt: skip


def service(data, name):
    """A sentence on a service as the cluster runs it (site.json services): the portal's
    overview page, or the monitoring dashboard. Never an address: that is private."""
    svc = data["services"]
    if name == "overview":
        if svc["portal"] and svc["overview"]:
            return (f"한눈에 보는 개요는 **웹 포털에 로그인한 뒤** 상단 메뉴의 **{svc['overview']}** 페이지에서 "
                    f"보실 수 있습니다. {PORTAL_ADDRESS}\n")
        return "한눈에 보는 개요는 `sq`의 첫 줄에 있습니다.\n"
    if name == "dashboard":
        if svc["dashboard"] and svc["portal"] and svc["menu"]:
            return (f"대시보드는 웹 포털에 클러스터 계정으로 로그인한 뒤 상단 메뉴의 **{svc['menu'][0]}**에서 "
                    f"여실 수 있습니다. {PORTAL_ADDRESS}\n")
        if svc["dashboard"]:
            return "대시보드 주소는 관리자에게 문의해 주세요.\n"
        return f"웹 대시보드는 운영하지 않습니다. {command(data, 'sq')}와 {command(data, 'usage:gpu')}로 확인해 주세요.\n"
    if name == "job_notices":
        if not svc["job_notices"]:
            return "잡에 `--mail-type`을 적어도 알림은 보내지 않습니다.\n"
        mute = " 받지 않으려면 봇의 홈 탭에서 끄실 수 있습니다." if svc["bot"] else ""
        return ("잡에 `--mail-type=END,FAIL`(또는 `BEGIN`, `ALL` 등)을 적으면 그 일이 생길 때 잡의 소유자에게 "
                "Slack DM으로 알려 드립니다. 메일은 보내지 않으니 `--mail-user`는 적지 않으셔도 됩니다. 적더라도 "
                f"받는 사람은 잡의 소유자입니다. 짧은 사이에 생긴 알림은 한 메시지로 모아 드립니다.{mute}\n")
    raise SystemExit(f"unknown generated block: service:{name}")


def shared_data(data):
    """The shared data folders, each as a path (site.json paths)."""
    root = data["paths"]["shared"]
    return ", ".join(f"`{root}/{d}`" for d in data["paths"]["shared_data"]) + "\n"


def sessions_rule(data):
    if data["policy"]["interactive_team_qos"]:
        return ("`srun`, `salloc`으로 여는 GPU 세션은 팀 QoS(`--qos=<팀 QoS>`)로만 시작할 수 있습니다. "
                "팀 QoS 없이 제출하면 `qos`로 내 QoS를 확인하라는 안내와 함께 거부됩니다.\n")
    return "`srun`, `salloc`으로 여는 GPU 세션은 팀 QoS(`--qos=<팀 QoS>`)로 실행해 주세요.\n"


def login_parts(data):
    """Each login-node limit the cluster sets (site.json login) as the sentence writes it."""
    limits = data.get("login") or {}
    return [f"{label} {fmt(limits[key])}" for key, label, fmt in (
        ("cpus", "CPU", lambda n: f"{n}개"),
        ("memory_gib", "메모리", lambda n: f"{n} GB"),
        ("tasks", "프로세스", lambda n: f"{count(n)}개"),
    ) if key in limits]  # fmt: skip


def login_limits(data):
    """The login nodes' per-person limits as a sentence (site.json login), or that none is set."""
    parts = login_parts(data)
    if not parts:
        return "로그인 노드에는 사용자별 자원 한도가 따로 걸려 있지 않습니다.\n"
    return f"로그인 노드에는 한 사람당 {', '.join(parts)}까지 쓰실 수 있도록 제한이 걸려 있습니다.\n"


# The schedule's window whose work gives each login its own temporary folders
# (deepops roles/maintenance_window, the site's maintenance_window_works): until its
# start the sentence says from when.
PRIVATE_DIRS_WINDOW = "maintenance"


def login_private_dirs(data):
    """That each person has their own temporary folders on a login node (site.json login
    private_dirs), from the window that turns them on while the schedule holds it; nothing
    where the cluster keeps them shared."""
    dirs = (data.get("login") or {}).get("private_dirs")
    if not dirs:
        return "\n"
    span = data.get("windows", {}).get(PRIVATE_DIRS_WINDOW)
    start = f"**{moment(span['start'])}부터** " if span else ""
    names = ", ".join(f"`{d}`" for d in dirs)
    return (f"{start}로그인 노드의 {names}는 사용자마다 따로 있습니다. 다른 사용자의 파일은 보이지 않고, "
            "내 파일도 다른 사용자에게 보이지 않습니다.\n")


def table(header, rows):
    return "\n".join([f"| {header[0]} | {header[1]} |", "|---|---|", *(f"| {a} | {b} |" for a, b in rows)]) + "\n"


def bot_subcommands(data):
    """The cluster bot's subcommands as a table, each with its Korean help (site.json bot)."""
    bot = data["bot"]
    return table(("명령", "역할"), [(f"`{bot['command']} {s['name']}`", s["help"]) for s in bot["subcommands"]])


def commands_table(data):
    """The cluster's own commands and their subcommands as a table, each with its Korean
    summary (site.json commands)."""
    return table(("명령", "내용"), [(command(data, n), _command(data, n)[0]["summary_ko"]) for n in command_names(data)])


def report_when(data, name):
    """When the status channel's report NAME runs (site.json reports), in the channels'
    guides' words (scripts/channels.py when)."""
    import channels  # it reads this module too

    return channels.when(data["reports"][name])


def _tb(tib):
    """A size the site gives in TiB, in the binary units the limits are set and `usage disk`
    counts in: 10 TiB, and under one, 20 GiB."""
    return f"{tib:g} TiB" if tib >= 1 else f"{round(tib * 1024, -1):g} GiB"


# How a counted filesystem is named where its path alone does not say whose it is.
QUOTA_PLACES = {"/": "로그인 노드의 `/`"}


def _place(mount):
    return QUOTA_PLACES.get(mount, f"`{mount}`")


def _per_tb(data):
    """Files per TB of the largest counted filesystem (the smaller ones' round figures hide it)."""
    q = max(data["quota"].values(), key=lambda v: v["block_hard_tib"])
    return count(round(q["inode_hard"] / q["block_hard_tib"]))


def since(data, name):
    """When the schedule's NAME starts, as a page's sentence leads with it: its hour when
    the schedule gives one (2026-12-09(수) 10:00), else its day; "" when it has none."""
    if name in data.get("times", {}):
        return moment(data["times"][name])
    return day(data["dates"][name]) if name in data.get("dates", {}) else ""


def quota_section(data):
    """The per-person disk limits as the cluster sets them (site.json quota): what happens
    at a limit and what lifts it, from when the schedule gives (limits_from: people are
    told of the limits before they hold), the warning, a table, the files per TiB; or that
    there are none."""
    q, p = data["quota"], data["policy"]
    if not q:
        return ("사람마다 정해진 디스크 한도는 없습니다. 사용량은 Slack 디스크 리포트"
                f"({report_when(data, 'disk')})로 알려 드립니다.\n")
    start = since(data, "limits_from")
    start = f"**{start}부터** " if start else ""
    at = "더 쓸 수 없고, 새 잡 제출도 보류됩니다" if p.get("submit_holds_disk") else "더 쓸 수 없습니다"
    rows = [(_place(m), f"{_tb(v['block_hard_tib'])} | {count(v['inode_hard'])}개") for m, v in q.items()]
    return (
        f"사람마다 아래 디스크 한도(용량과 파일 수)가 있습니다. {start}한도에 도달하면 그 공간에 {at}. "
        "사용량이 한도 아래로 내려가면 바로 풀립니다. "
        f"한도의 {round(p['warn_fraction'] * 100)}%에 이르면 Slack으로 미리 알려 드립니다.\n\n"
        + "| 공간 | 용량 한도 | 파일 수 한도 |\n|---|---|---|\n"
        + "".join(f"| {a} | {b} |\n" for a, b in rows)
        + f"\n- 파일 수 한도는 용량에 비례합니다(1 TiB당 {_per_tb(data)}개). "
        "작은 파일 수천만 개는 파일 서버의 모든 사용자를 느리게 하니 묶음 포맷(tar, WebDataset, HDF5, Arrow 등)을 써 주세요.\n"
    )


def quota_each(data, mount):
    """One filesystem's per-person limit as the start of a sentence, or nothing."""
    q = data["quota"].get(mount)
    return f"한 사람에 {_tb(q['block_hard_tib'])}까지 쓰실 수 있고,\n" if q else "\n"


def bot(data, name):
    """The /cluster command as the cluster runs it (site.json services.bot): its
    requests, or whom to ask while there is no bot."""
    b = data["bot"]
    on = data["services"]["bot"]
    subs = {s["name"] for s in b["subcommands"]}

    def cmd(sub):
        if sub not in subs:
            raise SystemExit(f"bot:{name}: the bot has no {sub} (site.json bot.subcommands)")
        return f"`{b['command']} {sub}`"

    if name == "section":
        if not on:
            return "\n"
        return ("## 봇으로 하는 신청\n\n계정, 차단 해제, 공동작업 폴더, 공유 데이터는 Slack에서 클러스터 봇에게 신청하실 수 있습니다.\n"
                "아무 채널에서나 아래 명령을 입력해 주세요.\n\n" + bot_subcommands(data)
                + "\n관리자가 승인하면 봇이 DM으로 알려 드립니다. 봇의 홈 탭에서 내 신청과 공동작업 폴더를 보실 수 있습니다.\n")  # fmt: skip
    if name == "join":
        return (f"아직 계정이 없다면 Slack에서 {cmd('join')}으로 신청하세요.\n" if on
                else "아직 계정이 없다면 관리자에게 신청하세요.\n")  # fmt: skip
    if name == "unban_agents":  # the agent rules' register: the agent reports, the person asks
        return (f"차단되면 사용자에게 보고한다. 해제는 사용자가 Slack에서 {cmd('unban')}으로 신청한다.\n" if on
                else "차단되면 사용자에게 보고한다. 해제는 사용자가 관리자에게 요청한다.\n")  # fmt: skip
    if name == "unban":
        return f"{cmd('unban')}으로 해제를 신청해 주세요.\n" if on else "관리자에게 해제를 요청해 주세요.\n"
    if name == "leave":
        return (f"졸업 등으로 계정을 정리하실 때는 {cmd('leave')}로 신청해 주세요.\n" if on
                else "졸업 등으로 계정을 정리하실 때는 관리자에게 알려 주세요.\n")  # fmt: skip
    if name == "data":
        return (f"필요한 데이터를 받아 두는 신청은 {cmd('data')}로 하실 수 있습니다.\n" if on
                else "필요한 데이터는 관리자에게 요청해 주세요.\n")  # fmt: skip
    if name == "project":
        return (f"몇 사람이 함께 쓰는 데이터와 결과는 공동작업 폴더에 두세요. {cmd('project')}로 신청하실 수 있습니다.\n" if on
                else "몇 사람이 함께 쓰는 데이터와 결과를 둘 공동작업 폴더는 관리자에게 요청해 주세요.\n")  # fmt: skip
    raise SystemExit(f"unknown generated block: bot:{name}")


def quota(data, arg):
    if arg == "ratio":
        return _per_tb(data) + "\n"
    mount, _, field = arg.rpartition(":")
    q = data["quota"][mount]
    if field.startswith("block"):
        return _tb(q[field + "_tib"]) + "\n"
    return count(q[field]) + "\n"


def env(data):
    return {e["name"]: e for e in data.get("environment", [])}


def env_table(data):
    rows = ["| 변수 | 로그인 | 잡 안 |", "|---|---|---|"]
    for e in data.get("environment", []):
        login = f"`{e['login']}`" if e["login"] else "없음"
        job = f"`{e['job']}`" if e["job"] else "같음"
        rows.append(f"| `{e['name']}` | {login} | {job} |")
    return "\n".join(rows) + "\n"


KNOB_KIND = {"threads": "계산 스레드", "build": "빌드 병렬 수"}


def knob_value(value):
    """'{n}' is the count the cluster works out; anything else is set as it is."""
    if "{n}" not in value:
        return f"`{value}`"
    return "CPU 수" if value == "{n}" else f"`{value.replace('{n}', '')}` + CPU 수"


def threads_section(data):
    knobs = (data.get("threads") or {}).get("variables") or []
    if not knobs:
        return "\n"
    unknown = sorted({k["kind"] for k in knobs} - set(KNOB_KIND))
    if unknown:
        sys.exit(f"site.json threads: kinds with no wording: {unknown}")
    rows = ["| 변수 | 종류 | 값 |", "|---|---|---|"]
    rows += [f"| `{k['name']}` | {KNOB_KIND[k['kind']]} | {knob_value(k['value'])} |" for k in knobs]
    return ("## CPU 스레드 수와 빌드 병렬 수\n\n"
            "많은 라이브러리와 빌드 도구는 노드에 달린 CPU 수만큼 스레드나 병렬 작업을 띄웁니다. "
            "로그인 노드나 잡이 받은 CPU는 그보다 적어서, 그대로 두면 받은 CPU를 넘겨 오히려 느려집니다. "
            "그래서 클러스터가 아래 변수를 받은 CPU에 맞게 정해 둡니다.\n\n"
            "- **계산 스레드**: 로그인 노드에서는 쓸 수 있는 CPU 수, 잡 안에서는 태스크 하나의 몫입니다. "
            "몫은 `--cpus-per-task`이고, 그것이 없으면 그 노드에서 받은 CPU를 태스크 수나 GPU 수로 나눈 값입니다.\n"
            "- **빌드 병렬 수**: 로그인 노드에서는 쓸 수 있는 CPU 수, 잡 안에서는 그 노드에서 잡이 받은 CPU 수입니다.\n\n"
            "직접 정한 값이 있으면 클러스터는 바꾸지 않습니다. 명령줄의 `make -j`도 그대로 우선합니다. "
            "줄이고 싶을 때만 직접 정하세요(예: `export OMP_NUM_THREADS=4`). 늘리면 받은 CPU를 넘겨 느려집니다.\n\n"
            + "\n".join(rows) + "\n")


def models(data):
    hub = env(data).get("SHARED_HF_HUB_CACHE")
    if not hub:
        return "공용 모델 캐시는 없습니다. 모델은 각자 `HF_HOME` 아래에 내려받습니다.\n"
    return (f"공용 모델 캐시는 `{hub['login']}`에 있고, 모든 로그인과 잡에서 `SHARED_HF_HUB_CACHE`가 그곳을 가리킵니다. "
            "**읽기 전용**이라 여기에는 내려받을 수 없으니, 각자의 `HF_HUB_CACHE`로 바꾸지 말고 읽을 때 "
            "이 경로를 직접 주세요: `from_pretrained(<모델>, cache_dir=os.environ[\"SHARED_HF_HUB_CACHE\"], "
            "local_files_only=True)`, 또는 `HF_HUB_OFFLINE=1 hf download <모델> --cache-dir \"$SHARED_HF_HUB_CACHE\"`가 "
            "출력하는 스냅샷 경로. 그 밖의 모델은 평소처럼 각자의 캐시(`HF_HOME` 아래)에 내려받고, 여럿이 쓸 모델은 "
            "관리자에게 요청하세요.\n")


def body(data, name):
    kind, _, arg = name.partition(":")
    if name == "quota:section":
        return quota_section(data)
    if name.startswith("quota:each:"):
        return quota_each(data, name.removeprefix("quota:each:"))
    if name == "options:all":
        return options_all(data)
    if kind == "options":
        return options(data, arg)
    if kind == "command":
        if arg.endswith(":what"):
            return _command(data, arg.removesuffix(":what"))[0]["summary_ko"] + "\n"
        return command(data, arg) + "\n"
    if kind == "storage":
        mount, _, which = arg.rpartition(":")
        return storage(data, mount, which) + "\n"
    if name == "submit:refusals":
        return submit_refusals(data)
    if kind == "policy":
        return policy(data, arg)
    if kind == "quota":
        return quota(data, arg)
    if kind == "term":
        return term(data, arg) + "\n"
    if kind == "date":
        return f"{data['dates'][arg]}\n"
    if kind == "day":
        return f"{day(data['dates'][arg])}\n"
    if kind == "time":
        return f"{moment(data['times'][arg])}\n"
    if kind == "window":
        name, _, edge = arg.partition(":")
        if edge and edge not in ("start", "end"):
            raise SystemExit(f"unknown generated block: {name}")
        return f"{moment(data['windows'][name][edge]) if edge else window(data['windows'][name])}\n"
    if kind == "slurm":
        return f"{data['slurm'][arg]}\n"
    if name == "threads:section":
        return threads_section(data)
    if name == "env:table":
        return env_table(data)
    if kind == "env":
        return f"`{env(data)[arg]['login']}`\n"
    if name == "models":
        return models(data)
    if name == "service:portal":
        return portal(data)
    if name == "service:dashboards":
        return dashboards(data)
    if kind == "service":
        return service(data, arg)
    if name == "paths:shared_data":
        return shared_data(data)
    if kind == "chat" and arg in data["chat"]["channels"]:
        return f"`{data['chat']['channels'][arg]}`\n"
    if name == "rule:sessions":
        return sessions_rule(data)
    if kind == "rule":
        return rule_block(data, arg)
    if name == "login:limits":
        return login_limits(data)
    if name == "login:private_dirs":
        return login_private_dirs(data)
    if name == "login:limits:parts":  # the limits alone, as a notice's noun phrase lists them
        return ", ".join(login_parts(data)) + "\n"
    if kind == "bot" and arg in ("section", "unban", "leave", "data", "project", "join", "unban_agents"):
        return bot(data, arg)
    if name == "bot:command":
        return f"{data['bot']['command']}\n"
    if name == "bot:subcommands":
        return bot_subcommands(data)
    if kind == "reports":
        return report_when(data, arg) + "\n"
    if name == "commands:table":
        return commands_table(data)
    if name == "chat:channels":
        import channels  # the guides' sources; it reads this module too

        return channels.help_table(data)
    raise SystemExit(f"unknown generated block: {name}")


INLINE = re.compile(r"(<!-- BEGIN GENERATED: (\S+) -->)([^\n]*?)(<!-- END GENERATED: \2 -->)")
MARKER = r"<!-- (?:BEGIN|END) GENERATED: \S+ -->"
# A marker on a line of its own goes with its line; one inside a line (an inline value)
# goes alone and leaves the line's end, or the next line would join it (a list item glued
# onto the agent rules' line before it, 2026-11-27).
MARKER_LINE = re.compile(rf"^[ ]*{MARKER}[ ]*\n", re.M)
MARKERS = re.compile(MARKER)


def plain(text):
    """TEXT as a reader gets it: each generated block's value without its markers, every
    other line as it was. Every export of the pages (the agent rules, llms-full.txt, the
    Slack notices) reads the pages through this, so the block syntax is known here alone."""
    return MARKERS.sub("", MARKER_LINE.sub("", text))


def section(dirname, page):
    """The pages of the navigation section whose pages live in DIRNAME, each its title
    (the page's first heading) and first sentence (llms.summary: one reading of a page
    for the site map and here), linked relative to PAGE, the section's own index left out."""
    import posixpath

    import llms  # the site map's reader of the navigation; it reads this module too

    pages, _ = llms.nav(ROOT)
    found = [p for _, p in pages if posixpath.dirname(p) == dirname and posixpath.basename(p) != "index.md"]
    if not found:
        raise SystemExit(f"section:{dirname}: the navigation has no pages in {dirname}/")
    here = posixpath.dirname(page)
    lines = []
    for target in found:
        title, first = llms.summary((ROOT / llms.project_docs(ROOT) / target).read_text())
        link = posixpath.relpath(target, here or ".")
        lines.append(f"- [{title}]({link}): {first}".rstrip(": "))
    return "\n".join(lines) + "\n"


def fill(text, data, page=""):
    """TEXT with its generated blocks filled from DATA; PAGE (relative to docs/) places the
    links a section block writes."""

    def render(name):
        return section(name.split(":", 1)[1], page) if name.startswith("section:") else body(data, name)

    def one(m):
        indent = m.group(1)
        lines = render(m.group(3)).splitlines(keepends=True)
        return indent + m.group(2) + "".join(indent + line if line.strip() else line for line in lines) + m.group(5)

    text = BLOCK.sub(one, text)
    return INLINE.sub(lambda m: m.group(1) + render(m.group(2)).strip() + m.group(4), text)


# A date says when a change takes effect: that belongs to a notice. A guide, the policy
# or a reference states the rule as it is, so a date block anywhere else is refused, and
# so is a date typed by hand. A rule's own block may say the day the schedule gives for it
# (quota:section: the limits people are told of before they hold, owner 2026-12-05): that
# day is the cluster's, written by no one, and goes when the schedule drops it.
DATE_BLOCK = re.compile(r"<!-- BEGIN GENERATED: (?:date|day|time|window):\S+ -->")
DATE_TYPED = re.compile(r"(?<!\d)20\d\d-[01]\d-[0-3]\d(?!\d)|\d{1,2}월 ?\d{1,2}일")
NEWS = "docs/news/"


def dated(text):
    """Whether TEXT carries a date a page outside the notices may not: a date block, or
    a date typed outside every generated block."""
    return bool(DATE_BLOCK.search(text) or DATE_TYPED.search(INLINE.sub("", BLOCK.sub("", text))))


def dated_outside_news(root=ROOT):
    """The pages outside the notices that carry a date, as a block or typed: the rules, the
    guides, the snippets the agent rules include and the Slack channel guides state the rule
    as it is; when it changes is a notice's."""
    pages = [p for d in ("docs", "snippets", "slack") for p in sorted((root / d).rglob("*.md"))]
    return [p.relative_to(root) for p in pages
            if not p.relative_to(root).as_posix().startswith(NEWS) and dated(p.read_text())]  # fmt: skip


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    check = argv == ["--check"]
    data = json.loads(DATA.read_text())
    refused = dated_outside_news()
    for page in refused:
        print(f"{page}: a date outside {NEWS}: a date belongs in a notice; state the rule as it is", file=sys.stderr)
    if refused:
        return 1
    stale = []
    for page in sorted((ROOT / "docs").rglob("*.md")) + sorted((ROOT / "snippets").rglob("*.md")):
        text = page.read_text()
        docs = ROOT / "docs"
        new = fill(text, data, page.relative_to(docs).as_posix() if docs in page.parents else "")
        if new != text:
            stale.append(page.relative_to(ROOT))
            if not check:
                page.write_text(new)
    if check and stale:
        for page in stale:
            print(f"{page}: a generated block differs from data/site.json; run scripts/site_blocks.py", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
