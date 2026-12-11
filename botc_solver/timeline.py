# -*- coding: utf-8 -*-
"""通用时间轴模型：角色、阵营、能力分离。

这里只定义数据结构和查询，不包含任何单局玩家编号或单局角色组合。
具体求解器在这里之上枚举能力事件。
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .model import EVIL, GOOD, World
from .role_changes import character_at, team_at

# 角色卡自带的能力
INNATE_ABILITY = {
    "哲学家": "Philosopher",
    "舞蛇人": "SnakeCharmer",
    "理发师": "Barber",
    "方古": "FangGu",
    "洗脑师": "Cerenovus",
    "麻脸巫婆": "PitHag",
}


@dataclass
class PlayerState:
    character: str
    team: str
    abilities: set[str] = field(default_factory=set)
    poisoned: bool = False
    drunk: bool = False

    def can_use(self, ability: str) -> bool:
        return ability in self.abilities and not self.poisoned and not self.drunk


def initial_states(world: World) -> dict[str, PlayerState]:
    out: dict[str, PlayerState] = {}
    for p, r in world.role_of.items():
        ability = INNATE_ABILITY.get(r)
        out[p] = PlayerState(
            character=r,
            team=world.team_of(p),
            abilities={ability} if ability else set(),
        )
    return out


def ability_owner(states: dict[str, PlayerState], ability: str) -> list[str]:
    return [p for p, s in states.items() if ability in s.abilities]


def copy_states(states: dict[str, PlayerState]) -> dict[str, PlayerState]:
    return {
        p: PlayerState(
            s.character, s.team, set(s.abilities), s.poisoned, s.drunk
        )
        for p, s in states.items()
    }


def swap_character(
    states: dict[str, PlayerState], a: str, b: str, swap_team: bool = False
) -> None:
    sa, sb = states[a], states[b]
    sa.character, sb.character = sb.character, sa.character
    sa.abilities, sb.abilities = sb.abilities, sa.abilities
    if swap_team:
        sa.team, sb.team = sb.team, sa.team


def change_character(states: dict[str, PlayerState], p: str, character: str) -> None:
    s = states[p]
    s.character = character
    ability = INNATE_ABILITY.get(character)
    s.abilities = {ability} if ability else set()


def grant_ability(states: dict[str, PlayerState], p: str, ability: str) -> None:
    states[p].abilities.add(ability)


def state_at(
    world: World,
    states: dict[str, PlayerState],
    phase: int,
) -> dict[str, PlayerState]:
    """把初始状态和 world.changes/team_changes 合成到 phase。"""
    out = copy_states(states)
    for p in out:
        out[p].character = character_at(world.role_of, world.changes, p, phase)
        ability = INNATE_ABILITY.get(out[p].character)
        out[p].abilities = {ability} if ability else set()
        out[p].team = team_at(world.teams or {}, world.team_changes, p, phase)
    return out


def apply_philosopher(
    states: dict[str, PlayerState],
    philosopher: str,
    chosen_character: str,
) -> None:
    """哲学家获得 chosen_character 的能力；该角色当前拥有者醉酒。"""
    ability = INNATE_ABILITY.get(chosen_character)
    if ability is None:
        return
    states[philosopher].abilities.add(ability)
    for p, s in states.items():
        if p != philosopher and s.character == chosen_character:
            s.drunk = True


def apply_barber_swap(
    states: dict[str, PlayerState],
    a: str,
    b: str,
) -> None:
    """理发师死亡换位：只换角色/能力，不换阵营。"""
    swap_character(states, a, b, swap_team=False)


def apply_snake_charmer(
    states: dict[str, PlayerState],
    charmer: str,
    target: str,
) -> bool:
    """舞蛇人换位：若目标是当前恶魔，交换角色和阵营。"""
    if states[target].character not in ("方古", "诺-达鲺", "涡流", "亡骨魔"):
        return False
    swap_character(states, charmer, target, swap_team=True)
    return True


def apply_fang_gu(
    states: dict[str, PlayerState],
    fang_gu: str,
    target: str,
) -> bool:
    """方古传位：目标成方古，旧方古死亡。"""
    if states[target].character not in (
        "畸形秀演员", "心上人", "理发师", "呆瓜",
    ):
        return False
    change_character(states, target, "方古")
    states[target].team = EVIL
    states[fang_gu].team = EVIL
    return True


def final_evil(states: dict[str, PlayerState]) -> frozenset[str]:
    return frozenset(p for p, s in states.items() if s.team == EVIL)


def claim_is_trusted(states: dict[str, PlayerState], player: str) -> bool:
    """最后一天善良的玩家才必须说真话。"""
    return states[player].team == GOOD
