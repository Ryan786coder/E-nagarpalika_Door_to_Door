# # Copyright (c) 2024, NA and contributors
# # For license information, please see license.txt

import frappe
import json
from frappe.model.document import Document
from frappe.utils.print_format import get_pdf
import pdb
from datetime import datetime
from erpnext.accounts.utils import get_fiscal_year
# from door_to_door.door_to_door.doctype.d2d_demand_master.d2d_demand_master import create_jv_entry_for_credit
from door_to_door.utils.common import settle_door_to_door_demand ,get_formatted_address_from_d2d_id ,d2d_log_error, send_sms_template_d2d, settle_uncleared_d2d_demands
from frappe.utils import (
  pdf, nowdate, formatdate,getdate, format_date,
  getdate, now_datetime, get_files_path,
    flt )
from frappe.utils.pdf import get_pdf
from frappe import _
from door_to_door.utils.common import  get_logo
from enp_integration.modules.payment import create_payment_request
from door_to_door.controllers.queries import mask_sensitive_data
import os
import re

class CashDesk(Document):

    @frappe.whitelist()
    def submit_form(self):
        data=self.submit()
        return 'Confirm'
    def validate(self):
        self.validate_mandatory_fields()
        self.validate_payment()
        self.validate_round_off()
        if self.partial_payment:
            self.total_payable = flt(self.payment_received)
        elif flt(self.advance) > 0:
            self.total_payable = flt(self.advance)+flt(self.total_current_dues)
        else:
            self.total_payable = flt(self.total_current_dues)
    @frappe.whitelist()
    def validate_round_off(self):
        self.total_payable = flt(self.total_current_dues) + flt(self.advance)
        print("Total Payable before rounding: ", self.total_payable)
        if self.total_payable > 0:
            rounded_total_payable = round(self.total_payable)
            difference = rounded_total_payable - self.total_payable
            if abs(difference) > 0:
                self.advance = (self.advance or 0) + difference
                self.total_payable = rounded_total_payable
                # frappe.throw(_("Total Payable amount should be rounded to the nearest whole number. Please adjust the amount accordingly."))
            else:
                self.total_payable = rounded_total_payable
    def validate_payment(self):
        if self.is_new() and self.mode_of_collection == "ULB":
            if self.upi:
                payment_request = create_payment_request(self.consumer_name, self.epay_mobile_number,
                self.total_payable, self.email, "D2D Connection", str(self.d2d_id), self.doctype, self.name, self.ulb, self.address,enp_payment_gateway=self.enp_payment_gateway
                    )
                if payment_request.get('payment_status') == "Failed":
                    self.set('upi', 0)
                    frappe.throw(payment_request.get('message'))
            # if self.pos:
            #     payment_request = create_payment_request(self.consumer_name, self.epay_mobile_number,
            #     self.total_payable, self.email, "D2D Connection", str(self.d2d_id), self.doctype, self.name, self.ulb,self.address,payment_type="POS",method=self.pos_collection_type
            #         )
            #     if payment_request.get('payment_status') == "Failed":
            #         self.set('upi', 0)
            #         frappe.throw(payment_request.get('message'))
            # if self.upi:
            #     payment_request = create_payment_request(self.enp_payment_gateway, self.consumer_name, self.epay_mobile_number,
            #     self.total_payable, self.email, "D2D Connection", self.d2d_id, self.doctype, self.name, self.ulb, self.address
            #         )
            #     if payment_request.get('payment_status') == "Failed":
            #         self.set('upi', 0)
            #         frappe.throw(payment_request.get('message'))

 
    def validate_mandatory_fields(self):
        if not self.name:
            if not self.fees_amount and not self.arrear_fees and not self.advance:
                frappe.throw("At least one of Fees Amount, Arrear Fees, or Advance must be filled.")
        if self.cheque:
            if not self.cdate or not self.cnumber or not self.account_holder_name or not self.bank_name:
                frappe.throw("Kindly fill in all the mandatory fields for cheque payment before proceeding.")
    @frappe.whitelist()
    def get_connection_details(self):

        try:
            settle_door_to_door_demand(self.d2d_id)
            d2d_doc = frappe.get_doc("D2D Connection", str(self.d2d_id))

            if d2d_doc:
                self.ulb = d2d_doc.ulb
                self.old_d2d_id = d2d_doc.old_door_to_door_id
                self.property_id = d2d_doc.property_id
                self.old_property_id = d2d_doc.old_property_id
                self.usage_factor = d2d_doc.usage_factor
                english_name = (d2d_doc.applicant_name_in_english or "").strip()
                hindi_name = (d2d_doc.applicant_name_in_hindi or "").strip()

                if not re.search(r"[A-Za-z0-9\u0900-\u097F]", english_name):
                    english_name = hindi_name

                if not english_name:
                    english_name = ""

                firm_name = (d2d_doc.firm_name or "").strip()

                if firm_name and not d2d_doc.bulk_property_type:
                    formatted_name = f"{firm_name} C/O {english_name}" if english_name else firm_name
                else:
                    formatted_name = english_name

                if d2d_doc.bulk_property_type:
                    self.proprietor_name = english_name
                    self.consumer_name = english_name
                else:
                    self.consumer_name = formatted_name
                    
                self.address = d2d_doc.full_address or ", ".join(
                    filter(None, [
                        d2d_doc.house_number_in_english,
                        frappe.db.get_value("Colony", d2d_doc.colony, "colony") or "",
                        d2d_doc.postal_code,
                        d2d_doc.city
                    ])
                ) or ''
                self.ward = d2d_doc.ward
                self.zone = d2d_doc.zone
                self.colony = d2d_doc.colony
                self.connection_type = d2d_doc.connection_type
                self.mobile_number = d2d_doc.mobile_number
                self.samgara_id = mask_sensitive_data(d2d_doc.samagra_id)
                self.aadhar_number = mask_sensitive_data(d2d_doc.aadhaar_number)
                self.gst_number = ''
                self.email = d2d_doc.email_id
                self.posting_date = datetime.now()
                self.organization_name = d2d_doc.firm_name
                self.property_owner_name = d2d_doc.property_owner_name
                self.alternate_mobile = d2d_doc.alternate_mobile
                self.is_bulk_connection = 1 if d2d_doc.bulk_property_type else 0
                self.trade_license_id = d2d_doc.trade_id or ''

            demand_master_data = self.get_demand_master_data(str(self.d2d_id), d2d_doc.ulb)
            advance_demand_data = self.get_advance_demand_data(str(self.d2d_id), d2d_doc.ulb)
            result = self.is_katta_enable()
            return result

        except Exception as e:
            d2d_log_error("get_connection_details", frappe.get_traceback(), self.d2d_id)
            frappe.throw(str(e))

    @frappe.whitelist()
    def is_katta_enable(self):
        if self.ulb:
            if frappe.db.exists("D2D Ulb wise charges config", self.ulb):
                katta_enable = frappe.get_value("D2D Ulb wise charges config", self.ulb,"enable_katta_posting")
                if katta_enable:
                    return True
                
        return False

    @frappe.whitelist()
    def get_demand_master_data(self, d2d_id, ulb):
        """Fetch aggregated demand master data """
        try:
            # Initialize the required fields to 0
            self.fees_amount = 0
            self.penalty = 0
            self.fees_amount_arrear = 0
            self.penalty_arrear = 0
            self.total_current_amount = 0
            self.total_current_amount_arrear = 0
            # Define filters
            filters = {
                'ulb': ulb,
                'd2did': str(d2d_id),
                'clear': 0,
                'delete_demand': 0
            }

            d2d_demand_list = frappe.get_all(
                'D2D Demand Master',
                filters=filters,
                fields=['amount', 'ass_year', 'fees_type']
            )

            current_fiscal_year = get_fiscal_year(nowdate())[0]

            for demand in d2d_demand_list:

                if demand.amount is not None and demand.amount >= 0 and demand.fees_type:
                    if demand.ass_year == current_fiscal_year:
                        if demand.fees_type == "Penalty" or demand.fees_type == "PENALTY":
                            self.penalty += demand.amount
                        else:
                            self.fees_amount += demand.amount
                    else:
                        if demand.fees_type == "Penalty" or demand.fees_type == "PENALTY":
                            self.penalty_arrear += demand.amount
                        else:
                            self.fees_amount_arrear += demand.amount

            self.total_current_amount = self.fees_amount + self.penalty
            self.total_current_amount_arrear = self.fees_amount_arrear + self.penalty_arrear
            return {
                "total_balance_fees": self.total_current_amount,
                "total_arrear_fees":self.total_current_amount_arrear
            }

        except Exception as e:
            d2d_log_error("get_demand_master_data",frappe.get_traceback(),self.d2d_id)
            
    @frappe.whitelist()
    def get_advance_demand_data(self, d2d_id, ulb):
        """Fetch aggregated demand master data """
        try:
            current_year = frappe.utils.getdate().year

            # Define filters
            credit_filters = {
                'ulb': ulb,
                'd2did': str(d2d_id),
                'delete_credit': False,
                'is_reverse':False
            }

            demand_filters = {
                'ulb': ulb,
                'd2did': str(d2d_id),
                'delete_demand': False
            }

            credit_amount = frappe.get_all(
                'D2D Credit Master',
                filters=credit_filters,
                fields=[
                    "sum(amount) as total_credit"
                ]
            )[0]

            demand_amount = frappe.get_all(
                'D2D Demand Master',
                filters=demand_filters,
                fields=[
                    "sum(amount) as total_demand"
                ]
            )[0]
            advance_or_due_amount=  (demand_amount.total_demand or 0) - (credit_amount.total_credit or 0)
            # advance_or_due_amount=  (self.total_current_amount or 0) - (self.total_current_amount_arrear or 0)

            if advance_or_due_amount < 0:
                self.advance_paid = advance_or_due_amount
                self.total_current_dues =0
                self.fees_amount = 0
                self.penalty = 0
                self.total_current_amount = 0
                self.penalty_arrear = 0
                self.fees_amount_arrear = 0
                self.total_current_amount_arrear = 0
            else:
                self.total_current_dues = advance_or_due_amount
                if not self.partial_payment:
                    self.total_payable = round(advance_or_due_amount)
                    difference = round(advance_or_due_amount) - advance_or_due_amount
                    if difference != 0:
                        self.advance = (self.advance or 0) + difference
        except Exception as e:
            d2d_log_error("get_advance_demand_data",frappe.get_traceback(),self.d2d_id)    

    @frappe.whitelist()
    def update_d2d_connection_data(self):
        if self.mobile_number:
            frappe.db.set_value("D2D Connection", str(self.d2d_id), {
                'mobile_number': self.mobile_number,
            })
        if self.email:
            frappe.db.set_value("D2D Connection", str(self.d2d_id), {
                'email_id': self.email,
            })

    @frappe.whitelist()
    def save_payment_entry(self):
        """Save the payment entry in the database and also store an entry in another table."""
        try:
            current_date = datetime.now()
            current_month = current_date.month
            financial_year = get_fiscal_year(nowdate())[0]

            if self.payment_status == 'Pending' :
                self.db_set("payment_status", "Completed")
                
            if self.partial_payment:
                self.total_payable = self.payment_received
            elif flt(self.advance) > 0:
                self.total_payable = flt(self.advance)+flt(self.total_current_dues)
            else:
                self.total_payable = self.total_current_dues
                
            # self.save(ignore_permissions=True)
            if self.total_payable and self.payment_status == 'Completed':
                # Check payment methods
                if self.cheque:
                    credit_type= 'Cheque'
                elif self.cash:
                    credit_type= 'Cash'
                elif self.pos:
                    credit_type= 'POS'
                elif self.upi:
                    credit_type= 'UPI'
                elif self.other_payment_method:
                    credit_type= self.payment_method
                credit_master_id=self.create_credit_master_entry(self.total_payable, financial_year, current_date, current_month, credit_type)
                # settle_door_to_door_demand(self.d2d_id)
                settle_uncleared_d2d_demands(self,credit_master_id)
                
            frappe.db.commit()
            return "Payment entry saved successfully"
        except Exception as e:
            d2d_log_error("save_payment_entry",frappe.get_traceback(),self.d2d_id)


    @frappe.whitelist()
    def create_credit_master_entry(self, amount, financial_year, current_date, current_month, credit_type):
        try:
            frappe.set_user(self.owner)
            if frappe.db.exists("D2D Credit Master",{ "cashdesk_id": self.name }):
                frappe.throw(
                    f"D2D Credit already exists for Cashdesk ID: {self.name}"
                )
            d2d_credit = frappe.get_doc({
                'doctype': 'D2D Credit Master',
                'd2did': str(self.d2d_id),
                'amount': amount,
                'ulb': self.ulb,
                'year_ass': financial_year,
                'posting_date': self.posting_date,
                'receipt_no': self.name,
                'cashdesk_id':self.name,
                'cashier_id':frappe.session.user_fullname or frappe.get_value("User",self.owner,"full_name"),
                'zmonth': current_month,
                'remark': self.remarks,
                'ward': self.ward,
                'cr_date': self.posting_date,
                'receipt_date': self.posting_date,
                'credit_type': credit_type,
                'is_credit_system_generated':True,
                'mode_of_collection': self.mode_of_collection 

            })
            if credit_type == "POS":
                d2d_credit.cm_pos_reference_number = self.pos_reference_number
                d2d_credit.cm_pos_bank_name = self.bank_name_pos        
                d2d_credit.cm_transcation_date = self.transcation_date
                d2d_credit.cm_last_4_digits_of_card = self.last_4_digits_of_card
            if credit_type == 'Cheque':
                d2d_credit.cheque_issue_date = self.cdate
                d2d_credit.cheque_number = self.cnumber
                d2d_credit.account_holder_name = self.account_holder_name
                d2d_credit.bank_name = self.bank_name
                d2d_credit.cheque_status = "Pending"
            if credit_type == 'UPI':
                d2d_credit.upi_bank = self.epay_bank_name
                d2d_credit.cm_upi_bank_date = self.epay_bank_date
                d2d_credit.organization_name = self.organisation_name
                d2d_credit.upi_transaction_no = self.epay_transaction_number
                d2d_credit.cm_upi_payment_gateway = self.enp_payment_gateway
                d2d_credit.cm_upi_mobile_number = self.epay_mobile_number
            if credit_type == 'NEFT' or credit_type == 'RTGS':
                d2d_credit.other_payment_date = self.other_payment_date
                d2d_credit.other_payment_reference_number = self.other_payment_reference_number
                d2d_credit.other_payment_acc_holder_name = self.other_payment_acc_holder_name
                d2d_credit.other_payment_bank_name = self.other_payment_bank_name
            if self.katta_posting == 1:
                d2d_credit.katta_collection_user = self.katta_collection_user
                d2d_credit.katta_no = self.katta_no
                d2d_credit.katta_receipt_no = self.katta_receipt_no
                d2d_credit.katta_receipt_date = self.katta_receipt_date
                d2d_credit.is_katta_payment = True
                if self.check_posting_date_validation():
                    d2d_credit.posting_date = self.katta_receipt_date
                    d2d_credit.year_ass = get_fiscal_year(self.katta_receipt_date)
        
            d2d_credit.insert(ignore_permissions=True)

            try:
                ulb_name=frappe.db.get_value("ULB", self.ulb, "ulb_name") if self.ulb else None
                sms_content=f"प्रिय नागरिक, डोर-टू-डोर कनेक्शन क्र. {self.d2d_id} हेतु रुपए {amount} का भुगतान दिनांक {datetime.now()} को सफलतापूर्वक प्राप्त हो गया है। नगरीय विकास एवं आवास विभाग,म.प्र. शासन द्वारा सूचनार्थ|"
                sms_template_id="1007104428359758649"
                send_sms_template_d2d(self.mobile_number,sms_content,sms_template_id,"Error Send SMS Template for Demand Amount")
            except Exception as e:
                d2d_log_error(" Error New D2D Application SMS .", frappe.get_traceback(),self.ulb)
            # create_jv_entry_for_credit(d2d_credit.name)
            return d2d_credit
        except Exception as e:
            d2d_log_error("create_credit_master_entry",frappe.get_traceback(),self.d2d_id) 

    def update_posting_date(self):
        if self.check_posting_date_validation():
            self.posting_date = datetime.now()
        else:
            self.posting_date = self.katta_receipt_date

    def check_posting_date_validation(self):
        if frappe.db.exists("D2D Ulb wise charges config", self.ulb):
            katta_date_as_posting_date = frappe.get_all("D2D Ulb wise charges config",filters={"ulb":self.ulb},fields=["enable_katta_posting","katta_date_as_posting_date"])
            if katta_date_as_posting_date[0].get("enable_katta_posting") and katta_date_as_posting_date[0].get("katta_date_as_posting_date"):
                return True
        
        return False

