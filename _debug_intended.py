# -*- coding: utf-8 -*-
import linecache
import sys

sys.path.insert(0, r"D:\烃\BOTC\solver")

from _puzzle12 import make_script, make_facts
from botc_solver import EVIL, GOOD, World
from botc_solver.engine import _check_world
from botc_solver.death import phase_index

script = make_script()
facts = make_facts()

# 目标世界：1 初始女巫（恶），10 初始哲学家（善），11 理发师
# 11 在 N2 死亡 -> 1/10 交换：1 变哲学家（恶），10 变女巫（善）
world = World(
    {
        "1": "女巫", "2": "钟表匠", "3": "杂耍艺人",
        "4": "卖花女孩", "5": "艺术家", "6": "神谕者",
        "7": "镜像双子", "8": "呆瓜", "9": "诺-达鲺",
        "10": "哲学家", "11": "理发师", "12": "女裁缝",
    },
    script,
    changes=((phase_index(2, True), {"1": "哲学家", "10": "女巫"}),),
)
print("roles at phases:")
for day in (1, 2, 3, 4, 5):
    print(day, {p: world.role(p, phase_index(day, False)).name for p in facts.players})
print("teams:", {p: world.team_of(p) for p in facts.players})

lines = linecache.getlines(r"D:\烃\BOTC\solver\botc_solver\engine.py")


def tracer(frame, event, arg):
    if frame.f_code.co_name == "_check_world":
        if event == "return" and arg is None:
            ln = frame.f_lineno
            print("return None at line", ln, ":", lines[ln - 1].strip())
        return tracer
    return None


sys.settrace(tracer)
sol = _check_world(world, facts)
sys.settrace(None)
print("sol:", sol)
