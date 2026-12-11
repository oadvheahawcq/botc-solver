"""角色/阵营分离与角色变化模块。"""
from __future__ import annotations

import unittest

from botc_solver import (
    DEMON,
    GOOD,
    MINION,
    OUTSIDER,
    TOWNSFOLK,
    Facts,
    Role,
    Script,
    World,
    check_world,
    role_claim,
    towncrier_claim,
)
from botc_solver.role_changes import (
    CharacterChange,
    barber_swap_changes,
    character_at,
    pit_hag_change,
)


def make_script():
    roles = (
        Role("城镇公告员", TOWNSFOLK),
        Role("哲学家", TOWNSFOLK),
        Role("女巫", MINION),
        Role("洗脑师", MINION),
        Role("小恶魔", DEMON),
    )
    return Script(roles, {TOWNSFOLK: 2, OUTSIDER: 0, MINION: 2, DEMON: 1})


class TestCharacterTeamSeparation(unittest.TestCase):
    def test_good_witch_keeps_good_team(self):
        script = make_script()
        world = World(
            {"1": "城镇公告员", "2": "哲学家", "3": "女巫",
             "4": "洗脑师", "5": "小恶魔"},
            script,
            changes=((4, {"2": "女巫"}),),  # N2 后 2 变成女巫角色
        )
        # 2 的阵营仍是善良；角色类型变成爪牙
        self.assertEqual(world.team_of("2", 4), GOOD)
        self.assertEqual(world.role("2", 4).type, MINION)
        snap = world.at(4)
        self.assertEqual(snap.team_of("2"), GOOD)
        self.assertEqual(snap.role_of["2"], "女巫")

    def test_towncrier_detects_minion_character_not_team(self):
        script = make_script()
        world = World(
            {"1": "城镇公告员", "2": "哲学家", "3": "女巫",
             "4": "洗脑师", "5": "小恶魔"},
            script,
            changes=((4, {"2": "女巫"}),),
        )
        facts = Facts(
            players=("1", "2", "3", "4", "5"),
            seating=("1", "2", "3", "4", "5"),
            claims=(
                role_claim("1", "城镇公告员"),
                role_claim("2", "哲学家"),
                role_claim("3", "女巫"),
                role_claim("4", "洗脑师"),
                role_claim("5", "小恶魔"),
                towncrier_claim("1", True, day=3),
            ),
            nominations={3: ("2",)},
        )
        # 2 是善良阵营，但角色是女巫（爪牙类型）-> 公告员报“有”成立
        self.assertIsNotNone(check_world(world, facts))


class TestRoleChangeModule(unittest.TestCase):
    def test_character_at(self):
        base = {"a": "厨师", "b": "镇长"}
        changes = [CharacterChange(3, (("a", "镇长"), ("b", "厨师")), "test")]
        self.assertEqual(character_at(base, changes, "a", 2), "厨师")
        self.assertEqual(character_at(base, changes, "a", 3), "镇长")

    def test_barber_candidates(self):
        base = {"a": "厨师", "b": "镇长", "c": "僧侣"}
        changes = barber_swap_changes(base, 4, ["a", "b", "c"])
        self.assertEqual(len(changes), 3)
        mapping = dict(changes[0].mapping)
        self.assertEqual(mapping["a"], "镇长")
        self.assertEqual(mapping["b"], "厨师")

    def test_pit_hag_change(self):
        ch = pit_hag_change(4, "a", "女巫")
        self.assertEqual(ch.phase, 4)
        self.assertEqual(dict(ch.mapping), {"a": "女巫"})

    def test_change_only_character_not_team(self):
        script = make_script()
        world = World(
            {"1": "城镇公告员", "2": "哲学家", "3": "女巫",
             "4": "洗脑师", "5": "小恶魔"},
            script,
            changes=(pit_hag_change(4, "2", "女巫"),),
        )
        self.assertEqual(world.role("2", 4).name, "女巫")
        self.assertEqual(world.team_of("2", 4), GOOD)


if __name__ == "__main__":
    unittest.main()
