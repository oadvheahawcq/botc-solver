"""D3d 生死模型测试：僵怖假死。"""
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
        Role("厨师", TOWNSFOLK),
        Role("洗衣妇", TOWNSFOLK),
        Role("镇长", TOWNSFOLK),
        Role("士兵", TOWNSFOLK),
        Role("僧侣", TOWNSFOLK),
        Role("陌客", OUTSIDER),
        Role("男爵", MINION),
        Role("刺客", MINION),
        Role("僵怖", DEMON),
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


class TestZombuul(unittest.TestCase):
    def setUp(self):
        self.script = make_script({TOWNSFOLK: 3, OUTSIDER: 0, MINION: 1, DEMON: 1})
        self.players = ["p1", "p2", "p3", "p4", "p5"]
        self.world = w(
            self.script,
            p1="厨师", p2="洗衣妇", p3="镇长", p4="僵怖", p5="男爵",
        )

    def check(self, ledger, world=None, players=None, extra_claims=()):
        world = world or self.world
        players = players or self.players
        return check_world(
            world,
            make_facts(players, claims_for(world, players) + list(extra_claims), ledger),
        )

    def test_first_death_is_fake(self):
        # D1 处决僵怖：假死，游戏继续
        self.assertIsNotNone(self.check(DeathLedger(executions={1: ("p4", True)})))

    def test_fake_dead_cannot_be_executed_again(self):
        ledger = DeathLedger(executions={1: ("p4", True), 2: ("p4", True)})
        self.assertIsNone(self.check(ledger))

    def test_second_death_needs_extra_source(self):
        # 假死后 N2 再死：没有刺客/教父/造谣者，恶魔不能杀自己
        ledger = DeathLedger(executions={1: ("p4", True)}, night_deaths={2: ("p4",)})
        self.assertIsNone(self.check(ledger))

    def test_second_death_by_assassin(self):
        world = w(self.script, p1="厨师", p2="洗衣妇", p3="镇长", p4="僵怖", p5="刺客")
        ledger = DeathLedger(executions={1: ("p4", True)}, night_deaths={2: ("p4",)})
        self.assertIsNotNone(self.check(ledger, world=world))

    def test_no_attack_after_day_death(self):
        # D1 僵怖假死（也算"今天有人死"）-> N2 不攻击
        ledger = DeathLedger(executions={1: ("p4", True)}, night_deaths={2: ()})
        self.assertIsNotNone(self.check(ledger))

    def test_attacks_when_no_day_death(self):
        # D1 无人死 -> N2 攻击；没有保护 -> 必须有人死
        ledger = DeathLedger(night_deaths={2: ()})
        self.assertIsNone(self.check(ledger))

    def test_dead_player_execution_lets_it_attack(self):
        # N1 刺客杀 p1；D1 处决已死的 p1（无死亡）；N2 僵怖可以攻击
        world = w(self.script, p1="厨师", p2="洗衣妇", p3="镇长", p4="僵怖", p5="刺客")
        ledger = DeathLedger(
            night_deaths={1: ("p1",), 2: ("p2",)},
            executions={1: ("p1", False)},
        )
        self.assertIsNotNone(self.check(ledger, world=world))

    def test_fake_dead_zombuul_not_a_neighbor(self):
        # 假死僵怖不算共情者的邻座
        world = w(self.script, p1="共情者", p2="厨师", p3="镇长", p4="僵怖", p5="刺客")
        players = ["p1", "p4", "p2", "p3", "p5"]
        ledger = DeathLedger(
            executions={1: ("p4", True)},
            night_deaths={2: ("p2",)},
        )
        self.assertIsNotNone(
            self.check(ledger, world=world, players=players,
                       extra_claims=[empath_claim("p1", 1, day=2)])
        )


if __name__ == "__main__":
    unittest.main()
