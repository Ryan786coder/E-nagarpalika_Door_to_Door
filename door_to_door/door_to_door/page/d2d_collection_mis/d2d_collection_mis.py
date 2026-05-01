from datetime import datetime
import frappe
from frappe.utils.jinja import render_template
from frappe.utils.pdf import get_pdf
from decimal import Decimal, ROUND_HALF_UP
from frappe.utils import (
    now_datetime,
    format_datetime,
    formatdate,
    flt
)
from frappe import _
from door_to_door.utils.common import get_logo
import csv
import io
from door_to_door.utils.common import d2d_log_error ,get_formatted_address_from_d2d_id


@frappe.whitelist()
def get_d2d_collection_details(page=1, page_size=20, for_export=False, user=None, **kwargs):

    try:
        try:
            page = max(1, int(page))
            page_size = max(1, int(page_size))
        except ValueError:
            frappe.throw(_("Invalid page or page_size parameters"))

        filters = parse_filters(kwargs.get('filters', {}))
        validate_filters(filters)
        conditions = build_base_conditions(filters, user)

        transactions = fetch_transactions(conditions, page, page_size, for_export)
        processed_data = process_transactions(transactions)
        return {
            "status": "success",
            "transactions": processed_data["transactions"],
            "totals": processed_data["totals"],
            "grand_total": processed_data["grand_total"],
            "total_count": processed_data["total_count"]
        }

    except Exception as e:
        d2d_log_error(method="get_d2d_collection_details", error=frappe.get_traceback())
        return {
            "status": "error",
            "message": str(e),
            "transactions": [],
            "totals": {},
            "grand_total": 0,
            "total_count": 0
        }

def parse_filters(raw_filters):
    """Parse and normalize the filters from various input formats"""
    if isinstance(raw_filters, str):
        try:
            return frappe.parse_json(raw_filters) or {}
        except:
            return {}
    elif isinstance(raw_filters, dict):
        return raw_filters.copy()
    return {}

def validate_filters(filters):
    required_fields = ['from_date', 'to_date']
    missing = [field for field in required_fields if not filters.get(field)]
    
    if missing:
        frappe.throw(_("The following required parameters are missing: {0}").format(", ".join(missing)))

    try:
        from_date = datetime.strptime(filters['from_date'], "%Y-%m-%d").date()
        to_date = datetime.strptime(filters['to_date'], "%Y-%m-%d").date()
    except ValueError:
        frappe.throw(_("Invalid date format. Please use YYYY-MM-DD format"))

    if from_date > to_date:
        frappe.throw(_("From Date cannot be after To Date"))

def build_base_conditions(filters, user):

    if not filters.get('ulb'):
        frappe.throw("ULB filter is mandatory", title="Missing Filter")

    conditions = {
        "docstatus": 0,        
        "cr_date": ["between", [filters['from_date'], filters['to_date']]],
        "ulb": filters['ulb'],
        "delete_credit":0,
        "is_reverse" : 0
    }

    if filters.get('zone'):
        conditions["zone"] = filters['zone']

    if filters.get('ward'):
        conditions["ward"] = filters['ward']

    if user:
        conditions["owner"] = user
    if filters['from_date'] > filters['to_date']:
        frappe.throw("From Date cannot be after To Date", title="Invalid Date Range")
    return conditions

def fetch_transactions(conditions, page, page_size, for_export):
    fields = ["*"]

    return frappe.get_all(
        "D2D Credit Master",
        filters=conditions,
        fields=fields,
        limit=0 
    )

