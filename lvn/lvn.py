import json
import sys

prog = json.load(sys.stdin)

for func in prog.get("functions", []):
    # Mapping of (Value Tuple) -> Canonical Variable Name
    table = {}

    # Mapping of Variable Name -> Value Number
    var2num = {}
    next_num = 1

    for instr in func.get("instrs", []):
        if "op" not in instr:
            continue

        dest = instr.get("dest")
        op = instr["op"]

        if op == "const":
            # (op, value)
            value_tuple = ("const", instr["value"])
        elif "args" in instr:
            # For add/mul, use the NUMBERS of the arguments, not the names
            # This ensures 'add a b' and 'add x y' match if a==x and b==y
            arg_nums = [var2num[arg] for arg in instr["args"]]

            # For commutative ops (add/mul), sort args
            # so (add, 1, 2) is the same as (add, 2, 1)
            if op in ["add", "mul"]:
                arg_nums.sort()

            value_tuple = (op, *arg_nums)
        else:
            continue

        # Check if we've seen this value before
        if value_tuple in table:
            # REUSE: Use the existing number and canonical variable
            existing_num, canonical_var = table[value_tuple]

            # print(
            #     "Value Tuple: ",
            #     value_tuple,
            #     "Dest: ",
            #     dest,
            #     " Canonical: ",
            #     canonical_var,
            # )
            instr.update({"op": "id", "args": [canonical_var]})
            if "value" in instr:
                del instr["value"]
            var2num[dest] = var2num[canonical_var]

            # instr.update({"op": "id", "args": [canonical_var]})
            # del instr["value"] # if it was a const
        else:
            # Assign a new number and record in table
            var2num[dest] = next_num
            table[value_tuple] = (next_num, dest)
            next_num += 1

# Output the modified (or analyzed) program
json.dump(prog, sys.stdout, indent=2)
