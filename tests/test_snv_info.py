"""梦殒春宵信息角色：女裁缝 / 钟表匠 / 神谕者。"""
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
    clockmaker_claim,
    oracle_claim,
    role_claim,
    seamstress_claim,
)


def make_script(counts):
    roles = (
        Role("女裁缝", TOWNSFOLK),
        Role("钟表匠", TOWNSFOLK),
        Role("神谕者", TOWNSFOLK),
        Role("共情者", TOWNSFOLK),
        Role("厨师", TOWNSFOLK),
        Role("镇长", TOWNSFOLK),
        Role("僧侣", TOWNSFOLK),
        Role("陌客", OUTSIDER),
        Role("男爵", MINION),
        Role("间谍", MINION),
        Role("小恶魔", DEMON),
    )
    return Script(roles, counts)


def make_facts(players, claims, ledger=None):
    return Facts(players=tuple(players), seating=tuple(players), claims=tuple(claims), ledger=ledger)


def w(script, **role_of):
    return World(dict(role_of), script)


def claims_for(world, players):
    return [role_claim(p, world.role_of[p]) for p in players]


class TestSeamstress(unittest.TestCase):
    def setUp(self):
        self.script = make_script({TOWNSFOLK: 3, OUTSIDER: 0, MINION: 1, DEMON: 1})
        self.players = ["p1", "p2", "p3", "p4", "p5"]
        self.world = w(
            self.script,
            p1="女裁缝", p2="厨师", p3="镇长", p4="小恶魔", p5="男爵",
        )

    def check(self, extra, world=None):
        world = world or self.world
        return check_world(world, make_facts(self.players, claims_for(world, self.players) + list(extra)))

    def test_same_team(self):
        self.assertIsNotNone(self.check([seamstress_claim("p1", "p2", "p3", True)]))

    def test_different_team(self):
        self.assertIsNotNone(self.check([seamstress_claim("p1", "p2", "p4", False)]))

    def test_wrong_relation_rejected(self):
        self.assertIsNone(self.check([seamstress_claim("p1", "p2", "p3", False)]))

    def test_cannot_choose_self(self):
        self.assertIsNone(self.check([seamstress_claim("p1", "p1", "p2", True)]))

    def test_registration_can_flip(self):
        world = w(
            self.script,
            p1="女裁缝", p2="厨师", p3="镇长", p4="小恶魔", p5="陌客",
        )
        self.assertIsNotNone(self.check([seamstress_claim("p1", "p2", "p5", False)], world=world))


class TestClockmaker(unittest.TestCase):
    def setUp(self):
        self.script = make_script({TOWNSFOLK: 3, OUTSIDER: 0, MINION: 1, DEMON: 1})
        self.players = ["p1", "p2", "p3", "p4", "p5"]

    def check(self, world, extra):
        return check_world(world, make_facts(self.players, claims_for(world, self.players) + list(extra)))

    def test_adjacent_minion(self):
        world = w(self.script, p1="钟表匠", p2="厨师", p3="镇长", p4="小恶魔", p5="男爵")
        self.assertIsNotNone(self.check(world, [clockmaker_claim("p1", 1)]))

    def test_distance_two(self):
        world = w(self.script, p1="钟表匠", p2="小恶魔", p3="厨师", p4="镇长", p5="男爵")
        self.assertIsNotNone(self.check(world, [clockmaker_claim("p1", 2)]))

    def test_wrong_distance_rejected(self):
        world = w(self.script, p1="钟表匠", p2="厨师", p3="镇长", p4="小恶魔", p5="男爵")
        self.assertIsNone(self.check(world, [clockmaker_claim("p1", 3)]))


class TestOracle(unittest.TestCase):
    def setUp(self):
        self.script = make_script({TOWNSFOLK: 3, OUTSIDER: 1, MINION: 1, DEMON: 1})
        self.players = ["p1", "p2", "p3", "p4", "p5", "p6"]
        self.world = w(
            self.script,
            p1="神谕者", p2="厨师", p3="僧侣",
            p4="陌客", p5="小恶魔", p6="男爵",
        )

    def check(self, ledger, extra, world=None):
        world = world or self.world
        return check_world(
            world,
            make_facts(self.players, claims_for(world, self.players) + list(extra), ledger),
        )

    def test_dead_good_count(self):
        ledger = DeathLedger(night_deaths={1: ("p2",)})
        self.assertIsNotNone(self.check(ledger, [oracle_claim("p1", 0, day=2)]))

    def test_wrong_count_rejected(self):
        ledger = DeathLedger(night_deaths={1: ("p2",)})
        self.assertIsNone(self.check(ledger, [oracle_claim("p1", 1, day=2)]))

    def test_recluse_registration(self):
        ledger = DeathLedger(night_deaths={1: ("p4",)})
        self.assertIsNotNone(self.check(ledger, [oracle_claim("p1", 1, day=2)]))


if __name__ == "__main__":
    unittest.main()
