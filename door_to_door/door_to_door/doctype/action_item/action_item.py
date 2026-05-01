from door_to_door.door_to_door.doctype.door_to_door_apply_for_noc.door_to_door_apply_for_noc import applicant_details
import frappe
from frappe.model.document import Document
import json
from datetime import datetime
from door_to_door.logs.d2d_workflow_log import log_workflow_details
from frappe.utils.pdf import get_pdf
from frappe.utils.file_manager import save_file
from enp_integration.emudra import emudra_verification
from door_to_door.utils.common import d2d_log_error
from frappe import _

class Actionitem(Document):
    pass

@frappe.whitelist()
def fetch_details_by_action_item_name(action_item_name):
    """
    Retrieve details for a specific Action Item using its name (ID).
    """
    try:        
   
        action_item = frappe.get_doc("Action item", action_item_name)

        return {
            "success": True,
            "message": "Action item details fetched successfully",
            "doc": action_item.as_dict() 
        }

    except Exception as e:
        log_workflow_details(f"Error fetching action item details: {str(e)}")
        return {
            "success": False,
            "message": f"Error: {str(e)}"
        }



@frappe.whitelist()
def process_noc_action(action_type, noc_application_id, remarks=None, attachment=None):
    """
    Central function to handle all NOC application actions (approve/reject/return)
    """
    try:
        # 1. Get the NOC application
        noc_doc = frappe.get_doc("Door to Door Apply for NOC", noc_application_id)
        current_status = noc_doc.workflow_state
        
        # 2. Get the workflow and next state
        workflow = frappe.get_doc("Workflow", {"document_type": "Door to Door Apply for NOC"})
        next_state = get_next_state(workflow, current_status, action_type)
        
        # 3. Update NOC application status
        noc_doc.workflow_state = next_state
        noc_doc.save()
        log_workflow_details(f"NOC application {action_type}d successfully")
        existing = frappe.db.exists("Action item",{"application_number": noc_application_id,})
        if not existing:
            remarks = noc_doc.description or "NOC Application Submitted"
            attachment = noc_doc.attach_recipts
                
        # 4. Create action item entry
        create_action_log(
            noc_doc=noc_doc,
            action_type=action_type,
            previous_state=current_status,
            next_state=next_state,
            remarks=remarks,
            attachment=attachment
        )
        
        return {
            "success": True,
            "message": f"NOC application {action_type}d successfully",
            "new_state": next_state
        }
        
    except Exception as e:
        log_workflow_details(f"Error in NOC action processing: {str(e)}")
        return {
            "success": False,
            "message": f"Error processing action: {str(e)}"
        }

def get_next_state(workflow, current_state, action_type):
    """
    Determine the next state based on current state and action type
    """
    for transition in workflow.transitions:
        if transition.state == current_state and transition.action.lower() == action_type.lower():
            return transition.next_state
    frappe.throw(f"No valid transition found for {current_state} with action {action_type}")
    log_workflow_details(f"No valid transition found for {current_state} with action {action_type}")

