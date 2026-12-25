"""Minimize peak grid imports for a fleet with fixed charging windows."""
import argparse
import csv
from collections import deque
from pathlib import Path


def schedule(base, pv, fleet):
    """Inputs in hourly kW and AC kWh. Windows are [arrival, departure)."""
    n = len(base)
    if not n or len(pv) != n or any(type(x) is not int or x < 0 for x in base + pv):
        raise ValueError("Expected equal nonempty profiles of nonnegative integer kW")
    immediate = {}
    for name, a, d, energy, power in fleet:
        if (not name or name in immediate or
                any(type(x) is not int for x in (a, d, energy, power)) or
                not 0 <= a < d <= n or power <= 0 or not 0 <= energy <= (d-a)*power):
            raise ValueError(f"Invalid or infeasible request: {name}")
        immediate[name] = [min(power, max(0, energy-(t-a)*power)) if a <= t < d else 0
                           for t in range(n)]

    net = [x-y for x, y in zip(base, pv)]

    def imports(plan):
        return [max(0, value + sum(row[t] for row in plan.values()))
                for t, value in enumerate(net)]

    def feasible(limit):
        # Residual flow graph: source -> sessions -> hours -> sink.
        source, sink = -1, -2
        graph = {i: {} for i in range(-2, n+len(fleet))}

        def edge(u, v, cap):
            graph[u][v] = cap
            graph[v][u] = 0

        for t, value in enumerate(net):
            edge(t, sink, limit-value)
        for i, (_, a, d, energy, power) in enumerate(fleet, n):
            edge(source, i, energy)
            for t in range(a, d):
                edge(i, t, power)

        # Edmonds-Karp. Reverse edges allow earlier assignments to move.
        while any(graph[source].values()):
            parent = {source: None}
            queue = deque([source])
            while queue and sink not in parent:
                u = queue.popleft()
                for v, cap in graph[u].items():
                    if cap > 0 and v not in parent:
                        parent[v] = u
                        queue.append(v)
            if sink not in parent:
                return None
            path = []
            v = sink
            while v != source:
                path.append((parent[v], v))
                v = parent[v]
            amount = min(graph[u][v] for u, v in path)
            for u, v in path:
                graph[u][v] -= amount
                graph[v][u] += amount
        return {name: [graph[t].get(i, 0) for t in range(n)]
                for i, (name, *_) in enumerate(fleet, n)}

    baseline = imports(immediate)
    low, high = max(0, max(net)), max(baseline)
    while low < high:
        mid = (low+high)//2
        if feasible(mid) is None:
            low = mid+1
        else:
            high = mid
    plan = feasible(low)
    return baseline, imports(plan), plan


def run(folder, output):
    def rows(name):
        with (folder / name).open(encoding="utf-8-sig", newline="") as f:
            return list(csv.DictReader(f))

    site = rows("site.csv")
    fleet = [(r["id"], *[int(r[k]) for k in ("arrival", "departure", "kwh", "kw")])
             for r in rows("fleet.csv")]
    base = [int(r["load_kw"]) for r in site]
    pv = [int(r["solar_kw"]) for r in site]
    before, after, plan = schedule(base, pv, fleet)
    with output.open("x", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["hour", "immediate_grid_kw", "optimized_grid_kw",
                         *["kw_"+name for name in plan]])
        for t, (x, y) in enumerate(zip(before, after)):
            writer.writerow([t, x, y, *[row[t] for row in plan.values()]])
    saving = 100*(max(before)-max(after))/max(before) if max(before) else 0
    print(f"Peak: {max(before)} -> {max(after)} kW ({saving:.1f}% lower)")
    print(f"{len(plan)} sessions, {sum(map(sum, plan.values()))} AC kWh delivered")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument("--out", type=Path, default=Path("dispatch.csv"))
    args = parser.parse_args()
    run(args.data, args.out)

