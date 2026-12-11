"""求解器：枚举世界、检查声明、计算边际概率。

最小模型的两条记账规则：
1. 预算（投毒者）：每个毒期至多让 1 名善良玩家的能力失效。
2. 数学家：区间计数 [lo, hi]，声明落在区间内即自洽。

D2 生死模型（见 death.py）：
- 公开死亡账本作为约束：夜晚死亡、处决、处决是否致死
- D1：小恶魔击杀 + 处决 + 士兵/僧侣/镇长
- D2：刺客/教父/造谣者的额外击杀 + 沙巴洛斯双杀
- 胜负检查：所有恶魔真的死亡 / 只剩 2 人 / 镇长 3 人无处在决

已知简化（见 README）：
- 每个玩家每天至多一条信息声明
- 每个善良玩家都声明了自己的真实角色
- D2 仍不建模自杀传位、珀/普卡/僵尸/复活/假死、角色变化
- 数学家的声明视为观测，不参与预算（避免自指）
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from itertools import combinations, permutations

from .claims import (
    INFO_KIND,
    evaluate_info,
    fortuneteller_consistency,
    possible_roles,
)
from .death import (
    actual_death_phase,
    build_life,
    check_triggers,
    check_win,
    current_demon,
    deaths_ok,
    demon_poison_targets,
    execution_ok,
    ledger_valid,
    max_day,
    minstrel_drunk_nights,
    phase_index,
    role_player,
    validate_revivals,
)
from .model import (
    DEMON,
    EVIL,
    GOOD,
    MINION,
    OUTSIDER,
    TOWNSFOLK,
    Claim,
    Facts,
    Script,
    World,
)
from .role_changes import barber_swap_changes, pit_hag_change


@dataclass
class Solution:
    world: World
    malfunctions_lo: int
    malfunctions_hi: int


# ---------------- 枚举 ----------------

def effective_counts(script: Script, evil_roles: tuple[str, ...]) -> dict[str, int]:
    """按在场邪恶角色调整好人配置。"""
    counts = dict(script.counts)
    if "男爵" in evil_roles:
        counts[TOWNSFOLK] = counts.get(TOWNSFOLK, 0) - 2
        counts[OUTSIDER] = counts.get(OUTSIDER, 0) + 2
    if "方古" in evil_roles:
        # 方古：+1 外来者
        counts[TOWNSFOLK] = counts.get(TOWNSFOLK, 0) - 1
        counts[OUTSIDER] = counts.get(OUTSIDER, 0) + 1
    if "亡骨魔" in evil_roles:
        # 亡骨魔：-1 外来者
        counts[TOWNSFOLK] = counts.get(TOWNSFOLK, 0) + 1
        counts[OUTSIDER] = counts.get(OUTSIDER, 0) - 1
    return counts


def enumerate_worlds(script: Script, facts: Facts,
                     final_evil: frozenset[str] | None = None):
    """枚举：邪恶玩家集合 × 邪恶角色分配。

    善良角色由“最终善良玩家的角色声明”钉死（谜题模式）。
    final_evil 为最后一天仍邪恶的玩家集合；为 None 时沿用旧行为。
    """
    players = tuple(facts.players)
    n = len(players)
    if sum(script.counts.values()) != n:
        raise ValueError(f"人数配置 {script.counts} 与玩家数 {n} 不符")

    claimed: dict[str, str] = {}
    for c in facts.claims:
        if c.kind != "role" or c.day != 1:
            continue
        if c.by in claimed and claimed[c.by] != c.args[0]:
            return
        claimed[c.by] = c.args[0]

    k_min = script.counts.get(MINION, 0)
    k_dem = script.counts.get(DEMON, 0)
    k = k_min + k_dem

    for evil in combinations(players, k):
        evil_set = set(evil)
        if final_evil is not None and not evil_set <= final_evil:
            continue
        if any(q in evil_set for q in facts.must_good):
            continue
        good = [p for p in players if p not in evil_set]
        # 最终善良玩家的角色声明必须为真；初始善良但最终邪恶的玩家角色自由。
        fixed: list[str] = []
        free_players: list[str] = []
        bad = False
        for p in good:
            is_final_evil = final_evil is not None and p in final_evil
            if is_final_evil:
                free_players.append(p)
            elif p not in claimed:
                bad = True
                break
            else:
                fixed.append(claimed[p])
        if bad:
            continue
        if len(set(fixed)) != len(fixed):
            continue
        if any(not script.has(r) for r in fixed):
            continue
        used = set(fixed)
        pool = [
            r.name for r in script.roles
            if r.type in (TOWNSFOLK, OUTSIDER) and r.name not in used
        ]
        for free_roles in permutations(pool, len(free_players)):
            base = fixed + list(free_roles)
            if len(set(base)) != len(base):
                continue

        # 酒鬼：可以有一名善良玩家其实不是他声称的镇民，而是酒鬼。
        # 他的声明是一个“不在场”的镇民角色（假角色）。
            role_sets: list[tuple[list[str], dict[str, tuple[str, str]], set[str]]] = [(base, {}, set())]
            if script.has("酒鬼"):
                for d in good:
                    fake = claimed[d]
                    if not script.has(fake) or script.role(fake).type != TOWNSFOLK:
                        continue
                    others = [claimed[p] for p in good if p != d]
                    if fake in others or "酒鬼" in others:
                        continue
                    role_sets.append((others + ["酒鬼"], {d: ("酒鬼", fake)}, set()))
            if script.has("疯子"):
                for d in good:
                    fake = claimed[d]
                    if not script.has(fake) or script.role(fake).type != DEMON:
                        continue
                    others = [claimed[p] for p in good if p != d]
                    if fake in others or "疯子" in others:
                        continue
                    role_sets.append((others + ["疯子"], {d: ("疯子", fake)}, {fake}))

            for good_roles, specials, banned in role_sets:
                # 好人角色只能是镇民/外来者；酒鬼/疯子用“不在场的假角色”另行处理
                if any(script.role(r).type in (MINION, DEMON) for r in good_roles):
                    continue
                types = Counter(script.role(r).type for r in good_roles)
                used = set(good_roles) | banned
                minions = [r.name for r in script.roles_of_type(MINION) if r.name not in used]
                demons = [r.name for r in script.roles_of_type(DEMON) if r.name not in used]
                if len(minions) < k_min or len(demons) < k_dem:
                    continue
                for ms in combinations(minions, k_min):
                    for ds in combinations(demons, k_dem):
                        evil_roles = tuple(ms) + tuple(ds)
                        eff = effective_counts(script, evil_roles)
                        if eff.get(TOWNSFOLK, 0) < 0 or eff.get(OUTSIDER, 0) < 0:
                            continue
                        if (types.get(TOWNSFOLK, 0) != eff.get(TOWNSFOLK, 0)
                                or types.get(OUTSIDER, 0) != eff.get(OUTSIDER, 0)):
                            continue
                        for perm in permutations(evil_roles):
                            role_of = {}
                            if specials:
                                for p in good:
                                    role_of[p] = specials[p][0] if p in specials else claimed[p]
                            else:
                                fi = 0
                                fri = 0
                                for p in good:
                                    if p in free_players:
                                        role_of[p] = free_roles[fri]
                                        fri += 1
                                    else:
                                        role_of[p] = fixed[fi]
                                        fi += 1
                            role_of.update(dict(zip(evil, perm)))
                            yield World(role_of, script)


# ---------------- 检查 ----------------

def non_demon_can_kill(world: World, facts: Facts, life, day: int, target: str) -> bool:
    """近似判断目标能否由非恶魔来源死亡（祖母连带用）。"""
    for role in ("刺客", "教父", "造谣者"):
        p = role_player(world, role)
        if p is not None and life.actual_before_night(p, day):
            return True
    if world.role_of.get(target) in ("修补匠", "赌徒"):
        return True
    for c in facts.claims:
        if (c.kind == "moonchild" and c.args[0] == target
                and world.team_of(c.by) == GOOD
                and not life.actual_before_day(c.by, day)):
            return True
    return False


def check_world(world: World, facts: Facts,
                final_evil: frozenset[str] | None = None) -> Solution | None:
    """把“某天变成某角色”的公开声明变成候选角色变化；原因由求解器另行验证。"""
    if final_evil is None:
        final_evil = facts.final_evil
    if facts.role_change_claims and not world.changes:
        changes: list[tuple[int, dict[str, str]]] = []
        for by, role, day in facts.role_change_claims:
            if world.team_of(by) == EVIL:
                continue
            changes.append((phase_index(day, True), {by: role}))
        if changes:
            # 多条角色变化只能由麻脸巫婆完成；理发师/舞蛇人/方古各自受限。
            if len(changes) > 1 and not world.has_role("麻脸巫婆"):
                return None
            changed = World(world.role_of, world.script, changes=tuple(changes))
            # 亡骨魔的毒只能从 -1 或 +1 中选一侧，不能同时毒两侧。
            for vig_side in (-1, 1):
                sol = _check_world(changed, facts, vig_side=vig_side, final_evil=final_evil)
                if sol is not None:
                    return sol
                # 心上人死亡：固定随机选一名玩家醉酒；逐个目标尝试。
                life = build_life(changed, facts)
                if life is not None:
                    sweetheart = next(
                        (p for p in facts.players
                         if changed.role(p, phase_index(3, True)).name == "心上人"),
                        None,
                    )
                    if sweetheart is not None:
                        death = actual_death_phase(life, sweetheart)
                        if death is not None:
                            for target in facts.players:
                                sol = _check_world(
                                    changed, facts, extra_drunk=target,
                                    drunk_from_phase=death, vig_side=vig_side,
                                    final_evil=final_evil,
                                )
                                if sol is not None:
                                    return sol
            return None
    if not world.changes and facts.ledger is not None:
        barber = next((p for p in facts.players if world.role_of[p] == "理发师"), None)
        if barber is not None:
            sol = _check_world(world, facts, final_evil=final_evil)
            if sol is not None:
                return sol
            life = build_life(world, facts)
            if life is None:
                return None
            death = actual_death_phase(life, barber)
            if death is None:
                return None
            swap_phase = death if death % 2 == 0 else death + 1
            alive = [q for q in facts.players
                     if life.appears_before_night(q, swap_phase // 2)]
            role_of_at = {
                q: world.role(q, swap_phase).name for q in facts.players
            }
            for change in barber_swap_changes(role_of_at, swap_phase, alive):
                changed = World(world.role_of, world.script, changes=(change,))
                sol = _check_world(changed, facts, final_evil=final_evil)
                if sol is not None:
                    return sol
            return None

        # 舞蛇人：每夜可以选择一名玩家；若目标是恶魔，交换角色与阵营
        sc = next((p for p in facts.players if world.role_of[p] == "舞蛇人"), None)
        if sc is not None:
            sol = _check_world(world, facts, final_evil=final_evil)
            if sol is not None:
                return sol
            life = build_life(world, facts)
            if life is None:
                return None
            for day in range(1, max_day(facts.ledger, facts) + 1):
                if not life.actual_before_night(sc, day):
                    continue
                demon = current_demon(world, facts, life,
                                      phase_index(day, True), include_phase=False)
                if demon is None or demon == sc:
                    continue
                mapping = {sc: world.role_of[demon], demon: "舞蛇人"}
                changed = World(
                    world.role_of, world.script,
                    changes=((phase_index(day, True), mapping),),
                    team_changes=((phase_index(day, True), {sc: EVIL, demon: GOOD}),),
                )
                sol = _check_world(changed, facts, final_evil=final_evil)
                if sol is not None:
                    return sol
            return None

        # 方古：首次杀死外来者时，外来者变成方古，旧方古死亡
        fg = next((p for p in facts.players if world.role_of[p] == "方古"), None)
        if fg is not None:
            sol = _check_world(world, facts, final_evil=final_evil)
            if sol is not None:
                return sol
            life = build_life(world, facts)
            if life is None:
                return None
            for day in range(1, max_day(facts.ledger, facts) + 1):
                if not life.actual_before_night(fg, day):
                    continue
                for target in facts.players:
                    if world.script.role(world.role_of[target]).type != OUTSIDER:
                        continue
                    if not life.actual_before_night(target, day):
                        continue
                    changed = World(
                        world.role_of, world.script,
                        changes=((phase_index(day, True), {target: "方古"}),),
                        team_changes=((phase_index(day, True), {target: EVIL}),),
                    )
                    sol = _check_world(changed, facts, final_evil=final_evil)
                    if sol is not None:
                        return sol
            return None

        # 麻脸巫婆：每夜选择一名玩家和一个“不在场”的角色，使其变成该角色
        ph = next((p for p in facts.players if world.role_of[p] == "麻脸巫婆"), None)
        if ph is not None:
            sol = _check_world(world, facts, final_evil=final_evil)
            if sol is not None:
                return sol
            life = build_life(world, facts)
            if life is None:
                return None
            for day in range(1, max_day(facts.ledger, facts) + 1):
                if not life.actual_before_night(ph, day):
                    continue
                phase = phase_index(day, True)
                in_play = world.at(phase).roles_in_play()
                for target in facts.players:
                    if not life.actual_before_night(target, day):
                        continue
                    for role in world.script.roles:
                        if role.name in in_play:
                            continue
                        change = pit_hag_change(phase, target, role.name)
                        changed = World(world.role_of, world.script, changes=(change,))
                        sol = _check_world(changed, facts, final_evil=final_evil)
                        if sol is not None:
                            return sol
            return None
    return _check_world(world, facts, final_evil=final_evil)


def _check_world(world: World, facts: Facts,
                 extra_drunk: str | None = None,
                 drunk_from_phase: int | None = None,
                 vig_side: int = 0,
                 final_evil: frozenset[str] | None = None) -> Solution | None:
    for q in facts.must_good:
        if world.team_of(q) != GOOD:
            return None
    # 1) 角色声明：善良玩家必须与真实角色一致；酒鬼的声明是“不在场的镇民假角色”
    claimed_roles: dict[str, str] = {}
    for c in facts.claims:
        if c.kind != "role":
            continue
        claimed_roles[c.by] = c.args[0]
        if final_evil is not None and c.by in final_evil:
            continue  # 最终邪恶的声明自由
        phase = phase_index(c.day, False)
        snap = world.at(phase)
        if snap.team_of(c.by) == EVIL:
            continue
        actual = snap.role_of[c.by]
        if actual == "酒鬼":
            fake = c.args[0]
            if not world.script.has(fake) or world.script.role(fake).type != TOWNSFOLK:
                return None
            if fake in snap.roles_in_play():
                return None
        elif actual == "疯子":
            fake = c.args[0]
            if not world.script.has(fake) or world.script.role(fake).type != DEMON:
                return None
            if fake in snap.roles_in_play():
                return None
        elif actual != c.args[0]:
            return None

    # 1.1) 镜像双子：只能出现在声明过“对立双子”的对子里。
    # 一对要么是一善良 + 一邪恶（邪恶方是镜像双子），要么是两个邪恶（此时没有镜像双子）。
    pairs: set[frozenset[str]] = set()
    for c in facts.claims:
        if c.kind == "twins":
            pairs.add(frozenset((c.by, c.args[0])))
    if pairs:
        twin_players = [q for q in facts.players if world.role_of.get(q) == "镜像双子"]
        for t in twin_players:
            if not any(t in pair for pair in pairs):
                return None
        for pair in pairs:
            members = tuple(pair)
            evil_twins = [q for q in members if world.role_of.get(q) == "镜像双子"]
            if evil_twins:
                t = evil_twins[0]
                partner = members[0] if members[1] == t else members[1]
                if world.team_of(t) != EVIL or world.team_of(partner) != GOOD:
                    return None
            elif any(world.team_of(q) != EVIL for q in members):
                return None

    # 1.2) 管家：自己投票时，必须有人在同一天也投票（主人）
    butler = next((q for q in facts.players if world.role_of.get(q) == "管家"), None)
    if butler is not None:
        for _day, voters in facts.votes.items():
            if butler in voters and not any(v != butler for v in voters):
                return None

    # 1.5) 生死账本：生命时间轴 / 夜晚死亡 / 处决 / 复活 / 胜负
    ledger = facts.ledger
    life = None
    if ledger is not None:
        if not ledger_valid(ledger, facts.players):
            return None
        life = build_life(world, facts)
        if life is None:
            return None
        if not validate_revivals(world, facts, life):
            return None
        if not deaths_ok(world, facts, life):
            return None
        for day in range(1, max_day(ledger, facts) + 1):
            if not execution_ok(world, facts, life, day):
                return None
        if not check_win(world, facts, life):
            return None
        if not check_triggers(world, facts):
            return None

        # 白天非处决死亡只能由猎手或女巫/哲学家-女巫解释
        if ledger.day_deaths:
            slayer_targets = {
                c.args[0] for c in facts.claims
                if c.kind == "slayer" and world.team_of(c.by) == GOOD
            }
            for day, deads in ledger.day_deaths.items():
                witch = next(
                    (q for q in facts.players
                     if world.role(q, phase_index(day, False)).name == "女巫"),
                    None,
                )
                if witch is None:
                    for c in facts.claims:
                        if c.kind != "philosopher" or world.team_of(c.by) == EVIL:
                            continue
                        if c.args[0] != "女巫":
                            continue
                        if world.role(c.by, phase_index(day, False)).name == "哲学家":
                            witch = c.by
                            break
                for q in deads:
                    if q in slayer_targets:
                        continue
                    if (witch is not None and life.actual_before_day(witch, day)
                            and q in facts.nominations.get(day, ())):
                        continue
                    return None

        # 祖母：孙子被恶魔杀 -> 祖母必须同夜死亡（除非存在非恶魔来源）
        for c in facts.claims:
            if c.kind != "grandmother":
                continue
            if world.team_of(c.by) == EVIL or world.role_of[c.by] != "祖母":
                continue
            target = c.args[0]
            for day, deads in ledger.night_deaths.items():
                if target not in deads:
                    continue
                if not life.actual_before_night(c.by, day):
                    continue
                if c.by in deads:
                    continue
                if non_demon_can_kill(world, facts, life, day, target):
                    continue
                return None
    # 1.6) 呆瓜/月之子：死亡宣布后的公开选择
    drunk_nights = minstrel_drunk_nights(world, facts, life) if life is not None else set()
    minstrel = next((q for q in facts.players if world.role_of[q] == "吟游诗人"), None)
    if ledger is not None:
        for c in facts.claims:
            if c.kind == "klutz":
                p = c.by
                if (final_evil is not None and p in final_evil) or world.team_of(p) == EVIL:
                    continue  # 最终邪恶/邪恶呆瓜的声明自由
                role_now = world.role(p, phase_index(c.day, False)).name
                learned_klutz = any(
                    c2.kind == "philosopher" and c2.by == p and c2.args[0] == "呆瓜"
                    for c2 in facts.claims
                )
                if role_now != "呆瓜" and not (
                    role_now == "哲学家" and learned_klutz
                ):
                    return None
                if life.appears_before_day(p, c.day):
                    return None  # 还没得知死讯
                target = c.args[0]
                if target not in facts.players or not life.appears_before_day(target, c.day):
                    return None  # 目标必须存活
            elif c.kind == "moonchild":
                p = c.by
                if world.team_of(p) == EVIL:
                    continue
                if world.role_of[p] != "月之子":
                    return None
                if life.appears_before_day(p, c.day):
                    return None  # 还没得知死讯
                target = c.args[0]
                if target not in facts.players or not life.appears_before_day(target, c.day):
                    return None  # 目标必须存活
                if world.team_of(target) == GOOD:
                    # 善良目标在下一夜必须死亡
                    if target not in ledger.night(c.day + 1):
                        return None

        # 猎手：每局一次公开射击；命中即白天死亡
        slayer_claims = [
            c for c in facts.claims
            if c.kind == "slayer" and world.team_of(c.by) == GOOD
            and not (final_evil is not None and c.by in final_evil)
        ]
        if len(slayer_claims) > 1:
            return None
        for c in slayer_claims:
            p = c.by
            if world.role_of[p] != "猎手":
                return None
            if not life.appears_before_day(p, c.day):
                return None
            target, hit = c.args
            if target not in facts.players or not life.appears_before_day(target, c.day):
                return None
            is_demon = world.script.role(world.role_of[target]).type == DEMON
            can_register_demon = any(
                world.script.role(r).type == DEMON
                for r in possible_roles(target, world)
            )
            if hit:
                if target not in ledger.day_death(c.day):
                    return None
                if not is_demon and not can_register_demon:
                    return None
            else:
                # 不建模“猎手被毒/醉导致射不中恶魔”
                if is_demon:
                    return None

        # 贞洁者：首次被提名，提名者是镇民 -> 提名者被处决
        virgin_claims = [
            c for c in facts.claims
            if c.kind == "virgin" and world.team_of(c.by) == GOOD
            and not (final_evil is not None and c.by in final_evil)
        ]
        if len(virgin_claims) > 1:
            return None
        for c in virgin_claims:
            p = c.by
            if world.role_of[p] != "贞洁者":
                return None
            if not life.appears_before_day(p, c.day):
                return None
            nominator = c.args[0]
            if nominator not in facts.players or not life.appears_before_day(nominator, c.day):
                return None
            if world.script.role(world.role_of[nominator]).type == TOWNSFOLK:
                ex = ledger.execution(c.day)
                if ex is None or ex[0] != nominator or not ex[1]:
                    return None

    # 2) 信息声明按天分组（选择/触发类单独处理）
    by_day: dict[int, list[Claim]] = {}
    for c in facts.claims:
        if c.kind in ("role", "twins", "klutz", "moonchild", "slayer",
                      "virgin", "philosopher"):
            continue
        # 公告员/卖花女孩：声明的是 D_i，实际在 N_{i+1} 获得信息。
        info_day = c.day + 1 if (
            facts.info_night_shift and c.kind in ("towncrier", "flowergirl")
        ) else c.day
        by_day.setdefault(info_day, []).append(c)

    # 哲学家获得的能力（用于把“信息类型”换成被选角色的信息类型）
    # 当前角色是哲学家即可，不按阵营过滤：中途变成哲学家的邪恶玩家也能用。
    philosopher_roles: dict[str, str] = {}
    philosopher_claims: list[tuple[str, str, int]] = []
    is_snv = world.script.has("诺-达鲺") or world.script.has("亡骨魔")
    for c in facts.claims:
        if c.kind != "philosopher":
            continue
        if world.role(c.by, phase_index(c.day, False)).name != "哲学家":
            continue
        chosen = c.args[0]
        if not world.script.has(chosen):
            continue
        chosen_role = world.script.role(chosen)
        if chosen_role.type not in (TOWNSFOLK, OUTSIDER):
            continue  # 哲学家只能学善良角色
        philosopher_roles[c.by] = chosen
        philosopher_claims.append((c.by, chosen, c.day))

    lo_total = 0
    hi_total = 0
    for day in sorted(by_day):
        actual_poisoned: set[str] = set()
        if ledger is None:
            budget = 1 if world.has_role("投毒者") else 0
            if world.has_role("水手"):
                budget += 1
            if world.has_role("旅店老板"):
                budget += 1
            if world.has_role("侍臣"):
                budget += 1
            if world.has_role("莽夫"):
                budget += 1
            if world.has_role("诺-达鲺"):
                budget += 2
        else:
            poisoner = next((q for q in facts.players if world.role_of[q] == "投毒者"), None)
            budget = 1 if poisoner is not None and life.actual_before_night(poisoner, day) else 0
            # 心上人：死亡后有一名玩家永久醉酒 -> 之后每天多一条可假信息
            sweetheart = next((q for q in facts.players if world.role_of[q] == "心上人"), None)
            if (sweetheart is not None
                    and not life.actual_before_night(sweetheart, day + 1)):
                budget += 1
            # 水手/旅店老板：当夜各让一名玩家醉酒/中毒
            sailor = next((q for q in facts.players if world.role_of[q] == "水手"), None)
            if sailor is not None and life.actual_before_night(sailor, day):
                budget += 1
            innkeeper = next((q for q in facts.players if world.role_of[q] == "旅店老板"), None)
            if innkeeper is not None and life.actual_before_night(innkeeper, day):
                budget += 1
            courtier = next((q for q in facts.players if world.role_of[q] == "侍臣"), None)
            if courtier is not None and life.actual_before_night(courtier, day):
                budget += 1
            goon = next((q for q in facts.players if world.role_of[q] == "莽夫"), None)
            if goon is not None and life.actual_before_night(goon, day):
                budget += 1
            specific = demon_poison_targets(world, facts, life, day, vig_side)
            # 毒位只看角色类型；但死亡玩家已失去能力，不再计入“能力失效”
            active_specific = {
                q for q in specific if life.actual_before_night(q, day)
            }
            # 哲学家学了“某角色”：如果该角色在场，该玩家醉酒（3 天/夜）。
            philosopher_drunk: set[str] = set()
            for _by, chosen, cday in philosopher_claims:
                if cday <= day <= cday + 2:
                    for q in facts.players:
                        if world.role(q, phase_index(day, False)).name == chosen:
                            philosopher_drunk.add(q)
            budget += len(active_specific) + len(philosopher_drunk)
            actual_poisoned = active_specific | philosopher_drunk
            if (extra_drunk is not None and drunk_from_phase is not None
                    and phase_index(day, True) >= drunk_from_phase):
                actual_poisoned.add(extra_drunk)

        forced_poison: set[str] = set()   # 声明为假，只能靠毒/醉
        maths: list[Claim] = []

        for c in by_day[day]:
            p = c.by
            if ((final_evil is not None and p in final_evil)
                    or (final_evil is None and world.team_of(p) == EVIL)):
                continue  # 邪恶/最终邪恶的声明自由
            if life is not None and not life.actual_before_night(p, day):
                # 该玩家在这一夜之前已经死了，不可能得到这条信息
                return None
            if c.kind in ("ravenkeeper", "sage"):
                # 死亡触发信息：必须真的在该夜死亡
                if ledger is None or p not in ledger.night(c.day):
                    return None
            snap = world.at(phase_index(day, True))
            role_name = snap.role(p).name

            # 自由信息：博学者/艺术家；疯狂：畸形秀演员或被洗脑师诅咒
            if c.kind in ("savant", "artist"):
                need = "博学者" if c.kind == "savant" else "艺术家"
                if role_name != need:
                    return None
                continue
            if c.kind == "madness":
                if role_name == "畸形秀演员":
                    continue
                if any(snap.role(q).name == "洗脑师" for q in facts.players):
                    continue
                return None

            if role_name == "哲学家":
                chosen = philosopher_roles.get(p)
                if chosen is None or INFO_KIND.get(chosen) != c.kind:
                    return None
            elif role_name in ("酒鬼", "疯子"):
                # 酒鬼/疯子以为自己是假角色；信息是编的，不约束世界
                fake = claimed_roles.get(p)
                if fake is None or INFO_KIND.get(fake) != c.kind:
                    return None
                continue
            elif c.day in drunk_nights and p != minstrel:
                # 吟游诗人醉酒日：除吟游诗人外，信息是编的
                if INFO_KIND.get(role_name) != c.kind:
                    return None
                continue
            elif INFO_KIND.get(role_name) != c.kind:
                # 善良玩家给出了自己角色说不出的信息
                return None
            if c.kind == "mathematician":
                maths.append(c)
                continue
            ev = evaluate_info(c, snap, facts, life)
            if ev.status == "impossible":
                return None
            if snap.has_role("涡流"):
                # 涡流：所有善良信息都是假的；真信息反而不可能
                if ev.status == "true":
                    return None
                continue
            if p in actual_poisoned and ev.status == "true":
                # 中毒/醉酒的信息真假随机：真信息不再被否决
                continue
            if ev.status == "false":
                if is_snv and ledger is not None and p not in actual_poisoned:
                    # 4/6/10 这类“信息为假”必须由本人被毒/醉解释，
                    # 不能拿别人的毒位预算抵账。
                    return None
                forced_poison.add(p)

        if is_snv and ledger is not None:
            lo = len(forced_poison)
            hi = len(actual_poisoned)
        else:
            if len(forced_poison) > budget:
                return None
            lo = len(forced_poison)
            hi = budget

        for c in maths:
            n = c.args[0]
            if not (lo <= n <= hi):
                return None

        lo_total += lo
        hi_total += hi

    if not fortuneteller_consistency(world, facts):
        return None

    return Solution(world, lo_total, hi_total)


# ---------------- 求解 ----------------

def solve(script: Script, facts: Facts) -> list[Solution]:
    if facts.timeline_mode:
        from .snv_solver import solve_timeline
        return [Solution(w, 0, 0) for w in solve_timeline(script, facts)]
    out: list[Solution] = []
    seen: set[tuple[tuple[str, str], ...]] = set()
    if facts.enumerate_final_teams:
        players = tuple(facts.players)
        k = script.counts.get(MINION, 0) + script.counts.get(DEMON, 0)
        for r in (k, k + 1):
            for combo in combinations(players, r):
                fell = frozenset(combo)
                for w in enumerate_worlds(script, facts, final_evil=fell):
                    s = check_world(w, facts, final_evil=fell)
                    if s is not None:
                        key = tuple(sorted(w.role_of.items()))
                        if key not in seen:
                            seen.add(key)
                            out.append(s)
        return out
    for w in enumerate_worlds(script, facts):
        s = check_world(w, facts)
        if s is not None:
            out.append(s)
    return out


def marginals(solutions: list[Solution], players: tuple[str, ...]) -> dict[str, float]:
    if not solutions:
        return {p: float("nan") for p in players}
    n = len(solutions)
    return {
        p: sum(1 for s in solutions if s.world.team_of(p) == EVIL) / n
        for p in players
    }


def role_assignments(solutions: list[Solution],
                     players: tuple[str, ...] | None = None) -> list[dict[str, str]]:
    """只输出初始角色分配；玩家可据此自行还原完整世界线。"""
    out: list[dict[str, str]] = []
    for s in solutions:
        roles = dict(s.world.role_of)
        if players is not None:
            roles = {p: roles[p] for p in players}
        out.append(roles)
    return out


def solve_roles(script: Script, facts: Facts) -> list[dict[str, str]]:
    """一步到位：求解并只返回所有自洽的初始角色分配。"""
    return role_assignments(solve(script, facts), facts.players)
