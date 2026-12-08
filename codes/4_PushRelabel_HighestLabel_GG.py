import sys
import time


class Edge:

    def __init__(self, to: int, rev: int, cap: int):
        self.to = to
        self.rev = rev
        self.cap = cap


def push_relabel(
    V: int, E: int, s: int, t: int, edges: list, timeout_sec: float = 60.0
) -> tuple[int, int, int, float]:
    start_time = time.perf_counter()

    if s == t:
        return 0, 0, 0, 0.0

    adj = [[] for _ in range(V)]
    for u, v, c in edges:
        fwd = Edge(v, len(adj[v]), c)
        bwd = Edge(u, len(adj[u]), 0)
        adj[u].append(fwd)
        adj[v].append(bwd)

    height = [0] * V
    excess = [0] * V
    active = [False] * V
    buckets = [[] for _ in range(V)]
    max_h = 0

    push_count = 0
    relabel_count = 0
    timed_out = False

    def add_active(v: int) -> None:
        nonlocal max_h
        if v != s and v != t and excess[v] > 0 and height[v] < V:
            if not active[v]:
                h = height[v]
                buckets[h].append(v)
                active[v] = True
                if h > max_h:
                    max_h = h

    height[s] = V
    for edge in adj[s]:
        if edge.cap > 0:
            v = edge.to
            flow = edge.cap
            edge.cap = 0
            adj[v][edge.rev].cap += flow
            excess[v] += flow
            excess[s] -= flow
            add_active(v)

    def push(u: int, edge: Edge) -> None:
        nonlocal push_count
        push_count += 1

        v = edge.to
        delta = min(excess[u], edge.cap)
        edge.cap -= delta
        adj[v][edge.rev].cap += delta
        excess[u] -= delta
        excess[v] += delta
        add_active(v)

    def relabel(u: int) -> None:
        nonlocal relabel_count
        relabel_count += 1

        min_height = float("inf")
        for edge in adj[u]:
            if edge.cap > 0:
                if height[edge.to] < min_height:
                    min_height = height[edge.to]
        if min_height < float("inf"):
            height[u] = min_height + 1

    while max_h >= 0:
        if ((push_count + relabel_count) & 1023) == 0:
            if time.perf_counter() - start_time > timeout_sec:
                timed_out = True
                break

        if not buckets[max_h]:
            max_h -= 1
            continue

        u = buckets[max_h].pop()
        active[u] = False

        if height[u] >= V or excess[u] == 0:
            continue

        while excess[u] > 0 and height[u] < V:
            pushed = False
            for edge in adj[u]:
                if edge.cap > 0 and height[u] == height[edge.to] + 1:
                    push(u, edge)
                    pushed = True
                    if excess[u] == 0:
                        break
            if not pushed:
                relabel(u)
                if excess[u] > 0 and height[u] < V:
                    add_active(u)
                break

    elapsed_ms = (time.perf_counter() - start_time) * 1000.0
    result_flow = -1 if timed_out else excess[t]
    return result_flow, push_count, relabel_count, elapsed_ms


def main():
    input_data = sys.stdin.read().split()
    if not input_data:
        return

    V = int(input_data[0])
    E = int(input_data[1])
    s = int(input_data[2])
    t = int(input_data[3])

    edges = []
    idx = 4
    for _ in range(E):
        u = int(input_data[idx])
        v = int(input_data[idx + 1])
        c = int(input_data[idx + 2])
        edges.append((u, v, c))
        idx += 3

    max_flow, pushes, relabels, elapsed_ms = push_relabel(V, E, s, t, edges)
    print(f"{max_flow} {pushes} {relabels} {elapsed_ms:.3f}")


if __name__ == "__main__":
    main()

