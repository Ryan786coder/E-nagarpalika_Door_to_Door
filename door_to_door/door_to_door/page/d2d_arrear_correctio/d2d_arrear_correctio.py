import frappe
from frappe import _
from frappe.utils.pdf import get_pdf
from frappe.utils.jinja import render_template
from datetime import datetime
from collections import defaultdict
import pandas as pd
from io import BytesIO
from door_to_door.utils.common import get_logo, is_bulk_user
import calendar


@frappe.whitelist()
def get_collection_transactions(from_date=None, to_date=None, ulb=None, ward=None, zone=None, demand=None, credit=None):

    if not (int(demand) or int(credit)):
        frappe.throw(_("Please select demand or credit modification"))

    if not (from_date and to_date):
        frappe.throw(_("From Date and To Date are required"))

    if not ulb:
        frappe.throw(_("ULB is required"))

    bulk_user = is_bulk_user()

    if int(demand) == 1:
        filter_conditions = {
            "posting_date": ["between", [from_date, to_date]],
            "ulb": ulb
        }
        if ward:
            filter_conditions["ward"] = ward
        if zone:
            filter_conditions["zone"] = zone

        data = demand_modification(filter_conditions)

    elif int(credit) == 1:
        filter_conditions = {
            "receipt_date": ["between", [from_date, to_date]],
            "ulb": ulb
        }

        if ward:
            filter_conditions["ward"] = ward
        if zone:
            filter_conditions["zone"] = zone

        data = credit_modification(filter_conditions)

    else:
        return {"records": [], "credit_records": []}

    if bulk_user and data.get("records"):
        d2d_ids = list(set([row.get("d2d_id") for row in data["records"] if row.get("d2d_id")]))

        if d2d_ids:
            allowed_bulk_ids = frappe.get_all(
                "D2D Connection",
                filters={
                    "name": ["in", d2d_ids],
                    "bulk_property_type": 1
                },
                pluck="name"
            )

            allowed_bulk_ids = set(allowed_bulk_ids)

            filtered_records = [r for r in data["records"] if r.get("d2d_id") in allowed_bulk_ids]

            data["records"] = filtered_records
            data["credit_records"] = filtered_records
        else:
            data["records"] = []
            data["credit_records"] = []
    data["is_bulk"] = bulk_user  
    return data


def credit_modification(filter_conditions):
    records = frappe.get_list(
        'D2D Credit Modification',
        filters=filter_conditions,
        fields=['name', 'ulb', 'd2d_id', 'consumer_name', 'zone', 'ward', 'colony', 
                'address', 'add_credit', 'delete_credit', 'remark']
    )

    if not records:
        return {"records": [], "credit_records": []}

    parent_names = tuple(record['name'] for record in records)

    add_credit_details = frappe.get_all(
        "D2D Add Credit Modification List",
        filters={"parent": ["in", parent_names]},
        fields=["parent", "month", "fiscal_year", "modified", "modified_by", "fees_amount"]
    )

    delete_credit_details = frappe.get_all(
        "Delete Credit Modification List",
        filters={"parent": ["in", parent_names]},
        fields=["parent", "month", "fiscal_year", "fees_amount", "modified", "modified_by"]
    )

    add_credit_map = defaultdict(list)
    delete_credit_map = defaultdict(list)

    for detail in add_credit_details:
        add_credit_map[detail['parent']].append(detail)

    for detail in delete_credit_details:
        delete_credit_map[detail['parent']].append(detail)

    final_records = []
    ulb_map = {u["name"]: u["ulb_name"] for u in frappe.get_all("ULB", fields=["name", "ulb_name"])}

    for record in records:
        parent_data = {
            "name": record["name"],
            "ulb_code": record["ulb"],
            "d2d_id": record["d2d_id"],
            "consumer_name": record["consumer_name"],
            "zone": frappe.db.get_value('Zone', record["zone"], 'zone_name') if record["zone"] else "N/A",
            "ward": frappe.db.get_value('Ward', record["ward"], 'ward_name') if record["ward"] else "N/A",
            "colony": record["colony"],
            "address": record["address"],
            "type": "Credit Modified",
            "add_credit": record["add_credit"],
            "delete_credit": record["delete_credit"],
            "remark": record["remark"],
            "ulb_name": ulb_map.get(record["ulb"], None)
        }

        if record.get('add_credit'):
            for detail in add_credit_map.get(record['name'], []):
                month_name = calendar.month_abbr[int(detail["month"])] if detail.get("month") else "N/A"
                final_records.append({
                    **parent_data,
                    "month": month_name,
                    "year": detail["fiscal_year"],
                    "amount": detail["fees_amount"],
                    "modified_by": detail["modified_by"],
                    "modified": detail["modified"]
                })

        if record.get('delete_credit'):
            for detail in delete_credit_map.get(record['name'], []):
                month_name = calendar.month_abbr[int(detail["month"])] if detail.get("month") else "N/A"
                final_records.append({
                    **parent_data,
                    "month": month_name,
                    "year": detail["fiscal_year"],
                    "amount": detail["fees_amount"],
                    "modified_by": detail["modified_by"],
                    "modified": detail["modified"]
                })

    return {"records": final_records, "credit_records": final_records}


