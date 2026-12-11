"""D3a 生死模型测试：珀的 0/1/3 刀蓄力。"""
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
from botc_solver.death import po_sequences


def make_script(counts):
    roles = (
        Role("厨师", TOWNSFOLK),
        Role("洗衣妇", TOWNSFOLK),
        Role("共情者", TOWNSFOLK),
        Role("士兵", TOWNSFOLK),
        Role("僧侣", TOWNSFOLK),
        Role("镇长", TOWNSFOLK),
        Role("陌客", OUTSIDER),
        Role("男爵", MINION),
        Role("刺客", MINION),
        Role("珀", DEMON),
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


class TestPoSequences(unittest.TestCase):
    def test_sequences(self):
        got = {tuple(sorted(s.items())) for s in po_sequences(3)}
        expected = {
            ((1, 0), (2, 0), (3, 3)),
            ((1, 0), (2, 1), (3, 0)),
            ((1, 0), (2, 1), (3, 1)),
        }
        self.assertEqual(got, expected)


class TestPo(unittest.TestCase):
    def setUp(self):
        self.script = make_script({TOWNSFOLK: 5, OUTSIDER: 0, MINION: 1, DEMON: 1})
        self.players = ["p1", "p2", "p3", "p4", "p5", "p6", "p7"]
        self.world = w(
            self.script,
            p1="厨师", p2="洗衣妇", p3="共情者", p4="士兵", p5="僧侣",
            p6="珀", p7="男爵",
        )

    def check(self, ledger):
        return check_world(
            self.world,
            make_facts(self.players, claims_for(self.world, self.players), ledger),
        )

    def test_skip_n2(self):
        # N1 不行动；N2 珀可以选择不杀
        ledger = DeathLedger(night_deaths={1: (), 2: ()})
        self.assertIsNotNone(self.check(ledger))

    def test_three_on_n2_rejected(self):
        # N1 不是"没有选择"，N2 不可能直接 3 刀
        ledger = DeathLedger(night_deaths={1: (), 2: ("p1", "p2", "p3")})
        self.assertIsNone(self.check(ledger))

    def test_three_after_zero(self):
        # N2 不杀 -> N3 必须 3 刀
        ledger = DeathLedger(night_deaths={1: (), 2: (), 3: ("p1", "p2", "p3")})
        self.assertIsNotNone(self.check(ledger))

    def test_three_after_one_rejected(self):
        # N2 杀了 1 个 -> N3 只能 0/1 刀，3 死不成立
        ledger = DeathLedger(night_deaths={1: (), 2: ("p1",), 3: ("p2", "p3", "p5")})
        self.assertIsNone(self.check(ledger))

    def test_one_kill(self):
        ledger = DeathLedger(night_deaths={1: (), 2: ("p1",)})
        self.assertIsNotNone(self.check(ledger))


if __name__ == "__main__":
    unittest.main()
