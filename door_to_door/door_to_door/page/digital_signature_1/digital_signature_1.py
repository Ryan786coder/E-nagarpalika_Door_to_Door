from frappe import _
import frappe
import json
from door_to_door.door_to_door.doctype.action_item.action_item import generate_certificate_pdf, digi_sign_method
from enp_integration.emudra import emudra_verification
import os

@frappe.whitelist()
def fetch_d2d_filtered_data(page=1, page_size=25, for_excel=False, for_pdf=False, **filters):
    page = int(page)
    page_size = int(page_size)
    start = 0 if for_excel or for_pdf else (page - 1) * page_size
    batch_size = 50
    offset = start
    results = []


    conditions = {}
    if filters.get("ulb_city_code"):
        conditions["ulb"] = filters["ulb_city_code"]
    if filters.get("mobile"):
        conditions["mobile_number"] = filters['mobile']
    if filters.get("registration_number"):
        conditions["name"] = ["like", f"%{filters['registration_number']}%"]
    if filters.get("applicant"):
        conditions["applicant_name_in_english"] = ["like", f"%{filters['applicant']}%"]
    while len(results) < page_size:
        # Fetch batch
        d2d_records = frappe.get_list(
            "D2D Connection",
            filters=conditions,
            fields=["name", "applicant_name_in_english", "house_number_in_english", "mobile_number", "ward", "zone", "city", "localityin_english", "postal_code"],
            start=offset,
            page_length=batch_size,
            order_by="creation desc"
        )
        if not d2d_records:
            break  # No more records to fetch

        for application_data in d2d_records:
            # Filter based on d2d Certificate
            exists = frappe.db.exists(
                "Door To Door Certificate",
                {
                    "parent": application_data['name'],
                    "certificate_status": "Active"
                }
            )
            if not exists:
                continue
            ward = frappe.db.get_value('Ward', application_data['ward'], 'ward_name')
            zone = frappe.db.get_value('Zone', application_data['zone'], 'zone_name')
            user_address = fetch_address(application_data, ward, zone)

            application_data['ward'] = ward
            application_data['zone'] = zone
            application_data['address'] = user_address

            results.append(application_data)

            if len(results) >= page_size:
                break

        offset += batch_size

    total_results = get_total_filtered_d2d_licenses(conditions)

    return {
        "results": results,
        "total_results": min(total_results, 500)  # Optional: cap total count
    }

@frappe.whitelist()
def digi_sign_method_d2d(name):

    is_certificate = frappe.get_all("Door To Door Certificate",
                                    {"parent":name,"certificate_status":"Active"},["dispatch_no","certificate_without_signature","certificate_with_signature","name","parent","receipt_no"])
    
    if is_certificate[0].certificate_with_signature:
        return True, is_certificate[0].certificate_with_signature, is_certificate[0].name, is_certificate[0].parent, is_certificate[0].receipt_no

    if not is_certificate[0].certificate_without_signature:
        generate_certificate_pdf(name, noc_receipt_no="", language="en")
        is_certificate = frappe.get_all("Door To Door Certificate",
                                    {"parent":name,"certificate_status":"Active"},["dispatch_no","certificate_without_signature","name","receipt_no"])

    status,esigner_url, digi_id, d2d_id, receipt_no=digi_sign_method(name, noc_receipt_no="",language="en")
    return status,esigner_url, digi_id, d2d_id, receipt_no


@frappe.whitelist()
def download_without_ds_certificate_pdf(registration_no):

    is_certificate = frappe.get_all("Door To Door Certificate",
                                    {"parent":registration_no,"certificate_status":"Active"},["dispatch_no","certificate_without_signature","name","receipt_no"])
    
    if not is_certificate[0].certificate_without_signature:
        generate_certificate_pdf(registration_no, noc_receipt_no="", language="en")
        is_certificate = frappe.get_all("Door To Door Certificate",
                                    {"parent":registration_no,"certificate_status":"Active"},["dispatch_no","certificate_without_signature","name","receipt_no"])
        
    file_url = is_certificate[0].certificate_without_signature
    print("file_url",file_url)
    if not file_url or not file_url.startswith("/private/files/"):
        frappe.throw(_("Invalid or missing file path."))
    return {
        "file_url": file_url
    }


def get_total_filtered_d2d_licenses(conditions):
    """
    Get total count of filtered D2D Connections that have active certificates
    """
    # Start with base query
    filters = {}
    
    # Map conditions to D2D Connection fields
    if "ulb" in conditions:
        filters["ulb"] = conditions["ulb"]
    if "mobile_number" in conditions:
        filters["mobile_number"] = conditions["mobile_number"]
    if "name" in conditions:
        filters["name"] = conditions["name"]
    if "applicant_name_in_english" in conditions:
        filters["applicant_name_in_english"] = conditions["applicant_name_in_english"]
    
    # Get count of D2D Connections that have at least one active certificate
    d2d_connections = frappe.get_all(
        "D2D Connection",
        filters=filters,
        fields=["name"]
    )
    
    # Filter out connections that don't have an active certificate
    count = 0
    for conn in d2d_connections:
        exists = frappe.db.exists(
            "Door To Door Certificate",
            {
                "parent": conn.name,
                "certificate_status": "Active"
            }
        )
        if exists:
            count += 1
    
    return count


def fetch_address(application_data,ward,zone):
	if application_data:
		# for application_data in application:
		ward = frappe.db.get_value('Ward',application_data['ward'],'ward_name')
		zone = frappe.db.get_value('Zone',application_data['zone'],'zone_name')
		address_parts = [
			application_data.get('house_number_in_english') if application_data.get('house_number_in_english') else None ,
			application_data.get('localityin_english') if application_data.get('localityin_english') else None, 
			ward if ward else None,
			zone if zone else None,
			application_data.get('city') if application_data.get('city') else None,
			application_data.get('postal_code') if application_data.get('postal_code') else None
		]
		user_address = ", ".join(filter(None, address_parts))
		return user_address
	