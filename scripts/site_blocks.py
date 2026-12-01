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
  options:CMD     the options of the cluster command CMD, as a table
  options:all     every cluster command's options, each under its own heading
  command:CMD     the cluster command CMD, as code: a page names one only through this,
                  so it never names a command the cluster does not have; a subcommand
                  as command:CMD:SUB (`usage gpu`)
  command:CMD:what, command:CMD:SUB:what
                  what it shows, its Korean summary
  agents:prompt   the agent rules as agents get them (scripts/agent_rules.py prompt:
                  snippets/agent-prompt.md published), in one code block for the people's
                  page to show and copy; its links as written (the export makes them
                  absolute: the site's address stays out of the repository)
  commands:json   the cluster commands that print --json (theirs or a subcommand's), as
                  code: the agent rules send agents to it
  rules:section   every rule that acts on a person and the cluster runs (site.json
                  rules, active), as a table: its
                  title with its anchor (policy/rules/#ID, on the page the anchor names),
                  what the cluster does and the command that shows where one stands
  policy:FIELD    one value of site.json policy; warn_percent is warn_fraction as a percent;
                  gpus_per_node the allowed GPUs per node as a list (1, 2, 4, 8)
  storage:M:seq, storage:M:random
                  how fast the filesystem at M reads and writes (site.json storage, its
                  measured model): sequential in GB/s, random in operations a second
  submit:refusals the refusals of a submission the cluster's own limits give (the cap on
                  queued jobs, the submit holds), each a section with what to do
  date:NAME       one announced date (the site's schedule); in notices only (docs/news/)
  day:NAME        the same with its weekday, as the notices write it: 2026-11-25(수)
  quota:MOUNT:F   a limit of the filesystem at MOUNT: block_hard, block_warn (TB),
                  inode_hard, inode_warn (a count); quota:ratio, files per TB
  term:idle_job   the one name for a job whose allocated GPUs all sat idle (IDLE_JOB)
  rule:idle       the rule on such jobs as a sentence: that the owner is told by DM from
                  the idle hours, and the cancel with its warning, or that no cancel is
                  active (cancel 0)
  rule:ssh-rate   the SSH rate rule as sentences (site.json rules ssh-rate values): the
                  new connections it allows in its window, the block and its cap, the DMs
  message:NAME    the start of one message people see (site.json messages), as code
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
  rule:idle:plain, rule:sessions:plain
                  the same in the rule snippets' -한다 register (snippets/agent-prompt.md and
                  the snippets it includes)
  rule:sessions   whether srun and salloc GPU sessions must name a team QoS, checked at
                  submit (policy.interactive_team_qos), or only asked to
  quota:section   the per-person disk limits (what happens at one, the warning, a table),
                  that only some people have their own, or that there are none
  quota:each:M    "한 사람당 5 TB까지 쓰실 수 있고, " for mount M, or nothing
  bot:section, bot:unban, bot:leave, bot:data, bot:join
                  the /cluster command's requests, or whom to ask while the cluster runs
                  no bot (site.json services.bot)
  login:limits    the login nodes' per-person limits as a sentence (CPUs, memory,
                  processes), or that none is set
  bot:command     the cluster bot's slash command
  bot:subcommands the cluster bot's slash command and subcommands as a table, with their
                  Korean help
  commands:table  the cluster's own commands (sq, qos, ...) as a table, with their Korean
                  summaries (site.json commands)
  slurm:FIELD     one value of site.json slurm
  reports:NAME    when the status channel's report NAME runs (site.json reports), as
                  the channels' guides say it (scripts/channels.py when): 매일 09:00
  reports:list    the status channel's reports, each its card's title, when and what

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
# The one name for a job whose allocated GPUs all sat idle, as deepops' usage report
# names it (cluster_tools.usage_report.IDLE_JOB): a noun in titles and sentences alike
# (owner, 2026-11-27); pages write it through term:idle_job, and tests/test_terms.py
# holds it to deepops' glossary (site.json terms).
IDLE_JOB = "GPU 유휴 잡"
BLOCK = re.compile(r"^([ ]*)(<!-- BEGIN GENERATED: (\S+) -->\n)(.*?)([ ]*<!-- END GENERATED: \3 -->)", re.S | re.M)


def entry(data, words):
    """The cluster command WORDS (["usage", "gpu"]: a command, then its subcommands) as
    site.json commands holds it, refused when the cluster has none of that name."""
    found, have = None, data["commands"]
    for w in words:
        found = have.get(w) if isinstance(have, dict) else next((s for s in have if s["name"] == w), None)
        if found is None:
            raise SystemExit(f"command:{':'.join(words)}: the cluster has no such command (site.json commands)")
        have = found.get("subcommands") or []
    return found


def every_command(data):
    """[(name, entry)] of each cluster command and then its subcommands, in name order."""
    out = []
    for c in sorted(data["commands"]):
        out.append((c, data["commands"][c]))
        out += [(f"{c} {s['name']}", s) for s in data["commands"][c].get("subcommands") or []]
    return out


def options(data, command):
    rows = ["| 옵션 | 설명 |", "|---|---|"]
    for o in entry(data, command.split())["options"]:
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
    """The cluster command NAME ("usage gpu" for a subcommand) as code, refused when the
    cluster has none of that name."""
    entry(data, name.split())
    return f"`{name}`"


def options_heading_id(name):
    """The address the generator gives the heading "`NAME`의 옵션": usage-disk의-옵션."""
    return f"{name.replace(' ', '-')}의-옵션"


def options_all(data):
    """Every cluster command's options and each subcommand's, each under a heading of its own.
    A retired command's old heading address (site.json commands_retired) stays as an alias
    on the heading of the command that took its place, so links to it still land."""
    retired = data.get("commands_retired") or {}
    out = []
    for c, _ in every_command(data):
        aliases = "".join(f'<span id="{options_heading_id(old)}"></span>' for old, new in sorted(retired.items()) if new == c)
        out.append((aliases + "\n\n" if aliases else "") + f"#### `{c}`의 옵션\n\n" + options(data, c))
    return "\n".join(out)


# What the cluster does under a rule (site.json rules action, cluster_tools.rules), in the
# rules page's words; an action not here is refused, so the page never drops one.
ACTIONS = {"notice": "알림", "cancel": "잡 취소", "hold": "제출 보류", "purge": "파일 삭제",
           "refuse": "제출 거부", "limit": "한도 적용"}  # fmt: skip
# An action whose word differs by rule: the SSH rate rule refuses a new connection, not
# a submission.
RULE_ACTIONS = {("ssh-rate", "refuse"): "새 접속 거부"}


def rules_section(data, page):
    """Every rule that acts on a person as a table (site.json rules): its title carrying
    its anchor, what the cluster does, and the command that shows where one stands. Each
    anchor names a place on PAGE, the page this block sits on, so its links land. A rule
    the cluster does not run (rules active false, the gate usage reads) has no row."""
    here = page.removesuffix(".md") + "/"
    rows = []
    for r in data["rules"]:
        if not r["active"]:
            continue  # a rule this cluster does not run (usage shows it off)
        target, _, anchor = r["anchor"].partition("#")
        if target != here or not anchor:
            raise SystemExit(f"rules:section on {page}: rule {r['id']} links {r['anchor']}, not a place here")
        try:
            does = ", ".join(RULE_ACTIONS.get((r["id"], a.strip())) or ACTIONS[a.strip()] for a in r["action"].split(","))
        except KeyError as e:
            raise SystemExit(f"rule {r['id']}: action {e} has no Korean in scripts/site_blocks.py ACTIONS") from None
        rows.append(f'| <span id="{anchor}"></span>{r["title"]} | {does} | {command(data, r["check"])} |')
    return "\n".join(["| 규칙 | 조치 | 내 현황 |", "|---|---|---|", *rows]) + "\n"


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


def active(data, rule):
    """Whether the cluster runs RULE (site.json rules active: the gate usage reads). The
    disk rule is active while someone is limited: a filesystem's default (site.json quota)
    or a person's own limit."""
    return next(r["active"] for r in data["rules"] if r["id"] == rule)


def submit_refusals(data):
    """The refusals the cluster's own limits give a submission, each a section: the cap on
    queued and running jobs (policy.max_submit_jobs), and with the submit holds the end of
    a membership and a disk hard limit, each quoted as it begins (site.json messages). The
    disk refusal appears only while someone is limited (the disk rule active), so no page
    names a limit the cluster does not set."""
    p, m = data["policy"], data.get("messages", {})
    out = []
    if p.get("max_submit_jobs"):
        out.append("### `Job violates accounting/QOS policy`\n\n"
                   f"대기 중인 잡과 실행 중인 잡을 합쳐 한 사람이 **{p['max_submit_jobs']:,}개**까지 제출해 둘 수 있습니다. "
                   "배열 잡은 그 안의 태스크 하나하나를 잡 하나로 셉니다. 앞의 잡이 끝나거나 필요 없는 잡을 취소하면 다시 제출할 수 있습니다. "
                   "내 잡 수는 `squeue --me -h -r | wc -l`로 봅니다.\n")  # fmt: skip
    if p.get("submit_holds"):
        out.append(f"### `{m['hold_ended']}`\n\n"
                   "소속 기간이 끝나 새 잡을 낼 수 없습니다. 실행 중인 잡은 그대로 실행되고, 로그인은 메시지에 적힌 날짜까지 할 수 있으니 "
                   "그 전에 파일을 옮겨 주세요. 기간이 잘못되었다면 관리자에게 알려 주세요.\n")  # fmt: skip
        if p.get("submit_holds_disk") and active(data, "disk"):
            out.append(f"### `{m['hold_disk']}`\n\n"
                       "메시지에 적힌 곳에서 용량이나 파일 수가 한도에 도달해, 공간을 비울 때까지 새 잡을 낼 수 없습니다. 그곳에는 파일을 더 쓸 수도 없습니다. "
                       f"{command(data, 'usage disk')}로 어디에 얼마나 쓰는지와 정리 후보 폴더를 보고 공간을 비우면, "
                       "곧 다시 제출할 수 있습니다. 실행 중인 잡은 그대로 실행됩니다.\n")  # fmt: skip
    return "\n".join(out) or "\n"


def idle_rule(data, plain=False):
    """The rule on jobs leaving their GPUs idle as a sentence; PLAIN in the rule pages' -한다 register
    (snippets/agent-prompt.md and the snippets it includes), else the guides' polite one."""
    p = data["policy"]
    # The owner is told by DM, as everyone is of a rule on them; a channel names no one
    # (owner decision 12, 2026-11-28).
    tell, cancel, warn, kept = (
        ("DM으로 알린다", "취소되고", "미리 알린다", "취소하지는 않는다") if plain
        else ("DM으로 알려 드립니다", "취소되며", "미리 알려 드립니다", "취소하지는 않습니다")
    )  # fmt: skip
    text = f"Slurm 잡이 할당받은 GPU를 **{p['idle_hours']}시간 넘게 쓰지 않으면** {tell}."
    if p["cancel_after_hours"]:
        text += (f" 할당받은 GPU를 **{p['cancel_after_hours']}시간** 동안 쓰지 않은 잡은 자동으로 {cancel}, "
                 f"취소 **{p['cancel_warn_hours']}시간 전**에 {warn}.")
    else:
        text += f" {IDLE_JOB}을 자동으로 {kept}."
    return text + "\n"


def rule_values(data, rule_id):
    """The values of the rule RULE_ID as the cluster runs it (site.json rules)."""
    return next(r["values"] for r in data["rules"] if r["id"] == rule_id)


def ssh_rate_rule(data, plain=False):
    """The SSH rate rule as sentences (site.json rules ssh-rate): how many new connections
    in how long, the block and how it grows, and the DMs; PLAIN in the rule pages' -한다
    register, else the guides' polite one. Nothing when the cluster does not run it."""
    if not active(data, "ssh-rate"):
        return "\n"
    v = rule_values(data, "ssh-rate")
    warn = int(v["ssh_rate_refuse_sessions"] * v["cluster_user_warn_fraction"])
    blocked, goes, told = (
        ("차단된다", "늘어난다", "DM으로 알린다") if plain else ("차단됩니다", "늘어납니다", "DM으로 알려 드립니다")
    )  # fmt: skip
    window, refuse, block = v["ssh_rate_window_minutes"], v["ssh_rate_refuse_sessions"], v["ssh_rate_block_minutes"]
    if v["ssh_rate_mode"] != "refuse":  # warn: counted and told, nobody refused
        return (f"로그인 노드에 새 SSH 접속을 **{window}분 동안 {warn}번** 열면 몇 분 안에 {told}. "
                f"접속을 막지는 {'않는다' if plain else '않습니다'}.\n")
    # The DM comes from the usage report's few-minute round (deepops slurm-usage-report
    # --ssh), so it is neither instant nor a sure warning before a block.
    return (f"로그인 노드에 새 SSH 접속을 **{window}분 동안 {refuse}번** 열면, 그 뒤의 새 접속이 **{block}분** 동안 "
            f"{blocked}. 차단 중에도 {window}분 동안 {refuse}번 넘게 계속 접속을 시도하면 차단 시간이 {block}분씩 "
            f"{goes}(처음 차단된 때부터 최대 **{v['ssh_rate_block_max_minutes']}분**). "
            f"{window}분 동안 {warn}번에 도달하거나 차단되면 몇 분 안에 {told}.\n")  # fmt: skip


WEEKDAYS = "월화수목금토일"


def day(iso):
    """A date with its Korean weekday: 2026-11-25 -> 2026-11-25(수)."""
    return f"{iso}({WEEKDAYS[date.fromisoformat(iso).weekday()]})"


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
# at their own jobs and nodes. tests/test_site_blocks.py holds every exported uid to a line.
DASHBOARDS = {
    "slurm-gpu-allocation": "지금 GPU마다 누가 어떤 잡으로 쓰는지(**Allocations now**), 잡별 GPU 사용률과 메모리, "
                            "사용자별, 팀별 할당. 내 잡이 실행 중인 노드와 GPU를 여기서 찾습니다.",
    "gpu-nodes": "GPU 노드 한 대의 GPU(사용률, 메모리, 온도, 전력)와 CPU, 메모리, 디스크, 네트워크. "
                 "위쪽의 **hostname**에서 노드를 고릅니다.",
    "slurm-scheduler": "클러스터 전체의 노드 상태, 쓰고 있는 CPU와 GPU, 실행 중인 잡과 대기 중인 잡.",
    "storage-person": "한 사람의 파일시스템별 사용량과 파일 수(경고 수준과 한도), 정리 후보 폴더, 그 사람의 잡과 로그인 노드 작업의 I/O를 "
                      "시간에 따라 봅니다. `usage disk`와 `usage io`가 보여 주는 값입니다. 위쪽의 **user**에서 사람을 고릅니다.",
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
    return "".join(f"- **{b['title']}**: {DASHBOARDS.get(b['uid'], '')}".rstrip(": ") + "\n" for b in boards)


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
        return "웹 대시보드는 운영하지 않습니다. `sq`와 `usage gpu`로 확인해 주세요.\n"
    if name == "job_notices":
        if not svc["job_notices"]:
            return "잡에 `--mail-type`을 적더라도 알림은 보내지 않습니다.\n"
        mute = " 받지 않으려면 봇의 홈 탭에서 끄실 수 있습니다." if svc["bot"] else ""
        return ("잡에 `--mail-type=END,FAIL`(또는 `BEGIN`, `ALL` 등)을 적으면 지정한 이벤트(시작, 종료, 실패 등)가 생길 때 잡 소유자에게 "
                "Slack DM으로 알려 드립니다. 메일은 보내지 않으니 `--mail-user`는 적지 않으셔도 되고, 적으시더라도 "
                f"알림은 잡 소유자에게 갑니다. 짧은 시간 안의 여러 알림은 한 메시지로 묶어 드립니다.{mute}\n")
    raise SystemExit(f"unknown generated block: service:{name}")


def shared_data(data):
    """The shared data folders, each as a path (site.json paths)."""
    root = data["paths"]["shared"]
    return ", ".join(f"`{root}/{d}`" for d in data["paths"]["shared_data"]) + "\n"


def sessions_rule(data, plain=False):
    """Whether GPU sessions must name a team QoS; PLAIN in the rule pages' register."""
    if data["policy"]["interactive_team_qos"]:
        if plain:
            return ("`srun`, `salloc`으로 여는 GPU 세션은 팀 QoS(`--qos=<팀 QoS>`)로만 시작할 수 있다. "
                    "팀 QoS 없이 제출하면 `qos`로 내 QoS를 확인하라는 안내와 함께 거부된다.\n")
        return ("`srun`, `salloc`으로 여는 GPU 세션은 팀 QoS(`--qos=<팀 QoS>`)로만 시작할 수 있습니다. "
                "팀 QoS 없이 제출하면 `qos`로 내 QoS를 확인하라는 안내와 함께 거부됩니다.\n")
    if plain:
        return "`srun`, `salloc`으로 여는 GPU 세션은 팀 QoS(`--qos=<팀 QoS>`)로 실행한다.\n"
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
    return f"로그인 노드에서는 한 사람이 {', '.join(parts)}까지 쓰실 수 있습니다.\n"


FENCE_RUN = re.compile(r"^(`{3,}|~{3,})", re.M)
FENCE_LINE = re.compile(r"^\s*(`{3,}|~{3,})")


def in_code(lines):
    """[bool] for LINES: whether each is a fence line or inside a code block. A block ends
    only at a fence of its own character at least as long (CommonMark), so the agent rules
    shown in a four-backtick block keep their bash example inside it."""
    out, open_ = [], None
    for line in lines:
        m = FENCE_LINE.match(line)
        if m and open_ is None:
            open_ = m.group(1)
            out.append(True)
        elif m and m.group(1)[0] == open_[0] and len(m.group(1)) >= len(open_) and not line.strip()[len(m.group(1)):]:
            open_ = None
            out.append(True)
        else:
            out.append(open_ is not None)
    return out


def agents_prompt():
    """The agent rules as agents get them, links as written, in a code block fenced longer
    than any fence inside them (the rules hold a bash example)."""
    import agent_rules  # the export's reader; it reads this module too

    text = agent_rules.prompt(absolute=False)
    longest = max((len(m.group(1)) for m in FENCE_RUN.finditer(text)), default=0)
    fence = "`" * max(3, longest + 1)
    return f"{fence}markdown\n{text.rstrip(chr(10))}\n{fence}\n"


def json_commands(data):
    """The cluster commands with a --json option, on themselves or a subcommand."""
    def has(e):
        return any("--json" in o["flags"] for o in e.get("options") or [])

    names = [c for c, e in sorted(data["commands"].items()) if has(e) or any(has(s) for s in e.get("subcommands") or [])]
    if not names:
        raise SystemExit("commands:json: no cluster command prints --json (site.json commands)")
    return ", ".join(f"`{c}`" for c in names)


def table(header, rows):
    return "\n".join([f"| {header[0]} | {header[1]} |", "|---|---|", *(f"| {a} | {b} |" for a, b in rows)]) + "\n"


def bot_subcommands(data):
    """The cluster bot's subcommands as a table, each with its Korean help (site.json bot)."""
    bot = data["bot"]
    return table(("명령", "역할"), [(f"`{bot['command']} {s['name']}`", s["help"]) for s in bot["subcommands"]])


def commands_table(data):
    """The cluster's own commands and their subcommands as a table, each with its Korean
    summary (site.json commands)."""
    return table(("명령", "내용"), [(f"`{c}`", d["summary_ko"]) for c, d in every_command(data)])


# The status channel's reports (site.json reports), each by its card's title (deepops
# cluster_tools: disk_report, usage_report) and what it holds: the channels' guides and
# the monitoring page name them from here. They are the public record: people by name as
# text, never a mention; each person is told by DM (owner decision 12, 2026-11-28).
REPORTS = {
    "usage": ("GPU 사용 현황", "그날 누가 어떤 GPU를 쓰는지와 남은 GPU. 하루 한 메시지를 매시간 갱신하고, 그 시간의 "
              f"{IDLE_JOB}, 자동 취소, 공유 스토리지 부하는 스레드에 적습니다. 자정이 지나면 그날의 요약으로 바뀝니다"),
    "weekly": ("주간 GPU 사용", "지난 한 주 GPU시간 상위와 GPU 유휴 시간 상위"),
    "disk": ("디스크 사용량", "공간별 사용량, 경고 수준 초과 사용량, 여유 공간 부족 시 사용량 상위 사용자"),
}


def reports_list(data):
    """The status channel's reports as a list: each card's title, when, what it holds."""
    return "".join(f"- **{title}** ({report_when(data, k)}): {what}\n" for k, (title, what) in REPORTS.items())


def report_when(data, name):
    """When the status channel's report NAME runs (site.json reports), in the channels'
    guides' words (scripts/channels.py when)."""
    import channels  # it reads this module too

    return channels.when(data["reports"][name])


def _tb(tib):
    return f"{tib:g} TB"


def quota_section(data):
    """The per-person disk limits as the cluster sets them (site.json quota): what happens
    at a limit, the warning, a table, the files per TB; that only some people have their
    own (the disk rule active, no default); or that there are none yet."""
    q, p = data["quota"], data["policy"]
    if not q and active(data, "disk"):
        return ("기본 용량과 파일 수 한도는 없고, 따로 한도가 정해진 사람만 그 한도를 넘어 쓸 수 없습니다. "
                f"내 한도와 사용량은 {command(data, 'usage disk')}로, 전체 사용량은 Slack 디스크 리포트"
                f"({report_when(data, 'disk')})로 확인하실 수 있습니다.\n")
    if not q:
        return ("사람마다 정해진 용량과 파일 수 한도는 없습니다. 사용량은 Slack 디스크 리포트"
                f"({report_when(data, 'disk')})로 알려 드립니다.\n")
    spaces = "과 ".join(f"`{m}`" for m in q) if len(q) == 2 else ", ".join(f"`{m}`" for m in q)
    held = "고 새 잡 제출도 보류되니" if p.get("submit_holds_disk") else "으니"
    rows = [(f"`{m}`", f"{_tb(v['block_hard_tib'])} | {count(v['inode_hard'])} 개") for m, v in q.items()]
    first = next(iter(q.values()))
    return (
        f"사람마다 {spaces}에 아래 용량과 파일 수 한도가 있습니다. 한도에 이르면 그 공간에 더 쓸 수 없{held}, "
        f"그 전에 정리해 주시면 감사하겠습니다. 한도의 {round(p['warn_fraction'] * 100)}%에 이르면 DM으로 미리 알려 드립니다.\n\n"
        + "| 공간 | 용량 한도 | 파일 수 한도 |\n|---|---|---|\n"
        + "".join(f"| {a} | {b} |\n" for a, b in rows)
        + f"\n- 파일 수 한도는 용량에 비례합니다(1 TB당 {count(round(first['inode_hard'] / first['block_hard_tib']))} 개). "
        "작은 파일 수천만 개는 파일 서버의 모든 사용자를 느리게 하니 묶음 포맷(tar, WebDataset, HDF5, Arrow 등)을 써 주세요.\n"
    )


def quota_each(data, mount):
    """One filesystem's per-person limit as a sentence in the rule snippets' -한다
    register, or nothing."""
    q = data["quota"].get(mount)
    return f"한 사람당 {_tb(q['block_hard_tib'])}까지 쓸 수 있다.\n" if q else "\n"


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
        return (f"## Slack 명령 ({b['command']})\n\n계정, 차단 해제, 공동작업 폴더, 공유 데이터는 Slack에서 클러스터 봇에게 신청하실 수 있습니다.\n"
                "아무 채널에서나 아래 명령을 입력해 주세요.\n\n" + bot_subcommands(data)
                + "\n관리자가 승인하면 봇이 DM으로 알려 드립니다. 봇의 홈 탭에서 내 신청과 공동작업 폴더를 보실 수 있습니다.\n")  # fmt: skip
    if name == "join":
        return (f"아직 계정이 없다면 Slack에서 {cmd('join')}으로 신청해 주세요.\n" if on
                else "아직 계정이 없다면 관리자에게 신청해 주세요.\n")  # fmt: skip
    if name == "unban":
        return f"{cmd('unban')}으로 해제를 신청해 주세요.\n" if on else "관리자에게 해제를 요청해 주세요.\n"
    if name == "leave":
        return (f"졸업 등으로 계정을 정리하실 때는 {cmd('leave')}로 신청해 주세요.\n" if on
                else "졸업 등으로 계정을 정리하실 때는 관리자에게 알려 주세요.\n")  # fmt: skip
    if name == "data":
        return (f"필요한 공유 데이터는 {cmd('data')}로 신청하실 수 있습니다.\n" if on
                else "필요한 공유 데이터는 관리자에게 요청해 주세요.\n")  # fmt: skip
    raise SystemExit(f"unknown generated block: bot:{name}")


def quota(data, arg):
    if arg == "ratio":
        q = next(iter(data["quota"].values()))
        return count(round(q["inode_hard"] / q["block_hard_tib"])) + "\n"
    mount, _, field = arg.rpartition(":")
    q = data["quota"][mount]
    if field.startswith("block"):
        return f"{q[field + '_tib']:g} TB\n"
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
            "로그인 노드에서 쓸 수 있는 CPU나 잡이 받은 CPU는 그보다 적어서, 그대로 두면 코어 수보다 훨씬 많은 스레드가 코어를 나눠 쓰느라 오히려 느려집니다. "
            "그래서 클러스터가 쓸 수 있는 CPU 수에 맞춰 아래 변수를 정해 둡니다.\n\n"
            "- **계산 스레드**: 로그인 노드에서는 쓸 수 있는 CPU 수, 잡 안에서는 태스크 하나의 몫입니다. "
            "몫은 `--cpus-per-task`이고, 그것이 없으면 그 노드에서 받은 CPU를 태스크 수나 GPU 수로 나눈 값입니다.\n"
            "- **빌드 병렬 수**: 로그인 노드에서는 쓸 수 있는 CPU 수, 잡 안에서는 그 노드에서 잡이 받은 CPU 수입니다.\n\n"
            "이 값은 코어 수보다 스레드를 지나치게 많이 띄워 느려지는 일을 막는 기본값이라, 필요에 맞게 바꿔 쓰셔도 됩니다. "
            "직접 정한 값(예: `export OMP_NUM_THREADS=16`)이나 명령줄의 `make -j`가 있으면 클러스터는 그 값을 그대로 둡니다.\n\n"
            + "\n".join(rows) + "\n")


def models(data):
    hub = env(data).get("SHARED_HF_HUB_CACHE")
    if not hub:
        return "공용 모델 캐시는 없습니다. 모델은 각자 `HF_HOME` 아래에 내려받습니다.\n"
    return (f"공용 모델 캐시는 `{hub['login']}`에 있고, 로그인 노드와 모든 잡에서 `SHARED_HF_HUB_CACHE`가 그곳을 가리킵니다. "
            "**읽기 전용**이라 여기에는 내려받을 수 없으니, 이 경로를 각자의 `HF_HUB_CACHE`로 정하지 말고 읽을 때 "
            "이 경로를 직접 지정해 주세요: `from_pretrained(<모델>, cache_dir=os.environ[\"SHARED_HF_HUB_CACHE\"], "
            "local_files_only=True)`, 또는 `HF_HUB_OFFLINE=1 hf download <모델> --cache-dir \"$SHARED_HF_HUB_CACHE\"`가 "
            "출력하는 스냅샷 경로를 쓰시면 됩니다. 그 밖의 모델은 평소처럼 각자의 캐시(`HF_HOME` 아래)에 내려받고, 여럿이 쓸 모델은 "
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
        words = arg.split(":")
        if words[-1] == "what":
            return entry(data, words[:-1])["summary_ko"] + "\n"
        return command(data, " ".join(words)) + "\n"
    if kind == "storage":
        mount, _, which = arg.rpartition(":")
        return storage(data, mount, which) + "\n"
    if name == "submit:refusals":
        return submit_refusals(data)
    if kind == "policy":
        return policy(data, arg)
    if kind == "quota":
        return quota(data, arg)
    if name in ("rule:ssh-rate", "rule:ssh-rate:plain"):
        return ssh_rate_rule(data, plain=name.endswith(":plain"))
    if kind == "message":
        return f"`{data['messages'][arg]}`\n"
    if name in ("rule:idle", "rule:idle:plain"):
        return idle_rule(data, plain=name.endswith(":plain"))
    if name == "term:idle_job":
        return f"{IDLE_JOB}\n"
    if kind == "date":
        return f"{data['dates'][arg]}\n"
    if kind == "day":
        return f"{day(data['dates'][arg])}\n"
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
    if name in ("rule:sessions", "rule:sessions:plain"):
        return sessions_rule(data, plain=name.endswith(":plain"))
    if name == "login:limits":
        return login_limits(data)
    if kind == "bot" and arg in ("section", "unban", "leave", "data", "join"):
        return bot(data, arg)
    if name == "bot:command":
        return f"{data['bot']['command']}\n"
    if name == "bot:subcommands":
        return bot_subcommands(data)
    if name == "reports:list":
        return reports_list(data)
    if kind == "reports":
        return report_when(data, arg) + "\n"
    if name == "commands:table":
        return commands_table(data)
    if name == "commands:json":
        return json_commands(data) + "\n"
    if name == "agents:prompt":
        return agents_prompt()
    if name == "chat:channels":
        import channels  # the guides' sources; it reads this module too

        return channels.help_table(data)
    raise SystemExit(f"unknown generated block: {name}")


# An address kept for an old heading id (scripts/check_links.py, data/anchors.txt).
ALIAS = re.compile(r'<span id="[^"<>]*"></span>')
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
        if name.startswith("section:"):
            return section(name.split(":", 1)[1], page)
        return rules_section(data, page) if name == "rules:section" else body(data, name)

    def one(m):
        indent = m.group(1)
        lines = render(m.group(3)).splitlines(keepends=True)
        return indent + m.group(2) + "".join(indent + line if line.strip() else line for line in lines) + m.group(5)

    text = BLOCK.sub(one, text)
    return INLINE.sub(lambda m: m.group(1) + render(m.group(2)).strip() + m.group(4), text)


# A date says when a change takes effect: that belongs to a notice. A guide, the policy
# or a reference states the rule as it is, so a date block anywhere else is refused.
DATED = re.compile(r"<!-- BEGIN GENERATED: (?:date|day):\S+ -->"
                   r"|(?<!\d)20\d\d-[01]\d-[0-3]\d(?!\d)|\d{1,2}월 ?\d{1,2}일")  # a block, or a date typed by hand
NEWS = "docs/news/"


def dated_outside_news(root=ROOT):
    """The pages outside the notices that carry a date, as a block or typed: the rules, the
    guides, the snippets the agent rules include and the Slack channel guides state the rule
    as it is; when it changes is a notice's."""
    pages = [p for d in ("docs", "snippets", "slack") for p in sorted((root / d).rglob("*.md"))]
    return [p.relative_to(root) for p in pages
            if not p.relative_to(root).as_posix().startswith(NEWS) and DATED.search(p.read_text())]  # fmt: skip


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    check = argv == ["--check"]
    data = json.loads(DATA.read_text())
    dated = dated_outside_news()
    for page in dated:
        print(f"{page}: a date outside {NEWS}: a date belongs in a notice; state the rule as it is", file=sys.stderr)
    if dated:
        return 1
    stale = []
    # The snippets first: a page's agents:prompt shows them as filled.
    for page in sorted((ROOT / "snippets").rglob("*.md")) + sorted((ROOT / "docs").rglob("*.md")):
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
