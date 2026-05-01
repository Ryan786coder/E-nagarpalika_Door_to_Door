from datetime import datetime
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
from door_to_door.utils.common import d2d_log_error ,get_formatted_address_from_d2d_id,is_bulk_user,get_consumer_name
import csv
import io
import frappe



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

        is_bulk = is_bulk_user()
        transactions = fetch_transactions(conditions, page, page_size, for_export)
        
        if is_bulk:
            transactions = filter_bulk_transactions(transactions)
            
        processed_data = process_transactions(transactions, is_bulk)
        return {
            "transactions": processed_data["transactions"],
            "status": "success",
            "totals": processed_data["totals"],
            "grand_total": processed_data["grand_total"],
            "total_count": processed_data["total_count"],
            "is_bulk_user": is_bulk 
        }

    except Exception as e:
        d2d_log_error(method="get_d2d_collection_details", error=frappe.get_traceback())
        return {
            "status": "error",
            "message": str(e),
            "transactions": [],
            "totals": {},
            "grand_total": 0,
            "total_count": 0,
            "is_bulk_user": False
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
        "posting_date": ["between", [filters['from_date'], filters['to_date']]],
        "ulb": filters['ulb'],
        "delete_credit":0,
        "is_reverse" : 0
    }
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

def filter_bulk_transactions(transactions):
    """Filter transactions to only include those with bulk_property_type checked"""
    bulk_transactions = []
    
    for txn in transactions:
        d2d_id = txn.get("d2did")
        if d2d_id:
            bulk_property = frappe.db.get_value("D2D Connection", d2d_id, "bulk_property_type")
            if bulk_property == 1:
                bulk_transactions.append(txn)
    
    return bulk_transactions

@frappe.whitelist()
def process_transactions(transactions, is_bulk_user=False):
    totals = {
        "Cash": {"amount": 0, "count": 0},
        "Cheque": {"amount": 0, "count": 0},
        "POS": {"amount": 0, "count": 0},
        "UPI": {"amount": 0, "count": 0},
        "RTGS": {"amount": 0, "count": 0},
        "NEFT": {"amount": 0, "count": 0},
    }

    credit_map = {
        "Cash": "Cash",
        "Cheque": "Cheque",
        "POS": "POS",
        "RTGS": "RTGS",
        "NEFT": "NEFT",
        "UPI": "UPI",
        "NetBanking": "UPI",
        "Other Online": "UPI",
    }

    d2d_map, ward_map, zone_map, colony_map, owner_map = preload_master_data(transactions, is_bulk_user)
    cashdesk_map = preload_cashdesk_data(transactions)

    result = []

    for txn in transactions:
        row = txn.copy()

        row["posting_date_main"] = formatdate(txn.get("posting_date"), "dd-MM-yyyy")
        row["credit_master_amount"] = flt(txn.get("amount", 0))
        row["owner_name"] = owner_map.get(txn.get("owner"), txn.get("owner"))
        row["remarks"] = txn.get("remarks") or txn.get("remark") or ""
        conn = d2d_map.get(txn.get("d2did"))
        if conn:
            row.update({
                "ulb": conn.ulb,
                "d2d_id": conn.name,
                "consumer_name": get_consumer_name(txn.get("d2did")),
                "mobile_number": conn.mobile_number,
                "property_id": conn.property_id,
                "ward": ward_map.get(conn.ward, ""),
                "zone": zone_map.get(conn.zone, ""),
                "colony": colony_map.get(conn.colony, ""),
                "address": get_formatted_address_from_d2d_id(conn.name)
            })

        # ---- Cash Desk Fields (REQUIRED) ----
        cashdesk = cashdesk_map.get((txn.get("d2did"), txn.get("receipt_no")))
        if cashdesk:
            row.update(cashdesk)
        else:
            row.update({
                "penalty": 0,
                "arrear_fees_view": 0,
                "year": "",
                "total_payable": 0,
                "advance": 0,
                "arrear_fees": 0,
                "total_current_amount": 0,
                "total_current_amount_arrear": 0,
                "penalty2": 0,
            })

        # ---- Totals ----
        bucket = credit_map.get(txn.get("credit_type"))
        if bucket:
            totals[bucket]["amount"] += row["credit_master_amount"]
            totals[bucket]["count"] += 1

        result.append(row)

    return {
        "transactions": result,
        "totals": totals,
        "grand_total": sum(v["amount"] for v in totals.values()),
        "total_count": sum(v["count"] for v in totals.values())
    }



