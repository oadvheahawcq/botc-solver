"""D3f 生死模型测试：月之子 / 心上人。"""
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
    empath_claim,
    moonchild_claim,
    role_claim,
)


def make_script(counts):
    roles = (
        Role("共情者", TOWNSFOLK),
        Role("厨师", TOWNSFOLK),
        Role("洗衣妇", TOWNSFOLK),
        Role("僧侣", TOWNSFOLK),
        Role("镇长", TOWNSFOLK),
        Role("月之子", OUTSIDER),
        Role("心上人", OUTSIDER),
        Role("陌客", OUTSIDER),
        Role("男爵", MINION),
        Role("小恶魔", DEMON),
    )
    return Script(roles, counts)


def make_facts(players, claims, ledger=None):
    return Facts(
        players=tuple(players),
        seating=tuple(players),
        claims=tuple(claims),
        ledger=ledger,
    )


def w(script, **role_of):
    return World(dict(role_of), script)


def claims_for(world, players):
    return [role_claim(p, world.role_of[p]) for p in players]


class TestMoonchild(unittest.TestCase):
    def setUp(self):
        self.script = make_script({TOWNSFOLK: 3, OUTSIDER: 1, MINION: 1, DEMON: 1})
        self.players = ["p1", "p2", "p3", "p4", "p5", "p6"]
        self.world = w(
            self.script,
            p1="月之子", p2="厨师", p3="洗衣妇",
            p4="僧侣", p5="小恶魔", p6="男爵",
        )

    def check(self, ledger, extra=()):
        return check_world(
            self.world,
            make_facts(self.players, claims_for(self.world, self.players) + list(extra), ledger),
        )

    def test_good_target_dies_next_night(self):
        ledger = DeathLedger(night_deaths={1: ("p1",), 2: ("p2",)})
        self.assertIsNotNone(self.check(ledger, [moonchild_claim("p1", "p2", day=1)]))

    def test_good_target_must_die(self):
        ledger = DeathLedger(night_deaths={1: ("p1",)})
        self.assertIsNone(self.check(ledger, [moonchild_claim("p1", "p2", day=1)]))

    def test_evil_target_no_death(self):
        ledger = DeathLedger(night_deaths={1: ("p1",)})
        self.assertIsNotNone(self.check(ledger, [moonchild_claim("p1", "p6", day=1)]))

    def test_moonchild_must_learn_death(self):
        ledger = DeathLedger(night_deaths={1: ("p2",)})
        self.assertIsNone(self.check(ledger, [moonchild_claim("p1", "p6", day=1)]))


class TestSweetheart(unittest.TestCase):
    def setUp(self):
        self.script = make_script({TOWNSFOLK: 3, OUTSIDER: 1, MINION: 1, DEMON: 1})
        self.players = ["p1", "p2", "p3", "p4", "p5", "p6"]
        self.world = w(
            self.script,
            p1="心上人", p2="共情者", p3="厨师",
            p4="僧侣", p5="小恶魔", p6="男爵",
        )

    def check(self, ledger, world=None):
        world = world or self.world
        return check_world(
            world,
            make_facts(self.players, claims_for(world, self.players) + [empath_claim("p2", 0, day=2)], ledger),
        )

    def test_sweetheart_death_gives_drunk_budget(self):
        ledger = DeathLedger(night_deaths={1: ("p1",), 2: ("p3",)})
        self.assertIsNotNone(self.check(ledger))

    def test_no_sweetheart_no_budget(self):
        world = w(
            self.script,
            p1="陌客", p2="共情者", p3="厨师",
            p4="僧侣", p5="小恶魔", p6="男爵",
        )
        ledger = DeathLedger(night_deaths={1: ("p1",), 2: ("p3",)})
        self.assertIsNone(self.check(ledger, world=world))

    def test_alive_sweetheart_no_budget(self):
        # 心上人还活着；P2 报 1（邻座 p1、p3 都是好人 -> 实际 0），没有醉酒预算
        ledger = DeathLedger(night_deaths={2: ("p3",)})
        world = self.world
        facts = make_facts(
            self.players,
            claims_for(world, self.players) + [empath_claim("p2", 1, day=2)],
            ledger,
        )
        self.assertIsNone(check_world(world, facts))


if __name__ == "__main__":
    unittest.main()
