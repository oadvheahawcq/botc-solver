"""黯月初升效果角色：水手 / 驱魔人 / 旅店老板 / 茶艺师 / 魔鬼代言人 / 和平主义者。"""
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
        Role("厨师", TOWNSFOLK),
        Role("共情者", TOWNSFOLK),
        Role("镇长", TOWNSFOLK),
        Role("僧侣", TOWNSFOLK),
        Role("水手", TOWNSFOLK),
        Role("驱魔人", TOWNSFOLK),
        Role("旅店老板", TOWNSFOLK),
        Role("茶艺师", TOWNSFOLK),
        Role("魔鬼代言人", MINION),
        Role("和平主义者", TOWNSFOLK),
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


class TestSailorDrunk(unittest.TestCase):
    def setUp(self):
        self.script = make_script({TOWNSFOLK: 3, OUTSIDER: 0, MINION: 1, DEMON: 1})
        self.players = ["p1", "p2", "p3", "p4", "p5"]
        self.world = w(self.script, p1="水手", p2="共情者", p3="镇长", p4="小恶魔", p5="男爵")

    def check(self, world, extra):
        return check_world(world, make_facts(self.players, claims_for(world, self.players) + list(extra)))

    def test_sailor_gives_drunk_budget(self):
        # p2 邻座 p1/p3 都善良，实际 0；报 1 需要一条假信息预算
        self.assertIsNotNone(self.check(self.world, [empath_claim("p2", 1)]))

    def test_without_sailor_rejected(self):
        world = w(self.script, p1="厨师", p2="共情者", p3="镇长", p4="小恶魔", p5="男爵")
        self.assertIsNone(self.check(world, [empath_claim("p2", 1)]))


class TestExorcist(unittest.TestCase):
    def setUp(self):
        self.script = make_script({TOWNSFOLK: 3, OUTSIDER: 0, MINION: 1, DEMON: 1})
        self.players = ["p1", "p2", "p3", "p4", "p5"]

    def check(self, world):
        return check_world(world, make_facts(self.players, claims_for(world, self.players), DeathLedger()))

    def test_exorcist_blocks_night(self):
        world = w(self.script, p1="驱魔人", p2="厨师", p3="镇长", p4="小恶魔", p5="男爵")
        self.assertIsNotNone(self.check(world))

    def test_without_exorcist_rejected(self):
        world = w(self.script, p1="厨师", p2="厨师", p3="镇长", p4="小恶魔", p5="男爵")
        # 重复角色会导致角色声明重复，这里换一个不同的镇民
        world = w(self.script, p1="厨师", p2="共情者", p3="镇长", p4="小恶魔", p5="男爵")
        self.assertIsNone(self.check(world))


class TestInnkeeper(unittest.TestCase):
    def setUp(self):
        self.script = make_script({TOWNSFOLK: 3, OUTSIDER: 0, MINION: 1, DEMON: 1})
        self.players = ["p1", "p2", "p3", "p4", "p5"]
        self.world = w(self.script, p1="旅店老板", p2="共情者", p3="镇长", p4="小恶魔", p5="男爵")

    def check(self, world, extra):
        return check_world(world, make_facts(self.players, claims_for(world, self.players) + list(extra)))

    def test_innkeeper_poison_budget(self):
        self.assertIsNotNone(self.check(self.world, [empath_claim("p2", 1)]))

    def test_without_innkeeper_rejected(self):
        world = w(self.script, p1="厨师", p2="共情者", p3="镇长", p4="小恶魔", p5="男爵")
        self.assertIsNone(self.check(world, [empath_claim("p2", 1)]))


class TestTeaLady(unittest.TestCase):
    def setUp(self):
        self.script = make_script({TOWNSFOLK: 3, OUTSIDER: 0, MINION: 1, DEMON: 1})
        self.players = ["p1", "p2", "p3", "p4", "p5"]

    def check(self, world):
        return check_world(world, make_facts(self.players, claims_for(world, self.players), DeathLedger()))

    def test_neighbors_good(self):
        world = w(self.script, p1="茶艺师", p2="厨师", p3="小恶魔", p4="男爵", p5="镇长")
        self.assertIsNotNone(self.check(world))

    def test_neighbor_evil_rejected(self):
        world = w(self.script, p1="茶艺师", p2="厨师", p3="小恶魔", p4="镇长", p5="男爵")
        self.assertIsNone(self.check(world))


class TestExecutionSaves(unittest.TestCase):
    def setUp(self):
        self.script = make_script({TOWNSFOLK: 3, OUTSIDER: 0, MINION: 1, DEMON: 1})
        self.players = ["p1", "p2", "p3", "p4", "p5"]

    def check(self, world, ledger):
        return check_world(world, make_facts(self.players, claims_for(world, self.players), ledger))

    def test_devils_advocate(self):
        world = w(self.script, p1="魔鬼代言人", p2="厨师", p3="僧侣", p4="小恶魔", p5="男爵")
        ledger = DeathLedger(executions={1: ("p2", False)})
        self.assertIsNotNone(self.check(world, ledger))

    def test_no_advocate_rejected(self):
        world = w(self.script, p1="镇长", p2="厨师", p3="僧侣", p4="小恶魔", p5="男爵")
        ledger = DeathLedger(executions={1: ("p2", False)})
        self.assertIsNone(self.check(world, ledger))

    def test_pacifist_saves_good(self):
        world = w(self.script, p1="和平主义者", p2="厨师", p3="僧侣", p4="小恶魔", p5="男爵")
        ledger = DeathLedger(executions={1: ("p2", False)})
        self.assertIsNotNone(self.check(world, ledger))

    def test_pacifist_does_not_save_evil(self):
        world = w(self.script, p1="和平主义者", p2="厨师", p3="僧侣", p4="小恶魔", p5="男爵")
        ledger = DeathLedger(executions={1: ("p5", False)})
        self.assertIsNone(self.check(world, ledger))


if __name__ == "__main__":
    unittest.main()
