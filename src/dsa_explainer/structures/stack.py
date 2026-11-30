from .base import OpError, Structure


class Stack(Structure):
    kind = "stack"
    arity = {"push": 1, "pop": 0, "peek": 0, "is_empty": 0, "size": 0}

    def __init__(self, init: dict):
        self.items = list(init.get("items", []))

    def state(self):
        return {"kind": "stack", "items": list(self.items)}

    def apply(self, name, args):
        if name == "push":
            self.items.append(args[0])
            return None, [{"type": "add", "index": len(self.items) - 1, "value": args[0]}]
        if name in ("pop", "peek"):
            if not self.items:
                raise OpError(f"{name} on an empty stack")
            idx = len(self.items) - 1
            v = self.items[idx]
            if name == "pop":
                self.items.pop()
                return v, [{"type": "remove", "index": idx, "value": v}]
            return v, [{"type": "peek", "index": idx, "value": v}]
        if name == "is_empty":
            return not self.items, []
        return len(self.items), []  # size

    def facts(self, result):
        return {
            "size": len(self.items),
            "top": self.items[-1] if self.items else None,
            "items": list(self.items),
            "is_empty": not self.items,
            "result": result,
        }
