from .base import OpError, Structure


class Graph(Structure):
    """BFS / DFS one node at a time.

    start_bfs(s) / start_dfs(s) seed the frontier; step() visits one node.
    BFS frontier is a queue (front = index 0), DFS frontier is a stack (top = last).
    """
    kind = "graph"
    arity = {"start_bfs": 1, "start_dfs": 1, "step": 0}

    def __init__(self, init: dict):
        self.nodes = list(init.get("nodes", []))
        self.edges = [tuple(e) for e in init.get("edges", [])]
        self.directed = bool(init.get("directed", False))
        if len(set(self.nodes)) != len(self.nodes):
            raise OpError("duplicate node names")
        for a, b in self.edges:
            if a not in self.nodes or b not in self.nodes:
                raise OpError(f"edge {a}-{b} uses an unknown node")
        self.adj = {n: [] for n in self.nodes}
        for a, b in self.edges:
            self.adj[a].append(b)
            if not self.directed:
                self.adj[b].append(a)
        for n in self.nodes:
            self.adj[n] = sorted(set(self.adj[n]), key=self.nodes.index)
        self.mode = None
        self.frontier: list = []
        self.visited: list = []

    def state(self):
        return {
            "kind": "graph", "nodes": list(self.nodes), "edges": [list(e) for e in self.edges],
            "directed": self.directed, "mode": self.mode,
            "frontier": list(self.frontier), "visited": list(self.visited),
        }

    def apply(self, name, args):
        if name in ("start_bfs", "start_dfs"):
            s = args[0]
            if s not in self.nodes:
                raise OpError(f"start node {s} is not in the graph")
            self.mode = "bfs" if name == "start_bfs" else "dfs"
            self.frontier, self.visited = [s], []
            return None, [{"type": "discover", "node": s}]
        if self.mode is None:
            raise OpError("call start_bfs or start_dfs before step")
        if not self.frontier:
            raise OpError("the search is already finished")
        events = []
        if self.mode == "bfs":
            n = self.frontier.pop(0)
            self.visited.append(n)
            events.append({"type": "visit", "node": n})
            for nb in self.adj[n]:
                if nb not in self.visited and nb not in self.frontier:
                    self.frontier.append(nb)
                    events.append({"type": "discover", "node": nb})
        else:
            n = self.frontier.pop()
            self.visited.append(n)
            events.append({"type": "visit", "node": n})
            for nb in reversed(self.adj[n]):
                if nb not in self.visited:
                    self.frontier.append(nb)
                    events.append({"type": "discover", "node": nb})
            while self.frontier and self.frontier[-1] in self.visited:
                events.append({"type": "skip", "node": self.frontier.pop()})
        return n, events

    def facts(self, result):
        return {
            "visited": list(self.visited), "frontier": list(self.frontier),
            "result": result, "done": self.mode is not None and not self.frontier,
            "mode": self.mode,
        }
