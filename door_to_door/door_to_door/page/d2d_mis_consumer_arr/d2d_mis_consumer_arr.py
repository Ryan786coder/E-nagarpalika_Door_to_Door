import frappe
import json
from frappe import _
from frappe.utils import getdate, now_datetime, get_files_path ,cint
from door_to_door.utils.common import get_formatted_address_from_d2d_id, d2d_log_error
from frappe.utils.xlsxutils import make_xlsx
from frappe.utils.pdf import get_pdf
from datetime import datetime

@frappe.whitelist()
def get_consumer_record(filters=None, start=0, limit=20):
    try:
        filters = json.loads(filters) if filters else {}
        filters_dict = {"docstatus": 0, "clear": 0, "delete_demand": 0}

        for key in ["ulb", "ward", "zone"]:
            if filters.get(key):
                filters_dict[key] = filters[key]

        get_smaller_year = []
        if filters.get("financial_year"):
            year_list = frappe.db.get_all("Fiscal Year", pluck="name")
            get_smaller_year = get_smaller_years(year_list, filters["financial_year"])
            if get_smaller_year:
                filters_dict["ass_year"] = ["in", get_smaller_year]

        all_demand_records = frappe.get_all(
            "D2D Demand Master",
            fields=["*"],
            filters=filters_dict
        )

        demands_by_connection = {}
        for demand in all_demand_records:
            d2d_id = demand.get("d2did")
            if d2d_id:
                if d2d_id not in demands_by_connection:
                    demands_by_connection[d2d_id] = []
                demands_by_connection[d2d_id].append(demand)

        processed_demands = []
        for d2d_id, demands in demands_by_connection.items():
            if not demands:
                continue                
            sorted_demands = sorted(demands, key=lambda x: x.get("ass_year", ""), reverse=True)
            latest_demand = sorted_demands[0].copy()
            total_arrears = 0
            for demand in sorted_demands:
                total_arrears += demand.get("amount", 0)  
            latest_demand["cumulative_arrears_amount"] = total_arrears
            latest_demand["financial_year"] = latest_demand.get("ass_year", "")
            latest_demand["is_latest"] = True
            latest_demand["total_demands_count"] = len(sorted_demands)
            
            processed_demands.append(latest_demand)

        start_idx = cint(start)
        end_idx = start_idx + cint(limit) if limit else len(processed_demands)
        paginated_demands = processed_demands[start_idx:end_idx]

        ward_map = {w.name: w.ward_name for w in frappe.get_all("Ward", fields=["name", "ward_name"])}
        zone_map = {z.name: z.zone_name for z in frappe.get_all("Zone", fields=["name", "zone_name"])}
        colony_map = {c.name: c.colony for c in frappe.get_all("Colony", fields=["name", "colony"])}

        result = []

        for demand_record in paginated_demands:
            d2d_id = demand_record.get("d2did")
            if d2d_id:
                exists = frappe.db.get_values(
                    "D2D Connection",
                    {"name": d2d_id},
                    [
                        "name", "ulb", "applicant_name_in_english", 
                        "ward", "zone", "colony", "mobile_number",
                        "old_door_to_door_id", "property_id", "property_type",
                        "rate_zone", "usage_factor"
                    ],
                    as_dict=True
                )
                if exists:
                    connection = exists[0].copy()
                    
                    connection["financial_year"] = demand_record.get("financial_year", "")
                    connection["total_arrears_amount"] = demand_record.get("cumulative_arrears_amount", 0)
                    connection["latest_financial_year"] = demand_record.get("financial_year", "")
                    connection["total_demands_count"] = demand_record.get("total_demands_count", 1)

                    connection["ward"] = ward_map.get(connection.get("ward"), "")
                    connection["zone"] = zone_map.get(connection.get("zone"), "")
                    connection["colony"] = colony_map.get(connection.get("colony"), "")
                    connection["address"] = get_formatted_address_from_d2d_id(connection["name"])

                    result.append(connection)

        return {
            "total_count": len(processed_demands), 
            "data": result
        }

    except Exception as e:
        d2d_log_error("Error in get_consumer_record", frappe.get_traceback())
        return {
            "total_count": 0,
            "data": [],
            "error": str(e)
        }


