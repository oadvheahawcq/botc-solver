"""生死模型 D1+D2+D3：账本 + 夜杀来源 + 处决 + 保护 + 复活 + 假死 + 胜负。

D1：小恶魔 + 士兵/僧侣/镇长。
D2：额外击杀（刺客/教父/造谣者）+ 沙巴洛斯双杀。
D3a：珀的 0/1/3 刀蓄力。
D3b：普卡的延迟死亡。
D3c：教授复活（Life 时间轴）。
D3d：僵怖假死（actual / appears 分离）。
D3e：死亡触发（守鸦人/贤者/圣徒/呆瓜）。
D3f：月之子（死亡触发额外死亡）、心上人（死亡触发醉酒预算）。

只做"存在一条自洽世界线"的判定，不枚举死因；输出仍然只是初始角色。

时间轴用整数编码：
    N1 = 2, D1 = 3, N2 = 4, D2 = 5, ...
"""
from __future__ import annotations

from dataclasses import dataclass

from .model import DEMON, EVIL, GOOD, MINION, OUTSIDER, TOWNSFOLK, DeathLedger, Facts, World

# ---- 时间轴 ----


def phase_index(day: int, night: bool) -> int:
    return 2 * day if night else 2 * day + 1


def max_day(ledger: DeathLedger, facts: Facts) -> int:
    days = (set(ledger.night_deaths) | set(ledger.executions)
            | set(ledger.revivals) | set(ledger.day_deaths))
    days |= {c.day for c in facts.claims if c.kind != "role"}
    return max(days, default=1)


def max_phase(ledger: DeathLedger, facts: Facts) -> int:
    """最后一个"记录阶段"：事件的最大阶段；信息声明会把时间推到对应白天。"""
    phases = [phase_index(day, True) for day in ledger.night_deaths]
    phases += [phase_index(day, False) for day in ledger.executions]
    phases += [phase_index(day, False) for day in ledger.revivals]
    phases += [phase_index(day, False) for day in ledger.day_deaths]
    phases += [phase_index(c.day, False) for c in facts.claims if c.kind != "role"]
    return max(phases, default=phase_index(1, False))


def ledger_valid(ledger: DeathLedger, players: tuple[str, ...]) -> bool:
    known = set(players)
    for deaths in ledger.night_deaths.values():
        if any(p not in known for p in deaths):
            return False
    for p, _died in ledger.executions.values():
        if p not in known:
            return False
    for ps in ledger.revivals.values():
        if any(p not in known for p in ps):
            return False
    for ps in ledger.day_deaths.values():
        if any(p not in known for p in ps):
            return False
    return True


# ---- 生命时间轴 ----


@dataclass
class Life:
    """每个玩家的 (阶段, 真存活, 被当作存活) 转移表。"""

    transitions: dict[str, list[tuple[int, bool, bool]]]

    def _state_before(self, player: str, phase: int) -> tuple[bool, bool]:
        actual = appears = True
        for t, a, ap in self.transitions.get(player, ()):
            if t < phase:
                actual, appears = a, ap
            else:
                break
        return actual, appears

    def _state_after(self, player: str, phase: int) -> tuple[bool, bool]:
        actual = appears = True
        for t, a, ap in self.transitions.get(player, ()):
            if t <= phase:
                actual, appears = a, ap
            else:
                break
        return actual, appears

    def actual_before_night(self, player: str, day: int) -> bool:
        """第 day 夜开始时是否真的活着（当夜死亡仍算活着）。"""
        return self._state_before(player, phase_index(day, True))[0]

    def appears_before_night(self, player: str, day: int) -> bool:
        return self._state_before(player, phase_index(day, True))[1]

    def actual_before_day(self, player: str, day: int) -> bool:
        """第 day 天开始时是否真的活着（当天被处决仍算活着）。"""
        return self._state_before(player, phase_index(day, False))[0]

    def appears_before_day(self, player: str, day: int) -> bool:
        return self._state_before(player, phase_index(day, False))[1]

    def actual_after(self, player: str, idx: int) -> bool:
        return self._state_after(player, idx)[0]

    def appears_after(self, player: str, idx: int) -> bool:
        return self._state_after(player, idx)[1]

    def count_appears_after(self, players: tuple[str, ...], idx: int) -> int:
        return sum(1 for p in players if self.appears_after(p, idx))


