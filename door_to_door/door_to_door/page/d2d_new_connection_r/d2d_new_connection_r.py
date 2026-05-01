import frappe
import json
from frappe.utils import now_datetime, get_files_path
from frappe.utils.xlsxutils import make_xlsx
from frappe.utils.pdf import get_pdf
from frappe import _
from door_to_door.utils.common import get_formatted_address_from_d2d_id, d2d_log_error
from frappe.utils import now_datetime, formatdate


@frappe.whitelist()
def get_d2d_cashdesk_records(filters, start=0, limit=20):
    try:
        filters = json.loads(filters or "{}")
        start = int(start)
        limit = int(limit)

        conditions = ["1=1"]
        values = {}

        # Allowed filters mapping
        allowed_filters = {
            "ulb": "d.ulb",
            "property_id": "d.property_id",
            "consumer_name": "d.applicant_name_in_english",
            "mobile_number": "d.mobile_number",
            "ward": "d.ward",
            "zone": "d.zone",
            "colony": "d.colony",
        }

        for key, field in allowed_filters.items():
            if filters.get(key):
                conditions.append(f"{field} = %({key})s")
                values[key] = filters[key]

        conditions.append("d.connection_created_by = 'New Connection'")


        where_clause = " AND ".join(conditions)

        total_count = frappe.db.sql(
            f"""SELECT COUNT(*) 
                FROM `tabD2D Connection` d
                WHERE {where_clause}""",
            values,
            as_list=True,
        )[0][0]

        if total_count == 0:
            return {"data": [], "total_count": 0}

        data = frappe.db.sql(
            f"""
            SELECT 
                d.name,
                d.old_door_to_door_id,
                d.applicant_name_in_english,
                d.mobile_number,
                d.property_type,
                d.rate_zone,
                d.house_number_in_english,
                d.city,
                d.owner,
                d.postal_code,
                c.colony AS colony_name,
                w.ward_name,
                z.zone_name,
                u.usage_factor_test AS usage_factor
            FROM `tabD2D Connection` d
            LEFT JOIN `tabColony` c ON d.colony = c.name
            LEFT JOIN `tabWard` w ON d.ward = w.name
            LEFT JOIN `tabZone` z ON d.zone = z.name
            LEFT JOIN `tabD2D Usage Factor` u ON d.usage_factor = u.name
            WHERE {where_clause}
            ORDER BY d.creation DESC
            LIMIT {start}, {limit}
            """,
            values,
            as_dict=True,
        )

        for row in data:
            row["colony"] = row.pop("colony_name") or ""
            row["ward_name"] = row.get("ward_name") or ""
            row["zone_name"] = row.get("zone_name") or ""
            row["usage_factor"] = row.get("usage_factor") or ""

            row["address"] = get_formatted_address_from_d2d_id(row["name"])  or ""

            for field in ["name", "old_door_to_door_id", "applicant_name_in_english",
                        "mobile_number", "property_type", "rate_zone"]:
                row[field] = row.get(field) or ""

        return {
            "data": data,
            "total_count": total_count,
            "page": (start // limit) + 1,
            "page_length": limit,
        }
    except Exception as e:
        d2d_log_error("Error in get_d2d_new_connection_record_records", frappe.get_traceback())
        frappe.throw(_("Error fetching D2D records: {0}").format(str(e)))


@frappe.whitelist()
def export_d2d_to_excel(filters):
    try:
        data = get_d2d_cashdesk_records(filters, start=0, limit=999999)  # fetch all
        if not data or "data" not in data or not data["data"]:
            frappe.throw(_("No data to export"))

        columns = [
            ("Connection ID", "name"),
            ("Old D2D ID", "old_door_to_door_id"),
            ("Consumer Name", "applicant_name_in_english"),
            ("Mobile No.", "mobile_number"),
            ("Property Type", "property_type"),
            ("Rate Zone", "rate_zone"),
            ("Usage Factor", "usage_factor"),
            ("Address", "address"),
            ("Ward", "ward_name"),
            ("Zone", "zone_name"),
            ("Colony", "colony"),
            ("Created By", "owner")
        ]

        data_rows = [[col[0] for col in columns]]
        for record in data["data"]:
            row = [record.get(col[1], "") for col in columns]
            data_rows.append(row)

        xlsx_data = make_xlsx(data_rows, "D2D Records")

        timestamp = now_datetime().strftime("%Y-%m-%d_%H-%M-%S")
        file_name = f"d2d_new_connection_record_{timestamp}.xlsx"
        file_path = get_files_path(file_name)

        with open(file_path, "wb") as f:
            f.write(xlsx_data.getvalue())

        file_doc = frappe.get_doc({
            "doctype": "File",
            "file_name": file_name,
            "file_url": f"/files/{file_name}",
            "is_private": 0
        })
        file_doc.insert(ignore_permissions=True)

        return {"file_url": f"/files/{file_name}", "file_name": file_name}

    except Exception as e:
        d2d_log_error("Error in export_d2d_to_excel", frappe.get_traceback())
        frappe.throw(_("Error generating Excel file: {0}").format(str(e)))


@frappe.whitelist()
def export_d2d_to_pdf(filters):
    try:
        data = get_d2d_cashdesk_records(filters, start=0, limit=999999)  # fetch all
        if not data or "data" not in data or not data["data"]:
            frappe.throw(_("No data to export"))
        filters_dict = json.loads(filters)
        ulb = filters_dict.get("ulb")
        ulb_data = frappe.get_value("ULB", ulb, "ulb_name") if ulb else None
        user = frappe.session.user 
        full_name = frappe.utils.get_fullname(user)
        logo_url = frappe.db.get_value("Website Settings", "Website Settings", "app_logo")
        html = frappe.render_template(
            "door_to_door/templates/pdf/d2d_new_collection_report.html",
            {
                "ulb_data":ulb_data,
                "current_datetime": formatdate(now_datetime(), "dd-MM-yyyy"),
                "logo_url": logo_url,
                "user_name": full_name,
                "generated_on": now_datetime().strftime("%d-%m-%Y %H:%M:%S"),
                "data": data["data"],
            },
        )

        pdf = get_pdf(html, options={
            "orientation": "Landscape",
            "page-size": "A4",
            "margin-top": "10mm",
            "margin-right": "10mm",
            "margin-bottom": "10mm",
            "margin-left": "10mm",
            "encoding": "UTF-8",
            "quiet": ""
        })

        timestamp = now_datetime().strftime("%Y-%m-%d_%H-%M-%S")
        file_name = f"d2d_new_connection_record_{timestamp}.pdf"
        file_path = get_files_path(file_name)

        with open(file_path, "wb") as f:
            f.write(pdf)

        file_url = f"/files/{file_name}"
        file_doc = frappe.get_doc({
            "doctype": "File",
            "file_name": file_name,
            "file_url": file_url,
            "is_private": 0
        })
        file_doc.insert(ignore_permissions=True)

        return {"file_url": file_url, "file_name": file_name}

    except Exception as e:
        d2d_log_error("Error in export_d2d_to_pdf", frappe.get_traceback())
        frappe.throw(_("Error generating PDF file: {0}").format(str(e)))
