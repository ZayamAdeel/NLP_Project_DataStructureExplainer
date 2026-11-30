from .base import OpError, Structure


class LinkedList(Structure):
    kind = "linked_list"
    arity = {"insert_head": 1, "insert_tail": 1, "delete": 1, "search": 1}

    def __init__(self, init: dict):
        self.items = list(init.get("items", []))

    def state(self):
        return {"kind": "linked_list", "items": list(self.items)}

    def apply(self, name, args):
        v = args[0]
        if name == "insert_head":
            self.items.insert(0, v)
            return None, [{"type": "add", "index": 0, "value": v}]
        if name == "insert_tail":
            events = [{"type": "visit", "index": i, "value": x} for i, x in enumerate(self.items)]
            self.items.append(v)
            events.append({"type": "add", "index": len(self.items) - 1, "value": v})
            return None, events
        # delete / search walk from the head until the value is found
        events = []
        for i, x in enumerate(self.items):
            events.append({"type": "visit", "index": i, "value": x})
            if x == v:
                if name == "delete":
                    self.items.pop(i)
                    events.append({"type": "remove", "index": i, "value": v})
                return True, events
        if name == "delete":
            raise OpError(f"delete: {v} is not in the list")
        return False, events

    def facts(self, result):
        return {
            "size": len(self.items),
            "head": self.items[0] if self.items else None,
            "tail": self.items[-1] if self.items else None,
            "items": list(self.items),
            "result": result,
        }
