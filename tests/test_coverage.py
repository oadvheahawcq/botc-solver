"""对照 raw 剧本，确认 72 个基础角色全部在建模清单里。"""
from __future__ import annotations

import re
import unittest
from pathlib import Path

from botc_solver.coverage import MODELED_ROLES

SECTION = re.compile(r"^==\s*(镇民|外来者|爪牙|恶魔)\s*==\s*$")
LINK = re.compile(r"\[\[([^\]|]+)")


def roles_in(path: Path) -> set[str]:
    roles: set[str] = set()
    current: str | None = None
    for line in path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        m = SECTION.match(stripped)
        if m:
            current = m.group(1)
            continue
        if stripped.startswith("=="):
            current = None
            continue
        if current:
            link = LINK.search(line)
            if link:
                roles.add(link.group(1).strip())
    return roles


class TestCoverage(unittest.TestCase):
    def test_three_scripts_are_fully_modeled(self):
        raw = Path(__file__).resolve().parents[2] / "raw"
        files = ["03_暗流涌动.wiki", "script_黯月初升.wiki", "script_梦殒春宵.wiki"]
        roles: set[str] = set()
        for name in files:
            roles |= roles_in(raw / name)
        self.assertEqual(len(roles), 72)
        self.assertEqual(roles, set(MODELED_ROLES))


if __name__ == "__main__":
    unittest.main()
