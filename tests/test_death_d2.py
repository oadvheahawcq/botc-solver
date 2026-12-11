"""D2 生死模型测试：刺客 / 教父 / 造谣者 / 沙巴洛斯双杀。"""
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
        Role("共情者", TOWNSFOLK),
        Role("洗衣妇", TOWNSFOLK),
        Role("厨师", TOWNSFOLK),
        Role("镇长", TOWNSFOLK),
        Role("士兵", TOWNSFOLK),
        Role("僧侣", TOWNSFOLK),
        Role("造谣者", TOWNSFOLK),
        Role("陌客", OUTSIDER),
        Role("刺客", MINION),
        Role("教父", MINION),
        Role("男爵", MINION),
        Role("投毒者", MINION),
        Role("小恶魔", DEMON),
        Role("沙巴洛斯", DEMON),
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


class TestShabaloth(unittest.TestCase):
    def setUp(self):
        self.script = make_script({TOWNSFOLK: 3, OUTSIDER: 0, MINION: 1, DEMON: 1})
        self.players = ["p1", "p2", "p3", "p4", "p5"]
        self.world = w(
            self.script,
            p1="厨师", p2="洗衣妇", p3="镇长", p4="沙巴洛斯", p5="男爵",
        )

    def check(self, ledger, world=None):
        return check_world(
            world or self.world,
            make_facts(self.players, claims_for(world or self.world, self.players), ledger),
        )

    def test_two_kills_ok(self):
        self.assertIsNotNone(self.check(DeathLedger(night_deaths={1: ("p1", "p2")})))

    def test_one_death_needs_block(self):
        # 沙巴洛斯两刀；只死一个 -> 需要一次保护/免疫，当前没有
        self.assertIsNone(self.check(DeathLedger(night_deaths={1: ("p1",)})))

    def test_zero_deaths_needs_two_blocks(self):
        world = w(
            self.script,
            p1="士兵", p2="僧侣", p3="镇长", p4="沙巴洛斯", p5="男爵",
        )
        self.assertIsNotNone(self.check(DeathLedger(), world=world))

    def test_zero_deaths_with_one_block_rejected(self):
        world = w(
            self.script,
            p1="士兵", p2="厨师", p3="镇长", p4="沙巴洛斯", p5="男爵",
        )
        self.assertIsNone(self.check(DeathLedger(), world=world))

    def test_soldier_death_needs_non_demon_source(self):
        # p1 是士兵；没有刺客/教父/造谣者/毒，恶魔杀不死他
        world = w(
            self.script,
            p1="士兵", p2="厨师", p3="镇长", p4="沙巴洛斯", p5="男爵",
        )
        self.assertIsNone(self.check(DeathLedger(night_deaths={1: ("p1", "p2")}), world=world))


class TestAssassin(unittest.TestCase):
    def setUp(self):
        self.script = make_script({TOWNSFOLK: 3, OUTSIDER: 0, MINION: 1, DEMON: 1})
        self.players = ["p1", "p2", "p3", "p4", "p5"]

    def check(self, world, ledger):
        return check_world(
            world,
            make_facts(self.players, claims_for(world, self.players), ledger),
        )

    def test_assassin_kills_soldier(self):
        world = w(self.script, p1="士兵", p2="厨师", p3="刺客", p4="小恶魔", p5="僧侣")
        self.assertIsNotNone(self.check(world, DeathLedger(night_deaths={1: ("p1", "p2")})))

    def test_no_assassin_means_no_soldier_death(self):
        world = w(self.script, p1="士兵", p2="厨师", p3="男爵", p4="小恶魔", p5="僧侣")
        self.assertIsNone(self.check(world, DeathLedger(night_deaths={1: ("p1", "p2")})))


class TestGodfather(unittest.TestCase):
    def setUp(self):
        self.script = make_script({TOWNSFOLK: 3, OUTSIDER: 1, MINION: 1, DEMON: 1})
        self.players = ["p1", "p2", "p3", "p4", "p5", "p6"]

    def check(self, world, ledger):
        return check_world(
            world,
            make_facts(self.players, claims_for(world, self.players), ledger),
        )

    def test_outsider_execution_enables_extra_kill(self):
        # D1 处决了外来者陌客 p3；N2 教父可以多杀一个
        world = w(
            self.script,
            p1="厨师", p2="洗衣妇", p3="陌客", p4="教父", p5="小恶魔", p6="僧侣",
        )
        ledger = DeathLedger(
            executions={1: ("p3", True)},
            night_deaths={2: ("p1", "p2")},
        )
        self.assertIsNotNone(self.check(world, ledger))

    def test_town_execution_does_not_enable(self):
        world = w(
            self.script,
            p1="厨师", p2="洗衣妇", p3="陌客", p4="教父", p5="小恶魔", p6="僧侣",
        )
        ledger = DeathLedger(
            executions={1: ("p1", True)},
            night_deaths={2: ("p2", "p6")},
        )
        self.assertIsNone(self.check(world, ledger))


class TestGossip(unittest.TestCase):
    def setUp(self):
        self.script = make_script({TOWNSFOLK: 3, OUTSIDER: 1, MINION: 1, DEMON: 1})
        self.players = ["p1", "p2", "p3", "p4", "p5", "p6"]

    def check(self, world, ledger):
        return check_world(
            world,
            make_facts(self.players, claims_for(world, self.players), ledger),
        )

    def test_gossip_extra_kill(self):
        world = w(
            self.script,
            p1="厨师", p2="洗衣妇", p3="造谣者", p4="陌客", p5="小恶魔", p6="男爵",
        )
        self.assertIsNotNone(self.check(world, DeathLedger(night_deaths={1: ("p1", "p2")})))

    def test_no_gossip_two_deaths_rejected(self):
        world = w(
            self.script,
            p1="厨师", p2="洗衣妇", p3="镇长", p4="陌客", p5="小恶魔", p6="男爵",
        )
        self.assertIsNone(self.check(world, DeathLedger(night_deaths={1: ("p1", "p2")})))


if __name__ == "__main__":
    unittest.main()