@frappe.whitelist()
def get_tax_code(uld, payment_method):
    """Fetch child table entries based on the ULB and payment method from the parent document."""
    tax_doc = frappe.get_all(
        "D2D Ulb wise charges config",
        filters={"ulb": uld},
        fields=["name"]
    )
 
    if not tax_doc:
        frappe.throw("No configuration found for the provided ULB.")
 
    parent_id = tax_doc[0].name
 
    child_data = frappe.get_all(
        'D2D ULB Charges Child',
        filters={
            'parent': parent_id,
            'tax_code_description': payment_method  
        },
        fields=['tax_code', 'tax_code_description']
    )
 
    return child_data

@frappe.whitelist()
def partial_payable_amount(doc):
    doc = json.loads(doc)
    total_payable=flt(doc.get("payment_received"))
    if total_payable >= flt(doc.get("total_current_dues")):
        doc["payment_received"] = 0
        frappe.throw(_("Partial Payment should not be greater than or equals to the Total Dues"))
    return total_payable or 0

@frappe.whitelist()
def set_partial_payment(doc):
    doc = json.loads(doc)
    if (doc.get("partial_payment") == 1) and (flt(doc.get("total_current_dues")) <= 0):
        doc["partial_payment"] = False
        doc["total_payable"] = 0
        # frappe.throw(_("Partial Payment should not be greater than or equals to the Total Dues"))
        return False
    
    if doc.get("partial_payment") == 1:
        doc["advance"] = 0  
        doc["total_payable"] = 0
        doc["payment_received"] = 0
    else:
        doc["total_payable"] = doc.get("total_current_dues", 0)

    return True
 