def build_life(world: World, facts: Facts) -> Life | None:
    """从账本构造生命时间轴。

    - 夜晚死亡：N_i；处决死亡：D_i
    - 复活：D_i（黎明），先于当天处决结算
    - 僵怖：第一次死亡是假死（真活着、被当作死亡），第二次才是真死
    - 同一玩家在两次真死之间必须有复活，否则非法
    """
    ledger = facts.ledger
    if ledger is None:
        return Life({})

    events: dict[str, list[tuple[int, int, bool]]] = {}
    for day, deaths in ledger.night_deaths.items():
        for p in deaths:
            events.setdefault(p, []).append((phase_index(day, True), 1, False))
    for day, (p, died) in ledger.executions.items():
        if died:
            events.setdefault(p, []).append((phase_index(day, False), 1, False))
    for day, players in ledger.revivals.items():
        for p in players:
            events.setdefault(p, []).append((phase_index(day, False), 0, True))
    for day, players in ledger.day_deaths.items():
        for p in players:
            events.setdefault(p, []).append((phase_index(day, False), 1, False))

    transitions: dict[str, list[tuple[int, bool, bool]]] = {}
    for p, evs in events.items():
        evs.sort()
        actual = appears = True
        fake_used = False
        trans: list[tuple[int, bool, bool]] = []
        for _phase, _order, is_revival in evs:
            if is_revival:  # 复活
                if not actual:
                    actual = appears = True
                else:
                    return None  # 复活一个活人（包括假死僵怖）
            else:  # 死亡
                if world.role_of[p] == "僵怖" and not fake_used:
                    if not actual:
                        return None
                    # 首次死亡：假死
                    appears = False
                    fake_used = True
                else:
                    if not actual:
                        return None  # 没有复活就连死两次
                    actual = appears = False
            trans.append((_phase, actual, appears))
        transitions[p] = trans
    return Life(transitions)


def validate_revivals(world: World, facts: Facts, life: Life) -> bool:
    """教授复活：一次、教授在场且当夜活着、目标已（真）死且是镇民。"""
    ledger = facts.ledger
    assert ledger is not None
    revivals = [(day, p) for day, ps in ledger.revivals.items() for p in ps]
    if len(revivals) > 1:
        return False
    professor = role_player(world, "教授")
    for day, p in revivals:
        if professor is None:
            return False
        if not life.actual_before_night(professor, day):
            return False
        if world.script.role(world.role_of[p]).type != TOWNSFOLK:
            return False
        # 复活前必须真的死了（假死僵怖不算）
        if life.actual_before_day(p, day):
            return False
    return True


# ---- 夜晚死亡来源 ----


def role_player(world: World, role: str, phase: int | None = None) -> str | None:
    for p in world.role_of:
        if world.role(p, phase).name == role:
            return p
    return None


def actual_death_phase(life: Life, player: str) -> int | None:
    for phase, actual, _appears in life.transitions.get(player, ()):
        if not actual:
            return phase
    return None


def scarlet_succession(world: World, facts: Facts, life: Life):
    """红唇女郎：恶魔真的死亡且死后仍有 4 人存活 -> 她变成恶魔。"""
    sw = role_player(world, "红唇女郎")
    if sw is None:
        return None
    demons = [p for p in facts.players
              if world.script.role(world.role_of[p]).type == DEMON]
    if len(demons) != 1:
        return None
    old = demons[0]
    death = actual_death_phase(life, old)
    if death is None:
        return None
    if not life.actual_after(sw, death):
        return None
    if life.count_appears_after(facts.players, death) < 4:
        return None
    return old, sw, death


