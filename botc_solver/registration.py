"""登记（register）：陌客与间谍的"单向放行"范围。

关键点：放行是**单向**的。
- 陌客（善/外来者）：可被当作 邪恶 / 爪牙 / 恶魔；**不能**被当作镇民。
- 间谍（恶/爪牙）：可被当作 善良 / 镇民 / 外来者；**不能**被当作恶魔。
"""
from __future__ import annotations

from .model import (
    DEMON,
    EVIL,
    EVIL_TYPES,
    GOOD,
    GOOD_TYPES,
    MINION,
    OUTSIDER,
    TOWNSFOLK,
    Role,
    Script,
)


def registration_options(role: Role, script: Script) -> dict[str, set[str]]:
    """返回该角色在判定时可能被当作的 {team, type, roles}，含真实值。"""
    opts: dict[str, set[str]] = {
        "team": {role.team},
        "type": {role.type},
        "roles": {role.name},
    }
    if role.name == "陌客":
        opts["team"].add(EVIL)
        opts["type"] |= {MINION, DEMON}
        opts["roles"] |= {r.name for r in script.roles if r.type in EVIL_TYPES}
    elif role.name == "间谍":
        opts["team"].add(GOOD)
        opts["type"] |= {TOWNSFOLK, OUTSIDER}
        opts["roles"] |= {r.name for r in script.roles if r.type in GOOD_TYPES}
    return opts


def can_register_as(role: Role, script: Script, *, target_role: str | None = None,
                    target_team: str | None = None, target_type: str | None = None) -> bool:
    """单项判定：该角色能否被当作给定的角色 / 阵营 / 类型。"""
    opts = registration_options(role, script)
    if target_role is not None and target_role not in opts["roles"]:
        return False
    if target_team is not None and target_team not in opts["team"]:
        return False
    if target_type is not None and target_type not in opts["type"]:
        return False
    return True
