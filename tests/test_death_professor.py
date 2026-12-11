"""D3c 生死模型测试：教授复活。"""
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
    role_claim,
)


def make_script(counts):
    roles = (
        Role("共情者", TOWNSFOLK),
        Role("洗衣妇", TOWNSFOLK),
        Role("厨师", TOWNSFOLK),
        Role("镇长", TOWNSFOLK),
        Role("教授", TOWNSFOLK),
        Role("陌客", OUTSIDER),
        Role("男爵", MINION),
        Role("投毒者", MINION),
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


class TestProfessor(unittest.TestCase):
    def setUp(self):
        self.script = make_script({TOWNSFOLK: 3, OUTSIDER: 1, MINION: 1, DEMON: 1})
        self.players = ["p1", "p2", "p3", "p4", "p5", "p6"]
        self.world = w(
            self.script,
            p1="共情者", p2="洗衣妇", p3="教授",
            p4="陌客", p5="男爵", p6="小恶魔",
        )

    def check(self, ledger, world=None, extra_claims=()):
        world = world or self.world
        return check_world(
            world,
            make_facts(self.players, claims_for(world, self.players) + list(extra_claims), ledger),
        )

    def test_revive_townsfolk(self):
        ledger = DeathLedger(night_deaths={1: ("p1",)}, revivals={1: ("p1",)})
        self.assertIsNotNone(self.check(ledger))

    def test_revived_player_can_get_info_again(self):
        # p1 在 N1 死、D1 复活；N2 的共情者信息仍然有效
        ledger = DeathLedger(
            night_deaths={1: ("p1",), 2: ("p2",)},
            revivals={1: ("p1",)},
        )
        self.assertIsNotNone(self.check(ledger, extra_claims=[empath_claim("p1", 1, day=2)]))

    def test_no_professor_rejected(self):
        world = w(
            self.script,
            p1="共情者", p2="洗衣妇", p3="镇长",
            p4="陌客", p5="男爵", p6="小恶魔",
        )
        ledger = DeathLedger(night_deaths={1: ("p1",)}, revivals={1: ("p1",)})
        self.assertIsNone(self.check(ledger, world=world))

    def test_revive_outsider_rejected(self):
        ledger = DeathLedger(night_deaths={1: ("p4",)}, revivals={1: ("p4",)})
        self.assertIsNone(self.check(ledger))

    def test_revive_living_rejected(self):
        ledger = DeathLedger(revivals={1: ("p2",)})
        self.assertIsNone(self.check(ledger))

    def test_revived_player_can_die_again(self):
        ledger = DeathLedger(
            night_deaths={1: ("p1",), 2: ("p1",)},
            revivals={1: ("p1",)},
        )
        self.assertIsNotNone(self.check(ledger))

    def test_two_revivals_rejected(self):
        ledger = DeathLedger(
            night_deaths={1: ("p1", "p2")},
            revivals={1: ("p1", "p2")},
        )
        self.assertIsNone(self.check(ledger))


if __name__ == "__main__":
    unittest.main()
