import frappe


def execute():
    frappe.db.sql("""
        ALTER TABLE `tabAction item`
        CHANGE COLUMN `ulb1` `ulb` VARCHAR(255)
    """)