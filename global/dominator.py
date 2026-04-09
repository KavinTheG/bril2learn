import json
import sys


# Make a CFG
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


def get_reverse_post_order(cfg, entry_node):
    post_order = []
    visited = set()

    def walk(node):
        if node in visited or node == "EXIT":
            return
        visited.add(node)

        # Then append self
        post_order.append(node)

        for succ in cfg.get(node, []):
            walk(succ)

    walk(entry_node)
    return post_order


def get_predecssors(cfg):
    preds = {node: [] for node in cfg}
    for node, succs in cfg.items():
        for s in succs:
            if s in preds:
                preds[s].append(node)

    return preds


def domination_list(cfg, RPOT, preds):

    # Initialize all nodes
    all_nodes = set(cfg.keys())
    entry = RPOT[0]

    # Initialize the dom list with every node in cfg for every node
    dom = {node: all_nodes for node in cfg}

    # entry if the only node to dominate itself
    dom[entry] = {entry}

    # Iterative algo
    changed = True

    # dom[N] = N union(intersection(dom(p for preds[N])))
    while changed:
        changed = False

        for node in RPOT:
            if node == entry:
                continue

            old_dom = dom[node]
            new_dom = set()

            # intersection of all dom[p]
            for p in preds[node]:
                new_dom = set.intersection(dom[p])

            # Union with self
            new_dom.append(node)

            if old_dom == new_dom:
                dom[node] = new_dom
                changed = False

    return dom


# def domination_list(cfg, RPOT, preds):
#     all_nodes = set(cfg.keys())
#     entry = RPOT[0]
#     dom = {node: all_nodes for node in cfg}
#     dom[entry] = {entry}
#
#     changed = True
#
#     while changed:
#         changed = False
#         for node in RPOT:
#             if node == entry:
#                 continue
#
#             # Get predessors
#             p_list = preds.get(node, [])
#             if p_list:
#                 # Get the current dominator sets for all predessors
#                 pred_doms = [dom[p] for p in p_list]
#                 new_dom = set.intersection(*pred_doms)
#             else:
#                 new_dom = set()
#
#             # Union with itself
#             new_dom.add(node)
#
#             if dom[node] != new_dom:
#                 dom[node] = new_dom
#                 changed = True
#
#     return dom


def compute_df(dominance_list, RPOT, preds):
    df = {node: set() for node in cfg}
    for node in RPOT:
        for comparison_node in RPOT:
            if not len(preds[comparison_node]) > 1:
                continue

            # Does this potential df dominante node?
            if node in dominance_list[comparison_node] and node != comparison_node:
                continue

            for p in preds[comparison_node]:
                # Does node dominate a predecssors of
                # potential df?
                if node in dominance_list[p]:
                    df[node].add(comparison_node)
                    break

    return df


prog = json.load(sys.stdin)

# Worklist dictionary
worklist = []

in_live = {}
out_live = {}


# Make CFG
cfgs, bb_to_instrs = build_cfg(prog)

cfg = cfgs["main"]

# Post-order CFG
order = get_reverse_post_order(cfgs["main"], "entry")

# get predecssors
preds = get_predecssors(cfg)
print("predecssors:", preds)

print("CFG:", cfg)
print("RPOT:", order)

dom = domination_list(cfg, order, preds)
print("Dom:", dom)


df = compute_df(dom, order, preds)
print("DF:", df)