def process_transactions(transactions):
    totals = {
        "Cash": {"amount": 0, "count": 0},
        "Cheque": {"amount": 0, "count": 0},
        "POS": {"amount": 0, "count": 0},
        "UPI": {"amount": 0, "count": 0}
    }

    result = []

    for txn in transactions:
        txn["posting_date_main"] = formatdate(txn["cr_date"], "dd-mm-yyyy")
        txn["credit_master_amount"] = txn["amount"]
        txn["cheque_number1"] = txn["cheque_number"]
        txn["bank_name_main"] = txn["bank_name"]
        txn["account_holder_name_main"] = txn["account_holder_name"]
        txn["remark"] = txn["remark"]

        txn.update(get_additional_info(txn))

        cashdesk_data = frappe.get_value(
            "Cash Desk",
            {
                "d2d_id": txn["d2did"],
                "name": txn["receipt_no"],
            },
            "*",
            as_dict=True
        )

        if cashdesk_data:
            if cashdesk_data.get("ward"):
                fetched_ward = frappe.db.get_value("Ward", cashdesk_data.get("ward"), "ward_name")
                if fetched_ward:
                    cashdesk_data["ward"] = fetched_ward

            if cashdesk_data.get("zone"):
                fetched_zone = frappe.db.get_value("Zone", cashdesk_data.get("zone"), "zone_name")
                if fetched_zone:
                    cashdesk_data["zone"] = fetched_zone
            if cashdesk_data.get("d2d_id"):
                cashdesk_data["address"] = get_formatted_address_from_d2d_id(cashdesk_data["d2d_id"])
            
            if cashdesk_data.get("remarks"):
                cashdesk_data["remark"] = cashdesk_data["remarks"]
            txn.update(cashdesk_data)
        else:

            connection_data = frappe.get_value(
                "D2D Connection",
                {
                    "name": txn["d2did"],
                },
                "*",
                as_dict=True
            )
            if connection_data:
                txn.update({
                    "d2d_id" : connection_data.get("name"),
                    "ulb": connection_data.get("ulb"),
                    "colony": connection_data.get("colony"),
                    "penalty": 0,
                    "arrear_fees_view": 0,
                    "consumer_name": connection_data.get("applicant_name_in_english"),
                    "year": "",
                    "total_payable": 0,
                    "advance": 0,
                    "ward": frappe.db.get_value("Ward", connection_data.get("ward"), "ward_name") or connection_data.get("ward"),
                    "mobile_number": connection_data.get("mobile_number"),
                    "arrear_fees": 0,
                    "zone": frappe.db.get_value("Zone", connection_data.get("zone"), "zone_name") or connection_data.get("zone"),
                    "total_current_amount": 0,
                    "total_current_amount_arrear": 0,
                    "penalty2": 0,
                    "property_id": "",
                    "address": connection_data.get("full_address")  or ", ".join(
                        filter(None, [
                            connection_data.get("house_number_in_english"),
                            frappe.db.get_value("Colony", connection_data.get("colony"), "colony") or "",
                            connection_data.get("postal_code"),
                            connection_data.get("city")
                        ])
                    ) or '',
                })
            else:
                txn.update({
                    "ulb": "",
                    "colony": "",
                    "penalty": 0,
                    "arrear_fees_view": 0,
                    "consumer_name": "",
                    "year": "",
                    "total_payable": 0,
                    "advance": 0,
                    "ward": "",
                    "mobile_number": "",
                    "arrear_fees": 0,
                    "zone": "",
                    "total_current_amount": 0,
                    "total_current_amount_arrear": 0,
                    "penalty2": 0,
                    "property_id": "",
                    "address": ""
                })
        update_totals(totals, txn)
        result.append(txn)
    return {
        "transactions": result,
        "totals": totals,
        "grand_total": sum(t["amount"] for t in totals.values()),
        "total_count": sum(t["count"] for t in totals.values())
    }

def get_additional_info(txn):
    """Fetch additional information for a transaction"""
    info = {}
    
    if txn.get("ward"):
        info["ward_name"] = frappe.db.get_value("Ward", txn["ward"], "ward_name") or txn["ward"]
    
    if txn.get("owner"):
        info["owner_name"] = frappe.db.get_value("User", txn["owner"], "full_name") or txn["owner"]
    
    return info

