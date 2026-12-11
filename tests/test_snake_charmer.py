"""角色变化：舞蛇人与恶魔交换角色和阵营。"""
from __future__ import annotations

import unittest

from botc_solver import (
    DEMON,
    MINION,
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
        Role("舞蛇人", TOWNSFOLK),
        Role("厨师", TOWNSFOLK),
        Role("僧侣", TOWNSFOLK),
        Role("男爵", MINION),
        Role("小恶魔", DEMON),
    )
    return Script(roles, {TOWNSFOLK: 3, MINION: 1, DEMON: 1})


def make_facts(players, claims, ledger):
    return Facts(players=tuple(players), seating=tuple(players),
                 claims=tuple(claims), ledger=ledger)


class TestSnakeCharmer(unittest.TestCase):
    def setUp(self):
        self.script = make_script()
        self.players = ["p1", "p2", "p3", "p4", "p5"]
        self.claims = [
            role_claim("p1", "舞蛇人"),
            role_claim("p2", "厨师"),
            role_claim("p3", "僧侣"),
            role_claim("p4", "舞蛇人"),
            role_claim("p5", "男爵"),
        ]

    def test_swaps_with_demon(self):
        world = World(
            {"p1": "舞蛇人", "p2": "厨师", "p3": "僧侣",
             "p4": "小恶魔", "p5": "男爵"},
            self.script,
        )
        ledger = DeathLedger(
            executions={1: ("p4", True)},
            night_deaths={2: ("p2",)},
        )
        self.assertIsNotNone(check_world(world, make_facts(self.players, self.claims, ledger)))

    def test_dead_snake_charmer_cannot_swap(self):
        world = World(
            {"p1": "舞蛇人", "p2": "厨师", "p3": "僧侣",
             "p4": "小恶魔", "p5": "男爵"},
            self.script,
        )
        ledger = DeathLedger(
            night_deaths={1: ("p1",)},
            executions={1: ("p4", True)},
        )
        # N2 仍在继续 -> 没换位时恶魔已死，应该游戏结束
        ledger.night_deaths[2] = ("p2",)
        self.assertIsNone(check_world(world, make_facts(self.players, self.claims, ledger)))


if __name__ == "__main__":
    unittest.main()
