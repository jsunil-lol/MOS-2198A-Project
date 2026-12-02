"""Supplier Rescue AI — Streamlit app.

The four steps on the page:
  1. Email received  -> Claude reads the delay email; the presenter confirms it
  2. Impact          -> impact.py works out which customer orders fall short
  3. Options         -> each backup supplier, on extra cost and units short
  4. Recommendation  -> code picks the option; Claude explains it and drafts emails

Without an API key the whole sample scenario still runs: step 1 uses Claude's
recorded reply to the sample email, and step 4 uses wording written by code.
"""

import json
from pathlib import Path

import anthropic
import streamlit as st

import claude_client
from explanation import WAITING, choose_recommendation, explain_recovery
from offline_explanation import explain_without_ai
from scenario_loader import analyze_scenario
from supplier_delay import (
    FIELD_LABELS,
    FIELDS,
    DelayExtraction,
    ExtractionError,
    extract_supplier_delay,
    load_saved_extraction,
)

DATA_DIR = Path(__file__).parent / "data"
SAMPLE_EMAIL_PATH = DATA_DIR / "sample_delay_email.txt"
SAVED_EXTRACTION_PATH = DATA_DIR / "sample_extraction.json"
SCENARIO_PATH = DATA_DIR / "demo_scenario.json"

st.set_page_config(page_title="Supplier Rescue AI", page_icon="🛟", layout="wide")

HAS_KEY = claude_client.has_api_key()


def reset_from(step: int) -> None:
    """Clear results from `step` onwards when earlier inputs change."""
    keys = {1: ["extraction", "extraction_source", "extraction_error"],
            2: ["confirmed_delay"],
            4: ["explanation", "explanation_for"]}
    for s, names in keys.items():
        if s >= step:
            for name in names:
                st.session_state.pop(name, None)


def money(value, currency: str) -> str:
    return f"{currency} {value:,.2f}"


def short(units: int) -> str:
    return "on time" if units == 0 else f"{units} short"


# --- Header ------------------------------------------------------------------
st.title("🛟 Supplier Rescue AI")
st.subheader("When a supplier fails to deliver, figure out what to do next.")
st.write(
    "Paste a supplier delay email. Supplier Rescue AI finds the affected customer "
    "orders, compares alternative suppliers, and recommends the most cost-effective "
    "way to still meet every deadline."
)

steps = [
    ("1. Email received", "Claude reads the delay notice; you confirm it."),
    ("2. Impact", "Which customer orders fall short if we wait."),
    ("3. Options", "Each backup supplier on cost and units short."),
    ("4. Recommendation", "Code picks; Claude explains and drafts emails."),
]
for col, (title, desc) in zip(st.columns(len(steps)), steps):
    with col.container(border=True):
        st.markdown(f"**{title}**")
        st.caption(desc)

st.divider()

# --- Step 1: Email received --------------------------------------------------
st.header("1. Email received")

if st.button("Load sample email", key="load_sample", disabled=not SAMPLE_EMAIL_PATH.exists()):
    st.session_state.email_text = SAMPLE_EMAIL_PATH.read_text()
    reset_from(1)

email_text = st.text_area("Paste the supplier's delay email", key="email_text", height=230)
is_sample = (SAMPLE_EMAIL_PATH.exists()
             and email_text.strip() == SAMPLE_EMAIL_PATH.read_text().strip())

if not HAS_KEY:
    st.info(
        "No API key is set, so Claude can't read the email live. "
        + ("Use the saved result for the sample email, or enter the details by hand."
           if is_sample else "Enter the details by hand, or load the sample email.")
    )

b1, b2, b3 = st.columns([1.2, 1.4, 1.3])
extract_clicked = b1.button(
    "Extract delay details", key="extract", type="primary",
    disabled=not (HAS_KEY and email_text.strip()),
)
saved_clicked = b2.button(
    "Use saved sample result", key="use_saved",
    disabled=not (is_sample and SAVED_EXTRACTION_PATH.exists()),
    help="Claude's recorded reply to the sample email, checked by the same rules.",
)
manual_clicked = b3.button("Enter details by hand", key="manual")

if extract_clicked:
    reset_from(1)
    with st.spinner("Claude is reading the email..."):
        try:
            st.session_state.extraction = extract_supplier_delay(email_text)
            st.session_state.extraction_source = "live"
        except ExtractionError as e:
            st.session_state.extraction_error = str(e)
