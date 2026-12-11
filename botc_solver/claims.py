"""声明求值：可生产性（聊爆）与真实性（含登记放行）。

返回值三值 + 代价：
- true       : 在某个登记选择下成立；cost=0 表示无需登记，cost=1 表示必须借登记
- false      : 无法成立，需要"借口"（被毒 / 被醉）
- impossible : 该角色根本说不出这句话（聊爆）；任何借口都救不了

"世界相关"的可生产性（如洗衣妇报的角色必须在场）也放在这里：
解析层只负责把文本变成 Claim 的形状，是否需要世界信息由求值器决定。
"""
from __future__ import annotations

from dataclasses import dataclass
from itertools import product

from .death import Life, phase_index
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
from .registration import registration_options


@dataclass
class ClaimEval:
    status: str  # "true" | "false" | "impossible"
    cost: int = 0
    detail: str = ""


INFO_KIND = {
    "共情者": "empath",
    "洗衣妇": "washerwoman",
    "数学家": "mathematician",
    "守鸦人": "ravenkeeper",
    "贤者": "sage",
    "厨师": "chef",
    "调查员": "investigator",
    "图书管理员": "librarian",
    "占卜师": "fortuneteller",
    "送葬者": "undertaker",
    "女裁缝": "seamstress",
    "钟表匠": "clockmaker",
    "神谕者": "oracle",
    "祖母": "grandmother",
    "卖花女孩": "flowergirl",
    "城镇公告员": "towncrier",
    "杂耍艺人": "juggler",
    "筑梦师": "dreamer",
    "侍女": "chambermaid",
}


# ---------------- 基础工具 ----------------

def neighbors(facts: Facts, p: str, day: int | None = None,
              life: Life | None = None) -> list[str]:
    """顺时针、逆时针各找最近的一名存活玩家；去重。

    有生命时间轴时，"存活"按第 day 夜开始时的状态算（当夜死亡仍算在场）。
    """
    n = len(facts.seating)
    idx = facts.seating.index(p)
    out: list[str] = []
    for step in (-1, 1):
        for k in range(1, n):
            q = facts.seating[(idx + step * k) % n]
            if q == p:
                continue
            if life is not None and day is not None:
                alive = life.appears_before_night(q, day)
            else:
                alive = q in facts.alive
            if alive:
                out.append(q)
                break
    return list(dict.fromkeys(out))


def possible_teams(p: str, world: World, phase: int | None = None) -> set[str]:
    role = world.role(p, phase)
    opts = registration_options(role, world.script)
    base = world.team_of(p, phase)
    return {base} | (set(opts["team"]) - {role.team})


def possible_roles(p: str, world: World, phase: int | None = None) -> set[str]:
    role = world.role(p, phase)
    opts = registration_options(role, world.script)
    return set(opts["roles"])


# ---------------- 共情者 ----------------

def evaluate_empath(claim: Claim, world: World, facts: Facts,
                    life: Life | None = None) -> ClaimEval:
    """每个夜晚：得知邻近两名存活玩家中邪恶玩家的数量。

    可生产性：数量必须在 0..邻座人数 之间（被毒也不能报 3）。
    真实性：实际数量；若邻座中有陌客/间谍，登记可让数量 ±1，代价 1。
    """
    p = claim.by
    n = claim.args[0]
    nb = neighbors(facts, p, claim.day, life)

    if not isinstance(n, int) or n < 0 or n > len(nb):
        return ClaimEval("impossible", detail=f"邻座 {len(nb)} 人，不可能报 {n}")

    actual = sum(1 for q in nb if world.team_of(q) == EVIL)

    achievable: set[int] = {0}
    for q in nb:
        achievable = {
            base + (1 if team == EVIL else 0)
            for base in achievable
            for team in possible_teams(q, world)
        }

    if n not in achievable:
        return ClaimEval("false", detail="不是任何登记组合能得到的数字")
    if n == actual:
        return ClaimEval("true", 0)
    return ClaimEval("true", 1, "需要借陌客/间谍的登记")


# ---------------- 洗衣妇 ----------------