def minstrel_drunk_nights(world: World, facts: Facts, life: Life) -> set[int]:
    """吟游诗人：爪牙被处决并死亡后，下一夜/下一白天全员醉酒（除吟游诗人）。"""
    m = role_player(world, "吟游诗人")
    if m is None or facts.ledger is None:
        return set()
    out: set[int] = set()
    for day, (p, died) in facts.ledger.executions.items():
        if not died:
            continue
        if world.script.role(world.role(p, phase_index(day, False)).name).type != MINION:
            continue
        if not life.actual_before_day(m, day):
            continue
        out.add(day + 1)
    return out


def mastermind_extra(world: World, facts: Facts, life: Life):
    """主谋：恶魔被处决后，若主谋还活着，游戏再加时一晚一白天。"""
    mm = role_player(world, "主谋")
    if mm is None:
        return None
    demons = [p for p in facts.players
              if world.script.role(world.role_of[p]).type == DEMON]
    if len(demons) != 1:
        return None
    old = demons[0]
    death = actual_death_phase(life, old)
    if death is None or death % 2 == 0:
        return None  # 不是白天处决
    day = (death - 1) // 2
    ex = facts.ledger.execution(day) if facts.ledger is not None else None
    if ex is None or ex[0] != old or not ex[1]:
        return None
    if not life.actual_after(mm, phase_index(day, False)):
        return None
    return phase_index(day + 1, False), day  # 加时结束于 D_{day+1}


def current_demon(world: World, facts: Facts, life: Life, phase: int,
                  include_phase: bool = True) -> str | None:
    initial = [p for p in facts.players
               if world.script.role(world.role_of[p]).type == DEMON]
    if len(initial) != 1:
        return None
    old = initial[0]
    at = [p for p in facts.players if world.role(p, phase).type == DEMON]
    if old not in at:
        # 角色变化把恶魔角色换走了（例如舞蛇人换位）
        return at[0] if len(at) == 1 else None
    # 方古传位后，旧方古仍保留“方古”角色但已死；优先取还活着的另一个恶魔
    others = [p for p in at if p != old and life.actual_after(p, phase)]
    if others:
        return others[0]
    succession = scarlet_succession(world, facts, life)
    if succession is not None:
        _old, sw, death = succession
        if phase > death or (include_phase and phase == death):
            return sw
    return old


def demon_kills(world: World, facts: Facts, day: int) -> int:
    """默认恶魔刀数：小恶魔 1；沙巴洛斯 2；普卡 N1 不杀、之后 1；僵怖白天有人死就不攻击。

    珀的刀数由 po_sequences 覆盖，不走这里。
    """
    for p, r in world.at(phase_index(day, True)).role_of.items():
        if world.script.role(r).type == DEMON:
            if r == "沙巴洛斯":
                return 2
            if r == "普卡":
                return 0 if day == 1 else 1
            if r == "僵怖":
                if day == 1:
                    return 0
                ex = facts.ledger.execution(day - 1)
                return 0 if ex is not None and ex[1] else 1
            return 1
    return 0


def po_sequences(nights: int):
    """珀的刀数序列。

    - N1 不行动，刀数 0，且不算"没有选择"
    - 前一夜没有选择（0 刀）-> 本夜必须 3 刀
    - 否则本夜可以 0 或 1 刀；选 0 会让下一夜变成 3 刀
    """
    def rec(day: int, prev_zero: bool, caps: dict[int, int]):
        if day > nights:
            yield dict(caps)
            return
        if day == 1:
            caps[1] = 0
            yield from rec(2, False, caps)
        elif prev_zero:
            caps[day] = 3
            yield from rec(day + 1, False, caps)
        else:
            for c in (0, 1):
                caps[day] = c
                yield from rec(day + 1, c == 0, caps)

    yield from rec(1, False, {})


