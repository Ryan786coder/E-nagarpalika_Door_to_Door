import json
import frappe
from frappe import _
from datetime import datetime
from door_to_door.utils.common import settle_door_to_door_demand, d2d_log_error ,get_formatted_address_from_d2d_id, set_settlement_flag,is_bulk_user

@frappe.whitelist()
def search_applications(**filters):
	try:
		if not(filters.get("ulb")):
			frappe.throw(_("Please select ULB before proceeding."))

		if not(filters.get("name")):
			frappe.throw(_("Please enter Door To Door Connection ID before proceeding."))

		is_bulk = is_bulk_user()
		search_filters = {
			"delete_credit": 0,
		}
		if "System Manager" not in frappe.get_roles(frappe.session.user):
			search_filters["is_day_closed"] = 0
		d2d_connection_fields = ["mobile_number", "ulb"]

		for field, value in filters.items():
			if value:
				if field in d2d_connection_fields:
					search_filters[field] = value
				elif field == "name":
					search_filters["d2did"] = value

		results = frappe.get_list(
			"D2D Credit Master",
			filters=search_filters,
			fields=[
				"name as transaction_id",
				"d2did as consumer_id",
				"oldid as old_d2d_id",
				"receipt_no as name",
				"zone",
				"colony",
				"ward",
				"credit_type as connection_type",
				"organization_name as applicant_name_english",
				"cm_upi_mobile_number as mobile_number",
				"amount",
				"posting_date",
				"receipt_date",
			],
			order_by="creation DESC",
			limit_page_length=1,
			as_list=False,
		)
		if not results:
			return []

		consumer_id = results[0]["consumer_id"]
		connection_filters = {"name": consumer_id}

		if is_bulk:
			connection_filters["bulk_property_type"] = 1   # only bulk connections allowed

		connections = frappe.get_all(
			"D2D Connection",
			filters=connection_filters,
			fields=[
				"name",
				"mobile_number",
				"applicant_name_in_english",
				"property_type_name",
				"applicant_name_in_hindi",
				"fathershusband_name_in_english",
				"fathershusband_name_in_hindi",
				"email_id",
				"colony",
				"zone",	
				"ward",
				"aadhaar_number",
				"property_id",
				"old_property_id",
				"old_door_to_door_id",
				"house_number_in_english",
				"localityin_english",
				"city",
				"postal_code",
				"corresondence_city",
				"corresondence_zone",
				"corresondence_locality",
				"corresondence_postal_code",
				"no_of_household",
				"multiple_household",
				"ulb",
				"ulb_name",
				"full_address",
			],
			as_list=False,
		)
		if is_bulk and not connections:
			frappe.throw(_("This connection is not a bulk property. Access denied."))
		if not connections:
			return results
		
		connection = connections[0] 
		
		for item in results:
			if connection.get("ward"):
				item["ward"] = frappe.db.get_value('Ward', {'ward': connection["ward"]}, 'ward_name')

			if connection.get("zone"):
				item["zone"] = frappe.db.get_value('Zone', {'zone': connection["zone"]}, 'zone_name')

			if connection.get("colony"):
				item["colony"] = frappe.db.get_value('Colony', {'name': connection["colony"]}, 'colony')

			if item.get("consumer_id"):
				item["address"] = get_formatted_address_from_d2d_id(item.get("consumer_id"))

			if connection.get("mobile_number"):
				item["mobile_number"] = connection["mobile_number"]

			if connection.get("applicant_name_in_english"):
				item["applicant_name_english"] = connection["applicant_name_in_english"]

			if connection.get("property_type_name"):
				item["connection_type"] = connection["property_type_name"]

		return results

	except Exception as e:
		d2d_log_error(method="search_applications", error=frappe.get_traceback())
		frappe.throw(_("Failed to search applications: {0}").format(str(e)))