def evaluate_washerwoman(claim: Claim, world: World, facts: Facts) -> ClaimEval:
    """首个夜晚：得知两名玩家和一个镇民角色，其中一人是该角色。

    可生产性（含世界相关部分）：
    - 两名玩家必须存在且不同
    - 角色必须是剧本里的镇民角色，且**在场**
    真实性：两人之一是它（或被登记成它）。
    """
    a, b, r = claim.args
    if a == b or a not in facts.players or b not in facts.players:
        return ClaimEval("impossible", detail="必须指两名不同的在场玩家")
    if not world.script.has(r) or world.script.role(r).type != TOWNSFOLK:
        return ClaimEval("impossible", detail=f"{r} 不是剧本中的镇民角色")
    if r not in world.roles_in_play():
        return ClaimEval("impossible", detail=f"{r} 不在场")

    possible = possible_roles(a, world) | possible_roles(b, world)
    if r not in possible:
        return ClaimEval("false", detail="两人都不可能被当作该角色")

    actual = world.role_of[a] == r or world.role_of[b] == r
    if actual:
        return ClaimEval("true", 0)
    return ClaimEval("true", 1, "需要借登记")


# ---------------- 首夜：两玩家 + 一个角色 ----------------

def evaluate_pair_role(claim: Claim, role_type: str, world: World, facts: Facts) -> ClaimEval:
    """洗衣妇/调查员/图书管理员共用：两名玩家之一是该类型角色。

    图书管理员可以用 (None, None, None) 表示"没有外来者"。
    """
    a, b, role = claim.args
    if a is None and b is None and role is None:
        has_outsider = any(
            world.script.role(world.role_of[p]).type == OUTSIDER for p in facts.players
        )
        return ClaimEval("true" if not has_outsider else "false")

    if a == b or a not in facts.players or b not in facts.players:
        return ClaimEval("impossible", detail="必须指两名不同的在场玩家")
    if not world.script.has(role) or world.script.role(role).type != role_type:
        return ClaimEval("impossible", detail=f"{role} 不是对应类型的角色")
    if role not in world.roles_in_play():
        return ClaimEval("impossible", detail=f"{role} 不在场")

    possible = possible_roles(a, world) | possible_roles(b, world)
    if role not in possible:
        return ClaimEval("false", detail="两人都不可能被当作该角色")

    actual = world.role_of[a] == role or world.role_of[b] == role
    if actual:
        return ClaimEval("true", 0)
    return ClaimEval("true", 1, "需要借登记")


def evaluate_investigator(claim: Claim, world: World, facts: Facts,
                          life: Life | None = None) -> ClaimEval:
    return evaluate_pair_role(claim, MINION, world, facts)


def evaluate_librarian(claim: Claim, world: World, facts: Facts,
                       life: Life | None = None) -> ClaimEval:
    return evaluate_pair_role(claim, OUTSIDER, world, facts)


# ---------------- 厨师 ----------------

def evaluate_chef(claim: Claim, world: World, facts: Facts,
                  life: Life | None = None) -> ClaimEval:
    """厨师：首个夜晚，得知邻座邪恶玩家有多少对。"""
    n = claim.args[0]
    size = len(facts.players)
    if not isinstance(n, int) or n < 0 or n > size:
        return ClaimEval("impossible", detail=f"人数 {size}，不可能报 {n} 对")

    actual = 0
    for i in range(size):
        a = facts.seating[i]
        b = facts.seating[(i + 1) % size]
        if world.team_of(a) == EVIL and world.team_of(b) == EVIL:
            actual += 1

    # 登记可以让某个玩家的有效阵营翻转；用圆环 DP 求可能的对数
    opts = [possible_teams(p, world) for p in facts.seating]
    possible: set[int] = set()
    for first in opts[0]:
        states = {(first, 0)}
        for i in range(1, size):
            nxt = set()
            for prev, cnt in states:
                for team in opts[i]:
                    add = 1 if prev == EVIL and team == EVIL else 0
                    nxt.add((team, cnt + add))
            states = nxt
        for prev, cnt in states:
            if prev == EVIL and first == EVIL:
                cnt += 1
            possible.add(cnt)

    if n == actual:
        return ClaimEval("true", 0)
    if n in possible:
        return ClaimEval("true", 1, "登记改变了邻座邪恶对")
    return ClaimEval("false", detail="任何登记组合都得不到这个对数")


# ---------------- 占卜师 / 送葬者 ----------------

