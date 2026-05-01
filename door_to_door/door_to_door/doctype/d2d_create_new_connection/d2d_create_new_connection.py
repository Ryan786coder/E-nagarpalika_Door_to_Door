# Copyright (c) 2024, SRIT India Pvt Ltd and contributors
# For license information, please see license.txt
import json
import frappe
import re
from frappe.model.document import Document
from frappe.model.mapper import get_mapped_doc
from frappe.utils import nowdate
from frappe import _
from door_to_door.utils.common import d2d_log_error, get_formatted_address_from_d2d_id, send_sms_template_d2d
from door_to_door.utils.d2d_bill_calculation import d2d_bill_create
from door_to_door.controllers.queries import mask_sensitive_data

class D2DCreateNewConnection(Document):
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
		
	# @frappe.whitelist()
	# def set_bulk_property_type(self):
	# 	if self.bulk_property_type:
	# 		# property_type = frappe.db.get_value("D2D Quantity Rate Master",{"ulb":self.ulb},"property_type")
	# 		# self.property_type = property_type
	# 		# self.set_indore_or_quantity()
	# 		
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
		

	def validate(self):
		self.validate_mobile_number()
		self.validate_email()
		self.validate_square_feet_per_year()
		self.validate_indore_condition()
		self.validate_property_id()
	def validate_indore_condition(self):
		pass
	def validate_square_feet_per_year(self):
		if self.is_area_per_sq_ft:
			if not self.usage_factor_quantity or self.usage_factor_quantity <= 0:
				frappe.throw("Please enter a valid Square Feet Per Year value greater than 0.")
		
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
	def validate_property_id(self):
		property_id = (self.property_id or "").strip()
		if property_id:
			if not check_property_id(property_id):
				frappe.throw("Please enter correct Property ID.")
		return True
	@frappe.whitelist()
	def save_connection_details(self):
		d2d_id=self.create_d2d()
		# create_customer_from_d2d(d2d_id)
		return d2d_id

	def create_d2d(self):
		if not self.get("__islocal"):
			# doc_before_save = self.get_doc_before_save()
			d2d_doc = get_mapped_doc(
				"D2D Create New Connection",
				self.name,
				{
					"D2D Create New Connection": {
						"doctype": "D2D Connection",
						"field_map": {
							 "other_document": "other_attachment"
						}
					},
					
				},
				None,
			)
			d2d_doc.application_number=self.name
			d2d_doc.connection_created_by='New Connection'
			d2d_doc.insert(ignore_permissions=True)

		try:
			ulb_name=frappe.db.get_value("ULB", self.ulb, "ulb_name") if self.ulb else None
			sms_content=f"प्रिय नागरिक, डोर-टू-डोर कनेक्शन हेतु आपका आवेदन क्र. {self.name} स्वीकृत किया गया है। आपकी सिस्टम जनरेटेड Door To Door Connection ID {d2d_doc.name} है।-नगरीय विकास एवं आवास विभाग, म.प्र. शासन द्वारा सूचनार्थ|"
			sms_template_id="1007684195525354004"
			send_sms_template_d2d(self.mobile_number,sms_content,sms_template_id,"Error Send SMS Template for Demand Amount")
		except Exception as e:
			d2d_log_error(" Error New D2D Application SMS .", frappe.get_traceback(),self.ulb)		
		return d2d_doc.name

	@frappe.whitelist()
	def validate_property_id_with_ulb(self, property_id):
		if not (property_id and self.ulb):
			frappe.throw(_("Property ID and ULB is required to fetch connection details."))

		valid_property_data=frappe.db.get_all("Property", filters={"ulb_city_code" : self.ulb, "name": property_id}, pluck="name")
		if not valid_property_data:
			frappe.throw(_("Invalid Property ID for the entered ULB. Please correct and try again."))
		return True
	
	@frappe.whitelist()
	def validate_trade_id_with_ulb(self, trade_id):
		if not (trade_id and self.ulb):
			frappe.throw(_("Trade License ID and ULB is required to fetch connection details."))

		valid_property_data=frappe.db.get_all("Trade License Master", filters={"ulb" : self.ulb, "name": trade_id}, pluck="name")
		if not valid_property_data:
			frappe.throw(_("Invalid Trade License ID for the entered ULB. Please correct and try again."))
		return True

	@frappe.whitelist()
	def set_door_to_door_connection_value_from_property(self, property_id):
		try:
			property_data = frappe.get_doc("Property", property_id)

			# Filter and prioritize owners
			filtered_owners = sorted(
				[owner for owner in property_data.property_owner_details if owner.get("mobile_no")],
				key=lambda x: x.get("is_main_owner", 0),
				reverse=True
			)
			if not filtered_owners:
				return {"status": "Error", "message": "No valid owner found with a mobile number."}
			
			relation_list = frappe.get_list("Relation", fields=["name"])
			relation_names = [rel["name"] for rel in relation_list]
			relation_ship=""
			owner_data = filtered_owners[0]
			if owner_data.get("relation") in relation_names:
				relation_ship=owner_data.get("relation")

			fields_to_set = {
				"applicant_name_in_english": owner_data.get("owner_name"),
				"mobile_number": owner_data.get("mobile_no"),
				"fathershusband_name_in_english": owner_data.get("father_husband_name_in_english"),
				"aadhaar_number": mask_sensitive_data(owner_data.get("aadhar")),
				"email_id": owner_data.get("email_id"),
				"samagra_id": mask_sensitive_data(owner_data.get("samagarh_id")),
				"property_id": property_data.name,
				"house_number_in_english": property_data.house_no,
				"ward": property_data.ward_no,
				"zone": property_data.zone,
				"colony": property_data.colony,
				"localityin_english": property_data.locality,
				"postal_code": property_data.postal_code,
				"applicant_relationship": relation_ship,
				"data_sync_form":"Property"
			}
			for field, value in fields_to_set.items():
				setattr(self, field, value)

			return {"status": "Success"}

		except Exception as e:
			d2d_log_error("set_trade_connection_value_from_property", frappe.get_traceback(), self.ulb)
			return {"status": "Error", "message": str(e)}
	
	@frappe.whitelist()
	def set_door_to_door_connection_value_from_trade(self, trade_id):
		try:
			trade_data = frappe.get_doc("Trade License Master", trade_id)

			# Filter and prioritize owners
			relation_list = frappe.get_list("Relation", fields=["name"])
			relation_names = [rel["name"] for rel in relation_list]
			relation_ship=""
			if trade_data.get("applicant_relationship") in relation_names:
				relation_ship=trade_data.get("applicant_relationship")

			fields_to_set = {
				"applicant_name_in_english": trade_data.get("owner_name"),
				"firm_name":trade_data.get("firm_name"),
				"mobile_number": trade_data.get("mobile"),
				"fathershusband_name_in_english": trade_data.get("father_name"),
				# "aadhaar_number": mask_sensitive_data(trade_data.get("aadhar")),
				"email_id": trade_data.get("email"),
				"samagra_id": mask_sensitive_data(trade_data.get("samagra_id")),
				"property_id": trade_data.property_id,
				"trade_id": trade_data.name,
				"house_number_in_english": trade_data.houseplotbuilding_no,
				"ward": trade_data.ward,
				"zone": trade_data.zone,
				"colony": trade_data.colony,
				"localityin_english": "--",
				"postal_code": trade_data.pincode,
				"applicant_relationship": relation_ship,
				"data_sync_form":"Trade License"
			}
			for field, value in fields_to_set.items():
				setattr(self, field, value)

			return {"status": "Success"}

		except Exception as e:
			d2d_log_error("set_trade_connection_value_from_property", frappe.get_traceback(), self.ulb)
			return {"status": "Error", "message": str(e)}
		
	@frappe.whitelist()
	def property_owner_mobile_number(self,property_id):
		try:
			property_owner_details = frappe.get_all(
				'Property Owner Details',
				filters={'parent': ['in', property_id], 'idx': ['in', [0, 1]]},
				fields=['parent', 'owner_name', 'mobile_no', 'is_main_owner'],
				order_by='is_main_owner desc'  # Prioritize main owner
			)
			for owner in property_owner_details:
				if owner.get("mobile_no"):  # Return the first valid mobile number found
					return owner["mobile_no"]
			return None
		except Exception as e:
			d2d_log_error("property_owner_mobile_number", frappe.get_traceback())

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
			self.corresondence_full_address=self.full_address
		else:
			self.corresondence_house_no=None
			self.corresondence_ward=None
			self.corresondence_zone=None
			self.corresondence_colony=None
			self.corresondence_locality=None
			self.corresondence_city=None
			self.corresondence_postal_code=None
			self.corresondence_full_address=None

