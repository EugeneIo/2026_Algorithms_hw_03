from collections import deque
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
    in_queue = [False] * V
    queue = deque()

    push_count = 0
    relabel_count = 0
    ops_since_global = 0
    timed_out = False

    def global_relabel() -> None:
        for i in range(V):
            height[i] = V
        height[t] = 0

        bfs_queue = deque([t])
        while bfs_queue:
            u = bfs_queue.popleft()
            next_h = height[u] + 1
            for edge in adj[u]:
                v = edge.to
                if adj[v][edge.rev].cap > 0 and height[v] == V:
                    height[v] = next_h
                    bfs_queue.append(v)

        height[s] = V

    height[s] = V
    for edge in adj[s]:
        if edge.cap > 0:
            v = edge.to
            flow = edge.cap
            edge.cap = 0
            adj[v][edge.rev].cap += flow
            excess[v] += flow
            excess[s] -= flow
            if v != s and v != t and not in_queue[v]:
                queue.append(v)
                in_queue[v] = True

    global_relabel()

    def push(u: int, edge: Edge) -> None:
        nonlocal push_count, ops_since_global
        push_count += 1
        ops_since_global += 1

        v = edge.to
        delta = min(excess[u], edge.cap)
        edge.cap -= delta
        adj[v][edge.rev].cap += delta
        excess[u] -= delta
        excess[v] += delta
        if v != s and v != t and excess[v] > 0 and height[v] < V:
            if not in_queue[v]:
                queue.append(v)
                in_queue[v] = True

    def relabel(u: int) -> None:
        nonlocal relabel_count, ops_since_global
        relabel_count += 1
        ops_since_global += 1

        min_height = float("inf")
        for edge in adj[u]:
            if edge.cap > 0:
                if height[edge.to] < min_height:
                    min_height = height[edge.to]
        if min_height < float("inf"):
            height[u] = min_height + 1

    while queue:
        if ((push_count + relabel_count) & 1023) == 0:
            if time.perf_counter() - start_time > timeout_sec:
                timed_out = True
                break

        u = queue.popleft()
        in_queue[u] = False

        if height[u] >= V or excess[u] == 0:
            continue

        while excess[u] > 0 and height[u] < V:
            if ((push_count + relabel_count) & 1023) == 0:
                if time.perf_counter() - start_time > timeout_sec:
                    timed_out = True
                    break

            pushed = False
            for edge in adj[u]:
                if edge.cap > 0 and height[u] == height[edge.to] + 1:
                    push(u, edge)
                    pushed = True
                    if ops_since_global >= V:
                        global_relabel()
                        ops_since_global = 0
                    if excess[u] == 0 or height[u] >= V:
                        break
            if not pushed:
                relabel(u)
                if ops_since_global >= V:
                    global_relabel()
                    ops_since_global = 0

        if timed_out:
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