def block_capacity(world: World, facts: Facts, life: Life, day: int, deaths: set[str]) -> int:
    """能挡下多少次恶魔击杀。"""
    cap = 0
    snap = world.at(phase_index(day, True))
    any_dead = any(not life.appears_before_night(q, day) for q in facts.players)
    for p in facts.players:
        if not life.appears_before_night(p, day):
            continue
        role = snap.role_of[p]
        if role == "士兵" and p not in deaths:
            cap += 1
        elif role == "僧侣":
            cap += 1
        elif role == "镇长" and p not in deaths and any_dead:
            cap += 1
        elif role == "驱魔人":
            # 驱魔人可以让恶魔当夜不行动
            cap += 1
        elif role == "旅店老板":
            # 保护一名玩家
            cap += 1
        elif role == "茶艺师":
            nb = _neighbors(facts, life, day, p)
            if len(nb) == 2 and all(snap.team_of(q) == GOOD for q in nb):
                cap += 1
        elif role == "弄臣" and p not in deaths:
            cap += 1

    # 普卡：前一夜的目标如果在今夜之前已经死亡，延迟死亡就落空
    if role_player(world, "普卡", phase_index(day, True)) is not None and day > 1:
        if any(
            life.appears_before_night(q, day - 1) and not life.appears_before_night(q, day)
            for q in facts.players
        ):
            cap += 1
    return cap


def _neighbors(facts: Facts, life: Life, day: int, p: str) -> list[str]:
    n = len(facts.seating)
    idx = facts.seating.index(p)
    out: list[str] = []
    for step in (-1, 1):
        for k in range(1, n):
            q = facts.seating[(idx + step * k) % n]
            if q == p:
                continue
            if life.appears_before_night(q, day):
                out.append(q)
                break
    return list(dict.fromkeys(out))


def _nearest_townsfolk(world: World, facts: Facts, life: Life, day: int,
                       idx: int, direction: int) -> str | None:
    """从 idx 向外走：只看角色类型；非镇民顺延，直到碰到第一个镇民。

    毒位与生死无关，因此死亡玩家不停止，也不跳过；死亡玩家若仍是镇民，
    就仍然是这个方向的毒位。
    """
    seats = list(facts.seating)
    n = len(seats)
    for _ in range(n):
        q = seats[idx % n]
        if world.role(q, phase_index(day, True)).type == TOWNSFOLK:
            return q
        idx += direction
    return None


def demon_poison_targets(world: World, facts: Facts, life: Life, day: int,
                         vig_side: int = 0) -> set[str]:
    """诺-达鲺/亡骨魔的固定毒目标：左右各向外找第一个镇民（与生死无关）。"""
    targets: set[str] = set()
    seats = list(facts.seating)
    nd = role_player(world, "诺-达鲺", phase_index(day, True))
    if nd is not None and life.actual_before_night(nd, day):
        i = seats.index(nd)
        for direction in (-1, 1):
            q = _nearest_townsfolk(world, facts, life, day, i + direction, direction)
            if q is not None:
                targets.add(q)
    vig = role_player(world, "亡骨魔", phase_index(day, True))
    if vig is not None and life.actual_before_night(vig, day):
        dead_minions = [
            q for q in facts.players
            if world.role(q, phase_index(day, True)).type == MINION
            and not life.actual_before_night(q, day)
        ]
        for m in dead_minions:
            i = seats.index(m)
            directions = (-1, 1)
            if vig_side:
                directions = (vig_side,)
            for direction in directions:
                q = _nearest_townsfolk(world, facts, life, day, i + direction, direction)
                if q is not None:
                    targets.add(q)
    return targets


def outsider_executed(world: World, facts: Facts, day: int) -> bool:
    """第 day 天是否有外来者死于处决（教父的触发条件）。"""
    ledger = facts.ledger
    assert ledger is not None
    ex = ledger.execution(day)
    if ex is None:
        return False
    p, died = ex
    return died and world.script.role(world.role_of[p]).type == OUTSIDER


