import frappe
from door_to_door.utils.common import d2d_log_error

@frappe.whitelist()
def update_demand_collection_summary():
    try:
        from door_to_door.door_to_door.doctype.d2d_ulb_demand_collection_summary.d2d_ulb_demand_collection_summary import update_all_summaries
        update_all_summaries()
    except Exception as e:
        error = frappe.get_traceback()
        d2d_log_error(
            "update_demand_collection_summary Cronjob",
            e,
            None
        )

