from pathlib import Path

p = Path(r"D:\烃\BOTC\solver\botc_solver\snv_solver.py")
lines = p.read_text(encoding="utf-8").splitlines(keepends=True)
start = next(i for i, l in enumerate(lines) if l.lstrip().startswith("if any(world.role_of.get"))
for i in range(start, len(lines)):
    if lines[i].strip():
        lines[i] = "    " + lines[i]
p.write_text("".join(lines), encoding="utf-8")
print("indented from", start + 1)
