"""D1 生死模型演示：只输出初始角色。

场景：
    5 人局（3 镇民 / 0 外来者 / 1 爪牙 / 1 恶魔）
    N1：p3 死亡
    所有玩家声明了角色；没有信息声明

运行：
    python demo_death.py
    python demo_death.py --out report.txt   # UTF-8 报告
"""
from __future__ import annotations

import contextlib
import sys

from botc_solver import (
    DEMON,
    MINION,
    OUTSIDER,
    TOWNSFOLK,
    DeathLedger,
    Facts,
    Role,
    Script,
    role_assignments,
    role_claim,
    solve,
)


def build():
    roles = (
        Role("共情者", TOWNSFOLK),
        Role("洗衣妇", TOWNSFOLK),
        Role("厨师", TOWNSFOLK),
        Role("士兵", TOWNSFOLK),
        Role("僧侣", TOWNSFOLK),
        Role("镇长", TOWNSFOLK),
        Role("陌客", OUTSIDER),
        Role("投毒者", MINION),
        Role("男爵", MINION),
        Role("小恶魔", DEMON),
    )
    script = Script(roles, {TOWNSFOLK: 3, OUTSIDER: 0, MINION: 1, DEMON: 1})
    players = ("p1", "p2", "p3", "p4", "p5")
    claims = (
        role_claim("p1", "共情者"),
        role_claim("p2", "洗衣妇"),
        role_claim("p3", "厨师"),
        role_claim("p4", "小恶魔"),
        role_claim("p5", "男爵"),
    )
    ledger = DeathLedger(night_deaths={1: ("p3",)})
    facts = Facts(players=players, seating=players, claims=claims, ledger=ledger)
    return script, facts


def _run() -> None:
    script, facts = build()
    sols = solve(script, facts)
    print("=" * 72)
    print("5 人局；N1 p3 死亡；所有人声明角色")
    print("=" * 72)
    print(f"自洽世界：{len(sols)} 个")
    for i, roles in enumerate(role_assignments(sols, facts.players), 1):
        body = "  ".join(f"{p}={r}" for p, r in roles.items())
        print(f"  #{i}: {body}")
    print()
    print("输出只有初始角色；拿到它之后，死因/保护/替死等世界线细节由玩家自行还原。")


def main() -> None:
    if len(sys.argv) >= 3 and sys.argv[1] == "--out":
        with open(sys.argv[2], "w", encoding="utf-8", newline="\n") as fh:
            with contextlib.redirect_stdout(fh):
                _run()
    else:
        _run()


if __name__ == "__main__":
    main()