if saved_clicked:
    reset_from(1)
    try:
        st.session_state.extraction = load_saved_extraction(SAVED_EXTRACTION_PATH)
        st.session_state.extraction_source = "saved"
    except ExtractionError as e:
        st.session_state.extraction_error = str(e)
if manual_clicked:
    reset_from(1)
    st.session_state.extraction = DelayExtraction(None, None, None, None, FIELDS, ())
    st.session_state.extraction_source = "manual"

if st.session_state.get("extraction_error"):
    st.error(st.session_state.extraction_error + " You can also enter the details by hand.")

extraction = st.session_state.get("extraction")
if extraction is not None:
    source = st.session_state.get("extraction_source")
    if source == "saved":
        st.caption("📼 Saved result: Claude's recorded reply to this sample email, "
                   "checked by the same rules as a live reply.")
    if source == "manual":
        st.info("Type the four details from the email, then confirm.")
    elif extraction.complete:
        st.success("All four details were found. Check them, then confirm.")
    else:
        names = ", ".join(FIELD_LABELS[f] for f in extraction.missing)
        st.warning(f"Missing or unclear: **{names}**. Fill these in before confirming.")
    for note in extraction.notes:
        st.caption(f"⚠️ {note}")

    def flag(field: str) -> str:
        return " ⚠️" if source != "manual" and field in extraction.missing else ""

    with st.form("confirm_delay"):
        c1, c2, c3, c4 = st.columns(4)
        po = c1.text_input(FIELD_LABELS["po_number"] + flag("po_number"),
                           value=extraction.po_number or "")
        part = c2.text_input(FIELD_LABELS["part_number"] + flag("part_number"),
                             value=extraction.part_number or "")
        qty = c3.number_input(FIELD_LABELS["quantity"] + flag("quantity"),
                              value=extraction.quantity, min_value=1, step=1)
        arrival = c4.date_input(FIELD_LABELS["revised_arrival_on"] + flag("revised_arrival_on"),
                                value=extraction.revised_arrival_on, format="YYYY-MM-DD")
        confirmed = st.form_submit_button("Confirm details")

    if confirmed:
        if not (po.strip() and part.strip() and qty and arrival):
            st.error("Fill in all four details before confirming.")
        else:
            reset_from(2)
            st.session_state.confirmed_delay = {
                "po_number": po.strip(),
                "part_number": part.strip(),
                "quantity": int(qty),
                "revised_arrival_on": arrival,
            }

confirmed_delay = st.session_state.get("confirmed_delay")
if confirmed_delay:
    st.success(
        f"Confirmed: {confirmed_delay['quantity']} × {confirmed_delay['part_number']} "
        f"on {confirmed_delay['po_number']}, now arriving "
        f"{confirmed_delay['revised_arrival_on']:%Y-%m-%d}."
    )

# --- Steps 2–4 run only on confirmed details --------------------------------
analysis = None
if confirmed_delay:
    try:
        analysis = analyze_scenario(confirmed_delay, SCENARIO_PATH)
    except ValueError as e:
        st.error(f"These details don't match the demo scenario: {e}. Check them above.")

