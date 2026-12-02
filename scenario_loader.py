"""Connect confirmed supplier delay details to the fictional business scenario."""

import json
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Mapping, Union

from impact import CustomerOrder, DisruptionAnalysis, RecoveryOption, Shipment, analyze_disruption


def analyze_scenario(
    confirmed_delay: Mapping[str, object],
    scenario_path: Union[str, Path],
) -> DisruptionAnalysis:
    """Analyze a confirmed whole-shipment delay against a scenario JSON file.

    The mapping uses po_number, part_number, quantity, and revised_arrival_on,
    matching the confirmation form. The arrival may be a date or an ISO string.
    This single-purchase-order scenario supports delays to the entire shipment.
    Reject mismatched details so another part's inventory is never used.
    """
    scenario = json.loads(Path(scenario_path).read_text(encoding="utf-8"))
    purchase_order = scenario["purchase_order"]
    if confirmed_delay.get("po_number") != purchase_order["po_number"]:
        raise ValueError("Confirmed purchase order does not match this scenario")
    if confirmed_delay.get("part_number") != scenario["component"]["part_number"]:
        raise ValueError("Confirmed part number does not match this scenario")

    quantity = confirmed_delay.get("quantity")
    if type(quantity) is not int or quantity <= 0:
        raise ValueError("Confirmed quantity must be a positive whole number")
    if quantity != purchase_order["quantity"]:
        raise ValueError("This scenario requires a delay to the entire purchase order quantity")

    arrival = confirmed_delay.get("revised_arrival_on")
    if isinstance(arrival, str):
        try:
            arrival = date.fromisoformat(arrival)
        except ValueError as error:
            raise ValueError("Confirmed arrival must be a valid YYYY-MM-DD date") from error
    if not isinstance(arrival, date) or isinstance(arrival, datetime):
        raise ValueError("Confirmed arrival must be a date or a YYYY-MM-DD string")

    orders = [
        CustomerOrder(row["order_id"], row["quantity"], date.fromisoformat(row["due_on"]))
        for row in scenario["customer_orders"]
    ]
    offers = [
        RecoveryOption(
            row["supplier"],
            Shipment(
                row["quantity"], date.fromisoformat(row["arrives_on"]), Decimal(row["unit_cost"])
            ),
            Decimal(row["extra_fees"]),
        )
        for row in scenario["replacement_offers"]
    ]
    return analyze_disruption(
        as_of=date.fromisoformat(scenario["as_of"]),
        on_hand=scenario["inventory"]["on_hand"],
        orders=orders,
        delayed_shipment=Shipment(quantity, arrival, Decimal(purchase_order["unit_cost"])),
        options=offers,
    )