def night_ok(world: World, facts: Facts, life: Life, day: int,
             assassin_night: int | None = None,
             demon_capacity: int | None = None,
             forced_demon: set[str] | None = None,
             moonchild_target: str | None = None) -> bool:
    ledger = facts.ledger
    assert ledger is not None
    deaths = list(ledger.night(day))
    deaths_set = set(deaths)
    forced = forced_demon or set()

    demons = [p for p in facts.players if world.script.role(world.role_of[p]).type == DEMON]
    if len(demons) != 1:
        return False
    imp = current_demon(world, facts, life, phase_index(day, True), include_phase=False)
    extra = mastermind_extra(world, facts, life)
    mastermind_night = extra is not None and day == extra[1] + 1

    # 恶魔当夜必须能行动；主谋加时夜没有恶魔，但仍可能有其他夜间来源
    if mastermind_night:
        imp = None
        demon_capacity = 0
    elif imp is None:
        return False
    elif not life.actual_before_night(imp, day):
        # 恶魔已死但镜像双子还活着：游戏继续，只是没有恶魔刀
        twin = role_player(world, "镜像双子")
        if twin is not None and life.actual_before_night(twin, day):
            imp = None
            demon_capacity = 0
        else:
            return False

    # 每个死者在当夜开始时必须真的活着（假死僵怖仍可被杀）
    for d in deaths:
        if not life.actual_before_night(d, day):
            return False

    kills = demon_kills(world, facts, day) if demon_capacity is None else demon_capacity
    caps: dict[str, int] = {"demon": kills}

    if assassin_night == day:
        a = role_player(world, "刺客")
        if a is not None and life.actual_before_night(a, day):
            caps["assassin"] = 1

    gf = role_player(world, "教父")
    if gf is not None and life.actual_before_night(gf, day) and outsider_executed(world, facts, day - 1):
        caps["godfather"] = 1

    gossip = role_player(world, "造谣者")
    if gossip is not None and life.actual_before_night(gossip, day):
        caps["gossip"] = 1

    tinker = role_player(world, "修补匠")
    if tinker is not None and life.actual_before_night(tinker, day):
        caps["tinker"] = 1

    gambler = role_player(world, "赌徒")
    if gambler is not None and life.actual_before_night(gambler, day):
        caps["gambler"] = 1

    # 麻脸巫婆：若选择“已在场”的角色，目标死亡
    pit_hag = role_player(world, "麻脸巫婆")
    if pit_hag is not None and life.actual_before_night(pit_hag, day):
        caps["pit_hag"] = 1

    # 祖母：孙子当夜死亡时，祖母可以连带死亡（由 check_world 强制）
    gm = None
    for q in facts.players:
        if world.role_of[q] != "祖母":
            continue
        if not life.actual_before_night(q, day):
            continue
        if any(c.kind == "grandmother" and c.by == q and c.args[0] in deaths_set
               for c in facts.claims):
            gm = q
            break
    if gm is not None:
        caps["grandmother"] = 1

    if moonchild_target is not None:
        caps["moonchild"] = 1

    # 方古：首次杀外来者 -> 外来者变成方古，旧方古死亡（当夜无恶魔刀）
    fg_old = role_player(world, "方古")
    if fg_old is not None and fg_old in deaths_set:
        snap_fg = world.at(phase_index(day, True))
        targets = [p for p in facts.players
                   if p != fg_old and snap_fg.role_of[p] == "方古"]
        if targets:
            caps = {"fang_gu": 1}
            kills = 0
            demon_capacity = 0

    # 吟游诗人：爪牙被处决后的下一夜，除吟游诗人外全员醉酒
    if day in minstrel_drunk_nights(world, facts, life):
        kills = 0
        demon_capacity = 0
        caps = {}

    if sum(caps.values()) < len(deaths):
        return False

    poisoner = role_player(world, "投毒者")
    pukka = role_player(world, "普卡")

    def poisoner_ok(at_day: int) -> bool:
        return poisoner is not None and life.actual_before_night(poisoner, at_day)

    def allowed(source: str, d: str) -> bool:
        if source == "pit_hag":
            return True
        if source == "tinker":
            return d == tinker
        if source == "gambler":
            return d == gambler
        if source == "grandmother":
            return d == gm
        if source == "fang_gu":
            return d == fg_old
        if source == "moonchild":
            return d == moonchild_target
        if source != "demon":
            # 贤者的死者必须由恶魔造成
            if d in forced:
                return False
            return True
        # 恶魔不能杀自己（不建模自杀传位）
        if d == imp:
            return False
        # 普卡：当夜的死者必须是上一夜被下毒的人
        if pukka is not None:
            if day == 1:
                return False
            if not life.actual_before_night(pukka, day - 1):
                return False
            if not life.actual_before_night(d, day - 1):
                return False
            if world.role_of[d] == "士兵" and not poisoner_ok(day - 1):
                return False
            return True
        # 其他恶魔：士兵免疫，除非当夜被投毒者毒了
        if world.role_of[d] == "士兵":
            return poisoner_ok(day)
        return True

    used = {name: 0 for name in caps}

    def assign(i: int) -> bool:
        if i == len(deaths):
            blocked = kills - used.get("demon", 0)
            extra = 1 if (facts.allow_empty_demon and imp is not None) else 0
            return blocked <= block_capacity(world, facts, life, day, deaths_set) + extra
        d = deaths[i]
        for source in caps:
            if used[source] >= caps[source] or not allowed(source, d):
                continue
            used[source] += 1
            if assign(i + 1):
                return True
            used[source] -= 1
        return False

    return assign(0)


