"""角色变化：方古首次杀外来者后传位。"""
from __future__ import annotations

import unittest

from botc_solver import (
    DEMON,
    MINION,
    OUTSIDER,
    TOWNSFOLK,
    DeathLedger,
    Facts,
    Role,
    Script,
    World,
    check_world,
    role_claim,
)


def make_script():
    roles = (
        Role("方古", DEMON),
        Role("陌客", OUTSIDER),
        Role("厨师", TOWNSFOLK),
        Role("僧侣", TOWNSFOLK),
        Role("镇长", TOWNSFOLK),
        Role("男爵", MINION),
    )
    return Script(roles, {TOWNSFOLK: 3, OUTSIDER: 1, MINION: 1, DEMON: 1})


def make_facts(players, claims, ledger):
    return Facts(players=tuple(players), seating=tuple(players),
                 claims=tuple(claims), ledger=ledger)


class TestFangGu(unittest.TestCase):
    def setUp(self):
        self.script = make_script()
        self.players = ["p1", "p2", "p3", "p4", "p5", "p6"]
        self.claims = [
            role_claim("p1", "方古"),
            role_claim("p2", "厨师"),
            role_claim("p3", "僧侣"),
            role_claim("p4", "镇长"),
            role_claim("p5", "陌客"),
            role_claim("p6", "男爵"),
        ]

    def test_outsider_becomes_new_fang_gu(self):
        world = World(
            {"p1": "方古", "p2": "厨师", "p3": "僧侣",
             "p4": "镇长", "p5": "陌客", "p6": "男爵"},
            self.script,
        )
        ledger = DeathLedger(night_deaths={1: ("p1",), 2: ("p2",)})
        sol = check_world(world, make_facts(self.players, self.claims, ledger))
        self.assertIsNotNone(sol)
        # 输出仍是初始角色
        self.assertEqual(sol.world.role_of["p5"], "陌客")

    def test_without_transform_rejected(self):
        # 没有存活外来者可供传位 -> 旧方古夜里死不能被解释
        world = World(
            {"p1": "方古", "p2": "厨师", "p3": "僧侣",
             "p4": "镇长", "p5": "镇长", "p6": "男爵"},
            self.script,
        )
        claims = [
            role_claim("p1", "方古"),
            role_claim("p2", "厨师"),
            role_claim("p3", "僧侣"),
            role_claim("p4", "镇长"),
            role_claim("p5", "镇长"),
            role_claim("p6", "男爵"),
        ]
        ledger = DeathLedger(night_deaths={1: ("p1",)})
        self.assertIsNone(check_world(world, make_facts(self.players, claims, ledger)))


if __name__ == "__main__":
    unittest.main()