@frappe.whitelist()
def save_payment_entry(doc):
    """Save the payment entry in the database and also store an entry in another table."""
    try:
        if isinstance(doc, str):
            try:
                doc = frappe.get_doc(json.loads(doc))  # Parse JSON and convert to Frappe doc
            except json.JSONDecodeError:
                doc = frappe.get_doc(doc)
        elif isinstance(doc, dict):
            doc = frappe.get_doc(doc)
        else:
            print("Doc is already a Frappe Document:", doc)
        
        current_date = datetime.now()
        current_month = current_date.month
        current_user = frappe.session.user
        current_fiscal_year = frappe.get_all(
            'Fiscal Year',
            filters=[
                ['year_start_date', '<=', current_date],
                ['year_end_date', '>=', current_date]
            ],
            fields=['name']
        )

        if current_fiscal_year:
            financial_year = current_fiscal_year[0].name
        else:
            frappe.throw("Fiscal year not found for the current date.")

        if doc.payment_status == 'Pending' :
            doc.payment_status='Completed'
            frappe.db.commit()

        doc.save(ignore_permissions=True)
        
        if doc.partial_payment:
            doc.total_payable = doc.payment_received
        elif flt(doc.advance) > 0:
            doc.total_payable = flt(doc.advance)+flt(doc.total_current_dues)
        else:
            doc.total_payable = doc.total_current_dues
            
        if doc.total_payable and doc.payment_status == 'Completed':
            # Check payment methods
            if doc.cheque:
                credit_type= 'Cheque'
            elif doc.cash:
                credit_type= 'Cash'
            elif doc.pos:
                credit_type= 'POS'
            elif doc.upi:
                credit_type= 'UPI'
            else:
                credit_type= 'Other'
            credit_master_id=create_credit_master_entry(doc, doc.total_payable, financial_year, current_date, current_month, current_user, credit_type)
            settle_door_to_door_demand(str(doc.d2d_id))
            return credit_master_id
        frappe.db.commit()
        return "Payment entry saved successfully"
    except Exception as e:
        d2d_log_error("save_payment_entry",frappe.get_traceback(),str(doc.d2d_id))

