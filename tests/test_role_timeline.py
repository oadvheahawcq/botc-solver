"""角色变化时间轴：World.role_at 与按阶段求值的角色声明。"""
from __future__ import annotations

import unittest

from botc_solver import (
    DEMON,
    MINION,
    TOWNSFOLK,
    Facts,
    Role,
    Script,
    World,
    check_world,
    role_claim,
)


def make_script():
    roles = (
        Role("厨师", TOWNSFOLK),
        Role("镇长", TOWNSFOLK),
        Role("僧侣", TOWNSFOLK),
        Role("男爵", MINION),
        Role("小恶魔", DEMON),
    )
    return Script(roles, {TOWNSFOLK: 3, MINION: 1, DEMON: 1})


def make_facts(players, claims):
    return Facts(players=tuple(players), seating=tuple(players), claims=tuple(claims))


class TestRoleTimeline(unittest.TestCase):
    def setUp(self):
        self.script = make_script()
        self.players = ["p1", "p2", "p3", "p4", "p5"]
        self.world = World(
            {"p1": "厨师", "p2": "镇长", "p3": "僧侣", "p4": "小恶魔", "p5": "男爵"},
            self.script,
            changes=((3, {"p1": "镇长", "p2": "厨师"}),),
        )
        self.claims = [
            role_claim("p1", "镇长"),
            role_claim("p2", "厨师"),
            role_claim("p3", "僧侣"),
            role_claim("p4", "小恶魔"),
            role_claim("p5", "男爵"),
        ]

    def test_role_changes_at_phase(self):
        self.assertEqual(self.world.role("p1", 2).name, "厨师")
        self.assertEqual(self.world.role("p1", 3).name, "镇长")

    def test_claim_after_swap(self):
        self.assertIsNotNone(check_world(self.world, make_facts(self.players, self.claims)))

    def test_claim_before_swap_rejected(self):
        static = World(dict(self.world.role_of), self.script)
        self.assertIsNone(check_world(static, make_facts(self.players, self.claims)))


if __name__ == "__main__":
    unittest.main()