if analysis is not None:
    scenario = json.loads(SCENARIO_PATH.read_text(encoding="utf-8"))
    currency = scenario["currency"]
    orders = {row["order_id"]: row for row in scenario["customer_orders"]}
    choice = choose_recommendation(analysis)

    # --- Step 2: Impact ------------------------------------------------------
    st.divider()
    st.header("2. Impact: what happens if we just wait")
    st.caption(
        f"{scenario['inventory']['on_hand']} {scenario['component']['description'].lower()}s "
        f"on hand as of {scenario['as_of']}. Stock goes to the earliest-due order first."
    )
    st.dataframe([
        {
            "Customer order": i.order_id,
            "Units ordered": orders[i.order_id]["quantity"],
            "Due": orders[i.order_id]["due_on"],
            "Short on due date": i.shortage_at_due_date,
            "Fully supplied on": (i.projected_fulfillment_on.isoformat()
                                  if i.projected_fulfillment_on else "not enough supply"),
        }
        for i in analysis.baseline
    ], hide_index=True, width="stretch")
    late = [i for i in analysis.baseline if i.shortage_at_due_date]
    if late:
        st.warning("If we wait: " + "; ".join(
            f"**{i.order_id}** is {i.shortage_at_due_date} units short on its due date "
            f"({orders[i.order_id]['due_on']})" for i in late) + ".")
    else:
        st.success("If we wait, every order is still on time.")

    # --- Step 3: Options -----------------------------------------------------
    st.header("3. Options: compare the backup suppliers")
    rows = [(WAITING, 0, analysis.baseline)] + [
        (o.supplier, o.incremental_cost, o.orders) for o in analysis.options
    ]
    table = []
    for supplier, cost, impacts in rows:
        on_time = all(i.shortage_at_due_date == 0 for i in impacts)
        row = {"Option": ("⭐ " if choice and supplier == choice.supplier else "") + supplier,
               "Extra cost": money(cost, currency)}
        for i in sorted(impacts, key=lambda i: i.order_id):
            row[f"{i.order_id} (due {orders[i.order_id]['due_on']})"] = short(i.shortage_at_due_date)
        row["Meets every deadline"] = "✅ yes" if on_time else "❌ no"
        table.append(row)
    st.dataframe(table, hide_index=True, width="stretch")
    st.caption("Extra cost = (new unit price − original unit price) × units replaced + rush fees. "
               "Calculated by code, not AI.")

    # --- Step 4: Recommendation ----------------------------------------------
    st.header("4. Recommendation")
    if choice is None:
        st.error("No option meets every customer deadline. A person must decide.")
    elif choice.is_waiting:
        st.success("**Recommended: wait for the original shipment.** Every order stays on time "
                   "at no extra cost.")
    else:
        st.success(f"**Recommended: {choice.supplier}** — {money(choice.incremental_cost, currency)} "
                   "extra, and every customer order is on time.")
    st.caption("Chosen by code: the lowest-cost option that meets every customer deadline.")

    key = json.dumps(confirmed_delay, default=str, sort_keys=True)
    if st.session_state.get("explanation_for") != key:
        st.session_state.pop("explanation", None)

    if HAS_KEY:
        if st.button("Write explanation and draft emails with Claude", key="explain"):
            with st.spinner("Claude is writing the explanation and drafts..."):
                st.session_state.explanation = explain_recovery(analysis)
                st.session_state.explanation_for = key
    else:
        st.info("No API key, so this explanation was written by code instead of Claude. "
                "Draft emails need Claude.")
        st.write(explain_without_ai(analysis, currency))

    explanation = st.session_state.get("explanation")
    if explanation is not None:
        if explanation.recommendation:
            st.markdown("**Claude's explanation**")
            st.write(explanation.recommendation)
        else:
            st.write(explain_without_ai(analysis, currency))
        if explanation.needs_review:
            st.warning("**Needs review before use:**\n\n" + "\n".join(
                f"- {issue}" for issue in explanation.issues))
        else:
            st.caption("✅ Checked: every number is from the calculations, and the text "
                       "names the chosen option.")
        if explanation.supplier_email_draft:
            with st.expander("Draft email to the supplier"):
                st.text(explanation.supplier_email_draft)
        for draft in explanation.customer_email_drafts:
            if draft.text:
                with st.expander(f"Draft email to customer {draft.customer}"):
                    st.text(draft.text)
    st.caption("Drafts only. Nothing is sent automatically: a person reviews and approves "
               "every order and email.")

st.divider()

# --- Sidebar: Claude status and cost ----------------------------------------
with st.sidebar:
    st.header("Settings")
    st.caption(f"Model: `{claude_client.MODEL}`")

    if HAS_KEY:
        st.success("API key found in .env")
        if st.button("Test Claude connection", key="test_connection"):
            with st.spinner("Contacting Claude..."):
                try:
                    reply = claude_client.test_connection()
                    st.success(reply or "Connected.")
                except anthropic.AuthenticationError:
                    st.error("API key was rejected. Check ANTHROPIC_API_KEY in .env.")
                except anthropic.APIConnectionError:
                    st.error("Couldn't reach the Claude API. Check your internet connection.")
                except anthropic.APIStatusError as e:
                    st.error(f"Claude API error ({e.status_code}): {e.message}")
        usage = claude_client.usage_summary()
        cost = ("unknown" if usage.estimated_cost_usd is None
                else f"about US${usage.estimated_cost_usd:.4f}")
        st.caption(f"Claude calls so far: {usage.calls} · estimated cost {cost}")
    else:
        st.warning("No API key. The sample scenario still runs: use the saved sample result "
                   "in step 1. Add ANTHROPIC_API_KEY to .env to use Claude live.")

st.caption(
    "Class prototype. All suppliers, orders, and costs are fictional demonstration data."
)
