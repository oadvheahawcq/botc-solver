# -*- coding: utf-8 -*-
"""8 人梦殒春宵对局输入（只放公开声明）。"""
import sys
import time

sys.path.insert(0, r"D:\烃\BOTC\solver")

from botc_solver import (
    DEMON, MINION, OUTSIDER, TOWNSFOLK,
    DeathLedger, Facts, Role, Script,
    artist_claim, flowergirl_claim, klutz_claim,
    philosopher_claim, role_claim, seamstress_claim, solve,
    snakecharmer_claim, towncrier_claim,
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
    return Script(roles, {TOWNSFOLK: 5, OUTSIDER: 1, MINION: 1, DEMON: 1})


def make_facts():
    players = tuple(str(i) for i in range(1, 9))
    claims = [
        role_claim("1", "卖花女孩"),
        role_claim("2", "舞蛇人"),
        role_claim("3", "艺术家"),
        role_claim("4", "哲学家"),
        role_claim("5", "城镇公告员"),
        role_claim("6", "呆瓜"),
        role_claim("7", "理发师"),
        role_claim("8", "女裁缝"),

        role_claim("7", "洗脑师", day=2),

        flowergirl_claim("1", False, day=1),
        flowergirl_claim("1", False, day=2),
        flowergirl_claim("1", False, day=3),

        artist_claim("3", "1 是邪恶", day=3),

        philosopher_claim("4", "呆瓜", day=1),
        klutz_claim("4", "1", day=2),

        towncrier_claim("5", False, day=1),
        towncrier_claim("5", False, day=2),

        seamstress_claim("8", "5", "6", True, day=1),
        snakecharmer_claim("2", ("5", "3", "1"), day=3),
    ]
    ledger = DeathLedger(
        executions={1: ("7", True), 2: ("4", True)},
        night_deaths={2: ("8",), 3: ("2",), 4: ("5",)},
    )
    votes = {
        1: ("5", "6", "7", "8"),
        2: ("2", "4", "5", "8"),
        3: ("3", "6"),
    }
    nominations = {
        1: ("7",), 2: ("4",), 3: ("6",),
    }
    return Facts(
        players=players, seating=players, claims=tuple(claims),
        ledger=ledger, votes=votes, nominations=nominations,
        must_good=(),
        allow_empty_demon=True,
        info_night_shift=True,
        enumerate_final_teams=True,
        timeline_mode=True,
        role_change_claims=(("7", "洗脑师", 2),),
    )


if __name__ == "__main__":
    t0 = time.time()
    script = make_script()
    facts = make_facts()
    sols = solve(script, facts)
    print("solutions:", len(sols), "seconds:", round(time.time() - t0, 2))
    for s in sols[:20]:
        print({p: s.world.role_of[p] for p in facts.players})