def get_additional_info(txn):
    """Fetch additional information for a transaction"""
    info = {
        "ulb": "",
        "d2d_id":"",
        "colony": "",
        "consumer_name": "",
        "ward": "",
        "mobile_number": "",
        "zone": "",
        "property_id": "",
        "address": ""
    }

    d2d_master_data = frappe.get_doc("D2D Connection", txn.get("d2did"))
    if d2d_master_data:
        info.update({
            "ulb": d2d_master_data.ulb,
            "ward": frappe.db.get_value("Ward", d2d_master_data.ward, "ward_name") or "",
            "zone": frappe.db.get_value("Zone", d2d_master_data.zone, "zone_name") or "",
            "colony": frappe.db.get_value("Colony", d2d_master_data.colony, "colony") or "",
            "d2d_id":d2d_master_data.name,
            "property_id": d2d_master_data.property_id,
            "consumer_name": get_consumer_name(txn.get("d2did")),
            "mobile_number": d2d_master_data.mobile_number,
            "address": get_formatted_address_from_d2d_id(txn.get("d2did"))
        })
        
    if not info.get("owner_name") and txn.get("owner"):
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
    elif credit_type == "RTGS":
        totals["RTGS"]["amount"] += amount
        totals["RTGS"]["count"] += 1
    elif credit_type == "NEFT":
        totals["NEFT"]["amount"] += amount
        totals["NEFT"]["count"] += 1



@frappe.whitelist()
def download_d2d_pdf_report(filters=None, payment_mode=None, user=None, simplified=False, excel_type=None):
    try:
        filters = parse_filters(filters)
        user = filters.get("user")
        validate_filters(filters)

        if not filters.get("ulb"):
            frappe.throw(_("ULB is required for PDF generation"))

        ulb = frappe.get_doc("ULB", filters["ulb"])

        is_bulk = is_bulk_user()
        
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
        
        if is_bulk and not transactions:
            frappe.throw(_("No bulk property transactions found for the selected criteria"))
            
        if excel_type:
            if excel_type == "UPI":
                transactions = [
                    t for t in transactions
                    if t.get("credit_type") in ["NetBanking", "UPI", "Other Online"]
                ]
            elif excel_type in ["RTGS", "NEFT"]:
                transactions = [
                    t for t in transactions
                    if t.get("credit_type") == excel_type
                ]
            else:
                transactions = [
                    t for t in transactions
                    if t.get("credit_type") == excel_type
                ]

        if not transactions:
            frappe.throw(_("No transactions found for the selected criteria"))

        grand_total = sum(flt(t.get("credit_master_amount", 0)) for t in transactions)
        for txn in transactions:
            if txn.get("posting_date"):
                txn["posting_date"] = formatdate(txn["posting_date"], "dd-MM-yyyy")
            
            if txn.get("cheque_issue_date"):
                txn["cheque_issue_date"] = formatdate(txn["cheque_issue_date"], "dd-MM-yyyy")
            if txn.get("cheque_approved_date"):
                txn["cheque_approved_date"] = formatdate(txn["cheque_approved_date"], "dd-MM-yyyy")
            
            if txn.get("cm_transcation_date"):
                txn["cm_transcation_date"] = formatdate(txn["cm_transcation_date"], "dd-MM-yyyy")
            
            if txn.get("cm_upi_bank_date"):
                txn["cm_upi_bank_date"] = formatdate(txn["cm_upi_bank_date"], "dd-MM-yyyy")
            
            if txn.get("other_payment_date"):
                txn["other_payment_date"] = formatdate(txn["other_payment_date"], "dd-MM-yyyy")
            
            txn["formatted_amount"] = "₹{:,.2f}".format(flt(txn.get("credit_master_amount", 0)))
            
            txn["consumer_name"] = get_consumer_name(txn.get("d2did")) or ""
            txn["zone"] = txn.get("zone") or ""
            txn["ward"] = txn.get("ward") or ""
            txn["owner_name"] = frappe.db.get_value("User", txn.get("owner"), "full_name") or txn.get("owner_name")
            txn["remarks"] = txn.get("remarks") or txn.get("remark") or ""
            txn["organization_name"] = txn.get("organization_name") or ""
            txn["usage_factor"] = txn.get("usage_factor") or ""
            txn["is_bulk_connection"] = txn.get("is_bulk_connection") or ""

        current_year_fees_total = sum(flt(t.get("total_current_amount", 0)) for t in transactions)
        arrear_fees_total = sum(flt(t.get("total_current_amount_arrear", 0)) for t in transactions)
        penalty_fees_total = sum(flt(t.get("penalty", 0)) for t in transactions)
        adavce_total = sum(flt(t.get("advance", 0)) for t in transactions)
        partial_payment = sum(flt(t.get("payment_received", 0)) for t in transactions)
        grand_total_payable = sum(flt(t.get("total_payable", 0)) for t in transactions)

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
            "user_name": frappe.db.get_value("User", filters.get("user"), "full_name") or filters.get("user"),
            "simplified": simplified,
            "current_year_fees_total": current_year_fees_total,
            "arrear_fees_total": arrear_fees_total,
            "penalty_fees_total": penalty_fees_total,
            "advance_total": adavce_total,
            "partial_payment": partial_payment,
            "grand_total_payable": grand_total_payable,
            "accountant_report": True,
            "excel_type": excel_type,
            "is_bulk_user": is_bulk,
            "consumer_label": "Proprietor Name" if is_bulk else "Consumer Name"

        }

        template = "door_to_door/templates/pdf/my_collection_report_template.html"
        html = frappe.render_template(template, context)

        pdf = get_pdf(
            html,
            {
                "orientation": "Landscape",
                "no-background": True,
                "margin-top": "2mm",
                "margin-right": "2mm",
                "margin-bottom": "2mm",
                "margin-left": "2mm",
            },
        )

        filename = f"D2D_Collection_{excel_type or 'All'}_{filters['from_date']}_to_{filters['to_date']}.pdf"
        if is_bulk:
            filename = f"D2D_Bulk_Collection_{excel_type or 'All'}_{filters['from_date']}_to_{filters['to_date']}.pdf"
            
        frappe.local.response.update({
            "filename": filename,
            "filecontent": pdf,
            "type": "download",
            "content_type": "application/pdf"
        })

        return


    except Exception as e:
        d2d_log_error(method="download_d2d_pdf_report", error=frappe.get_traceback())
        frappe.throw(_("Failed to generate PDF: {0}").format(str(e)))


