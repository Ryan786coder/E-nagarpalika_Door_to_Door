# Copyright (c) 2025, SRIT India Pvt Ltd and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document
from frappe import _
from door_to_door.utils.common import d2d_log_error, send_sms_template_d2d
from door_to_door.controllers.queries import mask_sensitive_data

class D2DFreeze(Document):

	# def after_save(self):
	# 	self.freeze_unfreeze_sms(self.action_type)

	@frappe.whitelist()
	def save_connection(self):
		try:
			status=self.freeze_unfreeze_record()
			action_status="Freeze"
			if self.action_type == "Freeze":
				action_status="Unfreeze"
			else:
				action_status="Freeze"

			if status['status']=="error":
				frappe.msgprint(_(f"D2D Connection {action_status} failed"))
			return {"status": "success", "message": f"The record has been {action_status} successfully."}
		
		except Exception as e:
			d2d_log_error("save_connection", frappe.get_traceback(), self.door_to_door_id)
	
	@frappe.whitelist()
	def freeze_unfreeze_sms(self):
		d2d_url = "https://enagarpalika.mp.gov.in"
		if self.action_type == "Freeze":
			try:
				# ulb_name=frappe.db.get_value("ULB", self.ulb, "ulb_name") if self.ulb else None
				sms_content=f"Dear Citizen, Your Door-To-Door Connection no. {self.door_to_door_id} Unfreeze request reference {self.name} has been received.Please check the official website {d2d_url} for further updates.Urban Development & Housing Department, GoMP."
				sms_template_id="1007672541251720567"
				send_sms_template_d2d(self.mobile,sms_content,sms_template_id,"Error Send SMS Template for Demand Amount")
			except Exception as e:
				d2d_log_error(" Error New D2D Application SMS .", frappe.get_traceback(),self.ulb)
		elif self.action_type == "Unfreeze":
			try:
				ulb_name=frappe.db.get_value("ULB", self.ulb, "ulb_name") if self.ulb else None
				sms_content=f"Dear Citizen, Your Door-To-Door Connection No. {self.door_to_door_id} Freeze request reference no. {self.name} has been received. Please check the official website {d2d_url} for further updates.Urban Development & Housing Department, GoMP."
				sms_template_id="1007032901358643089"
				send_sms_template_d2d(self.mobile,sms_content,sms_template_id,"Error Send SMS Template for Demand Amount")
			except Exception as e:
				d2d_log_error(" Error New D2D Application SMS .", frappe.get_traceback(),self.ulb)

	@frappe.whitelist()
	def set_connection_value(self):
		try:
			details = frappe.get_doc('D2D Connection', self.door_to_door_id)

			self.ulb_code = details.ulb
			self.ulb = frappe.db.get_value("ULB", details.ulb, "ulb_name") or details.ulb
			self.old_door_to_door_id = details.old_door_to_door_id
			self.door_to_door_id = details.name
			if details.freeze_connection == 1:
				self.action_type = "Freeze"
			else:
				self.action_type = "Unfreeze"
			self.owner_name = details.applicant_name_in_english
			self.email = details.email_id
			self.mobile = details.mobile_number
			self.aadhaar_number = mask_sensitive_data(details.aadhaar_number)
			self.samagra_id = mask_sensitive_data(details.samagra_id)
			self.property_id = details.property_id
			self.fathers_name = details.fathershusband_name_in_english
			self.old_property_id = details.old_property_id

			self.house_number = details.house_number_in_english
			self.ward = details.ward
			self.zone = details.zone
			self.colony = frappe.db.get_value('Colony', details.colony, 'colony') if details.colony else None

			self.locality = details.localityin_english
			self.city = details.city
			self.postal_code = details.postal_code

			self.corresp_house_number = details.corresondence_house_no

			self.corresondence_ward = details.corresondence_ward
			self.corresondence_zone = details.corresondence_zone
			self.corresondence_colony = frappe.db.get_value('Colony', details.corresondence_colony, 'colony') if details.corresondence_colony else None

			self.corresondence_locality = details.corresondence_locality
			self.corresondence_city = details.corresondence_city
			self.corresp_postal_code = details.corresondence_postal_code

			self.property_type =  details.property_type
			self.property_type_name =  frappe.db.get_value('D2D Property Type', details.property_type, 'connection_type_text') if details.property_type else None
			self.rate_zone = details.rate_zone
			self.usage_factor = details.usage_factor
			self.usage_factor_name =  frappe.db.get_value('D2D Usage Factor', details.usage_factor, 'usage_factor_test') if details.usage_factor else None

			self.connection_type = details.property_type 
			self.connection_type_name =  frappe.db.get_value('D2D Property Type', details.property_type, 'connection_type_text') if details.property_type else None
			self.usage_factor_quality = ""
			self.rate = details.rate

		except Exception as e:
			d2d_log_error("set_connection_value", frappe.get_traceback(), self.door_to_door_id)

	def freeze_unfreeze_record(self):
		try:
			d2d_doc = frappe.get_doc('D2D Connection', self.door_to_door_id)
			if self.action_type == "Unfreeze":
				d2d_doc.freeze_connection = True
			elif self.action_type == "Freeze":
				d2d_doc.freeze_connection = False
			d2d_doc.save(ignore_permissions=True)
			# self.freeze_unfreeze_sms(self.action_type)
			return {"status": "success", "message": f"The record has been {self.action_type} successfully."}
		except Exception as e:
			d2d_log_error("freeze_record", frappe.get_traceback(), self.door_to_door_id)
			return {"status": "error", "message": str(e)}