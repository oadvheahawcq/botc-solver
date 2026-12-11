from pathlib import Path
import re

p = Path(r"D:\烃\BOTC\solver\botc_solver\snv_solver.py")
s = p.read_text(encoding="utf-8")
s = s.replace('    print("DBG-SOLVE-TIMELINE k", k, "players", facts.players)\n', '')
s = s.replace('        print("DBG-R", r)\n', '')
s = re.sub(r'\n *if dbg:\n *print\([^\n]*\)\n', '\n', s)
s = s.replace('                dbg = world.role_of == target_world\n', '')
s = s.replace('                if dbg:\n                    print("TARGET world final", target_evil)\n', '')
p.write_text(s, encoding="utf-8")
print("cleaned", len(s))