@frappe.whitelist()
def download_d2d_excel_report(filters=None, payment_mode=None, user=None, include_all_fields=False, excel_type=None):
    try:
        filters = parse_filters(filters)
        user = filters.get("user")
        validate_filters(filters)
        is_bulk = is_bulk_user()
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
        if is_bulk and not transactions:
            frappe.throw(_("No bulk property transactions found for the selected criteria"))
        if excel_type:
            if excel_type == "UPI": 
                transactions = [t for t in transactions if t.get("credit_type") in ["NetBanking", "UPI", "Other Online"]]
            elif excel_type in ["RTGS", "NEFT"]:
                transactions = [t for t in transactions if t.get("credit_type") == excel_type]
            else:
                transactions = [t for t in transactions if t.get("credit_type") == excel_type]

        if not transactions:
            frappe.throw(_("No transactions found for the selected criteria"))

        headers = [
            "ULB Name", "Receipt Number", "Receipt Date", "Payment Method",
            "Connection ID", 
            "Proprietor Name" if is_bulk else "Consumer Name",
            "Mobile Number",
            "Property Id", "Address", "Colony", "Zone", "Ward",
            "Year", "Owner","Remarks",
            "Current Fees Amount", "Current Penalty", "Current Total",
            "Arrears Fees Amount", "Arrears Penalty", "Arrear Totals",
            "Advance Amount", "All Total"
        ]
        
        if is_bulk:
            headers += [
                "Organization Name",
                "Usage Factor",
                "Bulk Generaters"
            ]

        if excel_type == "Cheque":
            headers += [
                "Bank Name", "Cheque Number", "Account Holder Name",
                "Cheque Issue Date", "Cheque Status", "Cheque Approved Date",
                "Transaction ID"
            ]
        elif excel_type == "POS":
            headers += [
                "POS Bank Name", "POS Reference Number", "Transaction Date"
            ]
        elif excel_type == "UPI":
            headers += [
                "Bank Name", "Epay Mobile Number", "Organization Name",
                "UPI Transaction No", "UPI Bank Date", "UPI Payment Gateway"
            ]
        elif excel_type in ["RTGS", "NEFT"]:
            headers += [
                "Bank Name", "Reference Number", "Account Holder Name",
                "Payment Date"
            ]
        elif not excel_type:
            headers += [
                "Bank Name", "Transaction/Cheque No"
            ]

        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(headers)

        for txn in transactions:
            row = [
                txn.get("ulb", ""),
                txn.get("name", ""),
                txn.get("posting_date", ""),
                txn.get("credit_type", ""),
                txn.get("d2d_id", txn.get("d2did", "")),
                txn.get("consumer_name", ""),
                txn.get("mobile_number", ""),
                txn.get("property_id", ""),
                txn.get("address", ""),
                txn.get("colony", ""),
                txn.get("zone", ""),
                txn.get("ward", ""),
                txn.get("year_ass", ""),
                txn.get("owner_name", ""),
                txn.get("remarks", ""),
                flt(txn.get("fees_amount", 0)),
                flt(txn.get("penalty", 0)),
                flt(txn.get("total_current_amount", 0)),
                flt(txn.get("fees_amount_arrear", 0)),
                flt(txn.get("penalty_arrear", 0)),
                flt(txn.get("total_current_amount_arrear", 0)),
                flt(txn.get("advance", 0)),
                flt(txn.get("credit_master_amount", 0))
            ]
            
            if is_bulk:
                row += [
                    txn.get("organization_name", ""),
                    txn.get("usage_factor", ""),
                    "Yes" if txn.get("is_bulk_connection") else "No"
                ]

            if excel_type == "Cheque":
                row += [
                    txn.get("bank_name", ""),
                    txn.get("cheque_number") or txn.get("cnumber") or "",
                    txn.get("account_holder_name", ""),
                    txn.get("cheque_issue_date", ""),
                    txn.get("cheque_status", ""),
                    txn.get("cheque_approved_date", ""),
                    txn.get("transaction_id", "")
                ]
            elif excel_type == "POS":
                row += [
                    txn.get("cm_pos_bank_name", ""),
                    txn.get("cm_pos_reference_number", ""),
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
            elif excel_type in ["RTGS", "NEFT"]:
                row += [
                    txn.get("other_payment_bank_name", ""),
                    txn.get("other_payment_reference_number", ""),
                    txn.get("other_payment_acc_holder_name", ""),
                    txn.get("other_payment_date", "")
                ]
            elif not excel_type:
                payment_detail = (
                    txn.get("cheque_number") or txn.get("cnumber") or ""
                    if txn.get("credit_type") == "Cheque"
                    else txn.get("transaction_id", "")
                )
                row += [
                    txn.get("bank_name", ""),
                    payment_detail
                ]

            writer.writerow(row)

        filename = f"D2D_Collection_{excel_type or 'All'}_{filters.get('from_date')}_to_{filters.get('to_date')}.csv"
        if is_bulk:
            filename = f"D2D_Bulk_Collection_{excel_type or 'All'}_{filters.get('from_date')}_to_{filters.get('to_date')}.csv"
        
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



def preload_master_data(transactions, is_bulk_user=False):
    d2d_ids = list({t.get("d2did") for t in transactions if t.get("d2did")})
    owners = list({t.get("owner") for t in transactions if t.get("owner")})

    d2d_filters = {"name": ["in", d2d_ids]}
    if is_bulk_user:
        d2d_filters["bulk_property_type"] = 1
    d2d_map = {
        d.name: d for d in frappe.get_all(
            "D2D Connection",
            filters=d2d_filters,
            fields=[
                "name", "ulb", "ward", "zone", "colony",
                "property_id", "applicant_name_in_english",
                "mobile_number","bulk_property_type"
            ]
        )
    }

    ward_map = dict(frappe.get_all("Ward", fields=["name", "ward_name"], as_list=True))
    zone_map = dict(frappe.get_all("Zone", fields=["name", "zone_name"], as_list=True))
    colony_map = dict(frappe.get_all("Colony", fields=["name", "colony"], as_list=True))

    owner_map = dict(
        frappe.get_all("User", filters={"name": ["in", owners]}, fields=["name", "full_name"], as_list=True)
    )

    return d2d_map, ward_map, zone_map, colony_map, owner_map



def preload_cashdesk_data(transactions):
    keys = [
        (t.get("d2did"), t.get("receipt_no"))
        for t in transactions
        if t.get("d2did") and t.get("receipt_no")
    ]

    if not keys:
        return {}

    d2d_ids = list({k[0] for k in keys})
    receipt_nos = list({k[1] for k in keys})

    cashdesks = frappe.get_all(
        "Cash Desk",
        filters={
            "d2d_id": ["in", d2d_ids],
            "name": ["in", receipt_nos],
        },
        fields="*"
    )

    return {
        (cd.d2d_id, cd.name): cd
        for cd in cashdesks
    }