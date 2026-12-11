"""黯月/梦殒收尾：女巫 / 侍女。"""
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
    chambermaid_claim,
    check_world,
    role_claim,
)


def make_script(counts):
    roles = (
        Role("女巫", MINION),
        Role("侍女", TOWNSFOLK),
        Role("共情者", TOWNSFOLK),
        Role("厨师", TOWNSFOLK),
        Role("僧侣", TOWNSFOLK),
        Role("镇长", TOWNSFOLK),
        Role("陌客", OUTSIDER),
        Role("男爵", MINION),
        Role("小恶魔", DEMON),
    )
    return Script(roles, counts)


def make_facts(players, claims, ledger=None, nominations=None):
    return Facts(players=tuple(players), seating=tuple(players), claims=tuple(claims),
                 ledger=ledger, nominations=nominations or {})


def w(script, **role_of):
    return World(dict(role_of), script)


def claims_for(world, players):
    return [role_claim(p, world.role_of[p]) for p in players]


class TestWitch(unittest.TestCase):
    def setUp(self):
        self.script = make_script({TOWNSFOLK: 3, OUTSIDER: 0, MINION: 1, DEMON: 1})
        self.players = ["p1", "p2", "p3", "p4", "p5"]

    def check(self, world, ledger, noms):
        return check_world(world, make_facts(self.players, claims_for(world, self.players), ledger, noms))

    def test_cursed_nominator_dies(self):
        world = w(self.script, p1="女巫", p2="厨师", p3="僧侣", p4="小恶魔", p5="陌客")
        ledger = DeathLedger(day_deaths={1: ("p2",)})
        self.assertIsNotNone(self.check(world, ledger, {1: ("p2",)}))

    def test_without_witch_rejected(self):
        world = w(self.script, p1="男爵", p2="厨师", p3="僧侣", p4="小恶魔", p5="陌客")
        ledger = DeathLedger(day_deaths={1: ("p2",)})
        self.assertIsNone(self.check(world, ledger, {1: ("p2",)}))


class TestChambermaid(unittest.TestCase):
    def setUp(self):
        self.script = make_script({TOWNSFOLK: 3, OUTSIDER: 0, MINION: 1, DEMON: 1})
        self.players = ["p1", "p2", "p3", "p4", "p5"]
        self.world = w(self.script, p1="侍女", p2="共情者", p3="镇长", p4="小恶魔", p5="男爵")

    def check(self, extra):
        return check_world(self.world, make_facts(self.players, claims_for(self.world, self.players) + list(extra)))

    def test_one_woke(self):
        self.assertIsNotNone(self.check([chambermaid_claim("p1", "p2", "p3", 1)]))

    def test_wrong_count_rejected(self):
        self.assertIsNone(self.check([chambermaid_claim("p1", "p2", "p3", 2)]))

    def test_cannot_choose_self(self):
        self.assertIsNone(self.check([chambermaid_claim("p1", "p1", "p2", 1)]))


if __name__ == "__main__":
    unittest.main()
