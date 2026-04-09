import json
import sys

# Worklist algorithm
"""
in[entry] = init
out[*] = init

worklist = all blocks
while worklist is not empty:
    b = pick any block from worklist
    in[b] = merge(out[p] for every predecessor p of b)
    out[b] = transfer(b, in[b])
    if out[b] changed:
        worklist += successors of b
"""


def build_cfg(prog):

    all_cfgs = {}
    all_instrs = {}

    for func in prog.get("functions", []):
        func_name = func.get("name", "unknown")
        instrs = func.get("instrs", [])

        func_cfg = {}
        func_instrs = {}

        curr_bb = "entry"
        func_cfg[curr_bb] = []
        func_instrs[curr_bb] = []

        for i, instr in enumerate(instrs):
            if "label" in instr:
                # Defining a new BB
                curr_bb = instr["label"]
                if curr_bb not in func_cfg:
                    func_cfg[curr_bb] = []
                if curr_bb not in func_instrs:
                    func_instrs[curr_bb] = []

            elif "op" in instr:
                func_instrs[curr_bb].append(instr)

                op = instr["op"]

                # Handle explicit control flow
                if op == "br" or op == "jmp":
                    func_cfg[curr_bb] = instr.get("labels", [])

                # Handle 'ret' (explicitly empty successors)
                elif op == "ret":
                    func_cfg[curr_bb] = []

                # Handle fall-throughs
                # If the next instruction is a label, this block ends and flows into it
                elif i + 1 < len(instrs) and "label" in instrs[i + 1]:
                    next_label = instrs[i + 1]["label"]
                    # Only set fall-through if we haven't already set a jump/branch
                    if not func_cfg[curr_bb]:
                        func_cfg[curr_bb] = [next_label]

        all_cfgs[func_name] = func_cfg
        all_instrs[func_name] = func_instrs

    return all_cfgs, all_instrs


def get_post_order(cfg, entry_node):
    post_order = []
    visited = set()

    def walk(node):
        if node in visited or node == "EXIT":
            return
        visited.add(node)

        for succ in cfg.get(node, []):
            walk(succ)

        # Then append self
        post_order.append(node)

    walk(entry_node)
    return post_order


def run_liveness(cfg, bb_to_instrs, post_order):
    # Initialize sets for every block
    live_in = {node: set() for node in cfg}
    live_out = {node: set() for node in cfg}

    changed = True
    while changed:
        changed = False

        # We go in post_order (or reverse post-order for backward analysis)
        # to propagate information.
        for node in post_order:
            # 1. Update Live-Out
            # Out[n] = Union of In[s] for all successors s
            new_out = set()
            for succ in cfg.get(node, []):
                if succ in live_in:
                    new_out.update(live_in[succ])
            live_out[node] = new_out

            # 2. Compute Live-In (The Transfer Function)
            # We work backward through the block's instructions
            current_bits = set(live_out[node])

            instrs = bb_to_instrs.get(node, [])
            for instr in reversed(instrs):
                # KILL: A definition makes a variable not live (before this line)
                if "dest" in instr:
                    current_bits.discard(instr["dest"])

                # A use makes a variable live (before this line)
                if "args" in instr:
                    for arg in instr["args"]:
                        current_bits.add(arg)

            # 3. Check if the In-set actually changed
            if current_bits != live_in[node]:
                live_in[node] = current_bits
                changed = True  # We need at least one more pass!

    return live_in, live_out


prog = json.load(sys.stdin)

# Worklist dictionary
worklist = []

in_live = {}
out_live = {}


# Make CFG
cfgs, bb_to_instrs = build_cfg(prog)

# Post-order CFG
order = get_post_order(cfgs["main"], "entry")

for func_name, adj_list in cfgs.items():
    print(f"Function: {func_name}")
    for block, successors in adj_list.items():
        # Join successors with a comma, or say "EXIT" if empty
        succ_str = ", ".join(successors) if successors else "EXIT"
        print(f"  {block}  ->  [{succ_str}]")

print("\nPost-order: ", order)
print("\nBB to Instrs: ", bb_to_instrs["main"])


live_in, live_out = run_liveness(cfgs["main"], bb_to_instrs["main"], order)

for node in cfgs["main"]:
    print(f"Block: {node}")
    print(f"  In:  {sorted(list(live_in[node]))}")
    print(f"  Out: {sorted(list(live_out[node]))}")
