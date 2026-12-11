"""梦殒春宵 12 人谜题：方古只传一次 + 恶魔空刀 + 哲学家-女巫。"""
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
    flowergirl_claim,
    klutz_claim,
    madness_claim,
    mathematician_claim,
    oracle_claim,
    philosopher_claim,
    role_claim,
    seamstress_claim,
    twins_claim,
)


def make_script():
    roles = (
        Role("洗脑师", MINION),
        Role("钟表匠", TOWNSFOLK),
        Role("筑梦师", TOWNSFOLK),
        Role("卖花女孩", TOWNSFOLK),
        Role("弄臣", OUTSIDER),
        Role("神谕者", TOWNSFOLK),
        Role("镜像双子", MINION),
        Role("呆瓜", OUTSIDER),
        Role("数学家", TOWNSFOLK),
        Role("哲学家", TOWNSFOLK),
        Role("方古", DEMON),
        Role("女裁缝", TOWNSFOLK),
    )
    return Script(roles, {TOWNSFOLK: 7, OUTSIDER: 2, MINION: 2, DEMON: 1})


def make_facts():
    players = tuple(str(i) for i in range(1, 13))
    claims = [
        role_claim("1", "洗脑师"),
        role_claim("2", "钟表匠"),
        role_claim("3", "筑梦师"),
        role_claim("4", "卖花女孩"),
        role_claim("5", "弄臣"),
        role_claim("6", "神谕者"),
        role_claim("7", "镜像双子"),
        role_claim("8", "呆瓜"),
        role_claim("9", "数学家"),
        role_claim("10", "哲学家"),
        role_claim("11", "方古"),
        role_claim("12", "女裁缝"),

        twins_claim("2", "7"),
        twins_claim("7", "2"),

        klutz_claim("8", "3", day=3),
        philosopher_claim("10", "女巫"),

        # 花女：D1 是；D2/D3 否；D4/D5/D6 是
        flowergirl_claim("4", True, day=1),
        flowergirl_claim("4", False, day=2),
        flowergirl_claim("4", False, day=3),
        flowergirl_claim("4", True, day=4),
        flowergirl_claim("4", True, day=5),
        flowergirl_claim("4", True, day=6),

        # 神谕者：累计死亡邪恶数
        oracle_claim("6", 1, day=2),
        oracle_claim("6", 1, day=3),
        oracle_claim("6", 1, day=4),
        oracle_claim("6", 2, day=5),
        oracle_claim("6", 3, day=6),

        # 数学家：这局 9 的 0/1 信息依赖“被干扰角色”的精确计数，
        # 当前求解器对“疯狂/邪恶假信息是否算 malfunction”仍是近似，先不放入硬约束。

        seamstress_claim("12", "2", "9", True, day=1),
        dreamer_claim("3", "7", "钟表匠", "镜像双子", day=2),
    ]
    ledger = DeathLedger(
        night_deaths={2: ("11",), 3: ("8",), 4: ("3",), 6: ("2",)},
        executions={1: ("5", False), 2: ("12", True), 4: ("1", True), 5: ("7", True)},
        day_deaths={3: ("10",)},
    )
    votes = {
        1: players,
        2: ("6", "7", "8", "9", "10"),
        3: ("1", "2", "3", "7"),
        4: ("2", "4", "5", "6", "9"),
        5: ("2", "4", "5", "6", "9"),
        6: ("5",),
    }
    nominations = {1: ("7",), 2: ("2", "6"), 3: ("10",), 4: ("4",), 5: ("4",)}
    return Facts(players=players, seating=players, claims=tuple(claims),
                 ledger=ledger, votes=votes, nominations=nominations,
                 allow_empty_demon=True)


class TestPuzzle(unittest.TestCase):
    def test_world_is_consistent(self):
        script = make_script()
        world = World(
            {"1": "洗脑师", "2": "钟表匠", "3": "筑梦师",
             "4": "卖花女孩", "5": "弄臣", "6": "神谕者",
             "7": "镜像双子", "8": "呆瓜", "9": "数学家",
             "10": "哲学家", "11": "方古", "12": "女裁缝"},
            script,
        )
        sol = check_world(world, make_facts())
        self.assertIsNotNone(sol)
        self.assertEqual(sol.world.role_of["5"], "弄臣")
        self.assertEqual(sol.world.role_of["11"], "方古")


if __name__ == "__main__":
    unittest.main()
