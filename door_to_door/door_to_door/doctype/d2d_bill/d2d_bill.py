# Copyright (c) 2025, SRIT India Pvt Ltd and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document
from frappe.utils import getdate


class D2DBill(Document):
	def autoname(self):
		# Get fiscal year start year from assessment_year
		if self.assessment_year:
			fiscal_year = frappe.get_doc("Fiscal Year", self.assessment_year)
			fiscal_start_year = getdate(fiscal_year.year_start_date).year
		else:
			# Fallback to current fiscal year
			from erpnext.accounts.utils import get_fiscal_year
			fiscal_year = get_fiscal_year(frappe.utils.today(), as_dict=True)
			fiscal_start_year = getdate(fiscal_year.year_start_date).year
		
		# Generate name in format: DB-{ulb}-{fiscal_year_start}-{number}
		prefix = f"DB-{self.ulb}-{fiscal_start_year}-"
		
		# Get the next number for this prefix
		last_bill = frappe.db.sql("""
			SELECT name FROM `tabD2D Bill` 
			WHERE name LIKE %s 
			ORDER BY name DESC 
			LIMIT 1
		""", (prefix + "%",))
		
		if last_bill:
			# Extract the number from the last bill
			last_name = last_bill[0][0]
			try:
				last_number = int(last_name.split("-")[-1])
				next_number = last_number + 1
			except (ValueError, IndexError):
				next_number = 1
		else:
			next_number = 1
		
		# Format the number with leading zeros (7 digits)
		self.name = f"{prefix}{next_number:07d}"
		
	def validate(self):
		self.validate_billing_type()
	
	def validate_billing_type(self):
		"""Validate billing type field"""
		if self.billing_type and self.billing_type not in ["Monthly", "Yearly"]:
			frappe.throw(_("Billing Type must be either 'Monthly' or 'Yearly'"))
	
	def before_save(self):
		"""Set default billing type if not provided"""
		if not self.billing_type:
			self.billing_type = "Monthly"
