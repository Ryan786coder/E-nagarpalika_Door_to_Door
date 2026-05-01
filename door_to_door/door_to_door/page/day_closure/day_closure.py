import frappe
import json
import openpyxl
from io import BytesIO
from frappe.utils.pdf import get_pdf
from frappe import _
from frappe.utils import format_date
from door_to_door.utils.common import d2d_log_error

@frappe.whitelist()
def get_d2d_day_close_connections(page=1, page_size=100, for_excel=False, for_pdf=False, **filters):
    page = int(page)
    page_size = int(page_size)
    start = 0 if (for_pdf or for_excel) else (page - 1) * page_size
    limit_page_length = None if (for_pdf or for_excel) else 5000

    conditions = {}
    # conditions["is_day_closed"]=0
    if filters.get("ulb"):
        conditions["ulb"] = filters["ulb"]
    if filters.get("date"):
        conditions["creation"] = ["between", [filters["date"], filters["date"]]]
    if filters.get("user_id"):
        conditions["owner"] = filters['user_id']
    if filters.get("is_day_closed"):
        conditions["is_day_closed"] = filters['is_day_closed']

    results = frappe.get_list(  
        "D2D Credit Master",
        filters=conditions,
        fields=["*"],
        order_by="cr_date desc"
    )

    for day_data in results:
        applicant_details = frappe.get_list(
            "D2D Connection",
            filters={"name": day_data['d2did']},
            fields=['applicant_name_in_english', 'mobile_number']
            )[0]
        if applicant_details["applicant_name_in_english"]:
            day_data['applicant_name_in_english']=applicant_details["applicant_name_in_english"]

        if applicant_details["mobile_number"]:
            day_data['mobile_number']=applicant_details["mobile_number"]

        if day_data['is_day_closed'] == 0:
           day_data['is_day_closed']= "Pending"
        else:
           day_data['is_day_closed']= "Completed"

    if for_excel:
        return generate_excel(results, "Day Closure Report")
    if for_pdf:
        return generate_pdf(results, filters.get("date"), "Day Closure Report", "collection_summary")
    
    return {
        "results": results,
        "total_results": len(results)
        }

@frappe.whitelist()
def confirm_day_closure(collections,**filters):
        try:
            collections = json.loads(collections)
            transaction_ids = [d.get("name") for d in collections if d.get("name")]
            if not transaction_ids:
                frappe.throw(_("No transaction IDs found."))

            frappe.db.sql(
                """
                UPDATE `tabD2D Credit Master`
                SET
                    is_day_closed = 1,
                    day_closure_date = %s,
                    day_closure_by = %s
                WHERE name IN ({})
                """.format(", ".join(["%s"] * len(transaction_ids))),
                [frappe.utils.today(), frappe.session.user] + transaction_ids
            )
            frappe.msgprint(_("Day closure completed successfully."))
        except Exception as e:
            d2d_log_error("confirm_day_closure",frappe.get_traceback(),filters.get("ulb"))

def generate_excel(results, report_title):
    workbook = openpyxl.Workbook()
    worksheet = workbook.active
    worksheet.title = report_title

    if results:
        headers = ["Transaction ID", "Door to Door ID", "Name", "Mobile No.", "Total Amount", "Transaction Date", "Day Closure Status", "Day Closure Date","Day Closure By" ]
        worksheet.append(headers)

        # Preparing data similar to JS
        data_rows = [
            [
                result.get("name"),
                result.get("d2did"),
                result.get("applicant_name_in_english"),
                result.get("mobile_number") or "",
                result.get("amount"),
                result.get("cr_date"),
                result.get("is_day_closed"),
                result.get("day_closure_date"),
                result.get("day_closure_by")
            ]
            for result in results
        ]

        for row in data_rows:
            worksheet.append(row)

    excel_file = BytesIO()
    workbook.save(excel_file)
    excel_file.seek(0)
    frappe.local.response.filename = f"{report_title}.xlsx"
    frappe.local.response.filecontent = excel_file.getvalue()
    frappe.local.response.type = "download"

    return frappe.local.response

@frappe.whitelist()
def generate_pdf(d2d_records, day_closure_date, report_title, title):
    day_closure_date = format_date(day_closure_date, "dd-MM-yyyy") if day_closure_date else None
    
    try:
        html_content = frappe.render_template("door_to_door/templates/pdf/mis_day_closure_report.html", {
            "transactions": d2d_records,
            "day_closure_date": day_closure_date,
            "title": title
        })
        pdf = get_pdf(html_content, {"orientation": "Landscape"})

        frappe.local.response.filename = f"{report_title}_{day_closure_date}.pdf"
        frappe.local.response.filecontent = pdf
        frappe.local.response.type = "download"

        return frappe.local.response
    except Exception as e:
            d2d_log_error("generate_pdf", frappe.get_traceback())

