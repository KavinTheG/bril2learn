import json
import sys

prog = json.load(sys.stdin)

for func in prog.get("functions", []):
    new_instrs = []
    last_def = {}
    used_vars = set()

    for instr in func.get("instrs", []):
        # Track uses
        for arg in instr.get("args", []):
            used_vars.add(arg)

        # Track defs
        if "dest" in instr:
            dest = instr["dest"]
            last_def[dest] = instr
            new_instrs.append(instr)
        else:
            new_instrs.append(instr)

    # Remove definitions that are never used
    final_instrs = []
    for instr in new_instrs:
        if "dest" in instr:
            if instr["dest"] not in used_vars:
                continue
        final_instrs.append(instr)

    func["instrs"] = final_instrs

json.dump(prog, sys.stdout, indent=2)
