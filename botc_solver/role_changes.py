"""角色变化模块：只改角色，不改阵营（除非能力明确改阵营）。

支持两种输入格式：
- `CharacterChange(phase, mapping, source)`
- 兼容旧的 `(phase, {player: new_role})`
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CharacterChange:
    phase: int
    mapping: tuple[tuple[str, str], ...]
    source: str = ""

    def as_dict(self) -> dict[str, str]:
        return dict(self.mapping)


def unpack_change(change) -> tuple[int, dict[str, str], str]:
    if isinstance(change, CharacterChange):
        return change.phase, dict(change.mapping), change.source
    phase, mapping = change
    return int(phase), dict(mapping), ""


def character_at(base_role_of: dict[str, str], changes, player: str, phase: int) -> str:
    role = base_role_of[player]
    for change in changes:
        ch_phase, mapping, _source = unpack_change(change)
        if ch_phase <= phase:
            role = mapping.get(player, role)
    return role


def barber_swap_changes(role_of_at_phase: dict[str, str], phase: int,
                        alive: list[str]) -> list[CharacterChange]:
    """理发师死亡后，恶魔可交换两名存活玩家的角色。"""
    out: list[CharacterChange] = []
    for i, a in enumerate(alive):
        for b in alive[i + 1:]:
            out.append(CharacterChange(
                phase,
                ((a, role_of_at_phase[b]), (b, role_of_at_phase[a])),
                "理发师",
            ))
    return out


def pit_hag_change(phase: int, target: str, role: str) -> CharacterChange:
    """麻脸巫婆把目标改成不在场角色。"""
    return CharacterChange(phase, ((target, role),), "麻脸巫婆")


@dataclass(frozen=True)
class TeamChange:
    phase: int
    mapping: tuple[tuple[str, str], ...]
    source: str = ""


def unpack_team_change(change) -> tuple[int, dict[str, str], str]:
    if isinstance(change, TeamChange):
        return change.phase, dict(change.mapping), change.source
    phase, mapping = change
    return int(phase), dict(mapping), ""


def team_at(base_teams: dict[str, str], changes, player: str,
            phase: int | None) -> str:
    team = base_teams[player]
    if phase is None:
        return team
    for change in changes:
        ch_phase, mapping, _source = unpack_team_change(change)
        if ch_phase <= phase:
            team = mapping.get(player, team)
    return team
