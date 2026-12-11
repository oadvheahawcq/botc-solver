# -*- coding: utf-8 -*-
import sys

sys.path.insert(0, r"D:\烃\BOTC\solver")

from _puzzle12 import make_script, make_facts
from botc_solver import World
from botc_solver.engine import _check_world
from botc_solver.death import (
    actual_death_phase, build_life, phase_index,
)
from botc_solver.role_changes import barber_swap_changes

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
barber = next((p for p in facts.players if initial.role_of[p] == "理发师"), None)
print("barber", barber)
life = build_life(initial, facts)
print("life", life.transitions if life else None)
death = actual_death_phase(life, barber)
print("death", death)
swap_phase = death if death % 2 == 0 else death + 1
print("swap_phase", swap_phase)
alive = [q for q in facts.players if life.appears_before_night(q, swap_phase)]
print("alive", alive)
role_of_at = {q: initial.role(q, swap_phase).name for q in facts.players}
print("role_of_at", role_of_at)
changes = barber_swap_changes(role_of_at, swap_phase, alive)
print("changes", len(changes))
for ch in changes:
    d = dict(ch.mapping)
    changed = World(initial.role_of, script, changes=(ch,))
    sol = _check_world(changed, facts)
    if {"1", "10"} <= set(d) or sol is not None:
        print("change", ch.mapping, "sol", sol is not None)
print("_check_world(initial)", _check_world(initial, facts))
