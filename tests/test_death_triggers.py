"""D3e 生死模型测试：死亡触发（守鸦人/贤者/圣徒/呆瓜）。"""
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
    klutz_claim,
    ravenkeeper_claim,
    role_claim,
    sage_claim,
)


def make_script(counts):
    roles = (
        Role("守鸦人", TOWNSFOLK),
        Role("贤者", TOWNSFOLK),
        Role("厨师", TOWNSFOLK),
        Role("洗衣妇", TOWNSFOLK),
        Role("僧侣", TOWNSFOLK),
        Role("镇长", TOWNSFOLK),
        Role("圣徒", OUTSIDER),
        Role("呆瓜", OUTSIDER),
        Role("陌客", OUTSIDER),
        Role("男爵", MINION),
        Role("刺客", MINION),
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


class TestRavenkeeper(unittest.TestCase):
    def setUp(self):
        self.script = make_script({TOWNSFOLK: 3, OUTSIDER: 1, MINION: 1, DEMON: 1})
        self.players = ["p1", "p2", "p3", "p4", "p5", "p6"]
        self.world = w(
            self.script,
            p1="守鸦人", p2="厨师", p3="贤者",
            p4="陌客", p5="小恶魔", p6="男爵",
        )

    def check(self, ledger, extra=()):
        return check_world(
            self.world,
            make_facts(self.players, claims_for(self.world, self.players) + list(extra), ledger),
        )

    def test_true(self):
        ledger = DeathLedger(night_deaths={1: ("p1",)})
        self.assertIsNotNone(
            self.check(ledger, [ravenkeeper_claim("p1", "p5", "小恶魔", day=1)])
        )

    def test_false_claim_rejected(self):
        ledger = DeathLedger(night_deaths={1: ("p1",)})
        self.assertIsNone(
            self.check(ledger, [ravenkeeper_claim("p1", "p2", "小恶魔", day=1)])
        )

    def test_must_have_died_at_night(self):
        ledger = DeathLedger(night_deaths={1: ("p2",)})
        self.assertIsNone(
            self.check(ledger, [ravenkeeper_claim("p1", "p5", "小恶魔", day=1)])
        )

    def test_recluse_registration(self):
        # 陌客可被当作恶魔
        ledger = DeathLedger(night_deaths={1: ("p1",)})
        self.assertIsNotNone(
            self.check(ledger, [ravenkeeper_claim("p1", "p4", "小恶魔", day=1)])
        )


class TestSage(unittest.TestCase):
    def setUp(self):
        self.script = make_script({TOWNSFOLK: 3, OUTSIDER: 1, MINION: 1, DEMON: 1})
        self.players = ["p1", "p2", "p3", "p4", "p5", "p6"]
        self.world = w(
            self.script,
            p1="贤者", p2="厨师", p3="守鸦人",
            p4="陌客", p5="小恶魔", p6="男爵",
        )

    def check(self, ledger, extra=()):
        return check_world(
            self.world,
            make_facts(self.players, claims_for(self.world, self.players) + list(extra), ledger),
        )

    def test_true(self):
        ledger = DeathLedger(night_deaths={1: ("p1",)})
        self.assertIsNotNone(self.check(ledger, [sage_claim("p1", "p5", "p2", day=1)]))

    def test_false_claim_rejected(self):
        ledger = DeathLedger(night_deaths={1: ("p1",)})
        self.assertIsNone(self.check(ledger, [sage_claim("p1", "p2", "p3", day=1)]))


class TestSaint(unittest.TestCase):
    def setUp(self):
        self.script = make_script({TOWNSFOLK: 3, OUTSIDER: 1, MINION: 1, DEMON: 1})
        self.players = ["p1", "p2", "p3", "p4", "p5", "p6"]
        self.world = w(
            self.script,
            p1="圣徒", p2="厨师", p3="洗衣妇",
            p4="僧侣", p5="小恶魔", p6="男爵",
        )

    def check(self, ledger):
        return check_world(
            self.world,
            make_facts(self.players, claims_for(self.world, self.players), ledger),
        )

    def test_saint_execution_ends_game(self):
        ledger = DeathLedger(executions={1: ("p1", True)})
        self.assertIsNotNone(self.check(ledger))

    def test_no_phases_after_saint_loss(self):
        ledger = DeathLedger(
            executions={1: ("p1", True)},
            night_deaths={2: ("p2",)},
        )
        self.assertIsNone(self.check(ledger))


class TestKlutz(unittest.TestCase):
    def setUp(self):
        self.script = make_script({TOWNSFOLK: 3, OUTSIDER: 1, MINION: 1, DEMON: 1})
        self.players = ["p1", "p2", "p3", "p4", "p5", "p6"]
        self.world = w(
            self.script,
            p1="呆瓜", p2="厨师", p3="洗衣妇",
            p4="僧侣", p5="小恶魔", p6="男爵",
        )

    def check(self, ledger, extra=()):
        return check_world(
            self.world,
            make_facts(self.players, claims_for(self.world, self.players) + list(extra), ledger),
        )

    def test_klutz_hits_evil_ends_game(self):
        ledger = DeathLedger(night_deaths={1: ("p1",)})
        self.assertIsNotNone(self.check(ledger, [klutz_claim("p1", "p6", day=1)]))

    def test_no_phases_after_klutz_loss(self):
        ledger = DeathLedger(night_deaths={1: ("p1",), 2: ("p2",)})
        self.assertIsNone(self.check(ledger, [klutz_claim("p1", "p6", day=1)]))

    def test_klutz_hits_good_no_loss(self):
        ledger = DeathLedger(night_deaths={1: ("p1",), 2: ("p3",)})
        self.assertIsNotNone(self.check(ledger, [klutz_claim("p1", "p2", day=1)]))

    def test_klutz_must_be_dead(self):
        ledger = DeathLedger(night_deaths={1: ("p2",)})
        self.assertIsNone(self.check(ledger, [klutz_claim("p1", "p6", day=1)]))


if __name__ == "__main__":
    unittest.main()
