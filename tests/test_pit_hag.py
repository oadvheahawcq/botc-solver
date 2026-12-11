"""角色变化：麻脸巫婆把一个“不在场”的角色塞给玩家。"""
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
        Role("麻脸巫婆", MINION),
        Role("男爵", MINION),
        Role("洗衣妇", TOWNSFOLK),
        Role("厨师", TOWNSFOLK),
        Role("僧侣", TOWNSFOLK),
        Role("陌客", OUTSIDER),
        Role("小恶魔", DEMON),
    )
    return Script(roles, {TOWNSFOLK: 3, OUTSIDER: 0, MINION: 1, DEMON: 1})


def make_facts(players, claims, ledger):
    return Facts(players=tuple(players), seating=tuple(players),
                 claims=tuple(claims), ledger=ledger)


class TestPitHag(unittest.TestCase):
    def setUp(self):
        self.script = make_script()
        self.players = ["p1", "p2", "p3", "p4", "p5"]
        self.world = World(
            {"p1": "麻脸巫婆", "p2": "厨师", "p3": "僧侣",
             "p4": "小恶魔", "p5": "陌客"},
            self.script,
        )
        self.ledger = DeathLedger(night_deaths={1: ()})
        self.claims = [
            role_claim("p1", "麻脸巫婆"),
            role_claim("p2", "洗衣妇", day=2),
            role_claim("p3", "僧侣"),
            role_claim("p4", "小恶魔"),
            role_claim("p5", "陌客"),
        ]

    def test_pit_hag_changes_role(self):
        sol = check_world(self.world, make_facts(self.players, self.claims, self.ledger))
        self.assertIsNotNone(sol)
        # 输出仍是初始角色
        self.assertEqual(sol.world.role_of["p2"], "厨师")

    def test_without_pit_hag_rejected(self):
        world = World(
            {"p1": "男爵", "p2": "厨师", "p3": "僧侣",
             "p4": "小恶魔", "p5": "陌客"},
            self.script,
        )
        self.assertIsNone(check_world(world, make_facts(self.players, self.claims, self.ledger)))

    def test_pit_hag_can_kill_when_role_in_play(self):
        # 2 死：恶魔 1 刀 + 麻脸巫婆选“已在场角色”杀 1 人
        world = World(
            {"p1": "麻脸巫婆", "p2": "厨师", "p3": "僧侣",
             "p4": "小恶魔", "p5": "陌客"},
            self.script,
        )
        ledger = DeathLedger(night_deaths={1: ("p2", "p3")})
        claims = [
            role_claim("p1", "麻脸巫婆"),
            role_claim("p2", "厨师"),
            role_claim("p3", "僧侣"),
            role_claim("p4", "小恶魔"),
            role_claim("p5", "陌客"),
        ]
        self.assertIsNotNone(check_world(world, make_facts(self.players, claims, ledger)))

    def test_two_deaths_without_pit_hag_rejected(self):
        world = World(
            {"p1": "男爵", "p2": "厨师", "p3": "僧侣",
             "p4": "小恶魔", "p5": "陌客"},
            self.script,
        )
        ledger = DeathLedger(night_deaths={1: ("p2", "p3")})
        claims = [
            role_claim("p1", "男爵"),
            role_claim("p2", "厨师"),
            role_claim("p3", "僧侣"),
            role_claim("p4", "小恶魔"),
            role_claim("p5", "陌客"),
        ]
        self.assertIsNone(check_world(world, make_facts(self.players, claims, ledger)))


if __name__ == "__main__":
    unittest.main()
