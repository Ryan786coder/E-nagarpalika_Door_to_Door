# Copyright (c) 2025, SRIT India Pvt Ltd and contributors
# For license information, please see license.txt

# import frappe
import json
import frappe
import re
from frappe.model.document import Document
from frappe.model.mapper import get_mapped_doc
from frappe.utils import nowdate
from frappe import _
from door_to_door.utils.common import d2d_log_error
from door_to_door.controllers.queries import mask_sensitive_data


class UpdateDoorToDoorConnection(Document):

	def validate(self):
		self.save_connection_details()
		self.validate_mobile_number()
		# self.validate_email()
  
	@frappe.whitelist()
	def set_property_type(self):
		property_type=frappe.get_list(
			"D2D Quantity Rate Master",
			filters={'ulb': self.ulb,
			},
			fields=["property_type"]
		)
		self.property_type = property_type[0].property_type if property_type else None
		self.ulb_quantity_rate_master()
  
	@frappe.whitelist()
	def ulb_quantity_rate_master(self):
		is_ulb_available=frappe.get_list(
			"D2D Quantity Rate Master",
			filters={'ulb': self.ulb,
			'property_type': self.property_type},
		)
		if is_ulb_available:
			self.is_quantity_ulb=1
			return True, [], ["usage_factor", "rate_type"]
		else:
			self.is_quantity_ulb=0
			if not self.bulk_property_type:
				return ulb_wise_reqired_field(self.ulb)
			return True, [], ["usage_factor"]
		
   
	@frappe.whitelist()
	def get_connection_update_d2d_connection_details(self):

		try:
			d2d_doc = frappe.get_doc("D2D Connection", self.d2d_id)

			if d2d_doc:
				self.ulb = d2d_doc.ulb
				self.applicant_name_in_english = d2d_doc.applicant_name_in_english
				self.applicant_relationship = d2d_doc.applicant_relationship
				self.fathershusband_name_in_english = d2d_doc.fathershusband_name_in_english
				self.mobile_number = d2d_doc.mobile_number
				self.property_id = d2d_doc.property_id
				self.email_id = d2d_doc.email_id
				self.samagra_id = mask_sensitive_data(d2d_doc.samagra_id)
				self.aadhar_number = mask_sensitive_data(d2d_doc.aadhaar_number)
				self.old_door_to_door_id = d2d_doc.old_door_to_door_id
				self.old_property_id = d2d_doc.old_property_id

				self.house_number_in_english = d2d_doc.house_number_in_english
				self.ward = d2d_doc.ward
				self.zone = d2d_doc.zone
				self.colony = d2d_doc.colony
				self.other_colony = d2d_doc.other_colony
				self.localityin_english = d2d_doc.localityin_english
				self.city = d2d_doc.city
				self.postal_code = d2d_doc.postal_code
				self.start_date = d2d_doc.start_date
				self.bulk_property_type = d2d_doc.bulk_property_type

				self.corresondence_house_no = d2d_doc.corresondence_house_no
				self.corresondence_ward = d2d_doc.corresondence_ward
				self.corresondence_zone = d2d_doc.corresondence_zone
				self.corresondence_colony = d2d_doc.corresondence_colony
				self.corresondence_locality = d2d_doc.corresondence_locality
				self.corresondence_city = d2d_doc.corresondence_city
				self.corresondence_postal_code = d2d_doc.corresondence_postal_code
    
				self.full_address = d2d_doc.full_address
				self.correspondence_full_address = d2d_doc.corresondence_full_address
    
				self.property_type = d2d_doc.property_type
				self.property_type_name = d2d_doc.property_type_name
				self.usage_factor = d2d_doc.usage_factor
				self.rate_zone = d2d_doc.rate_zone
				self.rate_type = d2d_doc.rate_type
				self.is_area_per_sq_ft = d2d_doc.is_area_per_sq_ft
    
				self.indore_or_quantity_rate_type = d2d_doc.indore_or_quantity_rate_type
				self.quantity_rate_type = d2d_doc.quantity_rate_type
				self.to_quantity = d2d_doc.to_quantity
				self.from_quantity = d2d_doc.from_quantity
				self.uom = d2d_doc.uom
				self.usage_factor_quantity = d2d_doc.usage_factor_quantity
				self.rate = d2d_doc.rate
				self.firm_name = d2d_doc.firm_name
				self.alternate_number = d2d_doc.alternate_mobile
				self.property_owner_name = d2d_doc.property_owner_name

			return "Connection details updated successfully."
		except Exception as e:
			d2d_log_error("get_connection_update_d2d_connection_details",frappe.get_traceback(),self.d2d_id)
   
   
	@frappe.whitelist()
	def set_bulk_property_type_check(self):
		bulk_property_type_check = 0
		bulk_property_type_check=frappe.get_all(
			"D2D Ulb wise charges config",
			filters={'ulb': self.ulb},
			pluck='enable_bulk_property_type'
		)
		print("bulk_property_type_check")
		if bulk_property_type_check:
			self.is_bulk_property_type=1
			
		else:
			self.is_bulk_property_type=0
		if "D2D Bulk User" in frappe.get_roles(frappe.session.user):
			self.ulb = "0152"
			self.bulk_property_type=1
			self.set_property_type()
   
	@frappe.whitelist()
	def set_indore_or_quantity(self):
		# Get the quantity rate details from the child table
		quantity_rate_details = frappe.get_all(
			"Quantity Rate Child",
			fields=["name", "rate","rate_type", "from_quantity", "to_quantity", "uom","per_sq_feet_per_year"],
			filters={
				"parent": self.ulb,
				"quantity_rate_type": self.indore_or_quantity_rate_type
			},
			limit=1
		)
		
		frappe.logger().debug(f"Quantity rate details: {quantity_rate_details}")
		
		if quantity_rate_details:
			details = quantity_rate_details[0]
			self.quantity_rate_type = details.get("rate_type")
			self.from_quantity = details.get("from_quantity")
			self.to_quantity = details.get("to_quantity")
			self.uom = details.get("uom")
			# self.usage_factor_quantity = 
			self.is_area_per_sq_ft = 1 if details.get("per_sq_feet_per_year") else 0
			self.rate = details.get("rate") if details.get("rate") else 0
		else:
			self.quantity_rate_type = None
			self.from_quantity = None
			self.to_quantity = None
			self.uom = None
			self.indore_or_quantity_rate_type = None
			self.is_area_per_sq_ft = 0	
			self.rate = 0
		


	def validate_mobile_number(self):
		if self.mobile_number:
			# Check if mobile_number is a 10-digit number
			if not re.fullmatch(r"\d{10}", self.mobile_number):
				frappe.throw("Mobile number must be exactly 10 digits and contain only numbers.")


	def validate_email(self):
		if self.email_id:
			email_regex = r'^[^\s@]+@[^\s@]+\.[^\s@]+$'
			if not re.match(email_regex, self.email_id):
				frappe.throw("Please enter a valid email address.")
	@frappe.whitelist()
	def save_connection_details(self):
		self.update_d2d_applicant_master_data()

	@frappe.whitelist()
	def set_details_d2d_details_same_as_general_details(self):
		if self.is_correspondence_address_same_as_connection_address == 1:
			self.corresondence_house_no=self.house_number_in_english
			self.corresondence_ward= frappe.db.get_value('Ward', self.ward, 'ward_name') if self.ward else ""
			self.corresondence_zone= frappe.db.get_value('Zone', self.zone, 'zone_name') if self.zone else ""
			if self.colony=="Others":
				self.corresondence_colony=self.other_colony if self.other_colony else""
			else:
				self.corresondence_colony= frappe.db.get_value('Colony', self.colony, 'colony') if self.colony else""
			self.corresondence_locality=self.localityin_english
			self.corresondence_city=self.city
			self.corresondence_postal_code=self.postal_code
			self.correspondence_full_address=self.full_address
		else:
			self.corresondence_house_no=None
			self.corresondence_ward=None
			self.corresondence_zone=None
			self.corresondence_colony=None
			self.corresondence_locality=None
			self.corresondence_city=None
			self.corresondence_postal_code=None
			self.correspondence_full_address=None


	@frappe.whitelist()
	def update_d2d_applicant_master_data(self):
			if not self.d2d_id:
				frappe.throw(_("Door To Door ID is required to update the Connection."))

			try:
				doc = frappe.get_doc("D2D Connection", self.d2d_id)

				# Updating fields
				doc.applicant_name_in_english = self.applicant_name_in_english
				doc.applicant_relationship = self.applicant_relationship
				doc.fathershusband_name_in_english = self.fathershusband_name_in_english
				doc.mobile_number = self.mobile_number
				doc.email_id = self.email_id
				doc.old_door_to_door_id = self.old_door_to_door_id
				doc.old_property_id = self.old_property_id

				doc.house_number_in_english = self.house_number_in_english
				doc.ward = self.ward
				doc.zone = self.zone
				doc.colony = self.colony
				doc.other_colony = self.other_colony
				doc.localityin_english = self.localityin_english
				doc.city = self.city
				doc.postal_code = self.postal_code

				doc.corresondence_house_no = self.corresondence_house_no
				doc.corresondence_ward = self.corresondence_ward
				doc.corresondence_zone = self.corresondence_zone
				doc.corresondence_colony = self.corresondence_colony
				doc.corresondence_locality = self.corresondence_locality
				doc.corresondence_city = self.corresondence_city
				doc.corresondence_postal_code = self.corresondence_postal_code
				doc.property_type = self.property_type
				doc.property_type_name = self.property_type_name
				doc.usage_factor = self.usage_factor
    
				doc.rate_zone = self.rate_zone
				doc.rate_type = self.rate_type
				doc.is_area_per_sq_ft = self.is_area_per_sq_ft
    
				doc.indore_or_quantity_rate_type = self.indore_or_quantity_rate_type
				doc.quantity_rate_type = self.quantity_rate_type
				doc.to_quantity = self.to_quantity
				doc.from_quantity = self.from_quantity
				doc.uom = self.uom
				doc.usage_factor_quantity = self.usage_factor_quantity
				doc.rate = self.rate
				doc.firm_name = self.firm_name
				doc.alternate_number = self.alternate_number
				doc.property_owner_name = self.property_owner_name
				doc.full_address = self.full_address 
				doc.corresondence_full_address = self.correspondence_full_address 

				doc.remark = self.remark
				if self.attachment:
					doc.update_attachment = self.attachment

				doc.save(ignore_permissions=True)  # Save the updated document
				frappe.db.commit()  # Ensure changes persist
				# self.save()
				return {"status": "success", "message": "D2D Connection updated successfully."}

			except frappe.DoesNotExistError:
				frappe.throw(_(f"Door To Door ID {self.d2d_id} does not exist."))

			except Exception as e:
				d2d_log_error("update_d2d_applicant_master_data",frappe.get_traceback(),self.d2d_id)
				frappe.log_error(frappe.get_traceback(), "D2D Connection Update Error")
				frappe.throw(_(f"An error occurred: {str(e)}"))

