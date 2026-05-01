# Copyright (c) 2024, SRIT India Pvt Ltd and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document
from door_to_door.utils.common import d2d_log_error
from datetime import datetime
from frappe import _
from door_to_door.utils.common import settle_door_to_door_demand,set_settlement_flag

class D2DCreditModification(Document):
	@frappe.whitelist(allow_guest=True)
	def get_credit_modification_data(self):
		d2d_connection_doc = frappe.get_doc('D2D Connection', self.d2d_id)
		ward= frappe.db.get_value('Ward', d2d_connection_doc.ward, 'ward_name') if d2d_connection_doc.ward else "N/A"
		zone= frappe.db.get_value('Zone', d2d_connection_doc.zone, 'zone_name') if d2d_connection_doc.zone else "N/A"
		colony = frappe.db.get_value('Colony', d2d_connection_doc.colony, 'colony') if d2d_connection_doc.colony else "N/A"
		address = ", ".join(filter(None, [ward, zone, colony]))
		
		self.ulb=d2d_connection_doc.ulb
		self.consumer_name=d2d_connection_doc.applicant_name_in_english
		self.zone=d2d_connection_doc.zone
		self.ward=d2d_connection_doc.ward
		self.colony=colony
		self.old_id=d2d_connection_doc.old_door_to_door_id
		self.address=address

	@frappe.whitelist()
	def set_delete_credit_details(self):

		credit_details=frappe.db.get_list('D2D Credit Master', 
			filters={'d2did': str(self.d2d_id), 'delete_credit':0 },
			fields=["year_ass","zmonth", "posting_date", "receipt_date","name", "receipt_no","amount"]
		)

		self.credit_list_add_table=[]
		self.credit_list_delete_table=[]
		for d2d_credit in credit_details:

			self.append(
				"credit_list_delete_table",
				{
					"fiscal_year":d2d_credit['year_ass'],
					"month":d2d_credit['zmonth'],
					"receipt_date":d2d_credit['receipt_date'] or d2d_credit['posting_date'],
					"credit_id": d2d_credit['name'],
					"receipt_number": d2d_credit['receipt_no'],
					"fees_amount":d2d_credit['amount'],
					"amount":d2d_credit['zmonth'],
					"door_to_door_id":self.d2d_id
				}
			)
		return True

	@frappe.whitelist()
	def modify_credit_corrections(self):
		try:
			lic_mst_doc = frappe.get_doc("D2D Connection",self.d2d_id)
			if self.total_amount <= 0:
				frappe.throw(_("Amount is required. Please enter a value greater than 0."))
			self.save()
						
			for demand_type_row in self.credit_list_add_table:
				d2d_credit = frappe.new_doc("D2D Credit Master")
				d2d_credit.ulb = lic_mst_doc.ulb
				d2d_credit.d2did = str(self.d2d_id)
				d2d_credit.posting_date = demand_type_row.receipt_date
				d2d_credit.year_ass = demand_type_row.fiscal_year
				d2d_credit.credit_type = "Cash"

				d2d_credit.zmonth = demand_type_row.month
				d2d_credit.amount = demand_type_row.fees_amount
				d2d_credit.remark = self.remark
				d2d_credit.receipt_no = demand_type_row.receipt_number

				d2d_credit.credit_modification_no = self.name
				d2d_credit.zone = lic_mst_doc.zone
				d2d_credit.ward =  lic_mst_doc.ward
				d2d_credit.is_credit_system_generated = 1
				d2d_credit.cashier_id = frappe.session.user

				d2d_credit.cr_date = datetime.now()
				d2d_credit.receipt_date = datetime.now()

				d2d_credit.flags.ignore_permissions = True
				d2d_credit.save()
			set_settlement_flag(self.d2d_id)
			settle_door_to_door_demand(self.d2d_id)

			return {"status": "success", "message": _("Credit created successfully.")}
		except Exception as e:
			d2d_log_error("D2D Modify Arrear Create Credit Error", frappe.get_traceback(), self.d2d_id)


	@frappe.whitelist()
	def delete_arrear_modi_credit(self):
		try:
			checked_rows = []
			unchecked_rows = []

			for row in self.credit_list_delete_table:
				if row.get("__checked"):
					credit_doc = frappe.get_doc("D2D Credit Master", row.credit_id)
					credit_doc.delete_credit = 1
					credit_doc.del_reason = "Delete from credit modification"
					credit_doc.del_remark = self.remark
					credit_doc.save()
					checked_rows.append(row)
				else:
					unchecked_rows.append(row)
			
			if not checked_rows:
				frappe.throw(_("Please select at least one credit to delete."))
				
			self.set("credit_list_delete_table", checked_rows)
			self.save()
			set_settlement_flag(self.d2d_id)
			settle_door_to_door_demand(self.d2d_id)
			return{"status": "success", "message": _("Selected credit deleted successfully.")}
		
		except Exception as e:
			d2d_log_error("D2D Credit Modification Delete Credit Error", frappe.get_traceback())


	@frappe.whitelist()
	def demand_calculation_detail(self):

		try:

			for row in self.credit_list_add_table:
				fees_amount = row.get("fees_amount", 0)
				if isinstance(fees_amount, (int, float)) and fees_amount < 0:
					self.total_amount=0
					frappe.throw(_("Fees amount cannot be negative. Please enter a valid positive amount."))
			
			self.total_amount = sum(row.get("fees_amount", 0) for row in self.credit_list_add_table if isinstance(row.get("fees_amount"), (int, float)))
		except Exception as e:
			d2d_log_error("demand_calculation_detail function error", frappe.get_traceback(), self.d2d_id)
