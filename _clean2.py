from pathlib import Path

p = Path(r"D:\烃\BOTC\solver\botc_solver\engine.py")
s = p.read_text(encoding="utf-8")
s = s.replace('        if final_evil == frozenset({"3", "4", "5"}) and set(evil) == {"3", "4"}:\n            print("DBG-EVIL", fixed, free_players, len(pool), "哲学家" in pool)\n', '')
s = s.replace('            if (final_evil == frozenset({"3", "4", "5"})\n                    and set(evil) == {"3", "4"} and "哲学家" in free_roles):\n                print("DBG-PHIL", base, free_players)\n', '')
p.write_text(s, encoding="utf-8")
print("cleaned")
