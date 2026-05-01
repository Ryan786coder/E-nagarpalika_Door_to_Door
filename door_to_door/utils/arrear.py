import frappe
import json
from datetime import date


def get_current_financial_year():
    today = date.today()
    current_year = today.year

    if today >= date(current_year, 4, 1):
        financial_year = f"{current_year}-{str(current_year + 1)[-2:]}"
    else:
        financial_year = f"{current_year - 1}-{str(current_year)[-2:]}"
    
    # print(f"Current Financial Year: {financial_year}")
    return financial_year


@frappe.whitelist()
def update_arrear_fees(filters=None):
    """Enqueue the update arrear fees job as a long-running task."""
    if filters and isinstance(filters, str):
        filters = json.loads(filters)

    frappe.enqueue(
        process_update_arrear_fees,
        filters=filters,
        queue="long",
        timeout=10000
    )

    return {
        "status": "success",
        "message": f"Update Arrear records for ULB and ward have been enqueued for processing."
    }
    # return {"status": "success", "message": "Arrear fee update has been enqueued."}

@frappe.whitelist()
def process_update_arrear_fees(filters=None):
    """Process arrear fee update in batches for D2D Demand Master."""
    if filters is None:
        filters = {}

    current_financial_year = get_current_financial_year()

    # Fetch all demands that are not cleared
    demands = frappe.get_all(
        'D2D Demand Master',
        filters={'clear': 0, **filters},
        fields=["name", "balance_fees", "ass_year", "arrear_fees"]
    )

    # print(f"Demands fetched: {len(demands)}")
    if not demands:
        return {"status": "error", "message": "No demands found for the given filters."}

    batch_size = 2500  # Process in batches
    for i in range(0, len(demands), batch_size):
        batch = demands[i:i + batch_size]

        frappe.enqueue(
            process_arrear_fees_batch,
            batch=batch,
            current_financial_year=current_financial_year,
            queue="long",
            timeout=10000
        )

    return {"status": "success", "message": "Arrear fees update is being processed in batches."}

@frappe.whitelist()
def process_arrear_fees_batch(batch, current_financial_year):
    """Process a batch of arrear fee updates."""
    messages = []

    for demand in batch:
        ass_year = demand['ass_year']
        # print(f"Processing demand: {demand['name']} with bill year: {ass_year}")

        if current_financial_year > ass_year:
            balance_fee = float(demand['balance_fees'] or 0.0)

            if float(demand['arrear_fees'] or 0.0) == 0.0:
                frappe.db.set_value('D2D Demand Master', demand['name'], {
                    'arrear_fees': balance_fee,
                    'arrear_balance': balance_fee
                })
                messages.append(f"Updated arrear fees for {demand['name']} to {balance_fee}.")
            else:
                messages.append(f"Arrear fees for {demand['name']} already set to {demand['arrear_fees']}. No update needed.")

            frappe.db.set_value('D2D Demand Master', demand['name'], 'balance_fees', 0.0)
        else:
            messages.append(f"Demand {demand['name']} is not eligible for arrear update.")

    frappe.db.commit()
    return {"status": "success", "messages": messages}

