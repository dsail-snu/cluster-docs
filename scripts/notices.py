#!/usr/bin/env python3
"""Notices: one Markdown file per notice in docs/news/posts. Standard library only.

  check [BASE]            validate every notice; with BASE (a git revision), also
                          require a new or changed notice when docs/policy/ changed
  export OUT              write every notice as its Slack message to OUT (the site's
                          notices.json): {"pins_max", "notices": [{id, date, text, blocks,
                          pin_until}]}

The notice format lives here and in CONTRIBUTING.md only; the site generator reads the
same files, so the site, its feed and Slack always show the same notice. This repository
holds no Slack credential: the cluster's bot reads notices.json from the published site
and posts each notice in the announcement channel once, on its date (deepops
roles/cluster_bot, cluster_bot.notices); id is the notice's page.
"""
import argparse
import json
import re
import subprocess
import sys
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import site_blocks  # noqa: E402
from siteurls import absolute_links, site_url  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
POSTS = "docs/news/posts"
# Paths whose changes change the rules: the policy pages and the rule blocks they include.
POLICY = ("docs/policy/", "snippets/")
CATEGORIES = {
    "policy": (":scroll:", "규정"),
    "update": (":arrows_counterclockwise:", "업데이트"),
    "maintenance": (":wrench:", "점검"),
    "notice": (":mega:", "공지"),
}
# How long each kind of notice stays pinned in the Slack channel, from its date: days, or
# UNTIL (the notice states its end, pin_until: in its front matter), or None (not pinned).
# pin_until: (a date, date:NAME of the site's schedule, or none) overrides the kind's;
# a notice of several kinds is pinned as long as the longest. The bot pins every notice
# whose day has come and whose pin_until has not passed, the newest PINS_MAX of them, and
# unpins the rest (deepops cluster_bot.notices): the pins are what people must know now.
UNTIL = "until"
PINS = {"policy": 60, "maintenance": UNTIL, "update": None, "notice": None}
PINS_MAX = 3
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
# The lead is what Slack shows: a short title, then only what people must newly know, one
# bullet each, starting with the day it takes effect. A bullet's further lines are indented.
TITLE_MAX = 40
LEAD_ITEM = re.compile(r"- \*\*\d{4}-\d{2}-\d{2}\D")
# The lead is noun phrases, as every message the cluster says in Slack (owner 2026-12-05):
# no line of it ends a sentence. One sentence may stand, a correction or an apology said to
# the readers, as a dated bullet of its own.
SENTENCE = re.compile(r"(?:니다|세요|시오|어요|아요|해요|지요|까요)[.!?]?(?=\s|$)")
# Slack's limits on a header's text and a section's text (the lead is held to the same):
# a longer one is refused, not cut.
HEADER_MAX, SECTION_MAX = 150, 3000


@dataclass
class Notice:
    path: str
    date: date
    slug: str
    categories: list
    title: str
    summary: str
    pin_until: date | None = None

    def url(self, site):
        return f"{site}news/{self.date:%Y/%m/%d}/{self.slug}/"


def pin_until(day, categories, value, dates):
    """The last day the notice stays pinned, or None: VALUE (its front matter's
    pin_until: YYYY-MM-DD, date:NAME of DATES, the site's schedule, or none), else the
    longest of its CATEGORIES' (PINS) from DAY; raises ValueError naming what is wrong."""
    if value == "none":
        return None
    if value:
        name = value.removeprefix("date:")
        if name != value and name not in dates:
            raise ValueError(f"pin_until: {value}: no such date in data/site.json dates")
        try:
            until = date.fromisoformat(dates[name] if name != value else value)
        except ValueError:
            raise ValueError("pin_until must be YYYY-MM-DD, date:NAME or none") from None
        if until < day:
            raise ValueError(f"pin_until {until} is before the notice's date {day}")
        return until
    rules = [PINS[c] for c in categories]
    if UNTIL in rules:
        raise ValueError(f"a notice of kind {', '.join(c for c in categories if PINS[c] == UNTIL)} "
                         "states its end: pin_until: YYYY-MM-DD or date:NAME")
    days = [r for r in rules if r is not None]
    return day + timedelta(days=max(days)) if days else None


