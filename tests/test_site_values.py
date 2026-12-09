"""A value the cluster's data owns (data/site.json) appears only as a generated value:
typed anywhere else in a page or snippet, it would go stale when the cluster changes."""

import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import channels  # noqa: E402
import site_blocks  # noqa: E402

DATA = json.loads((ROOT / "data" / "site.json").read_text())


def typed_forms(data):
    """The ways a page would type each owned value: dates as written, periods with their
    unit, the login limits, the channels and the bot's command as Slack shows them, the
    reports' schedules in the words the generators use."""
    p, s = data["policy"], data.get("slurm", {})
    forms = set(data.get("dates", {}).values())
    forms |= {f"{p['stale_days']}일", f"{p['grace_days']}일", f"{round(p['warn_fraction'] * 100)}%"}
    forms |= {f"{p['idle_hours']}시간"}
    if p.get("cancel_after_hours"):
        forms |= {f"{p['cancel_after_hours']}시간", f"{p['cancel_warn_hours']}시간"}
    forms |= set(site_blocks.login_parts(data))
    forms |= set(data.get("chat", {}).get("channels", {}).values())
    if data.get("bot"):
        forms |= {data["bot"]["command"]}
    forms |= {channels.when(v) for v in data.get("reports", {}).values()}
    forms |= {f"{v}초" for k, v in s.items() if k.endswith("_seconds")}
    for e in data.get("environment", []):
        forms |= {v for v in (e["login"], e["job"]) if v}
    if p.get("gpus_per_node"):
        forms |= {site_blocks.gpus_per_node(data)}
    if p.get("max_submit_jobs"):
        forms |= {f"{p['max_submit_jobs']:,}개"}
    for mount in data.get("storage", {}):
        for kind in ("seq", "random"):
            # each figure as the sentence writes it: "1.3 GB/s", "1,600번"
            forms |= set(re.findall(r"[\d.,]+ GB/s|[\d,]+번", site_blocks.storage(data, mount, kind)))
    for q in data.get("quota", {}).values():
        forms |= {site_blocks.size(q["block_hard_bytes"]), site_blocks.size(q["block_warn_bytes"])}
        forms |= {site_blocks.count(q["inode_hard"]), site_blocks.count(q["inode_warn"])}
    return forms


def outside_blocks(text):
    """TEXT without its generated blocks and its link targets: a link names a page (an
    earlier notice's file carries its date), it states no value."""
    text = site_blocks.BLOCK.sub("", text)
    text = site_blocks.INLINE.sub("", text)
    return re.sub(r"\]\([^)\s]*\)", "]()", text)


class TypedValues(unittest.TestCase):
    def test_a_link_target_states_no_value(self):
        self.assertNotIn("2026-11-25", outside_blocks("[지난 공지](2026-11-25-rules-revised.md)"))
        self.assertIn("2026-11-25", outside_blocks("2026-11-25부터 [지난 공지](x.md)"))

    def test_the_forms_cover_every_owned_kind(self):
        forms = typed_forms(DATA)
        p = DATA["policy"]
        if p.get("cancel_after_hours"):
            self.assertIn(f"{p['cancel_warn_hours']}시간", forms)
        self.assertLessEqual(set(site_blocks.login_parts(DATA)), forms)
        self.assertLessEqual(set(DATA["chat"]["channels"].values()), forms)
        self.assertIn(DATA["bot"]["command"], forms)
        self.assertLessEqual({channels.when(v) for v in DATA["reports"].values()}, forms)
        self.assertIn(site_blocks.gpus_per_node(DATA), forms)
        self.assertIn(f"{p['max_submit_jobs']:,}개", forms)
        for mount in DATA["storage"]:
            self.assertIn(site_blocks.storage(DATA, mount, "seq").split()[2] + " GB/s", forms, "the measured speeds")

    def test_no_owned_value_is_typed_outside_a_generated_block(self):
        forms = typed_forms(DATA)
        pages = sorted((ROOT / "docs").rglob("*.md")) + sorted((ROOT / "snippets").rglob("*.md"))
        found = []
        for page in pages:
            if "/news/posts/" in page.as_posix():
                continue  # a notice states what was announced on its date, a limit before it is set too
            text = re.sub(r"(?s)^---\n.*?\n---\n", "", page.read_text())  # front matter (a post's date)
            for form in forms:
                if re.search(rf"(?<![\d.]){re.escape(form)}", outside_blocks(text)):
                    found.append(f"{page.relative_to(ROOT)}: {form}")
        self.assertEqual(found, [], "render it with a generated block (scripts/site_blocks.py)")

    def test_no_variable_of_the_list_is_set_by_hand(self):
        """The cluster sets them (user_environment); a page telling people to set one
        teaches a value that goes stale, or overrides the cluster's."""
        names = [e["name"] for e in DATA.get("environment", [])]
        self.assertTrue(names)
        alt = "|".join(map(re.escape, names))
        setting = re.compile(rf"(?:\bexport|\bsetenv)\s+[^\n]*\b(?:{alt})\b|\b(?:{alt})=")
        pages = sorted((ROOT / "docs").rglob("*.md")) + sorted((ROOT / "snippets").rglob("*.md"))
        found = [f"{p.relative_to(ROOT)}: {m.group(0)}" for p in pages for m in setting.finditer(outside_blocks(p.read_text()))]
        self.assertEqual(found, [], "the cluster sets these; show them with env:table or env:NAME")


if __name__ == "__main__":
    unittest.main()
