# Copyright (c) 2024, SRIT India Pvt Ltd and contributors
# For license information, please see license.txt


import frappe
from datetime import datetime  # Ensure this line is correct
import json
from frappe.model.document import Document


class D2DTrackApp(Document):
    pass

@frappe.whitelist()
def fetch_details_by_application_number(application_number):
    action_details = fetch_action_item_by_application_number(application_number)
    
    if action_details:
        d2d_connection_id = action_details[0]['d2d_id']
        connection_details = fetch_connection_details(d2d_connection_id)
    else:
        connection_details = {}

    combined_details = {
        "connection_details": connection_details,
        "action_details": action_details
    }
    
    return combined_details



@frappe.whitelist()
def fetch_connection_details(d2d_connection_id):
    d2d_connection_doc = frappe.get_doc('D2D Connection', d2d_connection_id)
    colony_name = frappe.db.get_value("Colony", d2d_connection_doc.get('colony'), "colony") or ""
    ward_name = frappe.db.get_value("Ward", d2d_connection_doc.get('ward'), "ward_name") or ""
    zone_name = frappe.db.get_value("Zone", d2d_connection_doc.get('zone'), "zone_name") or ""
    ulb_name = frappe.db.get_value("ULB", d2d_connection_doc.get('ulb'), "concatenation_name") or ""
    rate_zone_name = frappe.db.get_value("Rate Zone", d2d_connection_doc.get('rate_zone'), "rate_zone_name") or ""

    connection_details = {
        "d2d_id": d2d_connection_doc.name,
        "old_door_to_door_id": d2d_connection_doc.old_door_to_door_id,
        "property_type": d2d_connection_doc.property_type,
        "rate_zone_name": rate_zone_name,
        "connection_type": d2d_connection_doc.connection_type,
        "usage_factor_qualityin_tonkg": d2d_connection_doc.usage_factor_quantity,
        "usage_factor": d2d_connection_doc.usage_factor,
        "rate": d2d_connection_doc.rate,
        "water_id": d2d_connection_doc.water_id,
        "address_details": {
            "ulb": ulb_name,
            "connection_address": {
                "ward": ward_name,
                "zone": zone_name,
                "house_number": d2d_connection_doc.house_number_in_english,
                "locality": d2d_connection_doc.localityin_english,
                "colony": colony_name,
                "city": d2d_connection_doc.city,
                "postal_code": d2d_connection_doc.postal_code,
            },
            "correspondence_address": {
                "c_ward": ward_name,
                "c_zone": zone_name,
                "c_house_number": d2d_connection_doc.corresondence_house_no,
                "c_locality": d2d_connection_doc.corresondence_locality,
                "c_colony": colony_name,
                "c_city": d2d_connection_doc.corresondence_city,
                "c_postal_code": d2d_connection_doc.corresondence_postal_code,
            }
        },
        "details_of_applicant": {
            "owner_name": d2d_connection_doc.applicant_name_in_english,
            "email": d2d_connection_doc.email_id,
            "mobile": d2d_connection_doc.mobile_number,
            "samagra_id": d2d_connection_doc.samagra_id,
            "aadhar_no": d2d_connection_doc.aadhaar_number,
            "property_id": d2d_connection_doc.property_id,
            "father_name": d2d_connection_doc.fathershusband_name_in_english,
        }
    }
    return connection_details

@frappe.whitelist()
def fetch_action_item_by_application_number(application_number):
    action_items = frappe.get_all("Action item", filters={"application_number": application_number}, fields=["name"], order_by="creation asc")
    all_action_details = []
    for action_item in action_items:
        action_item_name = action_item['name']
        track_doc = frappe.get_doc("Action item", action_item_name)
        
        action_details = {
            "d2d_id": track_doc.d2d_connection_id,
            "status": track_doc.status,
            "date": track_doc.creation,
            "user": track_doc.owner,
            "noc_number": track_doc.application_number,
            "applied_by": track_doc.applied_by,
            "attachment": track_doc.attachment,
            "remark": track_doc.remark,
        }
        all_action_details.append(action_details)
    return all_action_details