def parse(path, text, dates=None):
    """A notice from its file; raises ValueError naming what is wrong. DATES: the site's
    schedule (data/site.json dates), for pin_until: date:NAME."""
    match = re.match(r"---\n(.*?)\n---\n(.*)", text, re.S)
    if not match:
        raise ValueError("front matter (--- ... ---) missing")
    meta = {}
    for line in match.group(1).splitlines():
        key, sep, value = line.partition(":")
        if sep:
            meta[key.strip()] = value.split(" #")[0].strip()
    body = match.group(2)
    try:
        day = date.fromisoformat(meta.get("date", ""))
    except ValueError:
        raise ValueError("date must be YYYY-MM-DD") from None
    slug = meta.get("slug", "")
    if not SLUG.fullmatch(slug):
        raise ValueError("slug must be lowercase ASCII words joined by '-'")
    categories = [c.strip() for c in meta.get("categories", "").strip("[]").split(",") if c.strip()]
    unknown = set(categories) - set(CATEGORIES)
    if not categories or unknown:
        raise ValueError(f"categories must be some of {sorted(CATEGORIES)}")
    title = re.search(r"^# (.+)$", body, re.M)
    if not title:
        raise ValueError("a '# title' line is required")
    if "<!-- more -->" not in body:
        raise ValueError("'<!-- more -->' must end the summary")
    # A generated value (scripts/site_blocks.py) reads as its value alone in Slack.
    summary = site_blocks.plain(body[title.end():body.index("<!-- more -->")]).strip()
    if not summary:
        raise ValueError("a summary is required before '<!-- more -->'")
    shown = site_blocks.plain(title.group(1)).strip()  # a title may hold a generated value too
    if len(shown) > TITLE_MAX:
        raise ValueError(f"the title is longer than {TITLE_MAX} characters")
    for line in summary.splitlines():
        if line.strip() and not line.startswith("  ") and not LEAD_ITEM.match(line):
            raise ValueError(f"the summary is dated bullets only ('- **YYYY-MM-DD부터** ...'), not {line[:40]!r}")
    said = [line for line in summary.splitlines() for _ in SENTENCE.finditer(line)]
    if len(said) > 1 or any(line.startswith("  ") for line in said):
        raise ValueError("the summary is noun phrases ('대상: 내 잡'); one sentence at most, a dated bullet of its own, "
                         f"not {said[-1].strip()[:40]!r}")
    expected = f"{day:%Y-%m-%d}-{slug}.md"
    if Path(path).name != expected:
        raise ValueError(f"file name must be {expected}")
    until = pin_until(day, categories, meta.get("pin_until", ""), dates or {})
    return Notice(path, day, slug, categories, shown, summary, until)


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, check=True, capture_output=True, text=True).stdout


def changed(base, head="HEAD", status="AMR"):
    out = git("diff", "--name-only", f"--diff-filter={status}", base, head)
    return [p for p in out.splitlines() if p]


def all_notices():
    notices, errors = [], []
    dates = json.loads((ROOT / "data/site.json").read_text()).get("dates", {})
    for path in sorted((ROOT / POSTS).glob("*.md")):
        rel = str(path.relative_to(ROOT))
        try:
            notices.append(parse(rel, path.read_text(), dates))
        except ValueError as err:
            errors.append(f"{rel}: {err}")
    return notices, errors


def check(base):
    _, errors = all_notices()
    if base:
        files = changed(base)
        # A rule-neutral edit (rewording, restructuring) says so with a "No-Notice: <why>" trailer.
        waived = re.search(r"^No-Notice: \S", git("log", "--format=%B", f"{base}..HEAD"), re.M)
        if (any(p.startswith(POLICY) for p in files) and not waived
                and not any(p.startswith(POSTS + "/") for p in files)):
            errors.append(f"{' or '.join(POLICY)} changed without a notice in {POSTS}/ (see CONTRIBUTING.md)")
    for err in errors:
        print(err, file=sys.stderr)
    return 1 if errors else 0


BLOCK_START = re.compile(r"^(?:[-*+] |\d+[.)] |> |#{1,6} |\|)")


def unwrap(markdown):
    """Join the lines of each paragraph, as a Markdown renderer does.

    Sources are wrapped for editing, but Slack shows every newline, so a sentence
    would break mid-line. New lines start only at a list item, quote, heading, table
    row, a hard break (trailing backslash or two spaces) and around fenced code.
    """
    out, fenced = [], False
    for line in markdown.splitlines():
        if line.lstrip().startswith("```"):
            fenced = not fenced
            out.append(line)
            continue
        joinable = (out and out[-1].strip() and line.strip() and not fenced
                    and not BLOCK_START.match(line.lstrip()) and not out[-1].lstrip().startswith("```")
                    and not out[-1].endswith(("\\", "  ")))
        if joinable:
            out[-1] = out[-1] + " " + line.strip()
        else:
            out.append(line)
    # Drop the hard-break markers (trailing backslash or spaces) outside code fences.
    result, fenced = [], False
    for line in out:
        if line.lstrip().startswith("```"):
            fenced = not fenced
        result.append(line if fenced or line.lstrip().startswith("```") else re.sub(r"(\\| +)$", "", line))
    return "\n".join(result)


