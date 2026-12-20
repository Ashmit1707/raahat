"""Offline blanket benchmark. Run with Python 3.12 from a repository checkout."""
import random
import statistics
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from time import perf_counter_ns

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "planner"))
from app_plan import suggest

NOW = datetime(2026, 12, 20, tzinfo=timezone.utc)
METHODS = ("FIFO", "Largest", "Proportional", "Exposure first", "Raahat")
WEIGHT = {"outdoors": 3, "unheated": 2, "heated": 1}
SEED = 20261220


def scenario(rng):
    groups = []
    n = rng.randint(3, 10)
    waits = rng.sample(range(1, 721), n)
    for i, wait in enumerate(waits):
        size = rng.randint(2, 40)
        groups.append(dict(id=str(i), people=size, place="Hub",
                           needs={"blankets": size}, vulnerable=rng.randint(0, size // 3),
                           exposure=rng.choice(("outdoors", "unheated", "heated")),
                           at=NOW - timedelta(minutes=wait)))
    total = sum(g["people"] for g in groups)
    return groups, total * rng.randint(20, 90) // 100, rng.randint(-12, 4)


def offer(key, quantity):
    return dict(id=key, resource="blankets", qty=quantity, place="Hub")


def baseline(method, demand, dates, stock, groups):
    ids = range(len(demand))
    out = [0] * len(demand)
    if method == "Proportional":
        total = sum(demand)
        out = [stock * d // total for d in demand]
        order = sorted(ids, key=lambda i: (-(stock * demand[i] % total), dates[i]))
        for i in order[:stock - sum(out)]:
            out[i] += 1
    else:
        if method == "Exposure first":
            order = sorted(ids, key=lambda i: (-WEIGHT[groups[i]["exposure"]], dates[i]))
        elif method == "Largest":
            order = sorted(ids, key=lambda i: (-demand[i], dates[i]))
        elif method == "FIFO":
            order = sorted(ids, key=dates.__getitem__)
        else:
            raise ValueError(method)
        for i in order:
            out[i] = min(demand[i], stock)
            stock -= out[i]
    return out


def quantities(lines, n):
    out = [0] * n
    for line in lines:
        assert line["resource"] == "blankets" and type(line["qty"]) is int and line["qty"] > 0
        out[int(line["groupId"])] += line["qty"]
    return out


def recovery(groups, demand, dates, temp, method):
    # Identical approved plan for every method. One supplier backs the first
    # group, another covers all others and holds some unallocated stock.
    lost = demand[0]
    spare = lost // 2
    held = [0] + demand[1:]
    if method == "Raahat":
        offers = [offer("lost", lost), offer("kept", sum(held) + spare)]
        approved = [dict(id="a" + str(i), resource="blankets", groupId=str(i),
                         offerId="kept" if i else "lost", status="approved", qty=d)
                    for i, d in enumerate(demand)]
        plan = suggest(groups, offers, ["lost"], approved, NOW, temp)
        lines = plan["lines"]
        assert all(row in lines for row in approved[1:])
        assert all(row["offerId"] == "kept" for row in lines)
        after = quantities(lines, len(groups))
    else:
        remaining = [d - h for d, h in zip(demand, held)]
        added = baseline(method, remaining, dates, spare, groups)
        after = [h + a for h, a in zip(held, added)]
    assert all(h <= a <= d for h, a, d in zip(held, after, demand))
    assert sum(after) <= sum(held) + spare
    return sum(after) - sum(held), spare


def main():
    if not __debug__:
        raise RuntimeError("Run without -O so constraint checks are enabled")
    rng = random.Random(SEED)
    cases = [scenario(rng) for _ in range(1000)]
    print("method | outdoor unmet/need | weighted unmet | used/stock | mean coverage gap | "
          "zero-share groups | unmet after 6h/need | mean age of unmet units (min) | recovered/spare | median ms")
    for method in METHODS:
        unmet = outdoor = weighted = denominator = used = stock_total = recovered = spares = 0
        gaps, times = [], []
        zero = group_count = old_missing = old_total = age_sum = missing = 0
        for groups, stock, temp in cases:
            demand = [g["people"] for g in groups]
            dates = [g["at"] for g in groups]
            offers = [offer("pool", stock)]
            start = perf_counter_ns()
            if method == "Raahat":
                plan = suggest(groups, offers, [], None, NOW, temp)
                out = quantities(plan["lines"], len(groups))
            else:
                out = baseline(method, demand, dates, stock, groups)
            times.append((perf_counter_ns() - start) / 1e6)
            assert sum(out) <= stock and all(0 <= a <= d for a, d in zip(out, demand))
            used += sum(out)
            stock_total += stock
            rates = [a / d for a, d in zip(out, demand)]
            gaps.append(max(rates) - min(rates))
            for g, a, d in zip(groups, out, demand):
                group_count += 1
                zero += a == 0
                # Age at allocation, not elapsed time until a future delivery.
                minutes = (NOW - g["at"]) // timedelta(minutes=1)
                missing += d - a
                age_sum += minutes * (d - a)
                if minutes >= 360:
                    old_missing += d - a
                    old_total += d
                w = WEIGHT[g["exposure"]]
                if w == 3:
                    outdoor += d
                    unmet += d - a
                weighted += w * (d - a)
                denominator += w * d
            rescued, spare = recovery(groups, demand, dates, temp, method)
            recovered += rescued
            spares += spare
        print(f"{method} | {unmet}/{outdoor} ({unmet/outdoor:.2%}) | {weighted/denominator:.2%} | "
              f"{used}/{stock_total} | {statistics.mean(gaps):.2%} | {zero}/{group_count} ({zero/group_count:.2%}) | "
              f"{old_missing}/{old_total} ({old_missing/old_total:.2%}) | {age_sum/missing:.1f} | {recovered}/{spares} | "
              f"{statistics.median(times):.4f}")


if __name__ == "__main__":
    main()
