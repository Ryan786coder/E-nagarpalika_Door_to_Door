# Copyright (c) 2024, SRIT India Pvt Ltd and contributors
# For license information, please see license.txt

# import frappe
from frappe.model.document import Document


class D2DRateConfigurationMaster(Document):
	pass

# @frappe.whitelist()
# def get_usage_factore_code(doctype, txt, searchfield, start, page_len, filters):
#     # frappe.throw("usage of D2DRateConfigurationMaster.............")
#     usage_factor_code=frappe.get_all(
#         'D2D Usage Factor',
# 		fields=['usage_factor'],
# 		filters={'ulb': filters['ulb']}
# 	)
#     usage_factor_list = [entry['usage_factor'] for entry in usage_factor_code]
#     return [(code,) for code in usage_factor_list]
