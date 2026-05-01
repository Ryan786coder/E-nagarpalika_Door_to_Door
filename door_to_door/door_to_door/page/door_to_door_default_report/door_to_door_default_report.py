from erpnext.accounts.utils import get_fiscal_year
from frappe.utils import today
from frappe import _
from frappe.utils.xlsxutils import make_xlsx
from frappe.utils.pdf import get_pdf
from door_to_door.utils.common import get_logo, is_bulk_user
from datetime import datetime
from functools import lru_cache
import frappe


@frappe.whitelist()
def get_record(page_number=1, for_excel=False, for_pdf=False, **kwargs):
    filters = frappe.parse_json(kwargs or {})

    try:
        page_number = int(page_number)
    except:
        page_number = 1

    assessment_year = filters.get("ass_year") or get_fiscal_year(today(), as_dict=True)["name"]
    bulk_property_type = 1 if is_bulk_user() else None

    if for_pdf:
        return export_pdf(filters, assessment_year, bulk_property_type)
    elif for_excel:
        return export_excel(filters, assessment_year, bulk_property_type)

    return get_paginated_data(filters, assessment_year, bulk_property_type, page_number)


def build_query(filters, assessment_year, bulk_property_type, limit=None, offset=None, order_by=True):
    conditions = ["1=1"]
    params = []

    if filters.get("ulb"):
        conditions.append("c.ulb = %s")
        params.append(filters["ulb"])
    if filters.get("ward"):
        conditions.append("c.ward = %s")
        params.append(filters["ward"])
    if filters.get("property_type"):
        conditions.append("c.property_type = %s")
        params.append(filters["property_type"])
    if filters.get("d2d_id"):
        conditions.append("c.name = %s")
        params.append(filters["d2d_id"])
    if bulk_property_type is not None:
        conditions.append("c.bulk_property_type = %s")
        params.append(bulk_property_type)

    where_clause = " AND ".join(conditions)

    limit_clause = ""
    if limit:
        limit_clause = " LIMIT %s"
        params.append(limit)
        if offset:
            limit_clause += " OFFSET %s"
            params.append(offset)

    order_clause = "ORDER BY dm.current_amount DESC, c.ward" if order_by else ""

    query = f"""
        SELECT 
            c.ulb,
            c.name as d2d_id,

            CASE
                WHEN c.bulk_property_type = 0 AND c.firm_name != ''
                THEN CONCAT(c.firm_name, ' C/O ', c.applicant_name_in_english)
                ELSE c.applicant_name_in_english
            END AS consumer_name,

            dm.current_amount,
            dm.arrear_amount,
            (dm.current_amount + dm.arrear_amount) as total_due_amount,

            COALESCE(w.ward_name, c.ward) as ward,
            COALESCE(z.zone_name, c.zone) as zone,
            COALESCE(col.colony, c.colony) as colony,

            c.mobile_number,

            COALESCE(
                NULLIF(c.full_address, ''),
                CONCAT_WS(', ',
                    c.house_number_in_english,
                    COALESCE(col.colony, c.colony),
                    COALESCE(w.ward_name, c.ward),
                    COALESCE(z.zone_name, c.zone),
                    c.city,
                    c.postal_code
                )
            ) as address

        FROM `tabD2D Connection` c

        LEFT JOIN `tabWard` w ON w.name = c.ward
        LEFT JOIN `tabZone` z ON z.name = c.zone
        LEFT JOIN `tabColony` col ON col.name = c.colony

        INNER JOIN (
            SELECT 
                d2did,
                SUM(CASE WHEN ass_year = %s THEN amount ELSE 0 END) AS current_amount,
                SUM(CASE WHEN ass_year < %s THEN amount ELSE 0 END) AS arrear_amount
            FROM `tabD2D Demand Master`
            WHERE delete_demand = 0 AND clear = 0
            GROUP BY d2did
        ) dm ON dm.d2did = c.name

        WHERE {where_clause}
        AND (dm.current_amount + dm.arrear_amount) > 0

        {order_clause}
        {limit_clause}
    """

    final_params = [assessment_year, assessment_year] + params
    return query, final_params


