"""D3b 生死模型测试：普卡的延迟死亡。"""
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
        Role("厨师", TOWNSFOLK),
        Role("洗衣妇", TOWNSFOLK),
        Role("共情者", TOWNSFOLK),
        Role("镇长", TOWNSFOLK),
        Role("士兵", TOWNSFOLK),
        Role("僧侣", TOWNSFOLK),
        Role("陌客", OUTSIDER),
        Role("男爵", MINION),
        Role("投毒者", MINION),
        Role("普卡", DEMON),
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


class TestPukka(unittest.TestCase):
    def setUp(self):
        self.script = make_script({TOWNSFOLK: 3, OUTSIDER: 0, MINION: 1, DEMON: 1})
        self.players = ["p1", "p2", "p3", "p4", "p5"]
        self.world = w(
            self.script,
            p1="厨师", p2="洗衣妇", p3="镇长", p4="普卡", p5="男爵",
        )

    def check(self, ledger, world=None):
        world = world or self.world
        return check_world(
            world,
            make_facts(self.players, claims_for(world, self.players), ledger),
        )

    def test_delayed_death(self):
        # N1 下毒，N2 死亡
        self.assertIsNotNone(self.check(DeathLedger(night_deaths={1: (), 2: ("p1",)})))

    def test_n1_cannot_kill(self):
        # 普卡首个夜晚不造成死亡
        self.assertIsNone(self.check(DeathLedger(night_deaths={1: ("p1",)})))

    def test_n2_zero_death_needs_block(self):
        self.assertIsNone(self.check(DeathLedger(night_deaths={1: (), 2: ()})))

    def test_n2_zero_death_with_soldier(self):
        world = w(self.script, p1="士兵", p2="洗衣妇", p3="镇长", p4="普卡", p5="男爵")
        self.assertIsNotNone(self.check(DeathLedger(night_deaths={1: (), 2: ()}), world))

    def test_n2_zero_death_with_monk(self):
        world = w(self.script, p1="僧侣", p2="洗衣妇", p3="镇长", p4="普卡", p5="男爵")
        self.assertIsNotNone(self.check(DeathLedger(night_deaths={1: (), 2: ()}), world))

    def test_soldier_needs_poisoner(self):
        # 普卡毒士兵：士兵免疫，除非前一夜被投毒者毒了
        world = w(self.script, p1="士兵", p2="洗衣妇", p3="镇长", p4="普卡", p5="男爵")
        self.assertIsNone(self.check(DeathLedger(night_deaths={1: (), 2: ("p1",)}), world))

    def test_soldier_dies_if_poisoned(self):
        world = w(self.script, p1="士兵", p2="洗衣妇", p3="镇长", p4="普卡", p5="投毒者")
        self.assertIsNotNone(self.check(DeathLedger(night_deaths={1: (), 2: ("p1",)}), world))

    def test_delayed_death_target_died_early(self):
        # N2 p1 死；N3 0 死：普卡可以在 N2 再次指 p1（先选新目标，再结算旧毒）
        world = w(self.script, p1="厨师", p2="洗衣妇", p3="共情者", p4="普卡", p5="男爵")
        self.assertIsNotNone(
            self.check(DeathLedger(night_deaths={1: (), 2: ("p1",), 3: ()}), world)
        )


if __name__ == "__main__":
    unittest.main()
