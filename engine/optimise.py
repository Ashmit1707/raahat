"""The same job as improve.py with ready-made solvers (Google OR-Tools): a yardstick for our own.

Goods: network flow always, and CP-SAT as well when the problem is small. Shelter: CP-SAT.
The greedy plan is kept unless a solver finds one that is worth more."""
from collections import defaultdict

from ortools.graph.python import min_cost_flow
from ortools.sat.python import cp_model

import rules as R
from improve import SHARE_VALUE, TRIP_COST, WAVE, ImproveJob
from solve import solve

ROUNDS = 6
SMALL = 60                              # offer-group pairs up to which CP-SAT is asked too
WORK = 0.05                             # how long CP-SAT may think, in its own units (about seconds), so results repeat exactly
OPTIONS = 30                            # shelter: only the best offers per group are looked at


class BestJob(ImproveJob):
    def methods(self, arcs):
        return (self._flow, self._exact) if len(arcs) <= SMALL else (self._flow,)

    def _flow(self, arcs, steps, _):
        """OR-Tools' network flow: goods flow from offers to groups. Very fast, but it knows no cost per trip and no smallest load.
        So it is run a few times: a trip's cost is spread over what it carried last time, and loads that are too small are dropped."""
        offers, groups = sorted({o for o, _ in arcs}), sorted({g for _, g in arcs})
        node = {x: n for n, x in enumerate([None, *offers, *groups])}                      # None is the source, offers and groups never share ids
        sink, total = len(node), sum(self.left[o] for o in offers)
        best, worth, carried, dropped = {}, 0, {}, set()
        for _ in range(ROUNDS):
            flow, sent = min_cost_flow.SimpleMinCostFlow(), {}
            add = flow.add_arc_with_capacity_and_unit_cost
            add(0, sink, total, 0)                                                          # what stays with the givers
            for o in offers:
                add(0, node[o], self.left[o], 0)
            for g in groups:
                for n, value in steps[g]:
                    add(node[g], sink, n, -value)
            for (o, g), (most, _, cost) in arcs.items():
                if (o, g) not in dropped:
                    sent[o, g] = add(node[o], node[g], most, cost + TRIP_COST // carried.get((o, g), most))
            flow.set_node_supply(0, total)
            flow.set_node_supply(sink, -total)
            if flow.solve() != flow.OPTIMAL:
                break
            got = {k: n for k, a in sent.items() if (n := flow.flow(a))}
            small = {k for k, n in got.items() if n < arcs[k][1]}
            plan = {k: n for k, n in got.items() if k not in small}
            if (w := self._worth(plan, steps)) > worth:
                best, worth = plan, w
            if not small and all(carried.get(k) == n for k, n in got.items()):
                break
            dropped |= small
            carried |= got
        return best, False

    def _exact(self, arcs, steps, start):
        """OR-Tools' CP-SAT knows every rule and can prove that nothing better exists, but is far too slow for large incidents."""
        model, units, trip, worth = cp_model.CpModel(), {}, {}, []
        for key, (most, least, cost) in arcs.items():
            units[key], trip[key] = model.new_int_var(0, most, ""), model.new_bool_var("")
            model.add(units[key] <= most * trip[key])
            model.add(units[key] >= least * trip[key])
            worth.append(-cost * units[key] - TRIP_COST * trip[key])
            model.add_hint(units[key], start.get(key, 0))
            model.add_hint(trip[key], key in start)
        for g in sorted({g for _, g in arcs}):
            parts = [model.new_int_var(0, n, "") for n, _ in steps[g]]                      # worth less and less: filled in order by itself
            worth += [value * part for part, (_, value) in zip(parts, steps[g])]
            model.add(sum(v for (_, h), v in units.items() if h == g) == sum(parts))
        for o in sorted({o for o, _ in arcs}):
            model.add(sum(v for (p, _), v in units.items() if p == o) <= self.left[o])
        model.maximize(sum(worth))
        solver, status = self._run(model)
        if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
            return {}, False
        return {k: n for k, v in units.items() if (n := solver.value(v))}, status == cp_model.OPTIMAL

    @staticmethod
    def _run(model):
        solver = cp_model.CpSolver()
        solver.parameters.num_workers = 1                   # one worker and no clock: the same input gives the same plan
        solver.parameters.max_deterministic_time = WORK
        solver.parameters.random_seed = 1
        return solver, solver.solve(model)

    # ------------------------------------------------------------ shelter
    def shelter(self):
        """Which groups go where, so that the places are used best. Groups still go together."""
        busy = {t.group for t in self.led.active() if t.item == "heated_shelter" and t.id not in self.gone}
        first, worth = {}, defaultdict(int)
        for x, _, _, weight in self.want["heated_shelter"]:
            if x.group in busy:
                continue
            first.setdefault(x.group, x)
            worth[x.group] += x.people * (WAVE[0 if x.tier == 1 and x.vulnerable else 1] + round(SHARE_VALUE * weight / R.OVERDUE_SHARE))
        ways = {g: self.options(x)[:OPTIONS] for g, x in first.items()}
        if not any(ways.values()):
            return
        model, goes, value = cp_model.CpModel(), {}, {}
        for g, offers in ways.items():
            people = self.groups[g].people
            for o in offers:
                if self.left[o] >= self.places(g):
                    goes[o, g] = model.new_bool_var("")
                    value[o, g] = worth[g] - people * self._cost(o, g) - TRIP_COST
            model.add(sum(goes[o, g] for o in offers if (o, g) in goes) <= 1)
        for o in sorted({o for o, _ in goes}):
            model.add(sum(self.places(g) * v for (p, g), v in goes.items() if p == o) <= self.left[o])
        before = self.save()
        super().shelter()
        whole = {k for k, n in self.given.items() if k in goes and n == self.places(k[1])}
        self.restore(before)
        for key, v in goes.items():
            model.add_hint(v, key in whole)
        if goes:
            model.maximize(sum(value[k] * v for k, v in goes.items()))
            solver, status = self._run(model)
            if status in (cp_model.OPTIMAL, cp_model.FEASIBLE):
                whole = max(whole, {k for k, v in goes.items() if solver.value(v)}, key=lambda w: sum(value[k] for k in w))
        for o, g in sorted(whole, key=lambda k: list(first).index(k[1])):
            self.give(o, first[g], self.places(g))
        # what is left: busloads that may be asked to split, as in solve.py
        placed = {g for _, g in whole}
        rest, self.want["heated_shelter"] = self.want["heated_shelter"], [r for r in self.want["heated_shelter"] if r[0].group not in placed]
        super().shelter()
        self.want["heated_shelter"] = rest


def solve_best(records, ledger, roads, hour, coldest, oclock=None):
    """Same arguments and same kind of plan as solve.solve."""
    return solve(records, ledger, roads, hour, coldest, oclock, BestJob)