def get_count(filters, assessment_year, bulk_property_type):
    conditions = ["1=1"]
    params = [assessment_year, assessment_year]

    if filters.get("ulb"):
        conditions.append("c.ulb = %s")
        params.append(filters["ulb"])
    if filters.get("ward"):
        conditions.append("c.ward = %s")
        params.append(filters["ward"])
    if filters.get("property_type"):
        conditions.append("c.property_type = %s")
        params.append(filters["property_type"])
    if filters.get("d2d_id"):
        conditions.append("c.name = %s")
        params.append(filters["d2d_id"])
    if bulk_property_type is not None:
        conditions.append("c.bulk_property_type = %s")
        params.append(bulk_property_type)

    where_clause = " AND ".join(conditions)

    query = f"""
        SELECT COUNT(*) FROM (
            SELECT c.name
            FROM `tabD2D Connection` c

            INNER JOIN (
                SELECT 
                    d2did,
                    SUM(CASE WHEN ass_year = %s THEN amount ELSE 0 END) AS current_amount,
                    SUM(CASE WHEN ass_year < %s THEN amount ELSE 0 END) AS arrear_amount
                FROM `tabD2D Demand Master`
                WHERE delete_demand = 0 AND clear = 0 
                GROUP BY d2did
            ) dm ON dm.d2did = c.name

            WHERE {where_clause}
            AND (dm.current_amount + dm.arrear_amount) > 0
        ) t
    """

    return frappe.db.sql(query, params)[0][0]




def get_paginated_data(filters, assessment_year, bulk_property_type, page_number):
    page_size = 40
    offset = (page_number - 1) * page_size

    total_count = get_count(filters,assessment_year, bulk_property_type)

    if total_count == 0:
        return {
            "data": [],
            "total_count": 0,
            "total_pages": 0,
            "current_page": page_number,
            "page_size": page_size
        }

    query, params = build_query(filters, assessment_year, bulk_property_type, page_size, offset)
    data = frappe.db.sql(query, params, as_dict=True)

    return {
        "data": data,
        "total_count": total_count,
        "total_pages": (total_count + page_size - 1) // page_size,
        "current_page": page_number,
        "page_size": page_size
    }


def export_pdf(filters, assessment_year, bulk_property_type):
    query, params = build_query(filters, assessment_year, bulk_property_type, limit=None)
    results = frappe.db.sql(query, params, as_dict=True)

    ulb_name = get_ulb_name_cached(filters.get("ulb"))

    html = frappe.render_template(
        "door_to_door/templates/pdf/d2d_defaulter_report.html",
        {
            "ulb": filters.get("ulb", ""),
            "ulb_name": ulb_name,
            "transactions": results,
            "assessment_year": assessment_year,
            "report_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "title": "collection_summary",
            "report_title": "Door To Door Defaulter Report",
            "logo_url": get_logo(),
            "total_records": len(results)
        },
    )

    pdf = get_pdf(html, {
        "orientation": "Landscape",
        "page-size": "A4",
        "margin-top": "5mm",
        "margin-right": "5mm",
        "margin-bottom": "5mm",
        "margin-left": "5mm",
    })

    frappe.local.response.filename = f"Defaulter_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
    frappe.local.response.filecontent = pdf
    frappe.local.response.type = "download"
    return frappe.local.response



def export_excel(filters, assessment_year, bulk_property_type):
    query, params = build_query(filters, assessment_year, bulk_property_type, limit=None)
    results = frappe.db.sql(query, params, as_dict=True)

    headers = [
        _("ULB Code"), _("D2D ID"), _("Consumer Name"),
        _("Current"), _("Arrear"), _("Total"),
        _("Ward"), _("Zone"), _("Colony"),
        _("Mobile"), _("Address")
    ]

    data = [[
        r["ulb"], r["d2d_id"], r["consumer_name"],
        r["current_amount"], r["arrear_amount"], r["total_due_amount"],
        r["ward"], r["zone"], r["colony"],
        r["mobile_number"], r["address"]
    ] for r in results]

    xlsx = make_xlsx([headers] + data, "Defaulter Report")

    frappe.local.response.filename = f"Defaulter_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    frappe.local.response.filecontent = xlsx.getvalue()
    frappe.local.response.type = "download"
    return frappe.local.response


@lru_cache(maxsize=128)
def get_ulb_name_cached(ulb):
    if not ulb:
        return ""
    return frappe.db.get_value("ULB", ulb, "ulb_name") or ""