def create_credit_master_entry(doc, amount, financial_year, current_date, current_month, current_user, credit_type):
    try:
        frappe.set_user(doc.owner)
        d2d_credit = frappe.get_doc({
            'doctype': 'D2D Credit Master',
            'd2did': str(doc.d2d_id),
            'amount': amount,
            'ulb': doc.ulb,
            'year_ass': financial_year,
            'posting_date': current_date,
            'receipt_no': doc.name,
            'cashdesk_id':doc.name,
            'cashier_id':frappe.session.user,
            'zmonth': current_month,
            'remark': doc.remarks,
            'ward': doc.ward,
            'credit_type': credit_type,
            'cr_date': datetime.now(),
            'receipt_date': datetime.now(),
            'is_credit_system_generated':True,
            'mode_of_collection': doc.mode_of_collection 
        })
        if credit_type == "POS":
            d2d_credit.cm_pos_reference_number = doc.pos_reference_number
            d2d_credit.cm_pos_bank_name = doc.bank_name_pos        
            d2d_credit.cm_transcation_date = doc.transcation_date
            d2d_credit.cm_last_4_digits_of_card = doc.last_4_digits_of_card
        if credit_type == 'Cheque':
            d2d_credit.cheque_issue_date = doc.cdate
            d2d_credit.cheque_number = doc.cnumber
            d2d_credit.account_holder_name = doc.account_holder_name
            d2d_credit.bank_name = doc.bank_name
            d2d_credit.cheque_status = "Pending"
        if credit_type == 'UPI':
            d2d_credit.upi_bank = doc.epay_bank_name
            d2d_credit.cm_upi_bank_date = doc.epay_bank_date
            d2d_credit.organization_name = doc.organisation_name
            d2d_credit.upi_transaction_no = doc.epay_transaction_number
            d2d_credit.cm_upi_payment_gateway = doc.enp_payment_gateway
            d2d_credit.cm_upi_mobile_number = doc.epay_mobile_number
        frappe.log("D2D Credit Master Document: {}".format(d2d_credit.as_dict()))
    
        d2d_credit.insert()
        # create_jv_entry_for_credit(d2d_credit.name)
        return d2d_credit.name
    except Exception as e:
            d2d_log_error("create_credit_master_entry",frappe.get_traceback(),doc.d2d_id) 

       
from frappe.utils import flt, format_date, getdate
from frappe.utils.pdf import get_pdf

@frappe.whitelist()
def download_yearly_ledger(d2d_id=None, section=None, lang=None):
    try:
        if not all([d2d_id, lang]):
            frappe.throw("Missing required parameters")

        if lang not in ["en", "hi"]:
            frappe.throw("Invalid language")

        old_lang = frappe.local.lang
        try:
            frappe.local.lang = lang

            d2d_doc = frappe.get_doc("D2D Connection", str(d2d_id))
            ulb = frappe.get_doc("ULB", d2d_doc.ulb)
            colony_name = frappe.db.get_value("Colony", d2d_doc.colony, "colony") or ""
            ward_name = frappe.db.get_value("Ward", d2d_doc.ward, "ward_name") or ""
            D2D_property = frappe.get_value("D2D Property Type", d2d_doc.property_type)
            summary_data = get_summary_data(str(d2d_id))
            if not summary_data:
                frappe.throw("No yearly ledger data found")

            total_demand = sum(flt(i.get("demand")) for i in summary_data)
            total_credit = sum(flt(i.get("credit")) for i in summary_data)

            context = {
                "prop_type": D2D_property,
                "doc": d2d_doc,
                "ulb": ulb.ulb_name,
                "summary_data": summary_data,
                "colony_name": colony_name,
                "ward_name": ward_name,
                "total_demand": total_demand,
                "total_credit": total_credit,
                "total_balance": total_demand - total_credit,
                "nowdate": format_date(getdate()),
                "lang": lang,
                "address1":d2d_doc.full_address or get_formatted_address_from_d2d_id(str(d2d_id)),
                "logo_url": frappe.utils.get_url(
                    frappe.db.get_value("Website Settings", "Website Settings", "app_logo")
                )
            }

            html = frappe.render_template(
                "door_to_door/templates/pdf/yearly_ledger.html",
                context,
                is_path=True
            )

            pdf = get_pdf(html)

            filename = f"{d2d_id}_Yearly_Ledger_{lang}.pdf"

            frappe.local.response.update({
                "filename": filename,
                "filecontent": pdf,
                "type": "download",
                "content_type": "application/pdf",
            })

        finally:
            frappe.local.lang = old_lang
    except Exception as e:
        d2d_log_error("download_yearly_ledger_error", frappe.get_traceback(), d2d_id)



def get_summary_data(d2d_id):
    try:
        demand_data = frappe.db.sql(
            """
            SELECT ass_year, SUM(amount) as total_demand
            FROM `tabD2D Demand Master`
            WHERE d2did = %s AND delete_demand = 0
            GROUP BY ass_year
            """,
            (str(d2d_id),),
            as_dict=True,
        )

        credit_data = frappe.db.sql(
            """
            SELECT year_ass, SUM(amount) as total_credit
            FROM `tabD2D Credit Master`
            WHERE d2did = %s AND is_reverse = 0 AND delete_credit = 0
            GROUP BY year_ass
            """,
            (str(d2d_id),),
            as_dict=True,
        )

        credit_summary = {entry["year_ass"]: (entry["total_credit"] or 0) for entry in credit_data}
        
        # all_years = sorted(set([d["ass_year"] for d in demand_data]) | set(credit_summary.keys()))
        all_years = sorted(
            set([d["ass_year"] for d in demand_data if d.get("ass_year")]) |
            set(k for k in credit_summary.keys() if k)
        )
        summary_data = []
        cumulative_balance = 0.0

        for year in all_years:
            demand = next((float(d["total_demand"] or 0) for d in demand_data if d["ass_year"] == year), 0.0)
            credit = float(credit_summary.get(year, 0))
            
            # Calculate cumulative balance: previous balance + demand - credit
            cumulative_balance = cumulative_balance + demand - credit

            summary_data.append({
                "financial_year": year,
                "demand": demand,
                "credit": credit,
                "balance": cumulative_balance,
            })

        return summary_data

    except Exception:
        d2d_log_error("get_summary_data", frappe.get_traceback(), d2d_id)
        return []

