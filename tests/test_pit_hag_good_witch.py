"""麻脸巫婆把善良玩家改成女巫：角色变、阵营不变；女巫白天自咒。"""
from __future__ import annotations

import unittest

from botc_solver import (
    DEMON,
    GOOD,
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
from botc_solver.death import phase_index


def make_script():
    roles = (
        Role("哲学家", TOWNSFOLK),
        Role("城镇公告员", TOWNSFOLK),
        Role("麻脸巫婆", MINION),
        Role("洗脑师", MINION),
        Role("女巫", MINION),
        Role("小恶魔", DEMON),
    )
    return Script(roles, {TOWNSFOLK: 2, OUTSIDER: 0, MINION: 2, DEMON: 1})


class TestPitHagGoodWitch(unittest.TestCase):
    def test_good_witch_day_death(self):
        script = make_script()
        players = ("p1", "p2", "p3", "p4", "p5")
        world = World(
            {"p1": "麻脸巫婆", "p2": "哲学家", "p3": "洗脑师",
             "p4": "小恶魔", "p5": "城镇公告员"},
            script,
        )
        ledger = DeathLedger(
            night_deaths={1: ("p5",)},
            day_deaths={2: ("p2",)},
        )
        facts = Facts(
            players=players, seating=players,
            claims=(
                role_claim("p1", "麻脸巫婆"),
                role_claim("p2", "女巫"),
                role_claim("p3", "洗脑师"),
                role_claim("p4", "小恶魔"),
                role_claim("p5", "城镇公告员"),
            ),
            ledger=ledger,
            nominations={2: ("p2",)},
            allow_empty_demon=True,
        )
        sol = check_world(world, facts)
        self.assertIsNotNone(sol)
        # 初始角色仍是哲学家；N1 后被麻脸巫婆改成女巫
        self.assertEqual(sol.world.role_of["p2"], "哲学家")
        self.assertEqual(sol.world.role("p2", 1).name, "哲学家")
        self.assertEqual(sol.world.role("p2", phase_index(1, True)).name, "女巫")
        self.assertEqual(sol.world.role("p2", phase_index(2, True)).name, "女巫")
        # 阵营不变：p2 仍是善良
        self.assertEqual(sol.world.team_of("p2"), GOOD)


if __name__ == "__main__":
    unittest.main()
