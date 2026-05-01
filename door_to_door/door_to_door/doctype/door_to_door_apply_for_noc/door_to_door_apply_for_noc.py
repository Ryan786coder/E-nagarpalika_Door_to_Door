# Copyright (c) 2024, srit and contributors
# For license information, please see license.txt
import frappe
from frappe.model.document import Document
from datetime import datetime
import json
from frappe import _
from frappe.utils import nowdate, formatdate
from door_to_door.utils.common import fetch_connection_details, send_sms_template_d2d, d2d_log_error
from door_to_door.controllers.queries import mask_sensitive_data

class DoortoDoorApplyforNOC(Document):
    def on_update(self):
        if self.applied_by in ["ULB", "Legacy Connection"] and self.status == "In Progress":
            self.db_set("status", "Pending")
            self.db_set("workflow_state", "Pending")


    @frappe.whitelist()
    def after_insert(self):
        self.d2d_noc_sms(self.name)
    @frappe.whitelist()
    def d2d_noc_sms(self,noc_number):
        d2d_url = "https://enagarpalika.mp.gov.in"
        try:
            # ulb_name=frappe.db.get_value("ULB", self.ulb, "ulb_name") if self.ulb else None
            sms_content=f"प्रिय नागरिक, डोर-टू-डोर कनेक्शन क्र.{self.door_to_door_id} हेतु अनापत्ति प्रमाण पत्र (NOC) आवेदन क्र. {noc_number} सफलतापूर्वक प्राप्त हो गया है। अधिक जानकारी के लिए {d2d_url} पर क्लिक करें। नगरीय विकास एवं आवास विभाग, म.प्र. शासन द्वारा सूचनार्थ|"
            sms_template_id="1007145437836234954"
            send_sms_template_d2d(self.mobile_number_1,sms_content,sms_template_id,"Error Send SMS Template for Demand Amount")
        except Exception as e:
            d2d_log_error(" Error New D2D Application SMS .", frappe.get_traceback(),self.ulb)
    
    def validate(self):
        """Validate the document before saving"""
        self.validate_d2d_connection()
        
    def validate_d2d_connection(self):
        """Verify the Door to Door ID exists"""
        if not frappe.db.exists("D2D Connection", self.door_to_door_id):
            frappe.throw(_("No D2D Connection found with ID: {0}").format(self.door_to_door_id))

    @frappe.whitelist()
    def submit_form(self):
        """Submit the NOC form and populate data from D2D Connection"""
        d2d_data = frappe.get_doc("D2D Connection", self.door_to_door_id)
        
        # Populate fields from D2D Connection
        self.aadhar_number = mask_sensitive_data(d2d_data.aadhaar_number)
        self.samagra_id_1 = mask_sensitive_data(d2d_data.samagra_id)
        self.ulb1 = d2d_data.ulb
        
        doc = self.save()
        # Create certificate entry in D2D Connection's certificate_and_signature table
        certificate_data = {
            'doctype': 'Door To Door Certificate',
            'parent': self.door_to_door_id,
            'parenttype': 'D2D Connection',
            'parentfield': 'certificate_and_signature',
            'dispatch_no': self.name,
            'certificate_year': '2025-26',
            'issue_date': self.creation,
            'certificate_status': "Active",
            'receipt_no': self.name,
            'ulb': self.ulb1
        }
        
        # Create and save the certificate
        certificate = frappe.get_doc(certificate_data)
        certificate.insert(ignore_permissions=True)
        
        # Save the main document
        
        return {
            'name': self.name, 
            'message': 'Confirm',
            'certificate_created': True,
            'certificate_name': certificate.name
        }

    @frappe.whitelist()
    def get_connection_details(self):
        """Get connection details for the current NOC"""
        return get_d2d_connection_details(self.door_to_door_id)

    @frappe.whitelist()
    def get_financial_details(self):
        """Get financial details for the current NOC"""
        return get_demand_master_data(self.door_to_door_id)


@frappe.whitelist()
def get_user_roles():
    """Get roles of current user"""
    return frappe.get_roles(frappe.session.user)


@frappe.whitelist()
def get_d2d_connection_details(door_to_door_id):
    """Fetch D2D connection details with property type translation"""
    connection_details = fetch_connection_details(door_to_door_id)
    
    if connection_details.get('property_type'):
        property_type = frappe.db.get_value(
            "D2D Property Type",
            connection_details['property_type'],
            "connection_type_text"
        )
        connection_details['property_type'] = property_type
    
    return connection_details


