from collections import deque

from .base import OpError, Structure


class Queue(Structure):
    kind = "queue"
    arity = {"enqueue": 1, "dequeue": 0, "front": 0, "is_empty": 0, "size": 0}

    def __init__(self, init: dict):
        self.items = deque(init.get("items", []))

    def state(self):
        return {"kind": "queue", "items": list(self.items)}

    def apply(self, name, args):
        if name == "enqueue":
            self.items.append(args[0])
            return None, [{"type": "add", "index": len(self.items) - 1, "value": args[0]}]
        if name in ("dequeue", "front"):
            if not self.items:
                raise OpError(f"{name} on an empty queue")
            if name == "dequeue":
                v = self.items.popleft()
                return v, [{"type": "remove", "index": 0, "value": v}]
            return self.items[0], [{"type": "peek", "index": 0, "value": self.items[0]}]
        if name == "is_empty":
            return not self.items, []
        return len(self.items), []

    def facts(self, result):
        return {
            "size": len(self.items),
            "front": self.items[0] if self.items else None,
            "back": self.items[-1] if self.items else None,
            "items": list(self.items),
            "is_empty": not self.items,
            "result": result,
        }