def evaluate_fortuneteller(claim: Claim, world: World, facts: Facts,
                           life: Life | None = None) -> ClaimEval:
    a, b, yes = claim.args
    if a == b or a not in facts.players or b not in facts.players:
        return ClaimEval("impossible", detail="必须指两名不同的玩家")

    demons = [p for p in facts.players if world.script.role(world.role_of[p]).type == DEMON]
    if life is not None:
        phase = phase_index(claim.day, True)
        alive = [p for p in demons if life.actual_after(p, phase)]
        demons = alive or demons
    demon = demons[0] if demons else None
    in_pair = demon in (a, b)
    recluse = any(world.role_of[q] == "陌客" for q in (a, b))

    if yes:
        if in_pair:
            return ClaimEval("true", 0)
        if recluse:
            return ClaimEval("true", 1, "陌客被登记为恶魔")
        if any(world.team_of(q) == GOOD for q in (a, b)):
            return ClaimEval("true", 0, "可能是干扰项")
        return ClaimEval("false", detail="两人都不是恶魔，也没有善良的干扰项")
    if in_pair:
        return ClaimEval("false", detail="恶魔就在两人之中")
    return ClaimEval("true", 0)


def evaluate_undertaker(claim: Claim, world: World, facts: Facts,
                        life: Life | None = None) -> ClaimEval:
    role = claim.args[0]
    ledger = facts.ledger
    if ledger is None:
        return ClaimEval("impossible", detail="没有死亡账本")
    ex = ledger.execution(claim.day - 1)
    if ex is None:
        return ClaimEval("impossible", detail="前一天没有处决")
    p, _died = ex
    if not world.script.has(role):
        return ClaimEval("impossible", detail="角色不在剧本中")

    possible = possible_roles(p, world)
    if role not in possible:
        return ClaimEval("false", detail="被处决者不可能被当作该角色")
    if world.role_of[p] == role:
        return ClaimEval("true", 0)
    return ClaimEval("true", 1, "需要借登记")


def fortuneteller_consistency(world: World, facts: Facts) -> bool:
    """干扰项是固定的一个善良玩家；检查所有占卜师声明能否共享同一个干扰项。"""
    yes_pairs: list[set[str]] = []
    no_pairs: list[set[str]] = []

    for c in facts.claims:
        if c.kind != "fortuneteller":
            continue
        snap = world.at(phase_index(c.day, True))
        demons = [p for p in facts.players
                  if snap.script.role(snap.role_of[p]).type == DEMON]
        demon = demons[0] if demons else None
        p = c.by
        if snap.team_of(p) != GOOD or snap.role_of[p] != "占卜师":
            continue
        a, b, yes = c.args
        if a not in facts.players or b not in facts.players or a == b:
            continue
        if yes:
            if demon in (a, b):
                continue
            if any(snap.role_of[q] == "陌客" for q in (a, b)):
                continue
            if any(snap.team_of(q) == GOOD for q in (a, b)):
                yes_pairs.append({a, b})
        else:
            if demon in (a, b):
                continue
            no_pairs.append({a, b})

    good = [p for p in facts.players if world.team_of(p) == GOOD]
    if yes_pairs:
        inter = set.intersection(*yes_pairs)
        return any(p in good and not any(p in np for np in no_pairs) for p in inter)
    return any(not any(p in np for np in no_pairs) for p in good)


# ---------------- 梦殒春宵信息角色 ----------------

def evaluate_seamstress(claim: Claim, world: World, facts: Facts,
                        life: Life | None = None) -> ClaimEval:
    """女裁缝：每局一次，选除自己外两名玩家，得知他们是否同阵营。"""
    a, b, same = claim.args
    if a == b or a not in facts.players or b not in facts.players:
        return ClaimEval("impossible", detail="必须指两名不同的玩家")
    if a == claim.by or b == claim.by:
        return ClaimEval("impossible", detail="不能选择自己")

    actual = world.team_of(a) == world.team_of(b)
    if actual == same:
        return ClaimEval("true", 0)

    possible = {
        (ta == tb)
        for ta in possible_teams(a, world)
        for tb in possible_teams(b, world)
    }
    if same in possible:
        return ClaimEval("true", 1, "需要借登记")
    return ClaimEval("false", detail="无论登记如何，阵营关系都不对")


