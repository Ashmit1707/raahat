"""Segment 2: what goes straight to 112. Plain rules on the facts, so nobody's life depends on a score or on how loud a message is."""
import rules as R


def emergency(facts):
    """Reasons to hand a message to 112 at once. Empty: not an emergency."""
    situation = facts.get("situation")
    out = [situation] if situation in R.WHOLE_GROUP else []
    out += [v for v in facts.get("vulnerable") or () if v in R.ONE_PERSON]
    return out or [n for n in facts.get("needs") or () if n in R.ASKS_FOR]


def look_at_once(facts):
    """Not clearly an emergency, but a coordinator should read it now."""
    return facts.get("situation") in R.ALSO_TELL_112
