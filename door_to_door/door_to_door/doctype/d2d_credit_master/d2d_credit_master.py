# Copyright (c) 2024, SRIT India Pvt Ltd and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document


class D2DCreditMaster(Document):
    
    pass
    # def validate(self):
    #     if self.delete_credit == 1:
    #         self.on_delete_credit()

    # def on_trash(self):
    #     self.on_delete_credit()

    # def on_delete_credit(self):
    #     cash_desk_id = self.receipt_no
    #     if cash_desk_id:
    #         try:
    #             record = frappe.get_doc('Cash Desk', cash_desk_id)
    #             if self.type == "Fees":
    #                 record.total_payment -= record.fees_amount
    #                 record.fees_amount = 0
    #             elif self.type == "Arrear":
    #                 record.total_payment -= record.arrear_fees
    #                 record.arrear_fees = 0
    #             elif self.type == "Advance":
    #                 record.total_payment -= record.advance
    #                 record.advance = 0
    #                 record.balance_advance=0
    #             else:
    #                 frappe.throw("Unable to Delete Credit")
                
            
    #             record.save(ignore_permissions=True)
    #             frappe.db.commit()

    #             if record.fees_amount == 0 and record.arrear_fees == 0 and record.advance == 0 and record.total_payment == 0:
    #                 frappe.delete_doc('Cash Desk', cash_desk_id, ignore_permissions=True)
    #                 frappe.db.commit()

    #         except frappe.DoesNotExistError:
    #             frappe.log_error(f"Record with ID {cash_desk_id} not found in Cash Desk", "Update Failed")


@frappe.whitelist()
def update_credit_master_cash_desk_id(cash_desk_id, d2d_credit_master_name):
    """Update the cash-desk ID in the D2D Credit Master."""
    try:
        credit_master = frappe.get_doc("D2D Credit Master", d2d_credit_master_name)
        credit_master.receipt_no = cash_desk_id
        credit_master.save()
        frappe.db.commit()
        return "success"
    except Exception as e:
        frappe.log_error(message=str(e), title="Error updating cash-desk ID in D2D Credit Master")
        return "error"
