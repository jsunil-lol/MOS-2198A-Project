"""Plain-English recommendation written by code, for runs without an API key.

The choice itself comes from explanation.choose_recommendation, the same one
the AI path uses, and every number comes straight from impact.py. No Claude
call is made, so this always works: offline, with no key, or if Claude fails.
"""

from typing import Optional

from explanation import WAITING, choose_recommendation


def explain_without_ai(analysis, currency: str = "CAD") -> str:
    """Return 1–3 sentences explaining the calculated recommendation."""
    chosen = choose_recommendation(analysis)
    if chosen is None:
        return (
            "No option meets every customer deadline. A person must decide which "
            "orders to prioritise and what to tell those customers."
        )

    late_if_waiting = _late_orders(analysis.baseline)
    if chosen.is_waiting:
        return (
            "Wait for the original shipment: it still meets every customer deadline, "
            "so no extra cost is needed."
        )

    sentences = [
        f"Buy from {chosen.supplier}: it is the lowest-cost option that meets every "
        f"customer deadline, at {currency} {chosen.incremental_cost:.2f} extra."
    ]
    if late_if_waiting:
        sentences.append(f"Waiting for the delayed shipment would leave {late_if_waiting}.")
    cheaper = _cheaper_but_late(analysis, chosen.incremental_cost)
    if cheaper:
        option, shortfall = cheaper
        sentences.append(
            f"{option.supplier} costs less ({currency} {option.incremental_cost:.2f} extra) "
            f"but still leaves {shortfall}."
        )
    return " ".join(sentences)


def _late_orders(impacts) -> str:
    """'60 units short on order CO-1001', or '' when every order is on time."""
    parts = [
        f"{i.shortage_at_due_date} units short on order {i.order_id}"
        for i in impacts
        if i.shortage_at_due_date > 0
    ]
    return " and ".join(parts)


def _cheaper_but_late(analysis, chosen_cost) -> Optional[tuple]:
    """The cheapest option that costs less than the choice but misses a deadline."""
    candidates = [
        o for o in analysis.options
        if o.incremental_cost < chosen_cost and _late_orders(o.orders)
    ]
    if not candidates:
        return None
    option = min(candidates, key=lambda o: o.incremental_cost)
    return option, _late_orders(option.orders)


__all__ = ["explain_without_ai", "WAITING"]
