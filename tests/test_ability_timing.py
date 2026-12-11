"""能力时序：死亡/角色离场立刻失去能力；换角色视为重新入场。"""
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
    dreamer_claim,
    philosopher_claim,
    role_claim,
)


def make_script():
    roles = (
        Role("哲学家", TOWNSFOLK),
        Role("钟表匠", TOWNSFOLK),
        Role("筑梦师", TOWNSFOLK),
        Role("洗脑师", MINION),
        Role("小恶魔", DEMON),
    )
    return Script(roles, {TOWNSFOLK: 3, OUTSIDER: 0, MINION: 1, DEMON: 1})


def make_facts(claims, ledger=None):
    players = ("p1", "p2", "p3", "p4", "p5")
    return Facts(players=players, seating=players, claims=tuple(claims), ledger=ledger)


class TestAbilityTiming(unittest.TestCase):
    def setUp(self):
        self.script = make_script()
        # N2 时 p1 与 p2 交换角色：p2 成为哲学家，p1 成为钟表匠
        self.world = World(
            {"p1": "哲学家", "p2": "钟表匠", "p3": "筑梦师",
             "p4": "小恶魔", "p5": "洗脑师"},
            self.script,
            changes=((4, {"p1": "钟表匠", "p2": "哲学家"}),),
        )

    def base_claims(self):
        return [
            role_claim("p1", "哲学家"),
            role_claim("p2", "钟表匠"),
            role_claim("p3", "筑梦师"),
            role_claim("p4", "小恶魔"),
            role_claim("p5", "洗脑师"),
        ]

    def test_new_philosopher_can_learn_after_role_change(self):
        # p2 在 N2 变成哲学家，D2 重新学筑梦师，有效
        claims = self.base_claims() + [
            philosopher_claim("p2", "筑梦师", day=2),
            dreamer_claim("p2", "p1", "钟表匠", "小恶魔", day=2),
        ]
        self.assertIsNotNone(check_world(self.world, make_facts(claims)))

    def test_old_philosopher_loses_ability_after_role_change(self):
        # p1 在 N2 已经变成钟表匠，D2 不能再以哲学家身份学能力
        claims = self.base_claims() + [
            philosopher_claim("p1", "筑梦师", day=2),
            dreamer_claim("p1", "p2", "哲学家", "小恶魔", day=2),
        ]
        self.assertIsNone(check_world(self.world, make_facts(claims)))

    def test_dead_player_loses_ability(self):
        # p1 在 N1 死亡，D2 的信息不再成立
        ledger = DeathLedger(night_deaths={1: ("p1",)})
        claims = self.base_claims() + [
            dreamer_claim("p1", "p2", "钟表匠", "小恶魔", day=2),
        ]
        self.assertIsNone(check_world(self.world, make_facts(claims, ledger)))


if __name__ == "__main__":
    unittest.main()
