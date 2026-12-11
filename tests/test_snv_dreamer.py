"""梦殒/黯月：筑梦师 / 吟游诗人。"""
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
    dreamer_claim,
    empath_claim,
    role_claim,
)


def make_script(counts):
    roles = (
        Role("筑梦师", TOWNSFOLK),
        Role("吟游诗人", TOWNSFOLK),
        Role("共情者", TOWNSFOLK),
        Role("厨师", TOWNSFOLK),
        Role("僧侣", TOWNSFOLK),
        Role("镇长", TOWNSFOLK),
        Role("男爵", MINION),
        Role("小恶魔", DEMON),
    )
    return Script(roles, counts)


def make_facts(players, claims, ledger=None):
    return Facts(players=tuple(players), seating=tuple(players), claims=tuple(claims), ledger=ledger)


def w(script, **role_of):
    return World(dict(role_of), script)


def claims_for(world, players):
    return [role_claim(p, world.role_of[p]) for p in players]


class TestDreamer(unittest.TestCase):
    def setUp(self):
        self.script = make_script({TOWNSFOLK: 3, OUTSIDER: 0, MINION: 1, DEMON: 1})
        self.players = ["p1", "p2", "p3", "p4", "p5"]
        self.world = w(self.script, p1="筑梦师", p2="厨师", p3="镇长", p4="小恶魔", p5="男爵")

    def check(self, extra):
        return check_world(self.world, make_facts(self.players, claims_for(self.world, self.players) + list(extra)))

    def test_good_target(self):
        self.assertIsNotNone(self.check([dreamer_claim("p1", "p2", "厨师", "小恶魔")]))

    def test_evil_target(self):
        self.assertIsNotNone(self.check([dreamer_claim("p1", "p4", "厨师", "小恶魔")]))

    def test_wrong_good_role_rejected(self):
        self.assertIsNone(self.check([dreamer_claim("p1", "p2", "镇长", "小恶魔")]))

    def test_wrong_types_impossible(self):
        self.assertIsNone(self.check([dreamer_claim("p1", "p4", "小恶魔", "小恶魔")]))


class TestMinstrel(unittest.TestCase):
    def setUp(self):
        self.script = make_script({TOWNSFOLK: 3, OUTSIDER: 1, MINION: 1, DEMON: 1})
        self.players = ["p1", "p2", "p3", "p4", "p5", "p6"]

    def check(self, world, ledger):
        return check_world(
            world,
            make_facts(self.players, claims_for(world, self.players) + [empath_claim("p2", 1, day=2)], ledger),
        )

    def test_minstrel_drunk_day(self):
        world = w(
            self.script,
            p1="吟游诗人", p2="共情者", p3="厨师",
            p4="僧侣", p5="小恶魔", p6="男爵",
        )
        ledger = DeathLedger(executions={1: ("p6", True)}, night_deaths={2: ()})
        self.assertIsNotNone(self.check(world, ledger))

    def test_without_minstrel_rejected(self):
        world = w(
            self.script,
            p1="镇长", p2="共情者", p3="厨师",
            p4="僧侣", p5="小恶魔", p6="男爵",
        )
        ledger = DeathLedger(executions={1: ("p6", True)}, night_deaths={2: ()})
        self.assertIsNone(self.check(world, ledger))


if __name__ == "__main__":
    unittest.main()
