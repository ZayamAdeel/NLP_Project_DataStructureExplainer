from .base import OpError, Structure


class BubbleSort(Structure):
    kind = "sort"
    arity = {"bubble_pass": 0}

    def __init__(self, init: dict):
        self.array = list(init.get("items", []))
        if not all(isinstance(x, int) for x in self.array):
            raise OpError("sorting lesson needs integer values")
        self.sorted_from = len(self.array)  # indices >= sorted_from are final
        self.passes = 0

    def state(self):
        return {"kind": "sort", "array": list(self.array), "sorted_from": self.sorted_from,
                "passes": self.passes}

    def apply(self, name, args):
        if self.sorted_from <= 1:
            raise OpError("the array is already fully sorted; no more passes are needed")
        events, swaps = [], 0
        for j in range(self.sorted_from - 1):
            events.append({"type": "compare", "i": j, "j": j + 1})
            if self.array[j] > self.array[j + 1]:
                self.array[j], self.array[j + 1] = self.array[j + 1], self.array[j]
                swaps += 1
                events.append({"type": "swap", "i": j, "j": j + 1})
        self.sorted_from -= 1
        self.passes += 1
        return swaps, events

    def facts(self, result):
        placed = self.array[self.sorted_from] if self.sorted_from < len(self.array) else None
        return {
            "array": list(self.array), "swaps": result, "result": result, "passes": self.passes,
            "placed": placed, "is_sorted": self.array == sorted(self.array),
        }