def demand_modification(filter_conditions):

    records = frappe.get_list(
        'D2D Demand Modification',
        filters=filter_conditions,
        fields=[
            'name', 'ulb', 'd2d_id', 'year', 'consumer_name', 'zone', 'ward',
            'colony', 'address', 'add_demand', 'delete_demand', 'remark'
        ]
    )

    if not records:
        return {"records": [], "credit_records": []}

    parent_names = [record['name'] for record in records]

    add_demand_details = frappe.get_all(
        "Add Demand Modification List",
        filters={"parent": ["in", parent_names]},
        fields=["parent", "posting_date", "month", "type", "amount", "modified", "modified_by"]
    )

    yearly_add_demand_details = frappe.get_all(
        "Add Yearly Demand Modification",
        filters={"parent": ["in", parent_names]},
        fields=["parent", "posting_date", "year", "type", "amount", "modified", "modified_by"]
    )

    delete_demand_details = frappe.get_all(
        "Delete Demand Modification List",
        filters={"parent": ["in", parent_names]},
        fields=["parent", "month", "type", "amount", "modified", "modified_by"]
    )

    add_demand_map = defaultdict(list)
    delete_demand_map = defaultdict(list)

    for detail in add_demand_details:
        add_demand_map[detail['parent']].append(detail)

    for detail in yearly_add_demand_details:
        add_demand_map[detail['parent']].append({
            "parent": detail["parent"],
            "year": detail["year"],
            "month": get_month_from_posting_date(detail.get("posting_date")),
            "type": detail["type"],
            "amount": detail["amount"],
            "modified": detail["modified"],
            "modified_by": detail["modified_by"]
        })

    for detail in delete_demand_details:
        delete_demand_map[detail['parent']].append(detail)

    final_records = []
    ulb_map = {u["name"]: u["ulb_name"] for u in frappe.get_all("ULB", fields=["name", "ulb_name"])}

    for record in records:
        parent_data = {
            "name": record["name"],
            "ulb_code": record["ulb"],
            "d2d_id": record["d2d_id"],
            "consumer_name": record["consumer_name"],
            "zone": frappe.db.get_value('Zone', record["zone"], 'zone_name') if record["zone"] else "N/A",
            "ward": frappe.db.get_value('Ward', record["ward"], 'ward_name') if record["ward"] else "N/A",
            "colony": record["colony"],
            "address": record["address"],
            "add_demand": record["add_demand"],
            "delete_demand": record["delete_demand"],
            "remark": record["remark"],
            "ulb_name": ulb_map.get(record["ulb"], None)
        }

        if record.get('add_demand') and record['name'] in add_demand_map:
            for detail in add_demand_map[record['name']]:
                final_records.append({
                    **parent_data,
                    "demand_type": "Add",
                    "month": detail["month"],
                    "year": record.get('year') or detail.get("year"),
                    "amount": detail["amount"],
                    "type": detail["type"],
                    "modified_by": detail['modified_by'],
                    "modified": detail['modified'],
                    "remark": record.get('remark')
                })

        if record.get('delete_demand') and record['name'] in delete_demand_map:
            for detail in delete_demand_map[record['name']]:
                final_records.append({
                    **parent_data,
                    "demand_type": "Delete",
                    "month": detail["month"],
                    "year": record.get('year'),
                    "amount": detail["amount"],
                    "type": detail["type"],
                    "modified_by": detail['modified_by'],
                    "modified": detail['modified'],
                    "remark": record.get('remark')
                })

    return {"records": final_records, "credit_records": final_records}