@frappe.whitelist()
def get_smaller_years(year_list, selected_year):
    result = []
    found = False
    for y in year_list:
        if found:
            result.append(y)
        if y == selected_year:
            found = True
    return result


 
@frappe.whitelist()
def export_to_excel(filters):
    try:
        data = get_consumer_record(filters, start=0, limit=None)
        if not data or "data" not in data or not data["data"]:
            frappe.throw(_("No data to export"))

        columns = [
            ("ULB Code", "ulb"),
            ("Connection ID", "name"),
            ("Consumer Name", "applicant_name_in_english"),
            ("Ward", "ward"),
            ("Zone", "zone"),
            ("Colony", "colony"),
            ("Address", "address"),
            ("Mobile No.", "mobile_number"),
            ("Old ID", "old_door_to_door_id"),
            ("Property ID", "property_id")
        ]

        data_rows = [[col[0] for col in columns]]

        for record in data["data"]:
            row = [record.get(col[1], "") for col in columns]
            data_rows.append(row)

        xlsx_data = make_xlsx(data_rows, "Consumer Data")

        timestamp = now_datetime().strftime("%Y-%m-%d_%H-%M-%S")
        file_name = f"consumer_data_{timestamp}.xlsx"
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

        return {
            "file_url": f"/files/{file_name}",
            "file_name": file_name
        }

    except Exception as e:
        d2d_log_error("Error in export_to_excel", frappe.get_traceback())
        frappe.throw(_("Error generating Excel file: {0}").format(str(e)))

@frappe.whitelist()
def export_to_pdf(filters=None):
    try:
        data = get_consumer_record(filters, start=0, limit=None)
        if not data:
            frappe.throw(_("No data to export"))
        filters_value = frappe.parse_json(filters) if isinstance(filters, str) else (filters or {})
        ulb_code = filters_value.get("ulb")
        ulb_name = frappe.db.get_value("ULB", ulb_code, "ulb_name") if ulb_code else ""
        ulb_name = f'{ulb_code} : {ulb_name}' if ulb_name else ulb_code

        logo_url = frappe.db.get_value("Website Settings", "Website Settings", "app_logo")
        html = frappe.render_template(
            "door_to_door/templates/pdf/consumer_report_with_arrers.html",
            {
                "ulb_name": ulb_name,
                "logo_url": logo_url,
                "from_date": filters_value.get("from_date"),
                "to_date": filters_value.get("to_date"),
                "generated_on": now_datetime().strftime("%d-%m-%Y %H:%M:%S"),
                "generated_by": frappe.session.user,
                "data": data["data"],
            }
        )

        pdf = get_pdf(
            html,
            options={
                "orientation": "Landscape",
                "page-size": "A4",
                "margin-top": "10mm",
                "margin-right": "10mm",
                "margin-bottom": "10mm",
                "margin-left": "10mm",
                "encoding": "UTF-8",
                "quiet": "",
            },
        )

        timestamp = now_datetime().strftime("%Y-%m-%d_%H-%M-%S")
        file_name = f"consumer_data_{timestamp}.pdf"
        file_path = get_files_path(file_name)

        with open(file_path, "wb") as f:
            f.write(pdf)

        file_url = f"/files/{file_name}"
        file_doc = frappe.get_doc(
            {
                "doctype": "File",
                "file_name": file_name,
                "file_url": file_url,
                "is_private": 0,
            }
        )
        file_doc.insert(ignore_permissions=True)

        return {
            "file_url": file_url,
            "file_name": file_name,
        }


    except Exception as e:
        d2d_log_error("Error in export_to_pdf", frappe.get_traceback())
        frappe.throw(_("Error generating PDF file: {0}").format(str(e)))