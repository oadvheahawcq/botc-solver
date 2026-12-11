"""梦殒/黯月：城镇公告员 / 杂耍艺人 / 亡骨魔 / 镜像双子。"""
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
    juggler_claim,
    role_claim,
    towncrier_claim,
    twins_claim,
)


def make_script(counts):
    roles = (
        Role("城镇公告员", TOWNSFOLK),
        Role("杂耍艺人", TOWNSFOLK),
        Role("共情者", TOWNSFOLK),
        Role("厨师", TOWNSFOLK),
        Role("僧侣", TOWNSFOLK),
        Role("镇长", TOWNSFOLK),
        Role("陌客", OUTSIDER),
        Role("男爵", MINION),
        Role("镜像双子", MINION),
        Role("小恶魔", DEMON),
        Role("亡骨魔", DEMON),
    )
    return Script(roles, counts)


def make_facts(players, claims, ledger=None, votes=None, nominations=None):
    return Facts(players=tuple(players), seating=tuple(players), claims=tuple(claims),
                 ledger=ledger, votes=votes or {}, nominations=nominations or {})


def w(script, **role_of):
    return World(dict(role_of), script)


def claims_for(world, players):
    return [role_claim(p, world.role_of[p]) for p in players]


class TestTownCrier(unittest.TestCase):
    def setUp(self):
        self.script = make_script({TOWNSFOLK: 3, OUTSIDER: 0, MINION: 1, DEMON: 1})
        self.players = ["p1", "p2", "p3", "p4", "p5"]
        self.world = w(self.script, p1="城镇公告员", p2="厨师", p3="镇长", p4="小恶魔", p5="男爵")

    def check(self, nominated, noms):
        return check_world(
            self.world,
            make_facts(self.players, claims_for(self.world, self.players) + [towncrier_claim("p1", nominated)], nominations=noms),
        )

    def test_minion_nominated(self):
        self.assertIsNotNone(self.check(True, {1: ("p5",)}))

    def test_wrong_answer_rejected(self):
        self.assertIsNone(self.check(False, {1: ("p5",)}))


class TestJuggler(unittest.TestCase):
    def setUp(self):
        self.script = make_script({TOWNSFOLK: 3, OUTSIDER: 0, MINION: 1, DEMON: 1})
        self.players = ["p1", "p2", "p3", "p4", "p5"]
        self.world = w(self.script, p1="杂耍艺人", p2="厨师", p3="镇长", p4="小恶魔", p5="男爵")

    def check(self, count):
        guesses = (("p2", "厨师"), ("p4", "厨师"))
        return check_world(
            self.world,
            make_facts(self.players, claims_for(self.world, self.players) + [juggler_claim("p1", guesses, count)]),
        )

    def test_one_correct(self):
        self.assertIsNotNone(self.check(1))

    def test_two_correct_rejected(self):
        self.assertIsNone(self.check(2))


class TestVigormortis(unittest.TestCase):
    def setUp(self):
        self.script = make_script({TOWNSFOLK: 3, OUTSIDER: 1, MINION: 1, DEMON: 1})
        self.players = ["p1", "p2", "p3", "p4", "p5", "p6"]
        self.world = w(
            self.script,
            p1="共情者", p2="厨师", p3="僧侣",
            p4="陌客", p5="亡骨魔", p6="男爵",
        )

    def check(self, world, ledger):
        return check_world(
            world,
            make_facts(self.players, claims_for(world, self.players) + [empath_claim("p1", 0, day=2)], ledger),
        )

    def test_dead_minion_poisons_neighbors(self):
        ledger = DeathLedger(executions={1: ("p6", True)}, night_deaths={2: ()})
        self.assertIsNotNone(self.check(self.world, ledger))

    def test_without_vigormortis_rejected(self):
        world = w(
            self.script,
            p1="共情者", p2="厨师", p3="僧侣",
            p4="陌客", p5="小恶魔", p6="男爵",
        )
        ledger = DeathLedger(executions={1: ("p6", True)}, night_deaths={2: ()})
        self.assertIsNone(self.check(world, ledger))


class TestEvilTwin(unittest.TestCase):
    def setUp(self):
        self.script = make_script({TOWNSFOLK: 3, OUTSIDER: 1, MINION: 1, DEMON: 1})
        self.players = ["p1", "p2", "p3", "p4", "p5", "p6"]

    def check(self, world, ledger):
        claims = claims_for(world, self.players)
        if world.role_of.get("p1") == "镜像双子":
            claims.append(twins_claim("p1", "p2"))
        return check_world(world, make_facts(self.players, claims, ledger))

    def test_twin_blocks_good_win(self):
        world = w(
            self.script,
            p1="镜像双子", p2="厨师", p3="僧侣",
            p4="镇长", p5="小恶魔", p6="陌客",
        )
        ledger = DeathLedger(executions={1: ("p5", True)}, night_deaths={2: ()})
        self.assertIsNotNone(self.check(world, ledger))

    def test_good_twin_executed_while_twin_alive(self):
        world = w(
            self.script,
            p1="镜像双子", p2="厨师", p3="僧侣",
            p4="镇长", p5="小恶魔", p6="陌客",
        )
        ledger = DeathLedger(executions={1: ("p2", True)}, night_deaths={2: ()})
        self.assertIsNone(self.check(world, ledger))

    def test_good_twin_demon_kill_no_twin_win(self):
        world = w(
            self.script,
            p1="镜像双子", p2="厨师", p3="僧侣",
            p4="镇长", p5="小恶魔", p6="陌客",
        )
        ledger = DeathLedger(night_deaths={1: ("p2",)})
        self.assertIsNotNone(self.check(world, ledger))

    def test_good_twin_executed_after_twin_dead(self):
        world = w(
            self.script,
            p1="镜像双子", p2="厨师", p3="僧侣",
            p4="镇长", p5="小恶魔", p6="陌客",
        )
        ledger = DeathLedger(
            executions={1: ("p1", True), 2: ("p2", True)},
        )
        self.assertIsNotNone(self.check(world, ledger))

    def test_without_twin_game_ends(self):
        world = w(
            self.script,
            p1="男爵", p2="厨师", p3="僧侣",
            p4="镇长", p5="小恶魔", p6="陌客",
        )
        ledger = DeathLedger(executions={1: ("p5", True)}, night_deaths={2: ()})
        self.assertIsNone(self.check(world, ledger))


if __name__ == "__main__":
    unittest.main()