@frappe.whitelist()
def search_consumer(consumer_id):
	try:
		is_bulk = is_bulk_user()

		search_filters = {
			"d2did": consumer_id,
			"delete_credit": 0,
		}

		if "System Manager" not in frappe.get_roles(frappe.session.user):
			search_filters["is_day_closed"] = 0

		results = frappe.get_list(
			"D2D Credit Master",
			filters=search_filters,
			fields=[
				"name as transaction_id",
				"d2did as consumer_id",
				"receipt_no as name",
				"posting_date",
				"zone as credit_zone",
				"ward as credit_ward",
				"colony as credit_colony",
				"organization_name as consumer_name",
				"cm_upi_mobile_number as mobile_number",
				"credit_type as connection_type",
				"amount",
				"remarks as deletion_remark",
				"owner as user_id",
				"receipt_date",
				"credit_type",
				"email",
				"remark",
			],
			order_by="creation DESC",
			as_list=False,
		)

		if not results:
			return []
		connection_filters = {"name": consumer_id}

		if is_bulk:
			connection_filters["bulk_property_type"] = 1

		connection = frappe.get_all(
			"D2D Connection",
			filters=connection_filters,
			fields=[
				"name",
				"mobile_number",
				"applicant_name_in_english",
				"property_type_name",
				"email_id",
				"colony",
				"zone",
				"ward",
				"full_address",
				"house_number_in_english",
				"localityin_english",
				"city",
				"postal_code",
			],
			as_list=False,
		)

		# Block bulk user if not bulk connection
		if is_bulk and not connection:
			frappe.throw(_("This connection is not a bulk property. Access denied."))

		connection_data = connection[0] if connection else {}

		for item in results:			
			if item.get("posting_date"):
				item["receipt_date"] = item["posting_date"].strftime("%d-%m-%Y")

			if connection_data:
				if connection_data.get("ward"):
					item["ward"] = frappe.db.get_value('Ward', {'ward': connection_data["ward"]}, 'ward_name') or connection_data["ward"]
				else:
					item["ward"] = frappe.db.get_value('Ward', {'ward': item.get("credit_ward")}, 'ward_name') or item.get("credit_ward") or "N/A"

				if connection_data.get("zone"):
					item["zone"] = frappe.db.get_value('Zone', {'zone': connection_data["zone"]}, 'zone_name') or connection_data["zone"]
				else:
					item["zone"] = frappe.db.get_value('Zone', {'zone': item.get("credit_zone")}, 'zone_name') or item.get("credit_zone") or "N/A"

				if connection_data.get("colony"):
					item["colony"] = frappe.db.get_value('Colony', {'name': connection_data["colony"]}, 'colony') or connection_data["colony"]
				else:
					item["colony"] = frappe.db.get_value('Colony', {'name': item.get("credit_colony")}, 'colony') or item.get("credit_colony") or "N/A"

				# Consumer name from connection
				if connection_data.get("applicant_name_in_english"):
					item["consumer_name"] = connection_data["applicant_name_in_english"]
				
				# Mobile number from connection
				if connection_data.get("mobile_number"):
					item["mobile_number"] = connection_data["mobile_number"]
				
				if connection_data.get("email_id"):
					item["email_id"] = connection_data["email_id"]
				elif item.get("email"):
					item["email_id"] = item["email"]
				else:
					item["email_id"] = "N/A"
				
				if item.get("consumer_id"):
					item["address"] = get_formatted_address_from_d2d_id(consumer_id)
				else:
					address_parts = []
					if connection_data.get("house_number_in_english"):
						address_parts.append(connection_data["house_number_in_english"])
					if connection_data.get("localityin_english"):
						address_parts.append(connection_data["localityin_english"])
					if connection_data.get("city"):
						address_parts.append(connection_data["city"])
					if connection_data.get("postal_code"):
						address_parts.append(connection_data["postal_code"])
					
					item["address"] = ", ".join(filter(None, address_parts)) or "N/A"
				
				if connection_data.get("property_type_name"):
					item["connection_type"] = connection_data["property_type_name"]
			else:
				item["ward"] = frappe.db.get_value('Ward', {'ward': item.get("credit_ward")}, 'ward_name') or item.get("credit_ward") or "N/A"
				item["zone"] = frappe.db.get_value('Zone', {'zone': item.get("credit_zone")}, 'zone_name') or item.get("credit_zone") or "N/A"
				item["colony"] = frappe.db.get_value('Colony', {'name': item.get("credit_colony")}, 'colony') or item.get("credit_colony") or "N/A"
				
				if not item.get("email_id") and item.get("email"):
					item["email_id"] = item["email"]
				elif not item.get("email_id"):
					item["email_id"] = "N/A"
				
				try:
					item["address"] = get_formatted_address_from_d2d_id(item.get("consumer_id"))
				except:
					item["address"] = "N/A"

			item.pop("credit_zone", None)
			item.pop("credit_ward", None)
			item.pop("credit_colony", None)
			item.pop("email", None)

		return results

	except Exception as e:
		d2d_log_error(method="search_consumer", error=frappe.get_traceback())
		frappe.throw(_("Failed to search consumer applications: {0}").format(str(e)))

@frappe.whitelist()
def cancel_bill_and_update_credit(transaction_id,transaction_name,receipt_name, reverse_message,attachment):
	try:
		if not transaction_id:
			return {"status": "error", "message": "Invalid transaction ID"}
		doc = frappe.get_doc("D2D Credit Master", transaction_id)
		doc.reverse_remarks = reverse_message
		doc.reverse_date = datetime.now()
		doc.is_reverse = 1
		doc.delete_credit = 1
		doc.reverse_attachment = attachment
		doc.save(ignore_permissions=True)
		cash_desk_name = frappe.db.exists("Cash Desk", receipt_name)
		if cash_desk_name:
			cash_desk_doc = frappe.get_doc("Cash Desk", cash_desk_name)
			cash_desk_doc.delete_bill_payment_receipt = 1
			cash_desk_doc.payment_status = "Failed"
			cash_desk_doc.reversed_remarks = reverse_message
			cash_desk_doc.posting_date = datetime.now()
			cash_desk_doc.save(ignore_permissions=True)
		frappe.db.set_value("D2D Credit Master", transaction_id, "reverse_attachment", attachment)
		d2d_id = frappe.db.get_value("D2D Credit Master", transaction_id, "d2did")
		set_settlement_flag(d2d_id)
		settle_door_to_door_demand(d2d_id)

		return {"status": "success", "message": "Bill canceled and credit updated successfully"}

	except Exception as e:
		d2d_log_error(method="cancel_bill_and_update_credit", error=frappe.get_traceback())
		frappe.throw(_("Failed to cancel bill and update credit: {0}").format(str(e)))