import frappe 
from frappe import _
import json 
from datetime import datetime
from frappe.utils import getdate
from pypika.terms import Criterion
from door_to_door.utils.common import d2d_log_error , calculate_penalty_amount, create_demand_entry
from door_to_door.utils.common import settle_door_to_door_demand, set_settlement_flag, get_penalty_config
import pandas as pd
from io import BytesIO

@frappe.whitelist()
def search_applications(**kwargs):
    if not kwargs:
        return []

    applied_filters = frappe.parse_json(kwargs)
    query_filters = []

    # cp = frappe.qb.DocType("Sewerage Cheque Payment")
    cr = frappe.qb.DocType("D2D Credit Master")

    field_mapping = {
        "ulb": cr.ulb,  
        "posting_date": cr.posting_date,
        "day_closure_by": cr.day_closure_by,
        "cheque_number": cr.cheque_number,
        "d2d_connection": cr.d2did,
        "user_id":cr.owner
    }
    query_filters.append(cr.credit_type == "Cheque")    
    for field, db_field in field_mapping.items():
        if applied_filters.get(field):
            query_filters.append(db_field == applied_filters[field])

    query = (
        frappe.qb.from_(cr)
        .select(cr.name)
        .where(cr.is_day_closed == 1)
        .orderby(cr.posting_date, order=frappe.qb.desc)
    )

    if query_filters:
        query = query.where(Criterion.all(query_filters))
    result = query.run(as_dict=True)
    return [frappe.get_doc("D2D Credit Master", res["name"]) for res in result]


@frappe.whitelist()
def create_cheque_reject_demand(data):

    try:
        if isinstance(data, str): 
            data = json.loads(data) 
        door_to_door_connection = data.get('door_to_door_connection')

        create_reverse_entry(data.get('name'), data.get('source_doctype'))
        set_settlement_flag(door_to_door_connection)
        settle_door_to_door_demand(door_to_door_connection)
        create_cheque_penalty_demand(data,door_to_door_connection)
        # create_jv_entry_for_demand(new_demand.name)
        return "Cheque Reject"
    except Exception as e:
        d2d_log_error("create_cheque_reject_demand", frappe.get_traceback(), door_to_door_connection)

@frappe.whitelist()
def create_cheque_penalty_demand(data,door_to_door_connection=None):
    penalty_config = get_penalty_config(data.get("ulb"))
    penalty_amount = 0
    if penalty_config:
        penalty_amount = calculate_penalty_amount(
            penalty_config,
            data.get("amount")
        )
    if penalty_amount <= 0:
        frappe.throw("Calculated penalty amount is invalid")
    d2d_connection = frappe.db.get_value(
        "D2D Connection",
        door_to_door_connection,
        ["name", "old_door_to_door_id", "zone", "ward"],
        as_dict=True
    )
    create_demand_entry(
        d2d_connection=d2d_connection,
        ulb=data.get("ulb"),
        amount=penalty_amount,
        reference_document_type="D2D Credit Master",
        ref_no=data.get("name"),
        demand_type="PENALTY",
        remarks = "Cheque Bounce Penalty Generated"
    )
    
        

def create_reverse_entry(name,doc_type):
    doc = frappe.get_doc('D2D Credit Master', name)
    if doc:
        doc.is_reverse = 1
        doc.reverse_date = getdate()
        doc.reverse_by = frappe.session.user
        doc.reverse_remarks = "Cheque Bounce"
        doc.cheque_status = "Failed"
        doc.save(ignore_permissions=True)
        if doc.cashdesk_id:
            frappe.db.set_value("Cash Desk", doc.cashdesk_id, "payment_status", "Failed")
            frappe.db.commit()
    else:
        d2d_log_error(f"No D2D Credit Master document found for reference_document: {name}", "Reverse Entry Creation")


@frappe.whitelist()
def day_closure_status(name):
	result = frappe.get_list("D2D Credit Master", filters={"name": name}, fields=["name","is_day_closed", "day_closure_date", "day_closure_by"])
	return result[0]
    
@frappe.whitelist()
def update_cheque_approval_status(creditData, docid):

    if isinstance(creditData, str):
        creditData = json.loads(creditData)
    if docid:
        frappe.db.set_value(
        "D2D Credit Master",
            docid,
            {
                "cheque_status": "Success",
                "cheque_remark": creditData.get("remark"),
                "cheque_approved_date": creditData.get("cheque_clear_date")
            },
            update_modified=False
        )
        frappe.db.commit()
  

@frappe.whitelist()
def generate_excel(results):
    clean_results = [dict(record) for record in results]
    
    # Filter records where status is "Pending"
    pending_results = [record for record in clean_results if record.get("status") == "Pending"]

    column_order = [
        "name", "door_to_door_connection", "account_holder_name", "bank_name",
        "cheque_issue_date", "cheque_number", "status", "cheque_clear_date", "token_no"
    ]
    
    column_headers = {
        "name": "Transaction ID",
        "door_to_door_connection": "Connection ID",
        "account_holder_name": "Owner Name",
        "bank_name": "Bank Name",
        "cheque_issue_date": "Cheque Date",
        "cheque_number": "Cheque Number",
        "status": "Cheque Status",
        "cheque_clear_date": "Cheque Clear Date",
        "token_no": "Token Number/Rejection Mark"
    }

    # Create DataFrame only if there are pending results
    if not pending_results:
        frappe.throw("No records with status 'Pending' found.")

    df = pd.DataFrame(pending_results)
    df = df[column_order].rename(columns=column_headers)

    for col in df.columns:
        df[col] = df[col].apply(lambda x: str(x) if isinstance(x, (dict, list, tuple)) else x)

    excel_file = BytesIO()
    df.to_excel(excel_file, index=False, sheet_name="Door_To_Door_Cheque_Approval_List")
    excel_file.seek(0)

    frappe.local.response.filename = "Door_To_Door_Cheque_Approval_List.xlsx"
    frappe.local.response.filecontent = excel_file.getvalue()
    frappe.local.response.type = "download"

    return frappe.local.response

def get_demand_date_data(cheque_issue_date):
    cheque_issue_date_str = cheque_issue_date

    cheque_date = datetime.strptime(cheque_issue_date_str, "%Y-%m-%d")

    year = cheque_date.year
    month = cheque_date.month

    if month >= 4:
        fiscal_year = f"{year}-{str(year+1)[-2:]}"
    else:
        fiscal_year = f"{year-1}-{str(year)[-2:]}"

    return year, month, fiscal_year