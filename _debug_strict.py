import linecache
import sys
sys.path.insert(0, r"D:\烃\BOTC\solver")
from _puzzle12 import make_script, make_facts
from botc_solver import World
from botc_solver.engine import _check_world
from botc_solver.death import phase_index
script = make_script(); facts = make_facts()
world = World(
    {"1": "女巫", "2": "钟表匠", "3": "杂耍艺人", "4": "卖花女孩",
     "5": "艺术家", "6": "神谕者", "7": "镜像双子", "8": "呆瓜",
     "9": "诺-达鲺", "10": "哲学家", "11": "理发师", "12": "女裁缝"},
    script,
    changes=((phase_index(2, True), {"1": "哲学家", "10": "女巫"}),),
)
lines = linecache.getlines(r"D:\烃\BOTC\solver\botc_solver\engine.py")
def tracer(frame, event, arg):
    if frame.f_code.co_name == "_check_world":
        if event == "return" and arg is None:
            ln = frame.f_lineno
            print("line", ln, ":", lines[ln-1].strip())
            if ln == 651:
                print("p", frame.f_locals.get("p"))
                print("actual", frame.f_locals.get("actual_poisoned"))
                print("claim", frame.f_locals.get("c"))
                print("ev", frame.f_locals.get("ev"))
        return tracer
    return None
sys.settrace(tracer)
sol = _check_world(world, facts)
sys.settrace(None)
print("sol", sol)