@frappe.whitelist()
def get_demand_master_data(d2d_id):
    """Fetch aggregated demand master data"""
    current_year = frappe.utils.getdate().year

    data = frappe.get_all(
        'D2D Demand Master',
        filters={
            'd2did': d2d_id,
            'clear': False,
            'delete_demand': False
        },
        fields=[
            "sum(amount) as total_amount",
        ]
    )[0]   
    
    return {
        'total_amount': data["total_amount"] or 0  # return 0 if None
    }



@frappe.whitelist()
def applicant_details(door_to_door_id):
    """Get combined applicant and financial details"""
    details = get_d2d_connection_details(door_to_door_id)
    financials = get_demand_master_data(door_to_door_id)
    
    if not details:
        frappe.throw(_("No connection details found for ID: {0}").format(door_to_door_id))
    
    return details, financials


@frappe.whitelist()
def payment_entry(doc):
    doc_dict = frappe.parse_json(doc)
    total_dues = doc_dict.get('total_dues', 0)
    
    if not total_dues:
        return "no dues"
    
    payment_methods = ['cash', 'cheque', 'pos', 'upi']
    selected_method = next((m for m in payment_methods if doc_dict.get(m)), None)
    
    if not selected_method:
        frappe.throw(_("Please select a payment method"))
    
    return 'success'


@frappe.whitelist()
def save_payment_entry(doc):
    """Save payment entry and create credit master record"""
    try:
        doc = frappe.parse_json(doc)
        doc = frappe.get_doc(doc)
        
        current_date = datetime.now()
        current_month = current_date.month
        current_user = frappe.session.user
        
        # Get current fiscal year
        fiscal_year = frappe.db.get_value(
            "Fiscal Year",
            {
                'year_start_date': ('<=', current_date),
                'year_end_date': ('>=', current_date)
            },
            'name'
        )
        
        if not fiscal_year:
            frappe.throw(_("Fiscal year not found for the current date"))

        if doc.total_dues:
            if str(doc.total_dues).strip() != "":
                if doc.status != "Confirmed":
                    frappe.throw(_("payment must be confirmed"))
            
            create_credit_master_entry(doc, fiscal_year, current_date, current_month, current_user)

        frappe.db.commit()
        return _("Payment entry saved successfully")

    except Exception as e:
        frappe.log_error(frappe.get_traceback(), _("Payment Entry Error"))
        frappe.throw(_("Error saving payment entry: {0}").format(str(e)))


def create_credit_master_entry(doc, fiscal_year, current_date, current_month, current_user):
    """Create D2D Credit Master entry"""
    credit_master = frappe.get_doc({
        'doctype': 'D2D Credit Master',
        'ulb': doc.ulb1 or None,
        'd2did': doc.door_to_door_id or None,
        'amount': doc.total_dues or 0,
        'year_ass': fiscal_year or None,
        'posting_date': current_date or None,
        'receipt_no': doc.noc_number or None,
        'receipt_date': current_date or None,
        'zmonth': current_month or None,
        'posted_by': current_user or None,
        'cashier_id': frappe.session.user,

        'cleared': 0,
        'balance_credit': doc.total_dues or 0,
        'remark': 'Payment from NOC'
    })
    
    credit_master.insert(ignore_permissions=True)



@frappe.whitelist()
def download_documents(doc, lang, noc_number, door_to_door_id):
    """Generate NOC document PDF"""
    try:
        if lang:
            frappe.local.lang = lang

        doc = frappe.parse_json(doc)
        noc_doc = frappe.get_doc("Door to Door Apply for NOC", noc_number)
        details = get_d2d_connection_details(door_to_door_id)

        # Determine payment type
        payment_types = ['cash', 'cheque', 'pos', 'upi']
        payment_type = next(
            (pt.capitalize() for pt in payment_types if doc.get(pt)), 
            "NA"
        )
        
        context = {
            "noc_doc": noc_doc.as_dict(),
            "details": details,
            "payment_type": payment_type,
            "total_balance_fees": noc_doc.fees,
            "total_arrear_balance": noc_doc.arrear,
            "total_advance_credit": noc_doc.amount,
            "noc_number": noc_number,
            "d2d_id": door_to_door_id,
            "amount": doc.get("amount"),
            "current_date": formatdate(nowdate(), "dd.mm.yyyy")
        }
        
        return frappe.render_template(
            "door_to_door/templates/pdf/d2d_noc.html",
            context,
            lang
        )
        
    except Exception as e:
        frappe.log_error(
            message=frappe.get_traceback(), 
            title=_("NOC Document Generation Error")
        )
        frappe.throw(_("Error generating NOC document. Please try again."))