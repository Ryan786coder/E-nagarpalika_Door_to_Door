from __future__ import unicode_literals
import frappe
import json
from frappe import _
from frappe.utils import now_datetime, formatdate
from frappe.utils.xlsxutils import make_xlsx
from frappe.utils.pdf import get_pdf
from frappe.utils.file_manager import save_file
from door_to_door.utils.common import d2d_log_error, is_bulk_user

@frappe.whitelist()
def get_d2d_payment_collection_details(filters=None, start=0, limit=20):
    try:
        if filters and isinstance(filters, str):
            filters = json.loads(filters)

        start = int(start or 0)
        limit = int(limit or 20)

        is_bulk = is_bulk_user()

        from_date = filters.get("from_date")
        to_date = filters.get("to_date")
        ulb = filters.get("ulb")

        if not (from_date and to_date and ulb):
            frappe.throw(_("Please provide 'from_date', 'to_date', and 'ulb' in filters."))

        bulk_condition = ""
        if is_bulk:
            bulk_condition = " AND conn.bulk_property_type = 1 "

        total_count = frappe.db.sql(f"""
            SELECT COUNT(*)
            FROM `tabD2D Credit Master` cm
            LEFT JOIN `tabD2D Connection` conn ON conn.name = cm.d2did
            WHERE cm.creation BETWEEN %s AND %s
            AND cm.ulb = %s
            AND cm.credit_type = 'UPI'
            {bulk_condition}
        """, (from_date, to_date, ulb), )[0][0]
        limit_condition = ""
        params = [from_date, to_date, ulb]

        if limit and limit > 0:
            limit_condition = " LIMIT %s OFFSET %s "
            params.extend([limit, start])

        data = frappe.db.sql(f"""
            SELECT
                cm.name,
                cm.receipt_no,
                cm.owner,
                cm.ulb,
                cm.d2did,
                cm.amount,
                cm.tax_code,
                cm.posting_date,
                cm.cashier_id,
                cm.cr_date,

                conn.applicant_name_in_english,
                conn.mobile_number,
                conn.ward,
                conn.zone,
                conn.colony,
                conn.bulk_property_type,
                conn.property_owner_name,
                conn.alternate_mobile,
                conn.firm_name,
                conn.usage_factor,

                z.zone_name,
                w.ward_name,
                c.colony AS colony_name,

                u.ulb_name
            FROM `tabD2D Credit Master` cm
            LEFT JOIN `tabD2D Connection` conn ON conn.name = cm.d2did
            LEFT JOIN `tabZone` z ON z.name = conn.zone
            LEFT JOIN `tabWard` w ON w.name = conn.ward
            LEFT JOIN `tabColony` c ON c.name = conn.colony
            LEFT JOIN `tabULB` u ON u.name = cm.ulb
            WHERE cm.creation BETWEEN %s AND %s
            AND cm.ulb = %s
            AND cm.credit_type = 'UPI'
            {bulk_condition}
            ORDER BY cm.creation DESC
            {limit_condition}
        """, tuple(params), as_dict=True, )

        for row in data:
            row["combined_ulb"] = f"{ulb}: {row.get('ulb_name') or ''}"

        return {
            "data": data,
            "total_count": total_count,
            "is_bulk_user": 1 if is_bulk else 0
        }

    except Exception as e:
        d2d_log_error(
            title="D2D Payment Collection Fetch Error",
            message=str(e),
            data=filters
        )
        frappe.throw(_("An error occurred while fetching D2D payment collection details."))


@frappe.whitelist()
def export_to_excel(filters):
    try:
        if isinstance(filters, str):
            filters = json.loads(filters)
        is_bulk = is_bulk_user()

        data_response = get_d2d_payment_collection_details(filters, start=0, limit=0)
        data = data_response.get("data")

        if not data:
            frappe.throw(_("No records found for export"))

        ulb = filters.get("ulb")
        ulb_name = data[0].get("ulb_name") if data else ""

        consumer_name_header = "Proprietor Name" if is_bulk else "Consumer Name"

        rows = [[
            "Receipt Number",
            "Receipt Date",
            "Total Amount",
            "Door to Door ID",
            consumer_name_header,
            "Ward",
            "Zone",
            "Colony",
            "Mobile Number"
        ]]

        if is_bulk:
            rows[0].extend([
                "Organization Name",
                "Property Owner",
                "Alternate Mobile",
                "Usage Factor"
            ])

        total_amount = 0

        for d in data:
            row = [
                d.get("receipt_no", ""),
                formatdate(d.get("cr_date")),
                d.get("amount", 0),
                d.get("d2did", ""),
                d.get("applicant_name_in_english", ""),
                d.get("ward_name", ""),
                d.get("zone_name", ""),
                d.get("colony_name", ""),
                d.get("mobile_number", "")
            ]

            if is_bulk:
                row.extend([
                    d.get("firm_name", ""),
                    d.get("property_owner_name", ""),
                    d.get("alternate_mobile", ""),
                    d.get("usage_factor", "")
                ])

            rows.append(row)
            total_amount += float(d.get("amount") or 0)

        rows.append(["Grand Total", "", total_amount])

        xlsx_file = make_xlsx(rows, "Payment Report")

        file_name = f"Payment_Report_{ulb}_{ulb_name}_{now_datetime().strftime('%Y%m%d_%H%M%S')}.xlsx"

        saved_file = save_file(
            file_name,
            xlsx_file.getvalue(),
            "File",
            "D2D Payment Report",
            is_private=0
        )

        return {"file_url": saved_file.file_url, "file_name": file_name}

    except Exception as e:
        d2d_log_error(
            title="D2D Payment Excel Export Error",
            message=str(e),
            data=filters
        )
        frappe.throw(_("An error occurred while exporting payment data to Excel."))

@frappe.whitelist()
def export_to_pdf(filters):
    try:
        if isinstance(filters, str):
            filters = json.loads(filters)

        is_bulk = is_bulk_user()

        data_response = get_d2d_payment_collection_details(filters, start=0, limit=0)
        data = data_response.get("data")

        if not data:
            frappe.throw(_("No records found for export"))

        ulb = filters.get("ulb")
        ulb_name = data[0].get("ulb_name") if data else ""

        total_amount = sum([float(row.get("amount") or 0) for row in data])

        logo_url = frappe.db.get_value("Website Settings", "Website Settings", "app_logo")

        user = frappe.session.user
        full_name = frappe.utils.get_fullname(user)

        context = {
            "data": data,
            "total_amount": total_amount,
            "ulb_code": ulb,
            "ulb_name": ulb_name,
            "from_date": formatdate(filters.get("from_date"), "dd-MM-yyyy"),
            "to_date": formatdate(filters.get("to_date"), "dd-MM-yyyy"),
            "user_name": full_name,
            "current_datetime": formatdate(now_datetime(), "dd-MM-yyyy"),
            "logo_url": logo_url,
            "is_bulk_user": is_bulk
        }

        html = frappe.render_template(
            "door_to_door/templates/pdf/online_payment_report.html",
            context
        )

        pdf_content = get_pdf(html, options={"orientation": "Landscape"})

        frappe.local.response.filename = f"Payment_Report_{ulb}_{ulb_name}_{now_datetime().strftime('%Y%m%d')}.pdf"
        frappe.local.response.filecontent = pdf_content
        frappe.local.response.type = "download"

    except Exception as e:
        d2d_log_error(
            title="D2D Payment PDF Export Error",
            message=str(e),
            data=filters
        )
        frappe.throw(_("An error occurred while exporting payment data to PDF."))