@frappe.whitelist()
def download_duplicate_receipt(receipt_id, d2d_id, lang=None):
    """Download duplicate receipt for a specific receipt ID from either Cash Desk or D2D Credit Master"""
    try:
        if not receipt_id or not d2d_id:
            d2d_log_error("download_duplicate_receipt_error", "Missing receipt_id or d2d_id", d2d_id)
            return

        if lang and getattr(frappe.local, 'lang', None) != lang:
            frappe.local.lang = lang

        # Try to find the receipt in Cash Desk first
        cash_desk_doc = None
        credit_master_doc = None

        if frappe.db.exists("Cash Desk", receipt_id):
            
            cash_desk_doc = frappe.get_doc("Cash Desk", receipt_id)
       
        if not cash_desk_doc:
            try:
                credit_master_doc = frappe.get_doc("D2D Credit Master", receipt_id)
            except Exception as e:
                d2d_log_error("download_duplicate_receipt_error", f"Receipt not found: {receipt_id}", d2d_id)
                return

        # Get D2D Connection details
        fields = [
            "applicant_name_in_english", "property_id", "ulb_name", "ulb", "email_id",
            "mobile_number", "property_type", "ward", "zone", "name",
            "house_number_in_english", "localityin_english", "postal_code", 
            "city", "colony","applicant_name_in_hindi"
        ]
        
        try:
            conn = frappe.get_cached_doc("D2D Connection", str(d2d_id), fields=fields)
        except Exception:
            d2d_log_error("download_duplicate_receipt_error", f"D2D Connection not found for ID {d2d_id}", d2d_id)
            return

        # Prepare context based on document type
        if cash_desk_doc:
            # Cash Desk receipt
            credit_type = (
                "Cheque" if cash_desk_doc.get("cheque") else
                "Cash" if cash_desk_doc.get("cash") else
                "POS" if cash_desk_doc.get("pos") else
                "UPI" if cash_desk_doc.get("upi") else
                "RTGS" if cash_desk_doc.get("credit_type") == "RTGS" else
                "NEFT" if cash_desk_doc.get("credit_type") == "NEFT" else
                "Other" if cash_desk_doc.get("other_payment_method") else "N/A"
            )
            payment_type = credit_type.capitalize()
            if credit_type == "Other":
                if cash_desk_doc.get("payment_method"):
                    credit_type = cash_desk_doc.get("payment_method")
                payment_type = credit_type.upper()
            posting_date = formatdate(cash_desk_doc.get("posting_date"), "dd-MM-yyyy") if cash_desk_doc.get("posting_date") else ""
            amount = flt(cash_desk_doc.get("total_payable") or 0)
            total_due = flt(cash_desk_doc.get("fees_amount_view") or 0) + flt(cash_desk_doc.get("arrear_fees_view") or 0)
            user_id = frappe.db.get_value("User",cash_desk_doc.get("owner"),"full_name") or cash_desk_doc.get("owner")
            context = {
                "owner_name": ( getattr(conn, "applicant_name_in_english", None) or getattr(conn, "applicant_name_in_hindi", None) or ""),
                "property_id": getattr(conn, "property_id", "") or "",
                "email_id": getattr(conn, "email_id", "") or "",
                "mobile_number": getattr(conn, "mobile_number", "") or "",
                # "prop_type": getattr(conn, "property_type", "Commercial") or "",
                "prop_type": frappe.db.get_value('D2D Property Type', {'name': conn.property_type}, 'connection_type_text') or conn.property_type or "",
                "d2d_id": str(d2d_id),
                "ward": getattr(conn, "ward", ""),
                "zone": getattr(conn, "zone", ""),
                "amount": amount,
                "total_balance_fees": flt(cash_desk_doc.get("total_current_amount") or 0),
                "total_arrear_balance": flt(cash_desk_doc.get("total_current_amount_arrear") or 0),
                "total_advance_credit": flt(cash_desk_doc.get("advance") or 0),
                "total_due": total_due,
                "current_date": formatdate(nowdate(), "dd-MM-yyyy"),
                "posting_date": posting_date,
                "receipt_no": cash_desk_doc.get("receipt_no") or "",
                "remark": cash_desk_doc.get("remarks") or "",
                "payment_type": payment_type,
                "doc_name": cash_desk_doc.get("name") or "",
                "address": cash_desk_doc.address or conn.full_address or get_formatted_address(conn),
                "duplicate": True,
                "d2d_oldid": cash_desk_doc.get("old_d2d_id") or "",
                "total_payable": amount,
                "user_id": user_id,
                "bulk_property_type":conn.bulk_property_type,
                "property_owner_name":conn.property_owner_name or "",
                "firm_name":conn.firm_name or "",
                "alternate_mobile":conn.alternate_mobile or "",
            }
        else:
            # D2D Credit Master receipt
            posting_date = formatdate(credit_master_doc.get("posting_date"), "dd-MM-yyyy") if credit_master_doc.get("posting_date") else ""
            amount = flt(credit_master_doc.get("amount") or 0)
            user_id = credit_master_doc.get("cashier_id") or credit_master_doc.get("owner")            
            context = {
                "owner_name": ( getattr(conn, "applicant_name_in_english", None) or getattr(conn, "applicant_name_in_hindi", None) or ""),
                "property_id": getattr(conn, "property_id", "") or "",
                "email_id": getattr(conn, "email_id", "") or "",
                "mobile_number": getattr(conn, "mobile_number", "") or "",
                "prop_type": getattr(conn, "property_type", "Commercial") or "",
                "d2d_id": str(d2d_id),
                "ward": getattr(conn, "ward", ""),
                "zone": getattr(conn, "zone", ""),
                "amount": amount,
                "total_balance_fees": 0,
                "total_arrear_balance": 0,
                "total_advance_credit": 0,
                "total_due": amount,
                "current_date": formatdate(nowdate(), "dd-MM-yyyy"),
                "posting_date": posting_date,
                "receipt_no": credit_master_doc.get("receipt_no") or "",
                "remark": credit_master_doc.get("remark") or "",
                "payment_type": payment_type or (credit_master_doc.get("credit_type") or "").capitalize() if credit_master_doc.get("credit_type") else "N/A",
                "doc_name": credit_master_doc.get("name") or "",
                "address": conn.full_address or get_formatted_address(conn) or "",
                "d2d_oldid": getattr(conn, "old_d2d_id", ""),
                "duplicate": True,
                "total_payable": amount,
                "user_id": user_id,
                "bulk_property_type":conn.bulk_property_type,
                "property_owner_name":conn.property_owner_name or "",
                "firm_name":conn.firm_name or "",
                "alternate_mobile":conn.alternate_mobile or "",
            }

        # Get ULB name
        conn_ulb_name = ""
        if conn.ulb:
            ulb_doc = frappe.get_cached_value("ULB", conn.ulb, "ulb_name")
            if ulb_doc:
                conn_ulb_name = f"{conn.ulb} : {ulb_doc}"
            else:
                conn_ulb_name = conn.ulb 
        
        context["ulb_name"] = conn_ulb_name
        context["logo_url"] = get_logo()
        context["title"] = _("Door-to-Door Collection Receipt")
        

        html = frappe.render_template(
            "door_to_door/templates/pdf/cashdesk_duplicate_receipt.html",
            {"context": context},
            lang
        )

        pdf_options = {
            "page-size": "A4",
            "margin-top": "15mm",
            "margin-right": "15mm",
            "margin-bottom": "15mm",
            "margin-left": "15mm",
            "encoding": "UTF-8",
            "quiet": "",
            "no-outline": None,
            "disable-smart-shrinking": True  
        }

        pdf_content = pdf.get_pdf(html, options=pdf_options)

        if not pdf_content:
            frappe.throw(_("Failed to generate PDF"))

        file_name = f"D2D_Duplicate_Receipt_{receipt_id}.pdf"

        frappe.local.response.update({
            "filename": file_name,
            "filecontent": pdf_content,
            "type": "download",
            "content_type": "application/pdf",
        })

    except Exception as e:
        d2d_log_error("download_duplicate_receipt_error", frappe.get_traceback(), d2d_id if 'd2d_id' in locals() else None)

