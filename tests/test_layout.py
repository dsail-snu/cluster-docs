"""One layout for every page: sections are parted by their headings, never by a hand
horizontal rule (owner 2026-12-09: three guides put `---` before each heading, the
other pages none; the Slack messages part their sections in one place too, deepops
cluster_tools.rich.dividers). The front matter's own `---` and code are left alone."""

import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import site_blocks  # noqa: E402
# A thematic break (CommonMark): three or more -, * or _ alone on a line, spaces between.
RULE = re.compile(r"^ {0,3}([-*_])(?:[ \t]*\1){2,}[ \t]*$")


def rules(text):
    """The line numbers of TEXT's thematic breaks, outside its front matter and fences."""
    lines = text.split("\n")
    start = 0
    if lines and lines[0] == "---":
        start = lines.index("---", 1) + 1
    body = lines[start:]
    return [n for n, (line, code) in enumerate(zip(body, site_blocks.in_code(body)), start + 1)
            if not code and RULE.match(line)]  # fmt: skip


class Layout(unittest.TestCase):
    def test_the_rule_reader(self):
        self.assertEqual(rules("---\na: 1\n---\n# t\n\n---\n\n## b\n```\n---\n```\n* * *\n"), [6, 12])
        # A longer fence holds a shorter one: the agent rules' bash example inside their block.
        self.assertEqual(rules("````md\n```bash\n---\n```\n---\n````\n---\n"), [7])

    def test_no_page_parts_its_sections_with_a_rule(self):
        for path in sorted([*(ROOT / "docs").rglob("*.md"), *(ROOT / "slack").rglob("*.md")]):
            with self.subTest(str(path.relative_to(ROOT))):
                self.assertEqual(rules(path.read_text()), [], "a heading parts a section")


if __name__ == "__main__":
    unittest.main()
