import frappe
from door_to_door.utils.common import d2d_log_error

def create_missing_d2d_credit_master():
    cashdesk_ids = frappe.db.sql("""
        SELECT cd.name
        FROM `tabCash Desk` cd
        LEFT JOIN `tabD2D Credit Master` cm
            ON cm.cashdesk_id = cd.name
        WHERE
            cd.payment_status = 'Completed'
            AND cm.name IS NULL
    """, pluck="name")

    if not cashdesk_ids:
        d2d_log_error("create_missing_d2d_credit_master", "No pending Cash Desk records found", None)
        return

    total = len(cashdesk_ids)
    success_count = 0
    fail_count = 0
    skipped_count = 0
    results = []

    for cashdesk_id in cashdesk_ids:
        try:
            # Extra safety
            if frappe.db.exists("D2D Credit Master", {"cashdesk_id": cashdesk_id}):
                skipped_count += 1
                results.append({
                    "cashdesk_id": cashdesk_id,
                    "status": "SKIPPED",
                    "message": "Credit already exists"
                })
                continue

            cd = frappe.get_doc("Cash Desk", cashdesk_id)
            cd.save_payment_entry()
            frappe.db.commit()

            success_count += 1
            results.append({
                "cashdesk_id": cashdesk_id,
                "status": "SUCCESS",
                "message": "Credit Master created successfully"
            })

        except Exception as e:
            frappe.db.rollback()
            fail_count += 1

            error = frappe.get_traceback()
            d2d_log_error(
                "create_missing_d2d_credit_master Cronjob",
                error,
                cashdesk_id
            )

            results.append({
                "cashdesk_id": cashdesk_id,
                "status": "FAILED",
                "message": str(e)
            })

    # Final summary tracking
    summary = (
        f"Total: {total}, "
        f"Success: {success_count}, "
        f"Failed: {fail_count}, "
        f"Skipped: {skipped_count}"
    )

    # Store summary in your custom log
    d2d_log_error(
        "create_missing_d2d_credit_master Cron Summary",
        summary,
        None
    )

    return {
        "total": total,
        "success": success_count,
        "failed": fail_count,
        "skipped": skipped_count,
        "details": results
    }

            