def deaths_ok(world: World, facts: Facts, life: Life) -> bool:
    """刺客每局只能一次：外层选一个夜晚作为唯一可用夜，其余夜晚禁用。

    珀：内层枚举 0/1/3 刀的合法序列。
    贤者：其死亡必须由恶魔造成。
    """
    ledger = facts.ledger
    assert ledger is not None
    days = list(range(1, max_day(ledger, facts) + 1))
    candidates: list[int | None] = [None]
    if role_player(world, "刺客") is not None:
        candidates += days

    forced: dict[int, set[str]] = {}
    for c in facts.claims:
        if (c.kind == "sage" and world.role_of[c.by] == "贤者"
                and world.team_of(c.by) == GOOD):
            forced.setdefault(c.day, set()).add(c.by)

    moonchild: dict[int, str] = {}
    for c in facts.claims:
        if (c.kind == "moonchild" and world.role_of[c.by] == "月之子"
                and world.team_of(c.by) == GOOD):
            target = c.args[0]
            if target in facts.players and world.team_of(target) == GOOD:
                moonchild[c.day + 1] = target

    if role_player(world, "珀") is not None:
        for assassin_night in candidates:
            for caps in po_sequences(len(days)):
                if all(night_ok(world, facts, life, d, assassin_night=assassin_night,
                                demon_capacity=caps[d],
                                forced_demon=forced.get(d, set()),
                                moonchild_target=moonchild.get(d)) for d in days):
                    return True
        return False

    for assassin_night in candidates:
        if all(night_ok(world, facts, life, d, assassin_night=assassin_night,
                        forced_demon=forced.get(d, set()),
                        moonchild_target=moonchild.get(d)) for d in days):
            return True
    return False


def execution_ok(world: World, facts: Facts, life: Life, day: int) -> bool:
    ledger = facts.ledger
    assert ledger is not None
    ex = ledger.execution(day)
    if ex is None:
        return True
    p, died = ex
    if not died:
        # 已死玩家可以被处决（无死亡）
        if not life.appears_before_day(p, day):
            return True
        # 活人处决却不死：魔鬼代言人 / 和平主义者
        da = role_player(world, "魔鬼代言人")
        if da is not None and life.appears_before_day(da, day):
            return True
        pac = role_player(world, "和平主义者")
        if (pac is not None and life.appears_before_day(pac, day)
                and world.team_of(p) == GOOD):
            return True
        fool = role_player(world, "弄臣")
        if (fool is not None and p == fool
                and life.appears_before_day(fool, day)):
            return True
        return False
    # 被处决者当天开始时必须被当作活着
    return life.appears_before_day(p, day)


