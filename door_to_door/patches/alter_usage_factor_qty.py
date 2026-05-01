import frappe

def execute():
    records = frappe.get_all("D2D Create New Connection",fields=["uom","usage_factor_quantity","name"])
    for record in records:
        old_value = record.usage_factor_quantity

        # 1️⃣ Move string → uom
        frappe.db.set_value(
            "D2D Create New Connection",
            record.name,
            "uom",
            old_value,
            update_modified=False
        )

        # 2️⃣ Force numeric reset
        frappe.db.set_value(
            "D2D Create New Connection",
            record.name,
            "usage_factor_quantity",
            0,
            update_modified=False
        )