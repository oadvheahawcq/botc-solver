"""BOTC 最小验证集：领域模型。

只保留验证五种机制所需的最小字段：
- 玩家、座位、存活
- 剧本角色与类型配额
- 声明（角色声明 / 信息声明）
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .role_changes import character_at, team_at

TOWNSFOLK = "镇民"
OUTSIDER = "外来者"
MINION = "爪牙"
DEMON = "恶魔"
GOOD = "善良"
EVIL = "邪恶"

GOOD_TYPES = frozenset({TOWNSFOLK, OUTSIDER})
EVIL_TYPES = frozenset({MINION, DEMON})


@dataclass(frozen=True)
class Role:
    name: str
    type: str

    @property
    def team(self) -> str:
        return EVIL if self.type in EVIL_TYPES else GOOD


@dataclass
class Script:
    roles: tuple[Role, ...]
    counts: dict[str, int]

    def role(self, name: str) -> Role:
        for r in self.roles:
            if r.name == name:
                return r
        raise KeyError(f"剧本中没有角色：{name}")

    def has(self, name: str) -> bool:
        return any(r.name == name for r in self.roles)

    def roles_of_type(self, type_: str) -> list[Role]:
        return [r for r in self.roles if r.type == type_]


@dataclass(frozen=True)
class Claim:
    by: str
    kind: str  # role | empath | washerwoman | mathematician
    day: int
    args: tuple

    def __str__(self) -> str:
        return f"{self.by}@{self.day}:{self.kind}{self.args}"


@dataclass
class DeathLedger:
    """公开死亡账本。

    - night_deaths: 第 i 夜死亡并被宣布的玩家（N_i）
    - executions:   第 i 天被处决的玩家 + 是否真的死亡（D_i）
    - revivals:     第 i 天黎明复活的玩家（D_i）

    缺省表示"该阶段没有记录"；在 D1 中视为没有死亡/没有处决。
    """

    night_deaths: dict[int, tuple[str, ...]] = field(default_factory=dict)
    executions: dict[int, tuple[str, bool]] = field(default_factory=dict)
    revivals: dict[int, tuple[str, ...]] = field(default_factory=dict)
    day_deaths: dict[int, tuple[str, ...]] = field(default_factory=dict)

    def night(self, day: int) -> tuple[str, ...]:
        return tuple(self.night_deaths.get(day, ()))

    def execution(self, day: int) -> tuple[str, bool] | None:
        return self.executions.get(day)

    def revival(self, day: int) -> tuple[str, ...]:
        return tuple(self.revivals.get(day, ()))

    def day_death(self, day: int) -> tuple[str, ...]:
        return tuple(self.day_deaths.get(day, ()))


@dataclass
class Facts:
    players: tuple[str, ...]
    seating: tuple[str, ...]
    claims: tuple[Claim, ...]
    alive: frozenset[str] | None = None
    ledger: DeathLedger | None = None
    votes: dict[int, tuple[str, ...]] = field(default_factory=dict)
    nominations: dict[int, tuple[str, ...]] = field(default_factory=dict)
    # 玩家自己视角里确定善良的人（例如“我”）
    must_good: tuple[str, ...] = ()
    # 公开“某天变成某角色”的声明（只有声明，不预设原因）
    role_change_claims: tuple[tuple[str, str, int], ...] = ()
    # 亡骨魔毒一侧：0=两侧，1=右手侧，-1=左手侧
    vigormortis_side: int = 0
    # 公告员/卖花女孩的声明日 D_i 在 N_{i+1} 才获得信息
    info_night_shift: bool = False
    # 最后一天的阵营决定声明可信度；为 None 时沿用旧行为
    final_evil: frozenset[str] | None = None
    # 求解时枚举“最终邪恶集合”，而不是只按初始阵营判断
    enumerate_final_teams: bool = False
    # 使用通用时间轴求解入口
    timeline_mode: bool = False
    # 已确认的全局状态（例如某玩家确实醉酒）；不是单局角色组合
    known_drunk: tuple[str, ...] = ()
    # 已确认的初始角色（来自玩家自己的最终公开信息）
    known_roles: tuple[tuple[str, str], ...] = ()
    # 允许恶魔“空刀”（选择死人/不产生死亡）
    allow_empty_demon: bool = False

    def __post_init__(self) -> None:
        if self.alive is None:
            self.alive = frozenset(self.players)
        if len(self.seating) != len(self.players) or set(self.seating) != set(self.players):
            raise ValueError("seating 必须恰好包含全部玩家且不重复")


@dataclass
class World:
    role_of: dict[str, str]
    script: Script
    # (phase, {player: new_role})，phase 之后该玩家变为新角色
    changes: tuple[tuple[int, dict[str, str]], ...] = ()
    # 阵营与角色分开：角色变化不改阵营；缺省按初始角色推导
    teams: dict[str, str] | None = None
    team_changes: tuple[tuple[int, dict[str, str]], ...] = ()

    def __post_init__(self) -> None:
        if self.teams is None:
            self.teams = {
                p: self.script.role(r).team for p, r in self.role_of.items()
            }

    def role(self, p: str, phase: int | None = None) -> Role:
        if phase is None:
            return self.script.role(self.role_of[p])
        return self.script.role(character_at(self.role_of, self.changes, p, phase))

    def team_of(self, p: str, phase: int | None = None) -> str:
        assert self.teams is not None
        return team_at(self.teams, self.team_changes, p, phase)

    def has_role(self, name: str, phase: int | None = None) -> bool:
        return any(self.role(p, phase).name == name for p in self.role_of)

    def roles_in_play(self, phase: int | None = None) -> frozenset[str]:
        return frozenset(self.role(p, phase).name for p in self.role_of)

    def at(self, phase: int) -> "World":
        """该阶段的静态快照，供声明/死亡求值直接使用。"""
        teams = {p: self.team_of(p, phase) for p in self.role_of}
        return World(
            {p: self.role(p, phase).name for p in self.role_of},
            self.script,
            teams=teams,
        )


# ---- 声明构造器（测试与 demo 用） ----

def role_claim(by: str, role: str, day: int = 1) -> Claim:
    return Claim(by, "role", day, (role,))


def empath_claim(by: str, n: int, day: int = 1) -> Claim:
    return Claim(by, "empath", day, (n,))


def washerwoman_claim(by: str, a: str, b: str, role: str, day: int = 1) -> Claim:
    return Claim(by, "washerwoman", day, (a, b, role))


def mathematician_claim(by: str, n: int, day: int = 1) -> Claim:
    return Claim(by, "mathematician", day, (n,))


def ravenkeeper_claim(by: str, target: str, role: str, day: int = 1) -> Claim:
    return Claim(by, "ravenkeeper", day, (target, role))


def sage_claim(by: str, a: str, b: str, day: int = 1) -> Claim:
    return Claim(by, "sage", day, (a, b))


def klutz_claim(by: str, target: str, day: int = 1) -> Claim:
    return Claim(by, "klutz", day, (target,))


def moonchild_claim(by: str, target: str, day: int = 1) -> Claim:
    return Claim(by, "moonchild", day, (target,))


def chef_claim(by: str, n: int, day: int = 1) -> Claim:
    return Claim(by, "chef", day, (n,))


def investigator_claim(by: str, a: str, b: str, role: str, day: int = 1) -> Claim:
    return Claim(by, "investigator", day, (a, b, role))


def librarian_claim(by: str, a: str | None = None, b: str | None = None,
                    role: str | None = None, day: int = 1) -> Claim:
    return Claim(by, "librarian", day, (a, b, role))


def fortuneteller_claim(by: str, a: str, b: str, yes: bool, day: int = 1) -> Claim:
    return Claim(by, "fortuneteller", day, (a, b, bool(yes)))


def undertaker_claim(by: str, role: str, day: int = 1) -> Claim:
    return Claim(by, "undertaker", day, (role,))


def slayer_claim(by: str, target: str, hit: bool, day: int = 1) -> Claim:
    return Claim(by, "slayer", day, (target, bool(hit)))


def virgin_nomination_claim(by: str, nominator: str, day: int = 1) -> Claim:
    return Claim(by, "virgin", day, (nominator,))


def seamstress_claim(by: str, a: str, b: str, same: bool, day: int = 1) -> Claim:
    return Claim(by, "seamstress", day, (a, b, bool(same)))


def clockmaker_claim(by: str, n: int, day: int = 1) -> Claim:
    return Claim(by, "clockmaker", day, (n,))


def oracle_claim(by: str, n: int, day: int = 1) -> Claim:
    return Claim(by, "oracle", day, (n,))


def grandmother_claim(by: str, target: str, role: str, day: int = 1) -> Claim:
    return Claim(by, "grandmother", day, (target, role))


def flowergirl_claim(by: str, voted: bool, day: int = 1) -> Claim:
    return Claim(by, "flowergirl", day, (bool(voted),))


def towncrier_claim(by: str, nominated: bool, day: int = 1) -> Claim:
    return Claim(by, "towncrier", day, (bool(nominated),))


def juggler_claim(by: str, guesses: tuple[tuple[str, str], ...], count: int,
                  day: int = 1) -> Claim:
    return Claim(by, "juggler", day, (tuple(guesses), count))


def dreamer_claim(by: str, target: str, good_role: str, evil_role: str,
                  day: int = 1) -> Claim:
    return Claim(by, "dreamer", day, (target, good_role, evil_role))


def chambermaid_claim(by: str, a: str, b: str, n: int, day: int = 1) -> Claim:
    return Claim(by, "chambermaid", day, (a, b, n))


def savant_claim(by: str, text: str, day: int = 1) -> Claim:
    return Claim(by, "savant", day, (text,))


def artist_claim(by: str, text: str, day: int = 1) -> Claim:
    return Claim(by, "artist", day, (text,))


def madness_claim(by: str, role: str, day: int = 1) -> Claim:
    return Claim(by, "madness", day, (role,))


def philosopher_claim(by: str, role: str, day: int = 1) -> Claim:
    return Claim(by, "philosopher", day, (role,))


def snakecharmer_claim(by: str, choices: tuple[str, ...], day: int = 1) -> Claim:
    return Claim(by, "snakecharmer", day, (tuple(choices),))


def twins_claim(by: str, other: str, day: int = 1) -> Claim:
    """声明与另一名玩家是对立双子。"""
    return Claim(by, "twins", day, (other,))
