"""最小验证集的演示：5 人局，共情者 + 洗衣妇 + 数学家。

运行：
    python demo.py
"""
from __future__ import annotations

import contextlib
import sys

from botc_solver import (
    DEMON,
    MINION,
    OUTSIDER,
    TOWNSFOLK,
    Facts,
    Role,
    Script,
    empath_claim,
    mathematician_claim,
    role_assignments,
    role_claim,
    solve,
)


def build():
    roles = (
        Role("共情者", TOWNSFOLK),
        Role("洗衣妇", TOWNSFOLK),
        Role("数学家", TOWNSFOLK),
        Role("厨师", TOWNSFOLK),
        Role("镇长", TOWNSFOLK),
        Role("陌客", OUTSIDER),
        Role("酒鬼", OUTSIDER),
        Role("投毒者", MINION),
        Role("间谍", MINION),
        Role("男爵", MINION),
        Role("小恶魔", DEMON),
    )
    script = Script(roles, {TOWNSFOLK: 3, OUTSIDER: 0, MINION: 1, DEMON: 1})
    players = ("p1", "p2", "p3", "p4", "p5")
    claims = (
        role_claim("p1", "共情者"),
        role_claim("p2", "洗衣妇"),
        role_claim("p3", "数学家"),
        role_claim("p4", "厨师"),
        role_claim("p5", "镇长"),
        empath_claim("p1", 1),
        mathematician_claim("p3", 0),
    )
    facts = Facts(players=players, seating=players, claims=claims)
    return script, facts


def _run() -> None:
    script, facts = build()
    sols = solve(script, facts)
    print("=" * 72)
    print("剧本：5 人局 / 3 镇民 / 0 外来者 / 1 爪牙 / 1 恶魔")
    print("声明：p1=共情者 报 1；p2=洗衣妇；p3=数学家 报 0；p4=厨师；p5=镇长")
    print("=" * 72)
    print(f"自洽世界：{len(sols)} 个")
    print()

    roles = role_assignments(sols, facts.players)
    print(f"前 10 个自洽世界的初始角色（共 {len(roles)} 个）：")
    for i, r in enumerate(roles[:10], 1):
        body = "  ".join(f"{p}={role}" for p, role in r.items())
        print(f"  #{i}: {body}")
    print()
    print("说明：共情者报 1，若邻座不是 1 个邪恶，只能由'被毒'解释；")
    print("      数学家报 0，只在没有登记/毒造成的 malfunction 时成立。")


def main() -> None:
    # demo.py --out report.txt 会把同一份输出以 UTF-8 写文件，
    # 避免 Windows 控制台代码页把中文显示成乱码。
    if len(sys.argv) >= 3 and sys.argv[1] == "--out":
        with open(sys.argv[2], "w", encoding="utf-8", newline="\n") as fh:
            with contextlib.redirect_stdout(fh):
                _run()
    else:
        _run()


if __name__ == "__main__":
    main()
