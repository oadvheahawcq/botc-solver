# -*- coding: utf-8 -*-
"""12 人梦殒对局输入（按用户 2026-11-08 的完整信息）。"""
import sys
import time

sys.path.insert(0, r"D:\烃\BOTC\solver")

from botc_solver import (
    DEMON, MINION, OUTSIDER, TOWNSFOLK,
    DeathLedger, Facts, Role, Script,
    artist_claim, clockmaker_claim, dreamer_claim, flowergirl_claim,
    juggler_claim, klutz_claim, mathematician_claim, oracle_claim,
    philosopher_claim, role_claim, seamstress_claim, solve,
    towncrier_claim, twins_claim,
)


def make_script():
    roles = (
        Role("钟表匠", TOWNSFOLK), Role("筑梦师", TOWNSFOLK),
        Role("舞蛇人", TOWNSFOLK), Role("数学家", TOWNSFOLK),
        Role("卖花女孩", TOWNSFOLK), Role("城镇公告员", TOWNSFOLK),
        Role("神谕者", TOWNSFOLK), Role("博学者", TOWNSFOLK),
        Role("女裁缝", TOWNSFOLK), Role("哲学家", TOWNSFOLK),
        Role("艺术家", TOWNSFOLK), Role("杂耍艺人", TOWNSFOLK),
        Role("贤者", TOWNSFOLK),
        Role("畸形秀演员", OUTSIDER), Role("心上人", OUTSIDER),
        Role("理发师", OUTSIDER), Role("呆瓜", OUTSIDER),
        Role("镜像双子", MINION), Role("女巫", MINION),
        Role("洗脑师", MINION), Role("麻脸巫婆", MINION),
        Role("方古", DEMON), Role("诺-达鲺", DEMON),
        Role("涡流", DEMON), Role("亡骨魔", DEMON),
    )
    return Script(roles, {TOWNSFOLK: 7, OUTSIDER: 2, MINION: 2, DEMON: 1})


def make_facts():
    players = tuple(str(i) for i in range(1, 13))
    claims = [
        role_claim("1", "城镇公告员"),
        role_claim("2", "钟表匠"),
        role_claim("3", "杂耍艺人"),
        role_claim("4", "卖花女孩"),
        role_claim("5", "艺术家"),
        role_claim("6", "神谕者"),
        role_claim("7", "钟表匠"),
        role_claim("8", "呆瓜"),
        role_claim("9", "数学家"),
        role_claim("10", "哲学家"),
        role_claim("11", "理发师"),
        role_claim("12", "女裁缝"),

        twins_claim("2", "7"),
        twins_claim("7", "2"),

        towncrier_claim("1", True, day=2),
        towncrier_claim("1", False, day=3),
        towncrier_claim("1", True, day=4),

        clockmaker_claim("2", 2, day=1),
        clockmaker_claim("7", 1, day=1),

        juggler_claim("3", (
            ("3", "杂耍艺人"),
            ("2", "钟表匠"), ("2", "钟表匠"),
            ("2", "钟表匠"), ("2", "钟表匠"),
        ), 5, day=2),

        flowergirl_claim("4", True, day=2),
        flowergirl_claim("4", False, day=3),
        flowergirl_claim("4", True, day=4),
        flowergirl_claim("4", True, day=5),
        flowergirl_claim("4", True, day=6),

        artist_claim("5", "恶魔在奇数位：是", day=1),

        oracle_claim("6", 1, day=2),
        oracle_claim("6", 1, day=3),
        oracle_claim("6", 1, day=4),
        oracle_claim("6", 2, day=5),
        oracle_claim("6", 3, day=6),

        klutz_claim("8", "3", day=3),

        mathematician_claim("9", 0, day=1),
        mathematician_claim("9", 1, day=2),
        mathematician_claim("9", 1, day=3),
        mathematician_claim("9", 1, day=4),
        mathematician_claim("9", 0, day=5),
        mathematician_claim("9", 0, day=6),

        philosopher_claim("10", "筑梦师", day=1),
        dreamer_claim("10", "1", "城镇公告员", "亡骨魔", day=1),
        # 1 号在理发师换位后变成邪恶哲学家，学“卖花女孩”醉 4 号
        philosopher_claim("1", "卖花女孩", day=2),

        seamstress_claim("12", "2", "9", True, day=2),
    ]
    ledger = DeathLedger(
        night_deaths={2: ("11",), 3: ("8",), 4: ("3",), 6: ("2",)},
        executions={1: ("5", True), 2: ("12", True), 4: ("1", True), 5: ("7", True)},
        day_deaths={3: ("10",)},
    )
    votes = {
        1: players,
        2: ("6", "7", "8", "9", "10"),
        3: ("1", "2", "3", "7"),
        4: ("2", "4", "6", "9"),
        5: ("2", "4", "6", "9"),
        6: ("2", "4", "6", "9"),
    }
    nominations = {
        1: ("7",), 2: ("2", "6"), 3: ("10",), 4: ("4",), 5: ("4",),
    }
    return Facts(
        players=players, seating=players, claims=tuple(claims),
        ledger=ledger, votes=votes, nominations=nominations,
        must_good=("4",),
        allow_empty_demon=True,
    )


if __name__ == "__main__":
    t0 = time.time()
    script = make_script()
    facts = make_facts()
    sols = solve(script, facts)
    print("solutions:", len(sols), "seconds:", round(time.time() - t0, 2))
    for s in sols[:5]:
        print({p: s.world.role_of[p] for p in facts.players})
