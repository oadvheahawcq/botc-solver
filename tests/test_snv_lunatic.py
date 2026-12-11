"""梦殒春宵：疯子（Lunatic）认知覆盖。"""
from __future__ import annotations

import unittest

from botc_solver import (
    DEMON,
    MINION,
    OUTSIDER,
    TOWNSFOLK,
    Facts,
    Role,
    Script,
    empath_claim,
    role_claim,
    solve,
)


def make_script(counts):
    roles = (
        Role("疯子", OUTSIDER),
        Role("厨师", TOWNSFOLK),
        Role("镇长", TOWNSFOLK),
        Role("洗衣妇", TOWNSFOLK),
        Role("陌客", OUTSIDER),
        Role("投毒者", MINION),
        Role("小恶魔", DEMON),
        Role("沙巴洛斯", DEMON),
    )
    return Script(roles, counts)


def make_facts(players, claims):
    return Facts(players=tuple(players), seating=tuple(players), claims=tuple(claims))


class TestLunatic(unittest.TestCase):
    def setUp(self):
        self.script = make_script({TOWNSFOLK: 3, OUTSIDER: 1, MINION: 1, DEMON: 1})
        self.players = ["p1", "p2", "p3", "p4", "p5", "p6"]
        self.claims = [
            role_claim("p1", "沙巴洛斯"),  # 疯子以为自己是恶魔
            role_claim("p2", "厨师"),
            role_claim("p3", "镇长"),
            role_claim("p4", "洗衣妇"),
            role_claim("p5", "小恶魔"),
            role_claim("p6", "投毒者"),
        ]

    def test_lunatic_identified(self):
        sols = solve(self.script, make_facts(self.players, self.claims))
        self.assertTrue(sols)
        self.assertTrue(any(s.world.role_of["p1"] == "疯子" for s in sols))

    def test_lunatic_has_no_real_info(self):
        sols = solve(
            self.script,
            make_facts(self.players, self.claims + [empath_claim("p1", 1)]),
        )
        # p1 如果只是邪恶玩家，声明自由；关键是不能有“p1=疯子且给出真信息”的世界
        self.assertTrue(all(s.world.role_of["p1"] != "疯子" for s in sols))


if __name__ == "__main__":
    unittest.main()
