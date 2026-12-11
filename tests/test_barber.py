"""角色变化：理发师死亡后交换两名玩家角色。"""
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


def make_script(counts):
    roles = (
        Role("理发师", OUTSIDER),
        Role("陌客", OUTSIDER),
        Role("厨师", TOWNSFOLK),
        Role("镇长", TOWNSFOLK),
        Role("僧侣", TOWNSFOLK),
        Role("男爵", MINION),
        Role("小恶魔", DEMON),
    )
    return Script(roles, counts)


def make_facts(players, claims, ledger):
    return Facts(players=tuple(players), seating=tuple(players),
                 claims=tuple(claims), ledger=ledger)


class TestBarber(unittest.TestCase):
    def setUp(self):
        self.script = make_script({TOWNSFOLK: 3, OUTSIDER: 1, MINION: 1, DEMON: 1})
        self.players = ["p1", "p2", "p3", "p4", "p5", "p6"]
        self.ledger = DeathLedger(executions={1: ("p1", True)}, night_deaths={2: ()})
        self.claims = [
            role_claim("p1", "理发师"),
            role_claim("p2", "镇长", day=2),
            role_claim("p3", "厨师", day=2),
            role_claim("p4", "僧侣"),
            role_claim("p5", "小恶魔"),
            role_claim("p6", "男爵"),
        ]

    def test_barber_swap_enables_later_claim(self):
        world = World(
            {"p1": "理发师", "p2": "厨师", "p3": "镇长",
             "p4": "僧侣", "p5": "小恶魔", "p6": "男爵"},
            self.script,
        )
        sol = check_world(world, make_facts(self.players, self.claims, self.ledger))
        self.assertIsNotNone(sol)
        # 输出仍是初始角色
        self.assertEqual(sol.world.role_of["p2"], "厨师")

    def test_without_barber_same_claims_rejected(self):
        script = make_script({TOWNSFOLK: 3, OUTSIDER: 1, MINION: 1, DEMON: 1})
        world = World(
            {"p1": "镇长", "p2": "厨师", "p3": "僧侣",
             "p4": "陌客", "p5": "小恶魔", "p6": "男爵"},
            script,
        )
        self.assertIsNone(check_world(world, make_facts(self.players, self.claims, self.ledger)))


if __name__ == "__main__":
    unittest.main()
