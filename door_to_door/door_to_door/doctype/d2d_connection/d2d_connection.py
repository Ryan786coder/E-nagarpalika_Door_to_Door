# # Copyright (c) 2024, SRIT and contributors
# # For license information, please see license.txt

import frappe
import json
from frappe.model.document import Document
import re


class D2DConnection(Document):
    pass
# 	def validate(self):
# 		self.validate_aadhar_number()
# 		self.validate_mobile_number()
	
# 	def validate_mobile_number(self):
# 		if self.mobile_number:
# 			# Check if mobile_number is a 10-digit number
# 			if not re.fullmatch(r"\d{10}", self.mobile_number):
# 				frappe.throw("Mobile number must be exactly 10 digits and contain only numbers.")
# 	def validate_aadhar_number(self):
# 		if self.aadhaar_number:
# 		# Check if aadhaar_number is a 12-digit number
# 			if not re.fullmatch(r"\d{12}", self.aadhaar_number):
# 				frappe.throw("Aadhaar number must be exactly 12 digits and contain only numbers.")
	
# @frappe.whitelist()
# def get_start_dates(doc):
#     doc = json.loads(doc)
#     ulb = doc.get('ulb') 
#     rate_zone = doc.get('rate_zone')
#     property_type = doc.get('property_type')

#     ulb_data = frappe.get_all('D2D Rate Configuration Master', filters={'ulb': ulb})
#     if not ulb_data:
#         return []

   

#     if ulb == "0152":
#         start_dates = frappe.get_all(
#             'Rate Config Child',
#             filters={
#                 'parent': ulb_data[0]['name'],
#                 'rate_zone': rate_zone,
#                 'connection_type': property_type
#             },
#             fields=['start_date'],
#             distinct=True
#         )
#         return [d['start_date'] for d in start_dates]
#     else:
#         return []

# @frappe.whitelist()
# def indore_fixed_rate(doc):
#     doc = json.loads(doc)
#     ulb = doc.get('ulb') 
#     rate_zone = doc.get('rate_zone')
#     property_type = doc.get('property_type')
#     start_date = doc.get('mapping_date')

#     ulb_data = frappe.get_all('D2D Rate Configuration Master', filters={'ulb': ulb})
#     if not ulb_data:
#         return []

#     if ulb == "0152":
#         indore_connections = frappe.get_all(
#             'Rate Config Child',
#             filters={
#                 'start_date': start_date,
#                 'parent': ulb_data[0]['name'],
#                 'rate_zone': rate_zone,
#                 'connection_type': property_type
#             },
#             fields=['rate', 'start_date'],
#             distinct=True
#         )
#         return indore_connections
#     else:
#         return []