def evaluate_clockmaker(claim: Claim, world: World, facts: Facts,
                        life: Life | None = None) -> ClaimEval:
    """钟表匠：首个夜晚，得知恶魔与最近爪牙之间隔了几个玩家。"""
    n = claim.args[0]
    size = len(facts.players)
    if not isinstance(n, int) or n < 0 or n >= size:
        return ClaimEval("impossible", detail=f"人数 {size}，不可能报 {n}")

    demons = [p for p in facts.players
              if world.script.role(world.role_of[p]).type == DEMON]
    if len(demons) != 1:
        return ClaimEval("impossible")
    demon = demons[0]
    minions = [p for p in facts.players
               if world.script.role(world.role_of[p]).type == MINION]
    recluse = [p for p in facts.players if world.role_of[p] == "陌客"]
    if not minions:
        return ClaimEval("false", detail="场上没有爪牙")

    idx = {p: i for i, p in enumerate(facts.seating)}

    def steps(a: str, b: str) -> int:
        d = abs(idx[a] - idx[b])
        return min(d, size - d)

    actual = min(steps(demon, m) for m in minions)
    if n == actual:
        return ClaimEval("true", 0)

    # 陌客可登记为爪牙，可能把最近距离拉近
    if recluse and recluse[0] not in minions:
        via = min(steps(demon, m) for m in minions + recluse)
        if n == via:
            return ClaimEval("true", 1, "陌客被登记为爪牙")
    return ClaimEval("false", detail="距离不匹配")


def evaluate_oracle(claim: Claim, world: World, facts: Facts,
                    life: Life | None = None) -> ClaimEval:
    """神谕者：每个夜晚，得知有多少名死亡玩家是邪恶的。"""
    n = claim.args[0]
    size = len(facts.players)
    if not isinstance(n, int) or n < 0 or n > size:
        return ClaimEval("impossible")

    if life is not None:
        phase = phase_index(claim.day, True)
        dead = [q for q in facts.players if not life.actual_after(q, phase)]
    else:
        dead = [q for q in facts.players if q not in facts.alive]

    actual = sum(1 for q in dead if world.team_of(q) == EVIL)
    possible: set[int] = {0}
    for q in dead:
        possible = {
            c + (1 if t == EVIL else 0)
            for c in possible
            for t in possible_teams(q, world)
        }

    if n == actual:
        return ClaimEval("true", 0)
    if n in possible:
        return ClaimEval("true", 1, "登记改变了死亡邪恶数")
    return ClaimEval("false", detail="不可能的死亡邪恶数")


def evaluate_grandmother(claim: Claim, world: World, facts: Facts,
                         life: Life | None = None) -> ClaimEval:
    """祖母：首夜得知一名善良玩家及其角色（死亡连带暂未建模）。"""
    target, role = claim.args
    if target not in facts.players or not world.script.has(role):
        return ClaimEval("impossible", detail="目标或角色不在剧本中")
    if world.script.role(role).type not in (TOWNSFOLK, OUTSIDER):
        return ClaimEval("impossible", detail="祖母只能得知善良角色")

    possible = possible_roles(target, world)
    if role not in possible:
        return ClaimEval("false", detail="目标不可能被当作该角色")
    if world.role_of[target] == role and world.team_of(target) == GOOD:
        return ClaimEval("true", 0)
    return ClaimEval("true", 1, "需要借登记")


def evaluate_flowergirl(claim: Claim, world: World, facts: Facts,
                        life: Life | None = None) -> ClaimEval:
    """卖花女孩：今天恶魔是否投了票。"""
    voted = claim.args[0]
    demons = [p for p in facts.players
              if world.script.role(world.role_of[p]).type == DEMON]
    if life is not None:
        phase = phase_index(claim.day, True)
        alive = [p for p in demons if life.actual_after(p, phase)]
        demons = alive or demons
    if len(demons) != 1:
        return ClaimEval("impossible")
    demon = demons[0]
    actual = demon in facts.votes.get(claim.day, ())
    if actual == voted:
        return ClaimEval("true", 0)
    return ClaimEval("false", detail="恶魔的投票行为对不上")


