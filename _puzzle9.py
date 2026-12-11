# -*- coding: utf-8 -*-
"""9 人 5211 梦殒春宵对局输入（按用户 2026-11-13 的完整声明）。"""
import sys
import time

sys.path.insert(0, r"D:\烃\BOTC\solver")

from botc_solver import (
    DEMON, MINION, OUTSIDER, TOWNSFOLK,
    DeathLedger, Facts, Role, Script,
    artist_claim, clockmaker_claim, dreamer_claim, flowergirl_claim,
    oracle_claim, philosopher_claim, role_claim, solve,
    towncrier_claim,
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
    return Script(roles, {TOWNSFOLK: 5, OUTSIDER: 2, MINION: 1, DEMON: 1})


def make_facts():
    players = tuple(str(i) for i in range(1, 10))
    claims = [
        role_claim("1", "神谕者"),
        role_claim("2", "筑梦师"),
        role_claim("3", "哲学家"),
        role_claim("4", "理发师"),
        role_claim("5", "艺术家"),
        role_claim("6", "舞蛇人"),
        role_claim("7", "城镇公告员"),
        role_claim("8", "卖花女孩"),
        role_claim("9", "畸形秀演员"),

        # “某天变成某角色”的公开声明
        role_claim("4", "艺术家", day=2),
        role_claim("5", "理发师", day=2),
        role_claim("6", "心上人", day=3),
        role_claim("7", "洗脑师", day=4),

        oracle_claim("1", 0, day=2),
        oracle_claim("1", 0, day=3),
        oracle_claim("1", 1, day=4),

        dreamer_claim("2", "7", "城镇公告员", "洗脑师", day=1),
        dreamer_claim("2", "3", "哲学家", "方古", day=2),
        dreamer_claim("2", "6", "杂耍艺人", "镜像双子", day=3),

        philosopher_claim("3", "钟表匠", day=2),
        clockmaker_claim("3", 3, day=2),

        artist_claim("5", "2 不是邪恶", day=1),

        towncrier_claim("7", True, day=1),
        towncrier_claim("7", True, day=2),

        flowergirl_claim("8", True, day=1),
        flowergirl_claim("8", True, day=2),
        flowergirl_claim("8", False, day=3),
    ]
    ledger = DeathLedger(
        executions={1: ("9", True), 2: ("3", True), 3: ("7", True)},
        night_deaths={2: ("4",), 3: ("6",), 4: ("2",)},
    )
    votes = {
        1: ("1", "2", "3", "4", "5"),
        2: ("1", "2", "6", "8"),
        3: ("1", "2", "5", "7", "8"),
    }
    nominations = {
        1: ("4",), 2: ("7",), 3: ("7",),
    }
    return Facts(
        players=players, seating=players, claims=tuple(claims),
        ledger=ledger, votes=votes, nominations=nominations,
        must_good=("2",),
        allow_empty_demon=True,
        info_night_shift=True,
        role_change_claims=(
            ("5", "理发师", 2),
            ("6", "心上人", 3),
            ("7", "洗脑师", 4),
        ),
    )


if __name__ == "__main__":
    t0 = time.time()
    script = make_script()
    facts = make_facts()
    sols = solve(script, facts)
    print("solutions:", len(sols), "seconds:", round(time.time() - t0, 2))
    for s in sols[:10]:
        print({p: s.world.role_of[p] for p in facts.players})