def update_totals(totals, txn):
    """Update the totals based on transaction type"""
    credit_type = txn.get("credit_type")
    amount = flt(txn.get("credit_master_amount", 0))
    
    if not credit_type or not amount:
        return

    if credit_type == "Cash":
        totals["Cash"]["amount"] += amount
        totals["Cash"]["count"] += 1
    elif credit_type == "Cheque":
        totals["Cheque"]["amount"] += amount
        totals["Cheque"]["count"] += 1
    elif credit_type == "POS":
        totals["POS"]["amount"] += amount
        totals["POS"]["count"] += 1
    elif credit_type in ["NetBanking", "UPI", "Other Online"]:
        totals["UPI"]["amount"] += amount
        totals["UPI"]["count"] += 1



@frappe.whitelist()
def download_d2d_pdf_report(filters=None, payment_mode=None, user=None, simplified=False, excel_type=None):
    try:
        filters = parse_filters(filters)
        user = filters.get("user")
        validate_filters(filters)

        if not filters.get("ulb"):
            frappe.throw(_("ULB is required for PDF generation"))

        ulb = frappe.get_doc("ULB", filters["ulb"])

        data = get_d2d_collection_details(
            page=1,
            page_size=0,
            for_export=True,
            user=user,
            filters=filters
        )

        if data["status"] != "success":
            frappe.throw(data.get("message", "Failed to fetch transaction data"))

        transactions = data["transactions"]
        if excel_type:
            if excel_type == "UPI":
                transactions = [
                    t for t in transactions
                    if t.get("credit_type") in ["NetBanking", "UPI", "Other Online"]
                ]
            else:
                transactions = [
                    t for t in transactions
                    if t.get("credit_type") == excel_type
                ]

        if not transactions:
            frappe.throw(_("No transactions found for the selected criteria"))

        grand_total = sum(flt(t.get("credit_master_amount", 0)) for t in transactions)

        context = {
            "ulb_name": ulb.ulb_name,
            "ulb_address": ulb.address,
            "from_date": formatdate(filters["from_date"]),
            "to_date": formatdate(filters["to_date"]),
            "transactions": transactions,
            "payment_mode": excel_type or _("All"),
            "current_datetime": format_datetime(now_datetime()),
            "grand_total": grand_total,
            "logo_url": get_logo(),
            "user_name": filters.get("user") or "",
            "simplified": simplified,
            "accountant_report": False
        }

        template = "door_to_door/templates/pdf/my_collection_report_template.html"
        html = frappe.render_template(template, context)

        pdf = get_pdf(
            html,
            {
                "orientation": "Portrait",
                "no-background": True,
                "margin-top": "15mm",
                "margin-right": "15mm",
                "margin-bottom": "15mm",
                "margin-left": "15mm",
            },
        )
        filename = f"D2D_Collection_{excel_type or 'All'}_{filters['from_date']}_to_{filters['to_date']}.pdf"
        filepath = frappe.get_site_path("public", "files", filename)

        with open(filepath, "wb") as f:
            f.write(pdf)

        file_url = f"/files/{filename}"
        return {"file_url": file_url, "file_name": filename}

    except Exception as e:
        d2d_log_error(method="download_d2d_pdf_report", error=frappe.get_traceback())
        frappe.throw(_("Failed to generate PDF: {0}").format(str(e)))