def evaluate_towncrier(claim: Claim, world: World, facts: Facts,
                       life: Life | None = None) -> ClaimEval:
    """城镇公告员：今天是否有爪牙提名。"""
    nominated = claim.args[0]
    nominators = facts.nominations.get(claim.day, ())
    minions = [p for p in facts.players
               if world.script.role(world.role_of[p]).type == MINION]
    actual_yes = any(n in minions for n in nominators)

    def can_be_minion(p: str) -> bool:
        return any(world.script.role(r).type == MINION for r in possible_roles(p, world))

    def can_be_good(p: str) -> bool:
        actual = world.script.role(world.role_of[p]).type
        if actual in (TOWNSFOLK, OUTSIDER):
            return True
        return any(world.script.role(r).type in (TOWNSFOLK, OUTSIDER)
                   for r in possible_roles(p, world))

    if nominated:
        if actual_yes:
            return ClaimEval("true", 0)
        if any(can_be_minion(n) for n in nominators):
            return ClaimEval("true", 1, "借登记把提名者当作爪牙")
        return ClaimEval("false", detail="提名者中没有爪牙")

    # “没有爪牙提名”要求所有提名者都能被登记为非爪牙
    if not actual_yes:
        return ClaimEval("true", 0)
    if nominators and all(can_be_good(n) for n in nominators):
        return ClaimEval("true", 1, "借登记把爪牙提名者当作好人")
    return ClaimEval("false", detail="提名者中存在无法登记为好人的爪牙")


def evaluate_juggler(claim: Claim, world: World, facts: Facts,
                     life: Life | None = None) -> ClaimEval:
    """杂耍艺人：首日公开猜测角色，得知猜对几个。"""
    guesses, count = claim.args
    if not isinstance(count, int) or count < 0 or count > len(guesses):
        return ClaimEval("impossible")

    actual = 0
    possible: set[int] = {0}
    for p, r in guesses:
        if p not in facts.players or not world.script.has(r):
            return ClaimEval("impossible")
        actual_ok = world.role_of[p] == r
        if actual_ok:
            actual += 1
        opts = {actual_ok}
        if r in possible_roles(p, world):
            opts.add(True)
        possible = {c + (1 if o else 0) for c in possible for o in opts}

    if count == actual:
        return ClaimEval("true", 0)
    if count in possible:
        return ClaimEval("true", 1, "登记改变了猜对数")
    return ClaimEval("false", detail="猜对数不可能")


def evaluate_dreamer(claim: Claim, world: World, facts: Facts,
                     life: Life | None = None) -> ClaimEval:
    """筑梦师：选择一名玩家，得知一个善良角色和一个邪恶角色，其中一个是其真实角色。"""
    target, good_role, evil_role = claim.args
    if target == claim.by or target not in facts.players:
        return ClaimEval("impossible", detail="不能选择自己或场外玩家")
    if not world.script.has(good_role) or not world.script.has(evil_role):
        return ClaimEval("impossible", detail="角色不在剧本中")
    if world.script.role(good_role).type not in (TOWNSFOLK, OUTSIDER):
        return ClaimEval("impossible", detail="第一个角色必须是善良角色")
    if world.script.role(evil_role).type not in (MINION, DEMON):
        return ClaimEval("impossible", detail="第二个角色必须是邪恶角色")

    actual = world.role_of[target]
    if actual == good_role or actual == evil_role:
        return ClaimEval("true", 0)
    return ClaimEval("false", detail="两个角色都不是目标的真实角色")


# 侍女：近似“夜里因自身能力被唤醒”的角色集合
WAKE_NIGHT_ROLES = {
    "投毒者", "间谍", "小恶魔", "沙巴洛斯", "珀", "普卡", "僵怖",
    "刺客", "教父", "造谣者", "数学家", "占卜师", "送葬者", "共情者",
    "女裁缝", "神谕者", "水手", "驱魔人", "旅店老板", "赌徒", "侍臣",
    "筑梦师", "舞蛇人", "麻脸巫婆", "方古", "亡骨魔", "诺-达鲺", "涡流",
    "洗脑师", "女巫", "卖花女孩", "城镇公告员",
}
FIRST_NIGHT_ROLES = {"洗衣妇", "图书管理员", "调查员", "厨师", "钟表匠", "祖母", "杂耍艺人"}