@frappe.whitelist()
def download_documents(doc, lang=None,is_citizen=False):
    try:
        if isinstance(doc, str):
            try:
                doc = frappe.parse_json(doc)
            except Exception:
                d2d_log_error("download_documents_error", "Invalid document format", None)
                return
        d2d_id = doc.get("d2d_id")
        duplicate = doc.get("duplicate", False)
        is_cashdesk = doc.get("is_cashdesk", False)
        
        if not d2d_id:
            d2d_log_error("download_documents_error", "Missing d2d_id", None)
            return

        if lang and getattr(frappe.local, 'lang', None) != lang:
            frappe.local.lang = lang

        fields = [
            "applicant_name_in_english", "property_id", "ulb_name", "ulb", "email_id",
            "mobile_number", "property_type", "ward", "zone", "name",
            "house_number_in_english", "localityin_english", "postal_code", 
            "city", "colony", "applicant_name_in_hindi" # Added applicant_name_in_hindi
        ]
        try:
            conn = frappe.get_cached_doc("D2D Connection", str(d2d_id), fields=fields)
        except Exception:
            d2d_log_error("download_documents_error", f"D2D Connection not found for ID {d2d_id}", d2d_id)
            return
        filters = {
            "d2d_id": str(d2d_id)
        }
 
        if is_cashdesk == True:
            filters["name"] = doc.get("name")
        else:
            receipt_ids = doc.get("receipt_ids")

            if receipt_ids:
                if isinstance(receipt_ids, str):
                    receipt_ids = [receipt_ids]  # Convert string to list with single item
                elif not isinstance(receipt_ids, (list, tuple)):
                    frappe.throw("receipt_ids must be a string or list of strings")
                
                if len(receipt_ids) == 0:
                    frappe.throw("No valid receipt IDs found")
                
                filters["name"] = receipt_ids[0] 
            else:
                frappe.throw("No valid receipt ID found")
        cash = frappe.get_cached_value(
            "Cash Desk",
            filters,
            [
                "name", "receipt_no", "posting_date", "cash", "cheque", "pos", "upi",
                "remarks", "ulb", "old_d2d_id", "advance", "amount",
                "fees_amount", "fees_amount_arrear", "arrear_fees", "penalty",
                "penalty_arrear", "total_current_amount", "total_current_amount_arrear",
                "total_payable", "fees_amount_view", "arrear_fees_view", "owner",
                "other_payment_method", "payment_method","katta_posting","katta_collection_user","katta_no","katta_receipt_no","katta_receipt_date"
            ],
            as_dict=True
        )
        
        receipt_ids = doc.get("receipt_ids")

        if isinstance(receipt_ids, (list, tuple)) and receipt_ids:
            receipt_ids = receipt_ids[0]
        else:
            receipt_ids = None

        credit_master = frappe.db.get_value(
            "D2D Credit Master",
            {"d2did": d2d_id, 'receipt_no': receipt_ids},
            [
                "name", "receipt_no", "posting_date", "credit_type",
                "remark", "ulb", "amount", "oldid", "d2did",
                "year_ass", "owner", "cashier_id"
            ],
            as_dict=True
        )

        posting_date = (
            formatdate(credit_master.get("posting_date"), "dd-MM-yyyy")
            if credit_master
            else formatdate(cash.get("posting_date"), "dd-MM-yyyy")
            if cash
            else ""
        )
        owner_name = getattr(conn, "applicant_name_in_english", None) \
            or getattr(conn, "applicant_name_in_hindi", None) or ""

        prop_type = frappe.db.get_value(
            "D2D Property Type",
            {"name": conn.property_type},
            "connection_type_text"
        ) or conn.property_type or ""

        conn_ulb_name = ""
        ulb_source = credit_master.ulb if not cash else conn.ulb

        if ulb_source:
            ulb_doc = frappe.get_cached_value("ULB", ulb_source, "ulb_name")
            conn_ulb_name = f"{ulb_source} : {ulb_doc}" if ulb_doc else ulb_source
        if not cash:
            credit_type_for_master = credit_master.get("credit_type") or "Other"
            payment_type = credit_type_for_master.capitalize()

            amount = flt(credit_master.get("amount") or 0)

            user_id = frappe.db.get_value(
                "User",
                credit_master.get("cashier_id"),
                "full_name"
            ) or credit_master.get("cashier_id")

            total_balance_fees = ""
            total_arrear_balance = ""
            total_advance_credit = ""
            total_due = ""
            total_payable = amount

            receipt_no = credit_master.get("receipt_no") or credit_master.get("name") or ""
            remark = credit_master.get("remark") or ""
            doc_name = credit_master.get("name") or ""
            address = conn.full_address or get_formatted_address(conn)
            
        else: 
            credit_type = (
            "Cheque" if cash.get("cheque") else
            "Cash" if cash.get("cash") else
            "POS" if cash.get("pos") else
            "UPI" if cash.get("upi") else
            "RTGS" if cash.get("credit_type") == "RTGS" else
            "NEFT" if cash.get("credit_type") == "NEFT" else
            "Other" if cash.get("other_payment_method") else "N/A"
        )

        payment_type = credit_type.capitalize()

        if credit_type == "Other" and cash.get("payment_method"):
            payment_type = cash.get("payment_method").upper()

        amount = flt(cash.get("amount") or 0)

        total_balance_fees = flt(cash.get("total_current_amount") or 0)
        total_arrear_balance = flt(cash.get("total_current_amount_arrear") or 0)
        total_advance_credit = flt(cash.get("advance") or 0)

        total_due = flt(cash.get("fees_amount_view") or 0) + flt(cash.get("arrear_fees_view") or 0)

        total_payable = flt(cash.get("total_payable") or 0)

        user_id = frappe.db.get_value(
            "User",
            cash.get("owner"),
            "full_name"
        ) or cash.get("owner")

        receipt_no = cash.get("name") or cash.get("receipt_no") or ""
        remark = cash.get("remarks") or ""
        doc_name = cash.get("name") or ""
        address = cash.get("address") or conn.full_address or get_formatted_address(conn)
        context = {
            "owner_name": owner_name,
            "property_id": getattr(conn, "property_id", "") or "",
            "ulb_name": conn_ulb_name,
            "email_id": getattr(conn, "email_id", "") or "",
            "mobile_number": getattr(conn, "mobile_number", "") or "",
            "prop_type": prop_type,
            "d2d_id": str(d2d_id),
            "ward": getattr(conn, "ward", "") or "",
            "zone": getattr(conn, "zone", "") or "",
            "amount": amount,
            "total_balance_fees": total_balance_fees,
            "total_arrear_balance": total_arrear_balance,
            "total_advance_credit": total_advance_credit,
            "total_due": total_due,
            "current_date": formatdate(nowdate(), "dd-MM-yyyy"),
            "posting_date": posting_date,
            "receipt_no": receipt_no,
            "remark": remark,
            "payment_type": payment_type,
            "doc_name": doc_name,
            "address": address,
            "logo_url": get_logo() or "",
            "title": _("Door-to-Door Collection Receipt"),
            "d2d_oldid": getattr(conn, "old_door_to_door_id", "") or "",
            "duplicate": duplicate,
            "total_payable": total_payable,
            "user_id": user_id,
            "is_citizen": is_citizen,
            "bulk_property_type": conn.bulk_property_type,
            "property_owner_name": conn.property_owner_name or "",
            "firm_name": conn.firm_name or "",
            "alternate_mobile": conn.alternate_mobile or "",
            "usage_factor": conn.usage_factor or ""
        }

        if cash.get("katta_posting"):
            context["katta_collection_user"] = cash.get("katta_collection_user")
            context["katta_no"] = cash.get("katta_no")
            context["katta_receipt"] = cash.get("katta_receipt_no")
            context["katta_receipt_date"] = formatdate(cash.get("katta_receipt_date"), "dd-MM-yyyy") if cash and cash.get("katta_receipt_date") else ""
        html = frappe.render_template(
            "door_to_door/templates/pdf/cashdesk_duplicate_receipt.html",
            {"context": context},
            lang
        )
        pdf_options = {
            "page-size": "A4",
            "margin-top": "15mm",
            "margin-right": "15mm",
            "margin-bottom": "15mm",
            "margin-left": "15mm",
            "encoding": "UTF-8",
            "quiet": "",
            "no-outline": None,
            "disable-smart-shrinking": True  
        }

        pdf_content = pdf.get_pdf(html, options=pdf_options)
        if is_citizen:
            frappe.local.response.filename = f"D2D_Receipt_{d2d_id}.pdf"
            frappe.local.response.filecontent = pdf_content
            frappe.local.response.type = "pdf"
            return
        file_name = f"D2D_Receipt_{d2d_id}.pdf"

        frappe.local.response.update({
            "filename": file_name,
            "filecontent": pdf_content,
            "type": "download",
            "content_type": "application/pdf",
        })
        return


    except Exception as e:
        d2d_log_error("download_documents_error", frappe.get_traceback(), d2d_id if 'd2d_id' in locals() else None)


