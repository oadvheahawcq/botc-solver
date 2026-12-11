"""黯月：祖母死亡连带。"""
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
        Role("祖母", TOWNSFOLK),
        Role("厨师", TOWNSFOLK),
        Role("僧侣", TOWNSFOLK),
        Role("刺客", MINION),
        Role("男爵", MINION),
        Role("小恶魔", DEMON),
    )
    return Script(roles, counts)


def make_facts(players, claims, ledger=None):
    return Facts(players=tuple(players), seating=tuple(players),
                 claims=tuple(claims), ledger=ledger)


def w(script, **role_of):
    return World(dict(role_of), script)


def claims_for(world, players):
    return [role_claim(p, world.role_of[p]) for p in players]


class TestGrandmotherTrigger(unittest.TestCase):
    def setUp(self):
        self.script = make_script({TOWNSFOLK: 3, OUTSIDER: 0, MINION: 1, DEMON: 1})
        self.players = ["p1", "p2", "p3", "p4", "p5"]

    def check(self, world, ledger):
        claims = claims_for(world, self.players) + [grandmother_claim("p1", "p2", "厨师")]
        return check_world(world, make_facts(self.players, claims, ledger))

    def test_grandmother_dies_with_grandchild(self):
        world = w(self.script, p1="祖母", p2="厨师", p3="僧侣", p4="小恶魔", p5="男爵")
        ledger = DeathLedger(night_deaths={1: ("p1", "p2")})
        self.assertIsNotNone(self.check(world, ledger))

    def test_grandmother_survives_grandchild_death_rejected(self):
        world = w(self.script, p1="祖母", p2="厨师", p3="僧侣", p4="小恶魔", p5="男爵")
        ledger = DeathLedger(night_deaths={1: ("p2",)})
        self.assertIsNone(self.check(world, ledger))

    def test_non_demon_source_allows_survival(self):
        # 刺客在场时，孙子可能是被刺客杀的，祖母不必死
        world = w(self.script, p1="祖母", p2="厨师", p3="僧侣", p4="小恶魔", p5="刺客")
        ledger = DeathLedger(night_deaths={1: ("p2", "p3")})
        self.assertIsNotNone(self.check(world, ledger))


if __name__ == "__main__":
    unittest.main()