# @frappe.whitelist()
# def set_rate(doc):
# 	doc = json.loads(doc)
# 	ulb = doc.get('ulb') 
# 	rate_zone = doc.get('rate_zone')
# 	property_type = doc.get('property_type')
# 	usage_factor = doc.get('usage_factor')

# 	ulb_data = frappe.get_all('D2D Rate Configuration Master', filters={'ulb': ulb})
# 	if not ulb_data:
# 		return []

# 	# if ulb != "0152":
# 		connections = frappe.get_all(
# 			'Rate Config Child',
# 			filters={
# 				'parent': ulb_data[0]['name'],
# 				'rate_zone': rate_zone,
# 				'connection_type': property_type,
# 				'usage_factor': usage_factor
# 			},
# 			fields=['rate'],
# 			distinct=True
# 		)
# 		return connections
# 	# else:
# 	# 	return []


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

@frappe.whitelist()	
def d2d_bill_create_cashdesk(filters, billing_type="Monthly"):
	try:
		filters = json.loads(filters)
		bill_date = nowdate()
		month = bill_date[5:7] if billing_type == "Monthly" else None
		year = frappe.db.get_value("Fiscal Year", {"year_start_date": ["<=", bill_date], "year_end_date": [">=", bill_date]}, "name")
		due_date = frappe.db.get_value("Fiscal Year", year, "year_end_date")
		
		if not filters.get("d2d_id"):
			frappe.throw("D2D ID is required for bill creation")
		
		if not filters.get("ulb"):
			frappe.throw("ULB is required for bill creation")
		
		existing_filters = {
			"assessment_year": year,
			"d2d_id": filters["d2d_id"],
			"ulb": filters["ulb"],
			"reversed": 0,
		}
		
		if billing_type == "Monthly" and month:
			existing_filters["month"] = month
		
		d2d_bill = frappe.db.get_value("D2D Bill", existing_filters, "name")
		
		if d2d_bill:
			db = frappe.get_doc("D2D Bill", d2d_bill)
			frappe.logger().info(f"Updating existing D2D Bill: {d2d_bill} for D2D ID: {filters['d2d_id']}")
		else:
			db = frappe.new_doc("D2D Bill")
			frappe.logger().info(f"Creating new D2D Bill for D2D ID: {filters['d2d_id']}")


		colony_name = get_name("Colony", "colony", filters.get("colony")) or ""
		ward_name = get_name("Ward", "ward_name", filters.get("ward")) or ""
		zone_name = get_name("Zone", "zone_name", filters.get("zone")) or ""
		update_data = {
			"naming_series": f"DB-.{filters['ulb']}.-.######.",
			"ulb": filters["ulb"],
			"d2d_id": filters["d2d_id"],
			"assessment_year": year,
			"bill_date": bill_date,
			"due_date": due_date,
			"property_type": filters.get("property_type") or "",
			"rate_zone": filters.get("rate_zone") or "",
			"rate_type": filters.get("rate_type") or "",
			"usage_factor": filters.get("usage_factor") or "",
			"colony": colony_name,
			"ward": ward_name,
			"zone": zone_name,
			"connection_date": filters.get("start_date") or filters.get("connection_date"),
			"billing_type": billing_type,
			"active": 1,
			"reversed": 0,
		}
		
		consumer_details = {
			"consumer_name": filters.get("applicant_name_in_english") or filters.get("applicant_name") or "",
			"mobile_number": filters.get("mobile_number") or filters.get("mobile") or "",
			"aadhar_number": filters.get("aadhaar_number") or filters.get("aadhar_number") or "",
		}
		


		address =  get_formatted_address_from_d2d_id(filters["d2d_id"]) or "Address not available"
		consumer_details["address"] = address
		
		db.update(update_data)
		db.update(consumer_details)

		db.save(ignore_permissions=True)
		frappe.db.commit()
		
		return {
			"success": True,
			"bill_name": db.name,
			"message": f"D2D Bill {'updated' if d2d_bill else 'created'} successfully"
		}
	except Exception as e:
		d2d_log_error("required_for_demand", frappe.get_traceback(),filters["ulb"])
		return {"status": "Error", "message": str(e)}


def get_name(doctype, name_field, value):
	return frappe.db.get_value(doctype, value, name_field) if value else ""