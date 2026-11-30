"""Template narration written *from the true trace*. Pure python, no pydantic.

Used for (1) the offline lesson library, (2) 'explain it for a beginner' rewrites
when no LLM is available, and (3) as a fallback when an LLM rewrite fails verification.
Every number or label in the text comes from the step's real state.
"""
from __future__ import annotations

from ..structures import claim_str

# key -> (base text, extra for beginners, extra for advanced, claim keys)
T: dict[str, tuple[str, str, str, list[str]]] = {
    # ---- stack
    "stack_intro": (
        "A stack is a last in, first out structure. We only ever add or remove items at the top.",
        "Think of a pile of plates: you can only touch the plate on top, so the last one you put down is the first one you pick up.",
        "Push, pop and peek all work on a single end, so each runs in constant time, whether the stack is backed by an array or a linked list.",
        []),
    "stack_push": (
        "Push {v}. It is placed on top, so the stack now holds {n_items}.",
        "Notice the new item sits above everything else, which means it will be the first to leave.",
        "This is a single append at the end of the array, so it runs in constant time.",
        ["size", "top"]),
    "stack_pop": (
        "Pop removes the top item, which is {r}. The stack now holds {n_items}.",
        "Only the top plate can come off, so we get back the item that was added most recently.",
        "Pop is constant time. Popping an empty stack would be an underflow error.",
        ["result", "size"]),
    "stack_peek": (
        "Peek reads the top item, {r}, without removing it. The size stays at {n}.",
        "It is like glancing at the top plate without picking it up.",
        "Peek is constant time and leaves the structure unchanged.",
        ["result", "size"]),
    "stack_is_empty": (
        "We ask whether the stack is empty. The answer is {r_word}, because it holds {n_items}.",
        "Checking first is how programs avoid taking an item from an empty stack.",
        "The emptiness check is constant time.",
        ["result", "size"]),
    "stack_size": (
        "Asking for the size returns {r}.",
        "The size is just a count of the items currently in the stack.",
        "Keeping a counter makes this constant time.",
        ["result"]),
    "stack_recap": (
        "To recap: a stack is last in, first out. It now holds {n_items}, with {top} on top.",
        "Remember the pile of plates: add and remove at the top only.",
        "Every core operation is constant time, and space grows linearly with the number of items.",
        ["size", "top"]),
    # ---- queue
    "queue_intro": (
        "A queue is a first in, first out structure. Items join at the back and leave from the front.",
        "Think of people waiting in line: whoever arrived first is served first.",
        "Enqueue and dequeue run in constant time when the queue is backed by a linked list or a circular buffer.",
        []),
    "queue_enqueue": (
        "Enqueue {v}. It joins the back of the queue, which now holds {n_items}.",
        "It is like a new person walking to the end of the line.",
        "Appending at the tail is constant time.",
        ["size", "back"]),
    "queue_dequeue": (
        "Dequeue removes the front item, {r}. The queue now holds {n_items}.",
        "The person who has waited the longest is served and leaves the line.",
        "Removing at the head is constant time, although shifting a plain array would cost linear time.",
        ["result", "size"]),
    "queue_front": (
        "Front shows the first item, {r}, without removing it. The size stays at {n}.",
        "That is the next person to be served.",
        "Reading the head is constant time.",
        ["result", "size"]),
    "queue_is_empty": (
        "We ask whether the queue is empty. The answer is {r_word}, because it holds {n_items}.",
        "An empty line means there is nobody left to serve.",
        "The emptiness check is constant time.",
        ["result", "size"]),
    "queue_size": (
        "Asking for the size returns {r}.",
        "It is simply how many items are waiting.",
        "A stored counter makes this constant time.",
        ["result"]),
    "queue_recap": (
        "To recap: a queue is first in, first out. It now holds {n_items}, with {front} at the front.",
        "Remember the line of people: join at the back, leave from the front.",
        "Both ends are touched in constant time, and space is linear in the number of items.",
        ["size", "front"]),
    # ---- linked list
    "linked_list_intro": (
        "A linked list stores items in nodes. Each node holds a value and points to the next node, and the head marks the start.",
        "Imagine a treasure hunt where every clue tells you where to find the next one.",
        "Inserting at the head is constant time, but finding a value means walking the list, which is linear time.",
        []),
    "linked_list_insert_head": (
        "Insert {v} at the head. It becomes the first node, so the list now holds {n_items}.",
        "Only the head pointer has to change, and nothing else needs to move.",
        "No traversal is needed, so this is constant time.",
        ["size", "head"]),
    "linked_list_insert_tail": (
        "Insert {v} at the tail. We walk to the last node and link the new node after it. The list now holds {n_items}.",
        "Without a shortcut we have to follow every arrow until we reach the end.",
        "Without a tail pointer this walk makes the operation linear time.",
        ["size", "tail"]),
    "linked_list_delete": (
        "Delete {v}. We walk along until we find it, then link its neighbours around it. The list now reads {items_s}.",
        "The removed node is simply skipped over, like removing one clue from the treasure hunt.",
        "Finding the node is linear time; unlinking it once found is constant time.",
        ["size", "items"]),
    "linked_list_search_hit": (
        "Search for {v}. We visit {path_s}, starting from the head, and find it. The result is {r_word}.",
        "We can only check one node at a time, following the arrows.",
        "Search is linear time in the worst case.",
        ["result"]),
    "linked_list_search_miss": (
        "Search for {v}. We visit {path_s} and reach the end of the list without a match, so the result is {r_word}.",
        "Because we cannot jump ahead, a missing value costs a look at every node.",
        "A failed search always touches every node, so it is linear time.",
        ["result"]),
    "linked_list_recap": (
        "To recap: the list reads {items_s}, with {n_items} in total. The head is {head}.",
        "Each node only knows about the next one, so we always start at the head.",
        "Head operations are constant time while search and tail insertion are linear.",
        ["size", "head", "items"]),
    # ---- binary search tree
    "bst_intro": (
        "A binary search tree keeps smaller values in the left subtree and larger values in the right subtree.",
        "That rule lets us ignore half of the remaining tree at every step, like guessing a number with higher or lower hints.",
        "Search and insert take time proportional to the height, which is logarithmic when the tree is balanced.",
        []),
    "bst_insert_root": (
        "The tree is empty, so {v} becomes the root.",
        "The first value always becomes the top of the tree.",
        "Insertion into an empty tree is constant time.",
        ["size", "root"]),
    "bst_insert": (
        "Insert {v}. We compare along the path {path_s}, going left for smaller values and right for larger ones, and place it as a new leaf. The tree now has {n_nodes} and a height of {height}.",
        "At every node we ask one question, smaller or larger, until we find an empty spot.",
        "The cost is proportional to the depth reached, so a skewed tree degrades to linear time.",
        ["size", "height"]),
    "bst_search_hit": (
        "Search for {v}. We follow the path {path_s} and find it, so the result is {r_word}.",
        "Each comparison tells us to go left or right, so we never check the other side.",
        "The search touches at most one node per level of the tree.",
        ["result"]),
    "bst_search_miss": (
        "Search for {v}. We follow the path {path_s} and fall off the tree without a match, so the result is {r_word}.",
        "When there is no child in the direction we need, the value cannot be in the tree.",
        "A miss still costs at most one comparison per level.",
        ["result"]),
    "bst_inorder": (
        "An in-order traversal visits the left subtree, then the node, then the right subtree. It outputs {items_s}, which is sorted.",
        "Reading the tree this way hands us the values from smallest to largest.",
        "This traversal is linear time and is the reason a binary search tree can produce sorted output.",
        ["result"]),
    "bst_recap": (
        "To recap: the tree holds {n_nodes}, the root is {root}, and its in-order output is {items_s}.",
        "Smaller on the left, larger on the right, at every node.",
        "Operations cost time proportional to the height, which is logarithmic only if the tree stays balanced.",
        ["size", "root", "items"]),
    # ---- BFS
    "bfs_intro": (
        "Breadth first search explores a graph level by level, using a queue to remember which nodes to visit next.",
        "Picture ripples spreading outwards from a stone dropped into water.",
        "It runs in time proportional to the number of nodes plus edges, and it finds shortest paths in unweighted graphs.",
        []),
    "bfs_start": (
        "We begin at {v} by putting it into the queue. Nothing has been visited yet.",
        "The queue holds nodes we have discovered but not explored yet.",
        "Marking a node as discovered when it enters the queue prevents duplicates.",
        ["frontier", "visited"]),
    "bfs_step": (
        "Take {r} from the front of the queue and visit it; it {new_phrase}. The queue is now {frontier_s}.",
        "We always finish the nodes that are closest to the start before moving further out.",
        "Each node enters the queue once, which keeps the total work linear in nodes plus edges.",
        ["result", "frontier", "visited"]),
    "bfs_recap": (
        "To recap: breadth first search visited the nodes in the order {visited_s}, finishing each level before the next.",
        "The queue is what keeps the search fair: first discovered, first explored.",
        "The visiting order is a breadth first order, and distances from the start never decrease along it.",
        ["visited"]),
    # ---- DFS
    "dfs_intro": (
        "Depth first search follows one path as far as it can before backing up, using a stack to remember where to return.",
        "It is like exploring a maze by always taking the next corridor until you hit a dead end.",
        "It runs in time proportional to the number of nodes plus edges.",
        []),
    "dfs_start": (
        "We begin at {v} by pushing it onto the stack. Nothing has been visited yet.",
        "The stack remembers where we still need to go.",
        "An iterative version needs an explicit stack, where recursion would use the call stack.",
        ["frontier", "visited"]),
    "dfs_step": (
        "Pop {r} from the top of the stack and visit it; it {new_phrase}. The stack is now {frontier_s}, listed from bottom to top.",
        "The newest discovery is explored first, so we keep going deeper.",
        "The same node can be pushed twice, so already visited nodes are skipped when they reach the top.",
        ["result", "frontier", "visited"]),
    "dfs_recap": (
        "To recap: depth first search visited the nodes in the order {visited_s}, going deep before going wide.",
        "When we hit a dead end, the stack takes us back to the last unexplored branch.",
        "The visiting order is a depth first order, and it is linear in nodes plus edges.",
        ["visited"]),
    # ---- bubble sort
    "sort_intro": (
        "Bubble sort repeatedly compares neighbouring items and swaps them when they are in the wrong order. We begin with {array_s}.",
        "Like bubbles rising in a glass, the biggest value floats to the right after every pass.",
        "It uses quadratic time in the worst case, but it sorts in place and is stable.",
        ["array"]),
    "sort_bubble_pass": (
        "Pass {passes}: we compare each neighbouring pair and swap when needed. That took {r} swaps, and the array is now {array_s}.",
        "The largest value we had not yet placed has bubbled to the end, so we never look at it again.",
        "Each pass shortens the unsorted region by one, so n items need at most n minus one passes.",
        ["swaps", "array", "placed"]),
    "sort_recap": (
        "To recap: after {passes} passes the array reads {array_s}, which is {sorted_word}.",
        "Each pass locks one more value into its final place at the right.",
        "With an early exit when a pass makes no swaps, the best case becomes linear time.",
        ["array", "is_sorted"]),
}


