import sys
sys.path.insert(0, r"D:\烃\BOTC\solver")
from _puzzle12 import make_script, make_facts
from botc_solver import World, check_world
script = make_script()
facts = make_facts()
initial = World(
    {"1": "女巫", "2": "钟表匠", "3": "杂耍艺人", "4": "卖花女孩",
     "5": "艺术家", "6": "神谕者", "7": "镜像双子", "8": "呆瓜",
     "9": "诺-达鲺", "10": "哲学家", "11": "理发师", "12": "女裁缝"},
    script,
)
sol = check_world(initial, facts)
print("check_world(initial):", sol is not None)
if sol:
    print({p: sol.world.role_of[p] for p in facts.players})
