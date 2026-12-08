from collections import deque
import sys
import time

SCALE_FACTOR = 2
DEBUG_CHECKS = False


def push_relabel(
    V: int,
    E: int,
    s: int,
    t: int,
    edges: list[tuple[int, int, int]],
    timeout_sec: float = 60.0,
) -> tuple[int, int, int, float]:
    start_time = time.perf_counter()

    if s == t or V == 0:
        return 0, 0, 0, 0.0

    to = []
    cap = []
    adj = [[] for _ in range(V)]

    for u, v, c in edges:
        fwd_id = len(to)
        to.append(v)
        cap.append(c)
        adj[u].append(fwd_id)

        bwd_id = len(to)
        to.append(u)
        cap.append(0)
        adj[v].append(bwd_id)

    h = [0] * V
    excess = [0] * V
    current = [0] * V
    in_queue = [False] * V
    queue = deque()

    push_count = 0
    relabel_count = 0
    timed_out = False

    h[s] = V
    for edge_id in adj[s]:
        c = cap[edge_id]
        if c > 0:
            v = to[edge_id]
            cap[edge_id] = 0
            cap[edge_id ^ 1] += c
            excess[v] += c
            excess[s] -= c
            push_count += 1

    emax = 0
    for v in range(V):
        if v != s and v != t and excess[v] > emax:
            emax = excess[v]

    if emax == 0:
        elapsed_ms = (time.perf_counter() - start_time) * 1000.0
        return excess[t], push_count, relabel_count, elapsed_ms

    delta = 1
    while delta * SCALE_FACTOR <= emax:
        delta *= SCALE_FACTOR

    n_phases = 0

    def discharge(u: int) -> None:
        nonlocal push_count, relabel_count, timed_out
        deg = len(adj[u])
        while excess[u] > 0 and h[u] < V:
            if ((push_count + relabel_count) & 1023) == 0:
                if time.perf_counter() - start_time > timeout_sec:
                    timed_out = True
                    break

            if current[u] < deg:
                edge_id = adj[u][current[u]]
                v = to[edge_id]
                if cap[edge_id] > 0 and h[u] == h[v] + 1:
                    d = excess[u] if excess[u] < cap[edge_id] else cap[edge_id]
                    cap[edge_id] -= d
                    cap[edge_id ^ 1] += d
                    excess[u] -= d
                    excess[v] += d
                    push_count += 1

                    if (
                        v != s
                        and v != t
                        and h[v] < V
                        and excess[v] >= delta
                        and not in_queue[v]
                    ):
                        queue.append(v)
                        in_queue[v] = True
                else:
                    current[u] += 1
            else:
                min_h = V
                for edge_id in adj[u]:
                    if cap[edge_id] > 0:
                        hv = h[to[edge_id]]
                        if hv < min_h:
                            min_h = hv
                new_h = min_h + 1 if min_h < V else V
                if new_h > V:
                    new_h = V
                h[u] = new_h
                relabel_count += 1
                current[u] = 0
                if h[u] >= V:
                    break

    while True:
        if time.perf_counter() - start_time > timeout_sec:
            timed_out = True
            break

        for u in range(V):
            if (
                u != s
                and u != t
                and h[u] < V
                and excess[u] >= delta
                and not in_queue[u]
            ):
                queue.append(u)
                in_queue[u] = True

        while queue:
            u = queue.popleft()
            in_queue[u] = False
            discharge(u)
            if timed_out:
                break

        if timed_out:
            break

        n_phases += 1

        if DEBUG_CHECKS:
            assert h[t] == 0, f"h[t] != 0: {h[t]}"
            assert h[s] == V, f"h[s] != V: {h[s]}"
            assert sum(excess) == 0, f"sum(excess) != 0: {sum(excess)}"
            for u in range(V):
                if u != s and u != t and h[u] < V:
                    assert (
                        excess[u] < delta
                    ), f"Active vertex {u} left with excess {excess[u]} >= {delta}"
                if u != s:
                    for edge_id in adj[u]:
                        if cap[edge_id] > 0:
                            v = to[edge_id]
                            assert (
                                h[u] <= h[v] + 1
                            ), f"Invalid labeling on ({u} -> {v}): {h[u]} > {h[v]} + 1"

        if delta == 1:
            if DEBUG_CHECKS:
                for u in range(V):
                    if u != s and u != t and h[u] < V:
                        assert (
                            excess[u] == 0
                        ), f"Final active vertex {u} has excess {excess[u]}"
            break

        delta //= SCALE_FACTOR

    elapsed_ms = (time.perf_counter() - start_time) * 1000.0
    result_flow = -1 if timed_out else excess[t]
    return result_flow, push_count, relabel_count, elapsed_ms


def main() -> None:
    tokens = sys.stdin.buffer.read().split()
    if not tokens:
        return

    V = int(tokens[0])
    E = int(tokens[1])
    s = int(tokens[2])
    t = int(tokens[3])

    edges = []
    idx = 4
    for _ in range(E):
        u = int(tokens[idx])
        v = int(tokens[idx + 1])
        c = int(tokens[idx + 2])
        edges.append((u, v, c))
        idx += 3

    max_flow, pushes, relabels, elapsed_ms = push_relabel(V, E, s, t, edges)
    print(f"{max_flow} {pushes} {relabels} {elapsed_ms:.3f}")


if __name__ == "__main__":
    main()
