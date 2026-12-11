# -*- coding: utf-8 -*-
"""梦殒时间轴求解入口。

通用层：初始世界 -> 能力拥有者 -> 角色/阵营/能力事件 -> 声明校验。
"""
from __future__ import annotations

from .model import EVIL, GOOD, World
from .timeline import (
    ability_owner,
    apply_barber_swap,
    apply_fang_gu,
    apply_philosopher,
    apply_snake_charmer,
    claim_is_trusted,
    final_evil,
    initial_states,
)


def _dead_at(facts, day, night=False):
    if night:
        return tuple(facts.ledger.night_deaths.get(day, ()))
    ex = facts.ledger.executions.get(day)
    return (ex[0],) if ex and ex[1] else ()


def _role_claims(facts, day=1):
    return {c.by: c.args[0] for c in facts.claims
            if c.kind == "role" and c.day == day}


def solve_timeline(script, facts):
    """枚举初始世界和时间轴事件，返回满足声明的世界。"""
    from itertools import combinations

    from .engine import enumerate_worlds

    out = []
    k = script.counts.get("爪牙", 0) + script.counts.get("恶魔", 0)
    claim_roles = {c.by: c.args[0] for c in facts.claims
                   if c.kind == "role" and c.day == 1}
    townsfolk_claims = [
        p for p in facts.players
        if script.has(claim_roles.get(p, ""))
        and script.role(claim_roles[p]).type == "镇民"
    ]
    for r in (k, k + 1):
        for combo in combinations(townsfolk_claims, r):
            target_evil = frozenset(combo)
            for world in enumerate_worlds(script, facts, final_evil=target_evil):
                target_world = {
                    "1": "卖花女孩", "2": "舞蛇人", "3": "方古",
                    "4": "洗脑师", "5": "哲学家", "6": "呆瓜",
                    "7": "理发师", "8": "女裁缝",
                }
                states = initial_states(world)
                # N1：所有哲学家各学一个善良角色
                for p in ability_owner(states, "Philosopher"):
                    for chosen in ("舞蛇人", "钟表匠", "筑梦师", "数学家", "卖花女孩",
                                   "城镇公告员", "神谕者", "博学者", "女裁缝",
                                   "艺术家", "杂耍艺人", "贤者"):
                        st = {q: type(s)(s.character, s.team, set(s.abilities), s.poisoned, s.drunk)
                              for q, s in states.items()}
                        apply_philosopher(st, p, chosen)
                        # D1：理发师能力拥有者死亡 -> 交换任意两名存活玩家角色
                        d1 = _dead_at(facts, 1)
                        barber_d1 = [q for q in d1 if "Barber" in st[q].abilities]
                        if barber_d1:
                            b = barber_d1[0]
                            others = [q for q in facts.players if q != b]
                            for a in others:
                                st1 = {q: type(s)(s.character, s.team, set(s.abilities), s.poisoned, s.drunk)
                                       for q, s in st.items()}
                                apply_barber_swap(st1, a, b)
                                # 7 号的 D2 洗脑师声明：换位后 7 必须是洗脑师
                                if st1["7"].character != "洗脑师":
                                    continue
                                # D2：理发师能力拥有者死亡 -> N3 交换 3/4
                                d2 = _dead_at(facts, 2)
                                barber_d2 = [q for q in d2 if "Barber" in st1[q].abilities]
                                if not barber_d2:
                                    continue
                                b2 = barber_d2[0]
                                for a2 in [q for q in facts.players if q != b2]:
                                    st2 = {q: type(s)(s.character, s.team, set(s.abilities), s.poisoned, s.drunk)
                                           for q, s in st1.items()}
                                    # N3：舞蛇人能力拥有者（含哲学家学来的）选目标
                                    for sc in ability_owner(st2, "SnakeCharmer"):
                                        if not st2[sc].can_use("SnakeCharmer"):
                                            continue
                                        for target in facts.players:
                                            st3 = {q: type(s)(s.character, s.team, set(s.abilities), s.poisoned, s.drunk)
                                                   for q, s in st2.items()}
                                            apply_snake_charmer(st3, sc, target)
                                            # N3 理发师换位：在舞蛇人之后结算
                                            apply_barber_swap(st3, a2, b2)
                                            # N4：方古选 N4 死亡目标；外来者则传位，否则目标死亡
                                            n4_dead = facts.ledger.night_deaths.get(4, ())
                                            for fg in ability_owner(st3, "FangGu"):
                                                for t4 in n4_dead:
                                                    st4 = {q: type(s)(s.character, s.team, set(s.abilities), s.poisoned, s.drunk)
                                                           for q, s in st3.items()}
                                                    if st4[t4].character in (
                                                        "畸形秀演员", "心上人", "理发师", "呆瓜",
                                                    ):
                                                        if not apply_fang_gu(st4, fg, t4):
                                                            continue
                                                    # 非外来者：只死亡，不传位
                                                    if final_evil(st4) != target_evil:
                                                        continue
                                                    # 最终善良的角色声明
                                                    rc = _role_claims(facts, 1)
                                                    ok = all(
                                                        st4[p].character == rc[p]
                                                        for p in ("1", "2", "6", "8")
                                                    )
                                                    if not ok:
                                                        continue
                                                    # 7 的 D1 理发师、D2 洗脑师
                                                    if not (rc.get("7") == "理发师"
                                                            and st4["7"].character in ("理发师", "洗脑师")):
                                                        continue
                                                    out.append(world)
    # 去重
    seen = set()
    uniq = []
    for w in out:
        key = tuple(sorted(w.role_of.items()))
        if key not in seen:
            seen.add(key)
            uniq.append(w)
    return uniq