@frappe.whitelist()
def create_action_log(noc_doc, action_type = None, previous_state=None, next_state=None, remarks=None, attachment=None):
    """
    Create a new Action Item entry for tracking
    """
    is_called_from_citizen_portal = False
    if isinstance(noc_doc, str):
        noc_doc = frappe.get_doc("Door to Door Apply for NOC", noc_doc)
        noc_doc.applied_by = "Citizen"
        noc_doc.save(ignore_permissions=True)
        is_called_from_citizen_portal = True   
        next_state = "In Progress"
        remarks = noc_doc.description or "NOC Application Submitted From Citizen Portal"
        attachment = noc_doc.attach_recipts
    action_item = frappe.new_doc("Action item")
    
    # Set basic details
    action_item.ulb = noc_doc.ulb1
    action_item.application_number = noc_doc.name
    action_item.status = next_state
    action_item.remark = remarks or f"Document {action_type}: {previous_state} → {next_state}"
    action_item.submitted_date = frappe.utils.today()
    action_item.submitted_time = frappe.utils.now()
    action_item.user_id = frappe.session.user
    action_item.attachment = attachment
    action_item.check_action_item = 1
    
    # Copy all relevant fields from NOC application
    field_mappings = {
        "ulb1": ["ulb", "city_ulb", "city_ulb1"],
        "old_property_id_1": ["old_property_id"],
        "colony1": ["colony1"],
        "aadhar_number": ["adhaar_number"],
        "mobile_number_1": ["mobile_num1"],
        "door_to_door_id": ["d2d_connection_id"],
        "consumer_name": ["consumer_name"],
        "property_type": ["property_type"],
        "samagra_id_1": ["samagra_id"],
        "property_id_1": ["property_id"],
        "ward1": ["ward1"],
        "connection_type": ["connection_type"],
        "email_id": ["email_id"],
        "zone1": ["zone1"],
        "usage_factor": ["usage_factor"],
        "applied_by": ["applied_by", "applied_by01"],
        "workflow_state": ["status"],
        "name": ["app_numb1"],
        "old_door_to_door_id_1": ["old_door_to_door_id"],
    }
    
    # Copy data from NOC application to Action Item using the mapping
    for noc_field, action_fields in field_mappings.items():
        value = noc_doc.get(noc_field)
        if value is not None:
            for action_field in action_fields:
                action_item.set(action_field, value)
        else:
            log_workflow_details(f"Field {noc_field} not found in NOC document")
    
    if is_called_from_citizen_portal:
        data = applicant_details(noc_doc.door_to_door_id)
        if isinstance(data, list):
            if data:
                data = data[0]
            else:
                print("No data returned from applicant_details")
        elif hasattr(data, '__dict__'):
            data = data.__dict__
        
        if isinstance(data, dict):
            action_item.set('old_door_to_door_id', data.get('old_door_to_door_id'))
            action_item.set('property_id', data.get('property_id'))
            action_item.set('old_property_id', data.get('old_property_id'))
            
            if data.get('details_of_applicant'):
                if isinstance(data['details_of_applicant'], dict):
                    action_item.set('consumer_name', data['details_of_applicant'].get('owner_name'))
                    action_item.set('email_id', data['details_of_applicant'].get('email'))
                    action_item.set('samagra_id', data['details_of_applicant'].get('samagra_id'))
                    action_item.set('mobile_num1', data['details_of_applicant'].get('mobile'))
                    action_item.set('adhaar_number', data['details_of_applicant'].get('aadhar_no'))
            
            if data.get('address_details'):
                if data['address_details'].get('connection_address'):
                    addr = data['address_details']['connection_address']
                    if isinstance(addr, dict):
                        action_item.set('ward1', addr.get('ward'))
                        action_item.set('zone1', addr.get('zone'))
                        action_item.set('colony1', addr.get('colony'))
            
            action_item.set('property_type', data.get('property_type'))
            action_item.set('connection_type', data.get('connection_type'))
            action_item.set('usage_factor', data.get('usage_factor'))
            
    action_item.save(ignore_permissions=True)
    if is_called_from_citizen_portal:
        frappe.db.commit()
    return action_item


@frappe.whitelist()
def get_action_history(application_number):
    """
    Get all action items for an application
    """
    try:
        action_items = frappe.get_all(
            "Action item",
            filters={
                "application_number": application_number
            },
            fields=[
                "name", "status",
                "applied_by", "attachment", "remark",
                "creation", "owner"
            ],
            order_by="creation asc"
        )
        
        return action_items

    except Exception as e:
        log_workflow_details(f"Error fetching action history: {str(e)}")
        return None


@frappe.whitelist()
def generate_certificate_pdf(d2d_id, noc_receipt_no="", language="en"):
    try:
        if language.lower() in ["en", "hi"]:
            frappe.local.lang = language.lower()
        else:
            frappe.local.lang = "en"  
        d2d_master_data = frappe.get_doc("D2D Connection", d2d_id)
        if not d2d_master_data:
            frappe.throw(_("No Door TO Door Connection data found for the provided registration number."))

        certificate = frappe.get_all("Door To Door Certificate",
                                     {"parent":d2d_master_data.name,"certificate_status":"Active"},["dispatch_no","certificate_year","issue_date","end_date","name","receipt_no"])
        ulb_name = frappe.db.get_value("ULB", d2d_master_data.ulb, "ulb_name") if d2d_master_data.ulb else None
        ulb_name = d2d_master_data.ulb +" : "+ ulb_name
        main_data = {
            "ulb_name": d2d_master_data.ulb_name or ulb_name,
            "d2d_id": d2d_master_data.name,
            "year_start_date": frappe.utils.today(),
            "year_end_date": frappe.utils.today(),
            "house_number_in_english": d2d_master_data.house_number_in_english,
            "ward": d2d_master_data.ward,
            "zone": d2d_master_data.zone,
            "colony": frappe.db.get_value('Colony', {'colony': d2d_master_data.colony}, 'colony') ,
            "city": d2d_master_data.city,
            "postal_code": d2d_master_data.postal_code,
            "localityin_english": d2d_master_data.localityin_english,
            "property_type": frappe.db.get_value('D2D Property Type', {'connection_type': d2d_master_data.property_type}, 'connection_type_text') ,
            "rate_zone": frappe.db.get_value('Rate Zone', {'name': d2d_master_data.rate_zone}, 'rate_zone_name'),
            "usage_factor" : frappe.db.get_value('D2D Usage Factor', {'name': d2d_master_data.usage_factor}, 'usage_factor_test'),
            "rate_type" : d2d_master_data.rate_type,
            "certificate_no" : certificate[0].receipt_no,
            "consumer_name" : d2d_master_data.applicant_name_in_english,
            "base_url" : frappe.utils.get_url(),
        }
        
        template_data = {"main_data": main_data, "lang": frappe.local.lang} 

        template_file = "d2d_noc_esign_certificate.html"
        html = frappe.render_template(f"door_to_door/templates/pdf/{template_file}", {
            "template_data": template_data
        })

        pdf = get_pdf(html)
        if not pdf:
            frappe.throw(_("PDF could not be generated. Please check your data or template."))

        filename = f"d2d_noc_{d2d_master_data.name}_{frappe.local.lang}.pdf"
        file_doc = save_file(filename, pdf, "D2D Connection", d2d_master_data.name, df="certificate_without_signature", is_private=1)
        frappe.db.set_value("Door To Door Certificate",
            {"name": certificate[0].name},
            "certificate_without_signature",
            file_doc.file_url
            )
        frappe.db.commit()
        response = {
                "file_url": file_doc.file_url,
                "certificate": certificate[0]
        }
        return response

    except Exception as e:
        d2d_log_error("Certificate PDF Generation Error", frappe.get_traceback())
        frappe.throw(_("An error occurred while generating the PDF. Please try again."))