@frappe.whitelist()
def download_d2d_excel_report(filters=None, payment_mode=None, user=None, include_all_fields=False, excel_type=None):
    try:
        filters = parse_filters(filters)
        user = filters.get("user")
        validate_filters(filters)

        data = get_d2d_collection_details(
            page=1,
            page_size=0,
            for_export=True,
            user=user,
            filters=filters
        )

        if data.get("status") != "success":
            frappe.throw(data.get("message", "Failed to fetch transaction data"))

        transactions = data.get("transactions", [])

        if excel_type:
            if excel_type == "UPI":
                transactions = [t for t in transactions if t.get("credit_type") in ["NetBanking", "UPI", "Other Online"]]
            else:
                transactions = [t for t in transactions if t.get("credit_type") == excel_type]

        if not transactions:
            frappe.throw(_("No transactions found for the selected criteria"))

        headers = [
            "ULB Name", "Connection ID", "Colony", "Current Penalty", "Arrear Totals",
            "Receipt Number", "Consumer Name", "Year", "Current Total", "Advance Amount",
            "Receipt Date", "Ward", "Mobile Number", "Arrears Fees Amount",
            "All Total", "Zone", "Current Fees Amount", "Arrears Penalty",
            "Property Id", "Address", "Owner"
        ]

        if excel_type == "Cheque":
            headers += [
                "Bank Name", "Cheque Number", "Cheque Status",
                "Cheque Issue Date", "Account Holder Name",
                "Cheque Approved Date", "Transaction ID"
            ]
        elif excel_type == "POS":
            headers += [
                "POS Reference Number", "POS Bank Name", "Transaction Date"
            ]
        elif excel_type == "UPI":
            headers += [
                "Bank Name", "Epay Mobile Number", "Organization Name",
                "UPI Transaction No", "UPI Bank Date", "UPI Payment Gateway"
            ]
        elif not excel_type:
            headers += [
                "Bank Name", "Transaction/Cheque No", "Payment Mode"
            ]

        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(headers)

        for txn in transactions:
            row = [
                txn.get("ulb", ""),
                txn.get("d2d_id", txn.get("d2did", "")),
                txn.get("colony", ""),
                flt(txn.get("penalty", 0)),
                flt(txn.get("total_current_amount_arrear", 0)),
                txn.get("name", ""),
                txn.get("consumer_name", ""),
                txn.get("year_ass", ""),
                flt(txn.get("total_current_amount", 0)),
                flt(txn.get("advance", 0)),
                txn.get("posting_date", ""),
                txn.get("ward", ""),
                txn.get("mobile_number", ""),
                flt(txn.get("fees_amount_arrear", 0)),
                flt(txn.get("credit_master_amount", 0)),
                txn.get("zone", ""),
                flt(txn.get("fees_amount", 0)),
                flt(txn.get("penalty_arrear", 0)),
                txn.get("property_id", ""),
                txn.get("address", ""),
                txn.get("owner_name", "")
            ]

            if excel_type == "Cheque":
                row += [
                    txn.get("bank_name_main", ""),
                    txn.get("cheque_number1", ""),
                    txn.get("cheque_status", ""),
                    txn.get("cheque_issue_date", ""),
                    txn.get("account_holder_name_main", ""),
                    txn.get("cheque_approved_date", ""),
                    txn.get("transaction_id", "")
                ]
            elif excel_type == "POS":
                row += [
                    txn.get("cm_pos_reference_number", ""),
                    txn.get("cm_pos_bank_name", ""),
                    txn.get("cm_transcation_date", "")
                ]
            elif excel_type == "UPI":
                row += [
                    txn.get("upi_bank", ""),
                    txn.get("cm_upi_mobile_number", ""),
                    txn.get("organization_name", ""),
                    txn.get("upi_transaction_no", ""),
                    txn.get("cm_upi_bank_date", ""),
                    txn.get("cm_upi_payment_gateway", "")
                ]
            elif not excel_type:
                payment_detail = (
                    txn.get("cheque_number1", "")
                    if txn.get("credit_type") == "Cheque"
                    else txn.get("transaction_id", "")
                )
                row += [
                    txn.get("bank_name_main", ""),
                    payment_detail,
                    txn.get("credit_type", "")
                ]

            writer.writerow(row)

        filename = f"D2D_Collection_{excel_type or 'All'}_{filters.get('from_date')}_to_{filters.get('to_date')}.csv"
        filepath = frappe.get_site_path("public", "files", filename)

        with open(filepath, "w", encoding="utf-8", newline="") as f:
            f.write(output.getvalue())

        file_url = f"/files/{filename}"

        return {
            "file_url": file_url,
            "file_name": filename,
        }

    except Exception as e:
        d2d_log_error(method="download_d2d_excel_report", error=frappe.get_traceback())
        frappe.throw(_("Failed to generate CSV: {0}").format(str(e)))
