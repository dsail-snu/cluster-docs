"""The cluster's rule register (data/site.json rules, deepops' cluster_tools.rules: what
`usage`, the bot and every DM act on) and the pages agree: each rule's anchor is a
heading of the page it names, under the register's own title, so a DM's link lands on
its rule (2026-12-04: seven of eleven anchors led nowhere); and no page names a command
the cluster retired (the docs told people to run three commands that were gone)."""

import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import site_blocks  # noqa: E402

DATA = json.loads((ROOT / "data" / "site.json").read_text())
HEADING = re.compile(r"^#{1,6}\s+(.*?)\s*\{\s*#([\w-]+)\s*\}\s*$", re.M)
PAGES = ("docs", "snippets", "slack")
# Where a retired name is history: the notices of the day it was the command's name.
QUOTING = ("docs/news/",)


def headings(page):
    """{anchor: title} of the headings of PAGE (a docs path as the register writes it,
    "policy/rules/") that set their own anchor."""
    path = ROOT / "docs" / (page.strip("/") + ".md")
    return {anchor: site_blocks.MARKERS.sub("", title) for title, anchor in HEADING.findall(path.read_text())}


class Register(unittest.TestCase):
    def test_every_rules_anchor_is_a_heading_under_its_title(self):
        for rule in DATA["rules"]:
            page, _, anchor = rule["anchor"].partition("#")
            found = headings(page)
            self.assertIn(anchor, found, f"{rule['id']}: docs/{page.strip('/')}.md has no heading {{ #{anchor} }}")
            self.assertIn(rule["title"], found[anchor].replace("`", ""), f"{rule['id']}: the heading at #{anchor}")

    def test_every_rule_names_a_command_the_cluster_has(self):
        for rule in DATA["rules"]:
            site_blocks.command(DATA, rule["check"].replace(" ", ":"))

    def test_the_check_is_caught_when_an_anchor_is_gone(self):
        self.assertNotIn("no-such-anchor", headings("policy/rules/"))


class RetiredCommands(unittest.TestCase):
    def test_no_page_names_a_retired_command(self):
        pattern = re.compile(DATA["commands_retired_pattern"])
        found = []
        for top in PAGES:
            for path in sorted((ROOT / top).rglob("*.md")):
                rel = path.relative_to(ROOT).as_posix()
                if rel.startswith(QUOTING):
                    continue
                found += [f"{rel}:{n}: {m.group(1)} -> {DATA['commands_retired'][m.group(1)]}"
                          for n, line in enumerate(path.read_text().splitlines(), 1)
                          for m in pattern.finditer(line)]  # fmt: skip
        self.assertEqual(found, [], "the cluster retired these commands (site.json commands_retired)")

    def test_the_pattern_catches_a_retired_name(self):
        pattern = re.compile(DATA["commands_retired_pattern"])
        for old in DATA["commands_retired"]:
            self.assertTrue(pattern.search(f"run `{old}` now"), old)


# A rule told by what does not happen (owner 2026-12-07: "누적 1시간째에 취소한다" says it):
# "종료하지는 않습니다", a list headed "취소하지 않는 경우:", "금지가 아니며, 사실만".
INDIRECT = re.compile(r"지는 않습니다|지 않는 경우:|사실만 알려|금지하지는")


class Direct(unittest.TestCase):
    """A rule says when X, Y happens; never the cases where nothing does."""

    def test_no_page_and_no_rule_sentence_is_told_by_what_does_not_happen(self):
        texts = {p.relative_to(ROOT).as_posix(): p.read_text() for top in PAGES for p in sorted((ROOT / top).rglob("*.md"))}
        for rule_id, sentence in site_blocks.RULE_SENTENCES.items():
            off = dict(DATA, rules=[dict(r, active=False) for r in DATA["rules"]])
            texts[f"rule:{rule_id}"] = sentence(DATA) + sentence(off)
        found = [f"{name}: {m.group()}" for name, text in texts.items() for m in INDIRECT.finditer(text)]
        self.assertEqual(found, [])

    def test_the_check_catches_the_sentences_it_was_written_for(self):
        for old in ("자동으로 종료하지는 않습니다.", "자동 취소하지 않는 경우:", "금지가 아니며, 사실만 알려 드립니다.",
                    "금지하지는 않지만, 5분 넘게"):
            self.assertTrue(INDIRECT.search(old), old)
        self.assertIsNone(INDIRECT.search("다시 실행되지 않습니다."))


if __name__ == "__main__":
    unittest.main()
