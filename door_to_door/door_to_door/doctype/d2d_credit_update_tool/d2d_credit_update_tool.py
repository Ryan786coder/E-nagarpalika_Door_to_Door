# Copyright (c) 2026, SRIT India Pvt Ltd and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document
from door_to_door.utils.common import settle_door_to_door_demand ,get_formatted_address_from_d2d_id ,d2d_log_error, send_sms_template_d2d, settle_uncleared_d2d_demands



class D2DCreditUpdateTool(Document):
	@frappe.whitelist()
	def update_total_payable(self):
		frappe.enqueue(
			self.update_cash_desk_total_payable,
			queue="long",
			timeout=6000
		)
  	

	def update_cash_desk_total_payable(self):

		if not self.posting_date:
			frappe.log_error("Posting date missing", "Cash Desk Update Failed")
			return

		try:
			
			records = frappe.get_all(
				"Cash Desk",
				filters={
					"total_payable": 0,
					"advance": (">", 0),
					"posting_date": self.posting_date
				},
				pluck="name"
			)

			if not records:
				return

			
			frappe.db.sql("""
				UPDATE `tabCash Desk`
				SET total_payable = advance + total_current_dues
				WHERE total_payable = 0
				AND advance > 0
				AND posting_date = %s
			""", self.posting_date)

			
			for name in records:
				try:
					doc = frappe.get_doc("Cash Desk", name)

					doc.save_payment_entry()

				except Exception:
					frappe.log_error(
						frappe.get_traceback(),
						f"Failed for Cash Desk: {name}"
					)

			frappe.db.commit()

		except Exception:
			d2d_log_error("update_cash_desk_total_payable",frappe.get_traceback(),"")