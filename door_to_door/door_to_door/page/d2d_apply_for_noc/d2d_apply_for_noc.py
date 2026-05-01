import frappe
from frappe import _
from frappe.utils import flt

@frappe.whitelist()
def get_filtered_d2d_connections(page=1, page_size=20, for_excel=False, for_pdf=False, **filters):
    try:

        page = int(page)
        page_size = int(page_size)
        start = 0 if for_excel or for_pdf else (page - 1) * page_size

        filter_conditions = [
            ["ulb", "=", filters["ulb"]],
            ["freeze_connection", "=", 0]
        ]

        if filters.get("d2d_id"):
            filter_conditions.append(["name", "=", filters['d2d_id']])

        if filters.get("old_door_to_door_id"):
            filter_conditions.append(["old_door_to_door_id", "like",filters['old_door_to_door_id']])

        if filters.get("property_id"):
            filter_conditions.append(["property_id", "like",filters['property_id']])

        if filters.get("old_property_id"):
            filter_conditions.append(["old_property_id", "like",filters['old_property_id']])

        if filters.get("samagra_id"):
            filter_conditions.append(["samagra_id", "like",filters['samagra_id']])

        if filters.get("mobile_number"):
            filter_conditions.append(["mobile_number", "like",filters['mobile_number']])


        if filters.get("ward"):
            filter_conditions.append(["ward", "=", filters["ward"]])

        if filters.get("zone"):
            filter_conditions.append(["zone", "=", filters["zone"]])

        if filters.get("colony"):
            filter_conditions.append(["colony", "=", filters["colony"]])

        connection_docs = frappe.get_list(
            "D2D Connection",
            filters=filter_conditions,
            fields=[
                'name', 'old_property_id', 'applicant_name_in_english',
                'house_number_in_english', 'mobile_number', 'connection_type',
                'usage_factor', 'usage_factor_quantity', 'ward', 'zone', 'colony', 'rate_zone',"property_type","connection_created_by"
            ],
            start=start,
            page_length=page_size if not (for_excel or for_pdf) else 0,
            order_by="creation desc"
        )

        result = []
        if connection_docs:
            ward_names = list({d['ward'] for d in connection_docs if d.get('ward')})
            zone_names = list({d['zone'] for d in connection_docs if d.get('zone')})
            colony_names = list({d['colony'] for d in connection_docs if d.get('colony')})
            rate_zone_names = list({d['rate_zone'] for d in connection_docs if d.get('rate_zone')})

            name_map = {
                'ward': get_name_map('Ward', ward_names, 'ward_name'),
                'zone': get_name_map('Zone', zone_names, 'zone_name'),
                'colony': get_name_map('Colony', colony_names, 'colony'),
                'rate_zone': get_name_map('Rate Zone', rate_zone_names, 'rate_zone_name')
            }

            for conn in connection_docs:
                conn['ward_name'] = name_map['ward'].get(conn.get('ward'), '') if conn.get('ward') else ''
                conn['zone_name'] = name_map['zone'].get(conn.get('zone'), '') if conn.get('zone') else ''
                conn['colony_name'] = name_map['colony'].get(conn.get('colony'), '') if conn.get('colony') else ''
                conn['rate_zone_name'] = name_map['rate_zone'].get(conn.get('rate_zone'), '') if conn.get('rate_zone') else ''
                if conn.get("connection_created_by") == "New Connection":
                    conn["connection_created_by"] = "ULB"
                result.append(conn)

     
        return {
            "connections": result,
            "total_count": frappe.db.count("D2D Connection", filters=filter_conditions),
            "page": page,
            "page_size": page_size
        }

    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "D2D Filter Error")
        frappe.throw(_("Error fetching connection data. Please try again later."), title=_("Server Error"))


def get_name_map(doctype, names, display_field):
    if not names:
        return {}
    records = frappe.get_all(
        doctype,
        filters={"name": ["in", names]},
        fields=["name", display_field]
    )
    return {r["name"]: r[display_field] for r in records}
