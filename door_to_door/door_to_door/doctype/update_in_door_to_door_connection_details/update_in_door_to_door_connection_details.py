# Copyright (c) 2024, srit and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document

# The main class for the 'Update in Door To Door Connection Details' Doctype
class UpdateinDoorToDoorConnectionDetails(Document):
    pass

# Function to fetch zones based on ULB and Ward from the ULB Ward Zone Mapping table
@frappe.whitelist()
def zoneulb(doctype, txt, searchfield, start, page_len, filters):

    ulb = filters.get("ulb") # Retrieve the 'ulb' from the filters
    ward = filters.get("ward") # Retrieve the 'ward' from the filters

    # SQL query to fetch the 'zone' for a given 'ulb' and 'ward'
    query = """
        SELECT zone
        FROM `tabULB Ward Zone Mapping`
        WHERE ulb = %s AND ward = %s
    """
    # Execute the SQL query and return the result
    result = frappe.db.sql(query, (ulb, ward))
    return result

# Function to fetch wards based on ULB from the ULB Ward Zone Mapping table
@frappe.whitelist()
def wardulb(doctype, txt, searchfield, start, page_len, filters):
    ulb = filters.get("ulb")
    query = """
        SELECT ward
        FROM `tabULB Ward Zone Mapping`
        WHERE ulb = %s
    """
    result = frappe.db.sql(query, ulb)
    return result

# Function to fetch colonies based on Ward, Zone, and ULB from the ULB Ward Zone Mapping table
@frappe.whitelist()
def colonyulb(doctype, txt, searchfield, start, page_len, filters):
    ward = filters.get("ward")
    zone = filters.get("zone")
    ulb = filters.get("ulb")

    query = """
        SELECT colony
        FROM `tabULB Ward Zone Mapping`
        WHERE zone = %s AND ulb = %s AND ward = %s
    """

    result = frappe.db.sql(query, (zone, ulb, ward))
    return result

# Function to retrieve applicant details based on the Door To Door ID
@frappe.whitelist()
def applicant_details(door_to_door_id):
    details = frappe.get_all('D2D Connection', filters={'name':door_to_door_id}, fields=["*"])
    if not details:
        frappe.throw("No details found for the given Door to Door ID.")
    for i in details:
        if i.name == door_to_door_id:
            property_details = frappe.get_doc('D2D Property Details List',{'parent':i.name})
            application_details = frappe.get_doc('D2D Applicant Details',{'parent':i.name})               
            return i, property_details, application_details