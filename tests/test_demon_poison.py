"""诺-达鲺/亡骨魔毒位：跳过非镇民，死亡不顺延。"""
from __future__ import annotations

import unittest

from botc_solver import DEMON, MINION, OUTSIDER, TOWNSFOLK, DeathLedger, Facts, Role, Script, World
from botc_solver.death import build_life, demon_poison_targets


def make_script():
    roles = (
        Role("诺-达鲺", DEMON),
        Role("厨师", TOWNSFOLK),
        Role("数学家", TOWNSFOLK),
        Role("陌客", OUTSIDER),
        Role("理发师", OUTSIDER),
    )
    return Script(roles, {TOWNSFOLK: 3, OUTSIDER: 2, MINION: 0, DEMON: 1})


class TestDemonPoisonTargets(unittest.TestCase):
    def facts(self, ledger=None, players=("p1", "p2", "p3", "p4", "p5")):
        return Facts(players=players, seating=players, claims=(), ledger=ledger)

    def test_skip_non_townsfolk_on_the_way(self):
        world = World(
            {"p1": "诺-达鲺", "p2": "陌客", "p3": "厨师",
             "p4": "厨师", "p5": "厨师"},
            make_script(),
        )
        facts = self.facts()
        life = build_life(world, facts)
        targets = demon_poison_targets(world, facts, life, 1)
        # p1 右边 p2 是陌客 -> 同方向继续到 p3
        self.assertIn("p3", targets)
        self.assertNotIn("p2", targets)
        self.assertIn("p5", targets)

    def test_role_change_to_non_townsfolk_spreads(self):
        world = World(
            {"p1": "诺-达鲺", "p2": "厨师", "p3": "厨师",
             "p4": "厨师", "p5": "厨师"},
            make_script(),
            changes=((2, {"p2": "陌客"}),),
        )
        facts = self.facts()
        life = build_life(world, facts)
        targets = demon_poison_targets(world, facts, life, 1)
        # p2 被改成陌客后，毒从 p1 右边越过 p2 到 p3
        self.assertIn("p3", targets)
        self.assertNotIn("p2", targets)

    def test_dead_townsfolk_still_is_target(self):
        ledger = DeathLedger(night_deaths={1: ("p2",)})
        world = World(
            {"p1": "诺-达鲺", "p2": "厨师", "p3": "厨师",
             "p4": "厨师", "p5": "厨师"},
            make_script(),
        )
        facts = self.facts(ledger=ledger)
        life = build_life(world, facts)
        targets = demon_poison_targets(world, facts, life, 2)
        # 毒位只看角色类型：p2 虽是死亡玩家，但仍是第一个镇民 -> 毒 p2
        self.assertIn("p2", targets)
        self.assertNotIn("p3", targets)
        self.assertIn("p5", targets)


    def test_skip_outsider_and_minion_to_townsfolk(self):
        script = Script(
            (Role("诺-达鲺", DEMON), Role("呆瓜", OUTSIDER),
             Role("镜像双子", MINION), Role("神谕者", TOWNSFOLK),
             Role("哲学家", TOWNSFOLK)),
            {},
        )
        world = World(
            {"6": "神谕者", "7": "镜像双子", "8": "呆瓜",
             "9": "诺-达鲺", "10": "哲学家"},
            script,
        )
        facts = Facts(
            players=("6", "7", "8", "9", "10"),
            seating=("6", "7", "8", "9", "10"),
            claims=(),
        )
        life = build_life(world, facts)
        targets = demon_poison_targets(world, facts, life, 1)
        # 9 左边：8 外来者、7 爪牙都跳过 -> 6 神谕者；右边 10 哲学家
        self.assertEqual(targets, {"6", "10"})


if __name__ == "__main__":
    unittest.main()