def get_formatted_address(d2d_doc):
    try:
        ward_name = frappe.get_value("Ward", d2d_doc.get("ward"), "ward_name") or ""
        zone_name = frappe.get_value("Zone", d2d_doc.get("zone"), "zone_name") or ""

        address_parts = [
            d2d_doc.get("house_number_in_english") or "",
            d2d_doc.get("localityin_english") or "",
            ward_name,
            zone_name,
            d2d_doc.get("city") or "",
            d2d_doc.get("postal_code") or ""
        ]
        return ', '.join(filter(None, address_parts))
    except Exception:
        return ""

# @frappe.whitelist()
# def convert_usage_factur_code_to_name(doc):
#         if isinstance(doc, str):
#             try:
#                 doc = frappe.get_doc(json.loads(doc)) 
#             except json.JSONDecodeError:
#                 doc = frappe.get_doc(doc)
#         elif isinstance(doc, dict):
#             doc = frappe.get_doc(doc)
#         else:
#             print("Doc is already a Frappe Document:", doc)
#         usage_factur_test=doc.usage_factor
#         usage_factor = frappe.db.get_value(
#             'D2D Usage Factor',
#             {'usage_factor_test': usage_factur_test},
#             'name'
#             )
#         return usage_factor



@frappe.whitelist()
def download_d2d_bill_cashdesk(d2d_id=None, section=None, lang=None , frm =None):

    try:
        if isinstance(frm, str):
            try:
                frm = json.loads(frm)
            except Exception as e:
                frappe.throw(f"An error occurred while downloading the bill: {e}")

        if not isinstance(frm, dict):
            frm = {}
        if not all([d2d_id, section, lang]):
            d2d_log_error(
                "download_d2d_bill_cashdesk_error",
                "Missing required parameters: d2d_id, section, lang are required",
                d2d_id
            )
            return

        if section not in ["173", "174"]:
            d2d_log_error("download_d2d_bill_cashdesk_error", f"Invalid section specified: {section}", d2d_id)
            return

        if lang not in ["en", "hi"]:
            d2d_log_error("download_d2d_bill_cashdesk_error", f"Invalid language specified: {lang}", d2d_id)
            return

        frappe.local.lang = lang

        bill_name = frappe.get_value("D2D Bill", {"d2d_id": str(d2d_id)}, "name")
            
        if not bill_name:
            d2d_log_error("download_d2d_bill_cashdesk_error", f"No D2D Bill found for D2D ID {d2d_id}", d2d_id)
            return

        bill_doc = frappe.get_doc("D2D Bill", bill_name)

        try:
            if frm.get("payment_status") == "Pending":
                if bill_doc.get("d2d_id") and bill_doc.get("ulb"):
                    bill_doc.amount = frm.get("total_current_dues", 0)
                    bill_doc.fees_amount = frm.get("fees_amount", 0)
                    bill_doc.penalty = frm.get("penalty", 0)
                    bill_doc.fees_amount_arrear = frm.get("fees_amount_arrear", 0)
                    bill_doc.penalty_arrear = frm.get("penalty_arrear", 0)
                    bill_doc.total_current_amount = frm.get("total_current_amount", 0)
                    bill_doc.total_current_amount_arrear = frm.get("total_current_amount_arrear", 0)
                    d2d_connection_data = frappe.db.get_value("D2D Connection",str(d2d_id),["trade_id", "property_id"],as_dict=True)
                    bill_doc.trade_id = d2d_connection_data.trade_id if d2d_connection_data else ""
                    bill_doc.property_id = d2d_connection_data.property_id if d2d_connection_data else ""
                else:
                    bill_doc.amount = 0
            else:
                bill_doc.amount = 0
                bill_doc.fees_amount = 0
                bill_doc.penalty = 0
                bill_doc.fees_amount_arrear = 0
                bill_doc.penalty_arrear = 0
                bill_doc.total_current_amount = 0
                bill_doc.total_current_amount_arrear = 0

        except Exception as e:
            d2d_log_error("download_d2d_bill_cashdesk_error", f"Demand data fetch failed: {e}", d2d_id)
            bill_doc.amount = 0
        try:
            d2d_log_error("duplicate_bill_download_attempt", f"Bill {bill_name} has been downloaded.", d2d_id)
        except Exception as log_err:
            frappe.logger().warning(f"Logging failed: {log_err}")

        template_path = {
            "173": "door_to_door/templates/pdf/ddm_bill_flat_173.html",
            "174": "door_to_door/templates/pdf/ddm_bill_flat_174.html"
        }.get(section)

        if not template_path:
            d2d_log_error("download_d2d_bill_cashdesk_error", f"Invalid section provided: {section}", d2d_id)
            return
        bill_doc.fiscal_year = bill_doc.assessment_year
        bill_doc.d2did = str(bill_doc.d2d_id)
        context = {
            "doc": bill_doc,
            "logo_url": get_logo(),
            "nowdate": format_date(getdate()),
            "lang": lang
        }

        html = frappe.render_template(template_path, context, is_path=True)
        pdf_content = get_pdf(html)

        if not pdf_content or len(pdf_content) < 100:
            d2d_log_error("download_d2d_bill_cashdesk_error", f"Generated PDF is empty for D2D ID {d2d_id}", d2d_id)
            return

        # REMOVE file saving + File doctype creation entirely

        pdf_content = get_pdf(html)

        if not pdf_content or len(pdf_content) < 100:
            d2d_log_error(
                "download_d2d_bill_cashdesk_error",
                f"Generated PDF is empty for D2D ID {d2d_id}",
                d2d_id
            )
            frappe.throw(_("Failed to generate PDF"))

        timestamp = now_datetime().strftime("%Y-%m-%d_%H-%M-%S")
        file_name = f"d2d_bill_{bill_name}.pdf"

        frappe.local.response.update({
            "filename": file_name,
            "filecontent": pdf_content,
            "type": "download",
            "content_type": "application/pdf"
        })

        return None

    except Exception as e:
        d2d_log_error("download_d2d_bill_cashdesk_exception", frappe.get_traceback(), d2d_id)
        return