@frappe.whitelist()
def digi_sign_method(d2d_id, noc_receipt_no="",language="en"):
    try:

        is_certificate = frappe.get_all("Door To Door Certificate",
                                     {"parent":d2d_id,"certificate_status":"Active"},["dispatch_no","ulb","certificate_without_signature", "certificate_with_signature","name","receipt_no"],order_by="creation desc",limit=1)

        if is_certificate[0].certificate_with_signature:
            return True, is_certificate[0].certificate_with_signature, is_certificate[0].name, d2d_id, is_certificate[0].receipt_no
        if not is_certificate[0].certificate_without_signature:
            generate_certificate_pdf(d2d_id, noc_receipt_no="", language="en") 
            is_certificate = frappe.get_all("Door To Door Certificate",
                                                {"parent":d2d_id,"certificate_status":"Active"},["dispatch_no","ulb","certificate_without_signature","name","receipt_no"],order_by="creation desc",limit=1)

        if is_certificate:
            e_sign_url=emudra_verification(is_certificate[0].ulb,"D2D Connection",d2d_id, "certificate_without_signature",is_certificate[0].certificate_without_signature)
            return False, e_sign_url, is_certificate[0].name, d2d_id, is_certificate[0].receipt_no
    except Exception as e:
        d2d_log_error("Door To Door Certificate Signature Failed", frappe.get_traceback())


@frappe.whitelist()
def update_digi_sign(digi_id, e_sig_url, user_info, ulb, receipt_no):
    try:
        # Get the document
        d2d_doc = frappe.get_doc("Door To Door Certificate", {"name": digi_id})
        
        # Update document fields
        d2d_doc.digital_signature = True
        d2d_doc.certificate_with_signature = e_sig_url
        d2d_doc.flags.ignore_permissions = True
        d2d_doc.save()
        frappe.db.commit()
        
        # Try to send SMS (currently commented out)
        try:
            # ulb_name = frappe.db.get_value("ULB", ulb, "ulb_name") if ulb else None
            # sms_content = f"प्रिय नागरिक, आपके डोर-टू-डोर अनापत्ति प्रमाण पत्र (NOC) आवेदन क्र. {receipt_no} को स्वीकृत कर दिया गया है। कृपया NOC डाउनलोड करने हेतु {'enagarpalika.mp.gov.in'} पर क्लिक करें। नगरीय विकास एवं आवास विभाग, म.प्र. शासन द्वारा सूचनार्थ|"
            # sms_template_id = "1007256571800256098"
            # error_log = "Error Send Door To Door SMS Template for Digital Signature"
            # response = send_sms_template_d2d(user_info['mobile'], sms_content, sms_template_id, error_log)
            pass
        except Exception as e:
            frappe.log_error("Error sending SMS for Digital Signature", frappe.get_traceback())
            d2d_log_error("update_digi_sign Error Send Door To Door SMS Template for Digital Signature", frappe.get_traceback(), ulb)
        
        # Return success response
        return {
            "status": "success",
            "message": "Digital signature updated successfully"
        }

    except Exception as e:
        frappe.log_error("Door To Door Certificate Update Signature Failed", frappe.get_traceback())
        d2d_log_error("Door To Door Certificate Update Signature Failed", frappe.get_traceback())
        frappe.throw("Failed to update digital signature. Please try again or contact support.")
