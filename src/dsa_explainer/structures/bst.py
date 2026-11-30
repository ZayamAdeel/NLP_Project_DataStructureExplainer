from .base import OpError, Structure


def _insert(node, v, path):
    if node is None:
        return {"v": v, "l": None, "r": None}
    path.append(node["v"])
    if v < node["v"]:
        node["l"] = _insert(node["l"], v, path)
    else:
        node["r"] = _insert(node["r"], v, path)
    return node


def _inorder(node, out):
    if node:
        _inorder(node["l"], out)
        out.append(node["v"])
        _inorder(node["r"], out)
    return out


def _height(node):
    return 0 if node is None else 1 + max(_height(node["l"]), _height(node["r"]))


def _copy(node):
    return None if node is None else {"v": node["v"], "l": _copy(node["l"]), "r": _copy(node["r"])}


class BST(Structure):
    """Binary search tree of distinct integers (height of a single node = 1)."""
    kind = "bst"
    arity = {"insert": 1, "search": 1, "inorder": 0}

    def __init__(self, init: dict):
        self.root = None
        for v in init.get("items", []):
            if not isinstance(v, int):
                raise OpError("BST values must be integers")
            self.root = _insert(self.root, v, [])

    def state(self):
        return {"kind": "bst", "tree": _copy(self.root), "items": _inorder(self.root, [])}

    def apply(self, name, args):
        if name == "inorder":
            order = _inorder(self.root, [])
            return order, [{"type": "visit", "value": x} for x in order]
        v = args[0]
        if not isinstance(v, int):
            raise OpError("BST values must be integers")
        if name == "insert":
            if v in _inorder(self.root, []):
                raise OpError(f"insert: {v} is already in the tree")
            path: list = []
            self.root = _insert(self.root, v, path)
            return None, [{"type": "visit", "value": x} for x in path] + [{"type": "add", "value": v}]
        events, node = [], self.root
        while node:
            events.append({"type": "visit", "value": node["v"]})
            if v == node["v"]:
                return True, events
            node = node["l"] if v < node["v"] else node["r"]
        return False, events

    def facts(self, result):
        items = _inorder(self.root, [])
        return {
            "size": len(items),
            "root": self.root["v"] if self.root else None,
            "height": _height(self.root),
            "items": items,
            "result": result,
        }