def key_for(kind: str, scene_kind: str, op_name: str | None, rec, mode: str | None) -> str:
    if scene_kind in ("intro", "recap"):
        prefix = mode if kind == "graph" else kind
        return f"{prefix}_{scene_kind}"
    if kind == "graph":
        m = rec.after.get("mode") or mode
        return f"{m}_start" if op_name.startswith("start") else f"{m}_step"
    if kind == "bst" and op_name == "insert":
        return "bst_insert_root" if rec.before["tree"] is None else "bst_insert"
    if kind in ("linked_list", "bst") and op_name == "search":
        return f"{kind}_search_{'hit' if rec.result else 'miss'}"
    return f"{kind}_{op_name}"


def _lst(x) -> str:
    return ", ".join(str(i) for i in x) if x else "empty"


def _ctx(rec, args) -> dict:
    f = rec.facts
    n = f.get("size", 0)
    c = {k: ("nothing" if v is None else v) for k, v in f.items() if not isinstance(v, (list, bool))}
    c.update(v=args[0] if args else "", r=f.get("result"), n=n)
    c["n_items"] = f"{n} item" + ("" if n == 1 else "s")
    c["n_nodes"] = f"{n} node" + ("" if n == 1 else "s")
    r = f.get("result")
    c["r_word"] = "yes" if r is True else "no" if r is False else str(r)
    for k in ("items", "array", "visited", "frontier"):
        if k in f:
            c[f"{k}_s"] = _lst(f[k])
    if "result" in f and isinstance(r, list):
        c["items_s"] = _lst(r)
    c["path_s"] = _lst([e.get("value", e.get("node")) for e in rec.events if e["type"] == "visit"])
    new = [e["node"] for e in rec.events if e["type"] == "discover"]
    c["new_phrase"] = f"adds {_lst(new)} to the frontier" if new else "adds nothing new"
    c["sorted_word"] = "sorted" if f.get("is_sorted") else "not yet sorted"
    return c


def narrate(kind, scene_kind, op_name, args, rec, level, mode=None):
    """Return (narration text, [(claim key, claim value string), ...])."""
    key = key_for(kind, scene_kind, op_name, rec, mode)
    if key not in T:
        raise KeyError(f"no narration template for {key}")
    base, beg, adv, claim_keys = T[key]
    text = base + (" " + beg if level == "beginner" else " " + adv if level == "advanced" else "")
    text = text.format_map(_ctx(rec, args))
    claims = [(k, claim_str(rec.facts[k])) for k in claim_keys if k in rec.facts]
    return text, claims