def get_demand_master_data(d2d_id, ulb, current_fiscal_year):
    """Fetch aggregated demand master data (field names and logic consistent with get_all_cash_desk_entries)"""
    try:
        # settle_door_to_door_demand(d2d_id)

        def extract_year(fiscal_year):
            if not fiscal_year or "-" not in fiscal_year:
                return None
            return int(fiscal_year.split("-")[0])

        fees_amount = 0
        penalty = 0
        fees_amount_arrear = 0
        penalty_arrear = 0

        current_year = extract_year(current_fiscal_year)

        filters = {
            "ulb": ulb,
            "d2did": str(d2d_id),
            "clear": 0,
            "delete_demand": 0
        }

        d2d_demand_list = frappe.get_list(
            "D2D Demand Master",
            filters=filters,
            fields=["amount", "ass_year", "fees_type"]
        )

        for demand in d2d_demand_list:
            if demand.amount is not None and demand.amount >= 0 and demand.fees_type:
                demand_year = extract_year(demand.ass_year)

                if demand_year == current_year:
                    if demand.fees_type.lower() == "penalty":
                        penalty += demand.amount
                    else:
                        fees_amount += demand.amount
                elif demand_year and demand_year < current_year:
                    if demand.fees_type.lower() == "penalty":
                        penalty_arrear += demand.amount
                    else:
                        fees_amount_arrear += demand.amount

        total_current_amount = fees_amount + penalty
        total_current_amount_arrear = fees_amount_arrear + penalty_arrear
        total_amount = total_current_amount + total_current_amount_arrear

        return {
            "fees_amount": fees_amount,
            "penalty": penalty,
            "fees_amount_arrear": fees_amount_arrear,
            "penalty_arrear": penalty_arrear,
            "total_current_amount": total_current_amount,
            "total_current_amount_arrear": total_current_amount_arrear,
            "amount": total_amount
        }

    except Exception:
        d2d_log_error("get_demand_master_data", frappe.get_traceback(), d2d_id)
        return {
            "fees_amount": 0,
            "penalty": 0,
            "fees_amount_arrear": 0,
            "penalty_arrear": 0,
            "total_current_amount": 0,
            "total_current_amount_arrear": 0,
            "amount": 0
        }

@frappe.whitelist()
def update_the_mobile_no(cash_desk_name, d2d_id, mobile):
    if not cash_desk_name:
        frappe.throw("Cash Desk name is required")
    if not mobile:
        frappe.throw("Mobile number is required")
    docstatus = frappe.db.get_value("Cash Desk", cash_desk_name, "docstatus")
    if docstatus == 1:
        frappe.throw("Cannot update mobile number after submission")

    frappe.db.set_value(
        "Cash Desk",
        cash_desk_name,
        "mobile_number",
        mobile,
        update_modified=False
    )
    if d2d_id:
        frappe.db.set_value(
            "D2D Connection",
            str(d2d_id),
            "mobile_number",
            mobile,
        )

    frappe.db.commit()
    return {
        "status": "success",
        "mobile": mobile
    }