# A link to another notice's file; the site serves it at the notice's own address.
POST_LINK = re.compile(r"\]\((?:\./)?(\d{4})-(\d{2})-(\d{2})-([a-z0-9-]+)\.md(#[^)]*)?\)")


def absolute(markdown, base, page):
    """Notice Markdown with its paragraphs unwrapped and every link absolute."""
    text = POST_LINK.sub(lambda m: f"]({base}news/{m[1]}/{m[2]}/{m[3]}/{m[4]}/{m[5] or ''})", unwrap(markdown))
    return absolute_links(text, base, page)


# Inline Markdown as Slack's rich text styles it: Slack's mrkdwn has no list and its
# *bold* closes only before a space or punctuation, so "**팀 QoS**로" would show its stars.
INLINE = re.compile(r"\*\*(?P<bold>.+?)\*\*|`(?P<code>[^`]+)`|\[(?P<text>[^\]]+)\]\((?P<url>[^)\s]+)\)")
ITEM = re.compile(r"^( *)- (.*)$")


def inline(text):
    """Rich text elements of one line: text, bold, code and links."""
    out, at = [], 0
    for m in INLINE.finditer(text):
        if m.start() > at:
            out.append({"type": "text", "text": text[at:m.start()]})
        if m["bold"] is not None:
            out += [dict(e, style={**e.get("style", {}), "bold": True}) for e in inline(m["bold"])]
        elif m["code"] is not None:
            out.append({"type": "text", "text": m["code"], "style": {"code": True}})
        else:
            out.append({"type": "link", "url": m["url"], "text": m["text"]})
        at = m.end()
    if at < len(text):
        out.append({"type": "text", "text": text[at:]})
    return out


def rich_text(markdown):
    """A rich_text block of unwrapped Markdown: list items (two spaces a level) as bullet
    lists by their indent, other lines as sections."""
    elements = []
    for line in markdown.split("\n"):
        if not line.strip():
            continue
        item = ITEM.match(line)
        if item:
            indent = len(item[1]) // 2
            section = {"type": "rich_text_section", "elements": inline(item[2])}
            last = elements[-1] if elements else {}
            if last.get("type") == "rich_text_list" and last["indent"] == indent:
                last["elements"].append(section)
            else:
                elements.append({"type": "rich_text_list", "style": "bullet", "indent": indent, "elements": [section]})
        else:
            section = inline(line.strip())
            if elements and elements[-1]["type"] == "rich_text_list":  # a paragraph after a list
                section.insert(0, {"type": "text", "text": "\n"})
            elements.append({"type": "rich_text_section", "elements": section})
    return {"type": "rich_text", "elements": elements}


# Every notice in Slack ends with this offer; the channel is the cluster's (data/site.json).
INVITE = "궁금한 점은 {help} 채널에 편하게 남겨 주세요."


def blocks(notice, base, help_channel):
    icon = CATEGORIES[notice.categories[0]][0]
    labels = ", ".join(CATEGORIES[c][1] for c in notice.categories)
    page = notice.path.removeprefix("docs/")
    header = f"{icon} {notice.title}"
    lead = absolute(notice.summary, base, page) + "\n" + INVITE.format(help=help_channel)
    if len(header) > HEADER_MAX or len(lead) > SECTION_MAX:
        raise ValueError(f"{notice.path}: the title or summary is longer than Slack shows ({HEADER_MAX}, {SECTION_MAX})")
    return [
        {"type": "header", "text": {"type": "plain_text", "text": header, "emoji": True}},
        rich_text(lead),
        {"type": "actions", "elements": [{"type": "button", "text": {"type": "plain_text", "text": "자세히 보기"},
                                          "url": notice.url(base)}]},
        {"type": "context", "elements": [{"type": "mrkdwn", "text": f"{labels}  |  {notice.date:%Y-%m-%d}"}]},
    ]


def export(out):
    notices, errors = all_notices()
    for err in errors:
        print(err, file=sys.stderr)
    if errors:
        return 1
    site = site_url(ROOT)
    help_channel = json.loads((ROOT / "data/site.json").read_text())["chat"]["channels"]["help"]
    try:
        doc = {"pins_max": PINS_MAX,
               "notices": [{"id": n.url(site), "date": f"{n.date:%Y-%m-%d}", "text": n.title,
                            "blocks": blocks(n, site, help_channel),
                            **({"pin_until": f"{n.pin_until:%Y-%m-%d}"} if n.pin_until else {})}
                           for n in sorted(notices, key=lambda n: (n.date, n.slug))]}
    except ValueError as err:
        print(err, file=sys.stderr)
        return 1
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check")
    c.add_argument("base", nargs="?")
    e = sub.add_parser("export")
    e.add_argument("out")
    args = ap.parse_args()
    if args.cmd == "check":
        return check(args.base)
    return export(args.out)


if __name__ == "__main__":
    sys.exit(main())
