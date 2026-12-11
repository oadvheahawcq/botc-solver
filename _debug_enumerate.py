# -*- coding: utf-8 -*-
import sys

sys.path.insert(0, r"D:\烃\BOTC\solver")

from _puzzle12 import make_script, make_facts
from botc_solver import World, check_world, enumerate_worlds, solve

script = make_script()
facts = make_facts()

initial = World(
    {
        "1": "女巫", "2": "钟表匠", "3": "杂耍艺人",
        "4": "卖花女孩", "5": "艺术家", "6": "神谕者",
        "7": "镜像双子", "8": "呆瓜", "9": "诺-达鲺",
        "10": "哲学家", "11": "理发师", "12": "女裁缝",
    },
    script,
)
print("check_world(initial):", check_world(initial, facts) is not None)

worlds = list(enumerate_worlds(script, facts))
print("enumerated worlds:", len(worlds))
target = initial
print("target in enumerated:", any(w.role_of == target.role_of for w in worlds))
for w in worlds:
    if w.role_of == target.role_of:
        print("target check:", check_world(w, facts) is not None)
        break

sols = solve(script, facts)
print("solve:", len(sols))