@frappe.whitelist()
def check_property_id(property_id):
	property_id_data = frappe.get_all('Property', filters={'name': property_id}, fields=['name'])
	if property_id_data:
		return True
	else:
		return False


@frappe.whitelist()
def ulb_wise_reqired_field(ulb):
	required_field, not_required_field= required_for_demand(ulb)
	# is_ulb_available=frappe.get_list(
	# 		"D2D Quantity Rate Master",
	# 		filters={'ulb': ['in', ulb]},
	# )
	# if is_ulb_available:
	# 	return True, required_field, not_required_field
	# else:
	return False,required_field, not_required_field
	

def required_for_demand(ulb, connection_created_by=None):
	try:
		# If connection is created by ULB, all fields are not required
		if connection_created_by == "Citizen":
			return [], ["usage_factor", "property_type", "rate_zone", "rate_type"]
			
		
		docname = frappe.get_value(
			"D2D Rate Configuration Master",
			{"ulb": ulb},  
			"name"
		)
		if not docname:
			frappe.throw(f"No D2D Rate Configuration Master found for ULB {ulb}")

		required_fields_for_ulb = frappe.get_doc("D2D Rate Configuration Master", docname)
		check_fields = ["usage_factor", "property_type", "rate_zone", "rate_type"]
		required_field = []
		not_required_field = []

		for field in check_fields:
			value = getattr(required_fields_for_ulb, field, None)  # check if value exists
			if value == 1 or value == "1":
				required_field.append(field)
			else:
				not_required_field.append(field)

		return required_field, not_required_field
	except Exception as e:
		d2d_log_error("required_for_demand", frappe.get_traceback(), ulb)
		return {"status": "Error", "message": str(e)}