@frappe.whitelist()
def download_pdf_files(ulb, user_id, from_date, to_date, ward, zone, transactions, type):
    report_pdf = generate_pdf(ulb, user_id, from_date, to_date, ward, zone, transactions, type)

    if report_pdf:
        filename = f"{type}_Correction_Report_{type}.pdf"
        frappe.local.response.filename = filename
        frappe.local.response.filecontent = report_pdf
        frappe.local.response.type = "download"
    else:
        frappe.throw(_("Could not generate PDF for the selected report type."))


def generate_pdf(ulb, user_id, from_date, to_date, ward, zone, transactions, type):

    from_date = datetime.strptime(from_date, "%Y-%m-%d").strftime("%d-%m-%Y")
    to_date = datetime.strptime(to_date, "%Y-%m-%d").strftime("%d-%m-%Y")

    ulb_name = frappe.db.get_value("ULB", ulb, "ulb_name") or " "

    cash_desk_html = render_template(
        "door_to_door/templates/pdf/d2d_arrear_correction_mis.html",
        {
            "ulb": ulb,
            "ulb_name": ulb_name,
            "user_id": user_id,
            "from_date": from_date,
            "to_date": to_date,
            "ward": ward,
            "zone": zone,
            "transactions": transactions,
            "type": type,
            "logo_url": get_logo(),
            "is_bulk": is_bulk_user()
        }
    )

    if not cash_desk_html:
        return False

    pdf = get_pdf(cash_desk_html, {
        "orientation": "Landscape",
        "page-size": "A4",
        "margin-top": "10mm",
        "margin-bottom": "10mm",
        "margin-left": "10mm",
        "margin-right": "10mm",
    })

    return pdf


@frappe.whitelist()
def generate_excel(results, type):
    bulk_user = is_bulk_user()
    clean_results = [dict(record) for record in results]

    column_order = [
        "ulb_code", "ulb_name", "d2d_id", "consumer_name", "year", "month", "type", "amount",
        "ward", "zone", "colony", "address", "modified_by", "modified", "remark"
    ]
    column_headers = {
        "ulb_code": "ULB Code",
        "ulb_name": "ULB Name",
        "d2d_id": "Door To Door ID",
        "consumer_name":  "Proprietor Name" if bulk_user else "Consumer Name",
        "year": "Year",
        "month": "Month",
        "type": "Type",
        "amount": "Amount",
        "ward": "Ward",
        "zone": "Zone",
        "colony": "Colony",
        "address": "Address",
        "modified_by": "Modified By",
        "modified": "Modified On",
        "remark": "Remarks"        
    }

    df = pd.DataFrame(clean_results)

    if df.empty:
        frappe.throw(_("No data found to export"))
    df = df[column_order].rename(columns=column_headers)
    for col in df.columns:
        df[col] = df[col].apply(lambda x: str(x) if isinstance(x, (dict, list, tuple)) else x)

    excel_file = BytesIO()
    df.to_excel(excel_file, index=False, sheet_name="Arrear Correction Report")
    excel_file.seek(0)

    frappe.local.response.filename = "Door_To_Door_Arrear_Correction_Report.xlsx"
    frappe.local.response.filecontent = excel_file.getvalue()
    frappe.local.response.type = "download"

    return frappe.local.response
 

MONTH_MAP = {
    1: "Jan", 2: "Feb", 3: "Mar", 4: "Apr",
    5: "May", 6: "Jun", 7: "Jul", 8: "Aug",
    9: "Sep", 10: "Oct", 11: "Nov", 12: "Dec"
}


def get_month_from_posting_date(posting_date):
    if not posting_date:
        return None
    month_no = datetime.strptime(str(posting_date), "%Y-%m-%d").month
    return MONTH_MAP.get(month_no)