# ---- 胜负 ----


def check_triggers(world: World, facts: Facts) -> bool:
    """圣徒/呆瓜：触发即结束，因此账本不能在触发之后继续。"""
    ledger = facts.ledger
    assert ledger is not None
    last = max_phase(ledger, facts)

    # 圣徒：死于处决 -> 游戏在该天结束
    for day, (p, died) in ledger.executions.items():
        if died and world.role_of[p] == "圣徒":
            if last > phase_index(day, False):
                return False

    # 呆瓜：得知死讯后指到邪恶 -> 阵营落败；游戏在该天结束
    for c in facts.claims:
        if c.kind != "klutz":
            continue
        p = c.by
        if world.team_of(p) != GOOD:
            continue
        learned_klutz = any(
            c2.kind == "philosopher" and c2.by == p and c2.args[0] == "呆瓜"
            for c2 in facts.claims
        )
        role_now = world.role(p, phase_index(c.day, False)).name
        if not (role_now == "呆瓜" or (role_now == "哲学家" and learned_klutz)):
            continue
        target = c.args[0]
        if target in facts.players and world.team_of(target) == EVIL:
            if last > phase_index(c.day, False):
                return False
    return True


def check_win(world: World, facts: Facts, life: Life) -> bool:
    """在最后一个记录阶段之前，不允许已经出现胜负（否则账本不该继续）。"""
    ledger = facts.ledger
    assert ledger is not None
    last = max_phase(ledger, facts)
    demons = [p for p in facts.players if world.script.role(world.role_of[p]).type == DEMON]
    evil_twin = role_player(world, "镜像双子")
    good_twin = None
    if evil_twin is not None:
        for c in facts.claims:
            if c.kind == "twins" and c.by == evil_twin:
                good_twin = c.args[0]
                break

    def good_twin_executed(idx: int) -> bool:
        if good_twin is None:
            return False
        for day, (p, died) in ledger.executions.items():
            if p == good_twin and died and idx >= phase_index(day, False):
                return True
        return False

    for idx in range(2, last):
        # 镜像双子：善良双子被“处决”且镜像双子仍活着，邪恶才胜。
        # 被恶魔杀死不算；镜像双子已死，能力也已失效。
        if (evil_twin is not None and good_twin is not None
                and world.team_of(good_twin) == GOOD
                and life.actual_after(evil_twin, idx)
                and good_twin_executed(idx)):
            return False
        # 善良胜：当前恶魔真的死亡（红唇女郎传位后看新恶魔）
        demon = current_demon(world, facts, life, idx, include_phase=True)
        extra = mastermind_extra(world, facts, life)
        if demon is None or not life.actual_after(demon, idx):
            # 主谋加时：从恶魔被处决到加时白天结束前，游戏都还没结束
            if extra is not None and idx <= extra[0]:
                continue
            # 镜像双子还活着：善良阵营无法获胜
            twin = role_player(world, "镜像双子")
            if twin is not None and life.actual_after(twin, idx):
                good_alive = any(
                    world.team_of(q, idx) == GOOD and life.actual_after(q, idx)
                    for q in facts.players
                )
                if good_alive:
                    continue
            return False
        # 邪恶胜：只剩两名"被当作存活"的玩家（假死僵怖不算）
        if life.count_appears_after(facts.players, idx) <= 2:
            return False
        # 镇长胜：白天结束、3 人存活、当天无人在处决中死亡
        if idx % 2 == 1:
            day = idx // 2
            if (ledger.execution(day) is None
                    and life.count_appears_after(facts.players, idx) == 3
                    and any(world.role_of[p] == "镇长" and life.appears_after(p, idx)
                            for p in facts.players)):
                return False
    return True
