"""黯月初升：修补匠 / 赌徒 / 弄臣 / 祖母。"""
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
    grandmother_claim,
    role_claim,
)


def make_script(counts):
    roles = (
        Role("修补匠", OUTSIDER),
        Role("赌徒", TOWNSFOLK),
        Role("弄臣", TOWNSFOLK),
        Role("祖母", TOWNSFOLK),
        Role("厨师", TOWNSFOLK),
        Role("僧侣", TOWNSFOLK),
        Role("镇长", TOWNSFOLK),
        Role("陌客", OUTSIDER),
        Role("男爵", MINION),
        Role("主谋", MINION),
        Role("小恶魔", DEMON),
        Role("沙巴洛斯", DEMON),
    )
    return Script(roles, counts)


def make_facts(players, claims, ledger=None):
    return Facts(players=tuple(players), seating=tuple(players), claims=tuple(claims), ledger=ledger)


def w(script, **role_of):
    return World(dict(role_of), script)


def claims_for(world, players):
    return [role_claim(p, world.role_of[p]) for p in players]


class TestTinkerGamblerSources(unittest.TestCase):
    def setUp(self):
        self.script = make_script({TOWNSFOLK: 3, OUTSIDER: 0, MINION: 1, DEMON: 1})
        self.players = ["p1", "p2", "p3", "p4", "p5"]

    def check(self, world, ledger):
        return check_world(world, make_facts(self.players, claims_for(world, self.players), ledger))

    def test_tinker_extra_death(self):
        # 沙巴洛斯 2 刀 + 修补匠 1 死 = 3 死
        world = w(self.script, p1="修补匠", p2="厨师", p3="僧侣", p4="沙巴洛斯", p5="男爵")
        ledger = DeathLedger(night_deaths={1: ("p1", "p2", "p3")})
        self.assertIsNotNone(self.check(world, ledger))

    def test_without_tinker_three_deaths_rejected(self):
        world = w(self.script, p1="镇长", p2="厨师", p3="僧侣", p4="沙巴洛斯", p5="男爵")
        ledger = DeathLedger(night_deaths={1: ("p1", "p2", "p3")})
        self.assertIsNone(self.check(world, ledger))

    def test_gambler_extra_death(self):
        world = w(self.script, p1="赌徒", p2="厨师", p3="僧侣", p4="沙巴洛斯", p5="男爵")
        ledger = DeathLedger(night_deaths={1: ("p1", "p2", "p3")})
        self.assertIsNotNone(self.check(world, ledger))


class TestFool(unittest.TestCase):
    def setUp(self):
        self.script = make_script({TOWNSFOLK: 3, OUTSIDER: 0, MINION: 1, DEMON: 1})
        self.players = ["p1", "p2", "p3", "p4", "p5"]

    def check(self, world, ledger):
        return check_world(world, make_facts(self.players, claims_for(world, self.players), ledger))

    def test_first_death_blocked(self):
        world = w(self.script, p1="弄臣", p2="厨师", p3="镇长", p4="小恶魔", p5="男爵")
        self.assertIsNotNone(self.check(world, DeathLedger()))

    def test_without_fool_no_block(self):
        world = w(self.script, p1="厨师", p2="镇长", p3="厨师", p4="小恶魔", p5="男爵")
        world = w(self.script, p1="厨师", p2="镇长", p3="祖母", p4="小恶魔", p5="男爵")
        self.assertIsNone(self.check(world, DeathLedger()))

    def test_fool_execution_survives(self):
        world = w(self.script, p1="弄臣", p2="厨师", p3="僧侣", p4="小恶魔", p5="男爵")
        ledger = DeathLedger(executions={1: ("p1", False)})
        self.assertIsNotNone(self.check(world, ledger))


class TestGrandmother(unittest.TestCase):
    def setUp(self):
        self.script = make_script({TOWNSFOLK: 3, OUTSIDER: 0, MINION: 1, DEMON: 1})
        self.players = ["p1", "p2", "p3", "p4", "p5"]
        self.world = w(self.script, p1="祖母", p2="厨师", p3="僧侣", p4="小恶魔", p5="男爵")

    def check(self, extra):
        return check_world(
            self.world,
            make_facts(self.players, claims_for(self.world, self.players) + list(extra)),
        )

    def test_true(self):
        self.assertIsNotNone(self.check([grandmother_claim("p1", "p2", "厨师")]))

    def test_wrong_role_rejected(self):
        self.assertIsNone(self.check([grandmother_claim("p1", "p2", "镇长")]))

    def test_evil_role_impossible(self):
        self.assertIsNone(self.check([grandmother_claim("p1", "p4", "小恶魔")]))


class TestMastermind(unittest.TestCase):
    def setUp(self):
        self.script = make_script({TOWNSFOLK: 3, OUTSIDER: 1, MINION: 1, DEMON: 1})
        self.players = ["p1", "p2", "p3", "p4", "p5", "p6"]
        self.world = w(
            self.script,
            p1="主谋", p2="厨师", p3="僧侣",
            p4="镇长", p5="小恶魔", p6="陌客",
        )

    def check(self, world, ledger):
        return check_world(world, make_facts(self.players, claims_for(world, self.players), ledger))

    def test_mastermind_extra_round(self):
        ledger = DeathLedger(
            executions={1: ("p5", True), 2: ("p1", True)},
            night_deaths={2: ()},
        )
        self.assertIsNotNone(self.check(self.world, ledger))

    def test_without_mastermind_rejected(self):
        world = w(
            self.script,
            p1="男爵", p2="厨师", p3="僧侣",
            p4="镇长", p5="小恶魔", p6="陌客",
        )
        ledger = DeathLedger(
            executions={1: ("p5", True), 2: ("p1", True)},
            night_deaths={2: ()},
        )
        self.assertIsNone(self.check(world, ledger))

    def test_no_phase_after_extra_day(self):
        ledger = DeathLedger(
            executions={1: ("p5", True), 2: ("p1", True)},
            night_deaths={2: (), 3: ("p2",)},
        )
        self.assertIsNone(self.check(self.world, ledger))


if __name__ == "__main__":
    unittest.main()