def evaluate_chambermaid(claim: Claim, world: World, facts: Facts,
                         life: Life | None = None) -> ClaimEval:
    """侍女：两名存活玩家中，当夜因自身能力被唤醒的人数。"""
    a, b, n = claim.args
    if a == b or a not in facts.players or b not in facts.players:
        return ClaimEval("impossible", detail="必须指两名不同的玩家")
    if a == claim.by or b == claim.by:
        return ClaimEval("impossible", detail="不能选择自己")
    if not isinstance(n, int) or n < 0 or n > 2:
        return ClaimEval("impossible", detail="人数只能是 0/1/2")
    if life is not None:
        for q in (a, b):
            if not life.appears_before_night(q, claim.day):
                return ClaimEval("impossible", detail="只能选择存活玩家")

    count = 0
    for q in (a, b):
        role = world.role_of[q]
        if role in WAKE_NIGHT_ROLES:
            count += 1
        elif claim.day == 1 and role in FIRST_NIGHT_ROLES:
            count += 1
    if n == count:
        return ClaimEval("true", 0)
    return ClaimEval("false", detail=f"当夜应有 {count} 人被唤醒")


# ---------------- 死亡触发信息 ----------------

def evaluate_ravenkeeper(claim: Claim, world: World, facts: Facts,
                         life: Life | None = None) -> ClaimEval:
    """守鸦人：夜晚死亡后得知一名玩家的角色。"""
    target, role = claim.args
    if target not in facts.players or not world.script.has(role):
        return ClaimEval("impossible", detail="目标或角色不在剧本中")

    possible = possible_roles(target, world)
    if role not in possible:
        return ClaimEval("false", detail="目标不可能被当作该角色")
    if world.role_of[target] == role:
        return ClaimEval("true", 0)
    return ClaimEval("true", 1, "需要借登记")


def evaluate_sage(claim: Claim, world: World, facts: Facts,
                  life: Life | None = None) -> ClaimEval:
    """贤者：被恶魔杀死后得知两名玩家，其中一名是恶魔。"""
    a, b = claim.args
    if a == b or a not in facts.players or b not in facts.players:
        return ClaimEval("impossible", detail="必须指两名不同的玩家")
    demons = [p for p in facts.players if world.script.role(world.role_of[p]).type == DEMON]
    if life is not None:
        phase = phase_index(claim.day, True)
        alive = [p for p in demons if life.actual_after(p, phase)]
        demons = alive or demons
    if demons and demons[0] in (a, b):
        return ClaimEval("true", 0)
    return ClaimEval("false", detail="恶魔不在两人之中")


# ---------------- 分发 ----------------

def evaluate_info(claim: Claim, world: World, facts: Facts,
                  life: Life | None = None) -> ClaimEval:
    if claim.kind == "empath":
        return evaluate_empath(claim, world, facts, life)
    if claim.kind == "washerwoman":
        return evaluate_washerwoman(claim, world, facts)
    if claim.kind == "ravenkeeper":
        return evaluate_ravenkeeper(claim, world, facts, life)
    if claim.kind == "sage":
        return evaluate_sage(claim, world, facts, life)
    if claim.kind == "chef":
        return evaluate_chef(claim, world, facts, life)
    if claim.kind == "investigator":
        return evaluate_investigator(claim, world, facts, life)
    if claim.kind == "librarian":
        return evaluate_librarian(claim, world, facts, life)
    if claim.kind == "fortuneteller":
        return evaluate_fortuneteller(claim, world, facts, life)
    if claim.kind == "undertaker":
        return evaluate_undertaker(claim, world, facts, life)
    if claim.kind == "seamstress":
        return evaluate_seamstress(claim, world, facts, life)
    if claim.kind == "clockmaker":
        return evaluate_clockmaker(claim, world, facts, life)
    if claim.kind == "oracle":
        return evaluate_oracle(claim, world, facts, life)
    if claim.kind == "grandmother":
        return evaluate_grandmother(claim, world, facts, life)
    if claim.kind == "flowergirl":
        return evaluate_flowergirl(claim, world, facts, life)
    if claim.kind == "towncrier":
        return evaluate_towncrier(claim, world, facts, life)
    if claim.kind == "juggler":
        return evaluate_juggler(claim, world, facts, life)
    if claim.kind == "dreamer":
        return evaluate_dreamer(claim, world, facts, life)
    if claim.kind == "chambermaid":
        return evaluate_chambermaid(claim, world, facts, life)
    raise ValueError(f"不支持的信息声明类型：{claim.kind}")
