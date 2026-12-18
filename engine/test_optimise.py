"""Run: .venv/Scripts/python test_optimise.py. Both optimisers must obey every rule the greedy engine obeys, and beat it where they should."""
import test_plan as T
from improve import solve_improved
from optimise import solve_best

SHELTER = T.SHELTER


def test_every_greedy_test_also_holds(solver=solve_best):
    greedy, T.solve = T.solve, solver
    try:
        for name, f in vars(T).items():
            if name.startswith("test_"):
                try:
                    f()
                except AssertionError as e:
                    raise AssertionError(name) from e
    finally:
        T.solve = greedy


def test_every_greedy_test_also_holds_for_ours():
    test_every_greedy_test_also_holds(solve_improved)


def both(rec, solver=solve_best):
    greedy, old, T.solve = T.plan(rec), T.solve, solver
    try:
        return greedy, T.plan(rec)
    finally:
        T.solve = old


def test_keeps_the_only_offer_a_later_group_can_have():
    """The two families of 5 fill the shelter for 10, so that the family of 8 still has the other one."""
    shut = T.GOOD_ROADS | {"gund to gagangir": [(0, "closed")]}
    rec = T.night({"A": {"place": "kullan", "size": 5} | SHELTER, "B": {"place": "kullan", "size": 5} | SHELTER, "C": {"place": "kullan", "size": 8} | SHELTER},
                  [("heated_shelter", 10, "kullan", {}), ("heated_shelter", 8, "kullan", {"confirmed": False})], shut)
    greedy, best = both(rec)
    assert sum(T.got(best, "heated_shelter").values()) == 18 >= sum(T.got(greedy, "heated_shelter").values())


def test_shelters_are_filled_better():
    rec = T.night({"A": {"size": 6} | SHELTER, "B": {"size": 5} | SHELTER, "C": {"size": 5} | SHELTER}, [("heated_shelter", 10, "gund", {})])
    greedy, best = both(rec)
    assert sum(T.got(greedy, "heated_shelter").values()) == 6 and sum(T.got(best, "heated_shelter").values()) == 10


def test_never_worth_less_than_the_greedy_plan():
    for n in range(6):
        rec = T.night({f"P{i}": {"size": (i * 7 + n) % 9 + 1, "place": ("gund", "kullan", "gagangir")[(i + n) % 3],
                                 "situation": ("cold_vehicle", "cold_room", "outside_vehicle")[i % 3], "needs": ["meals", "water"]} for i in range(12)},
                      [("blankets", 9 + n, "gund", {}), ("meals", 20, "kullan", {}), ("water", 15, "sonamarg", {"confirmed": False}), ("water", 9, "mamar", {})])
        for solver in (solve_best, solve_improved):
            _, best = both(rec, solver)
            assert best.gain and all(after >= before for _, before, after, _ in best.gain)


if __name__ == "__main__":
    tests = [f for name, f in list(globals().items()) if name.startswith("test_")]
    for f in tests:
        f()
    print(len(tests), "tests passed")
