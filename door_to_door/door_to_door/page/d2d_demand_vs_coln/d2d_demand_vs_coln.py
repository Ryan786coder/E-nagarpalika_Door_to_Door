import frappe
from frappe import _
from frappe.utils import today
from frappe.utils.xlsxutils import make_xlsx
from frappe.utils.pdf import get_pdf
from erpnext.accounts.utils import get_fiscal_year
from datetime import datetime

from door_to_door.utils.common import get_logo


# ----------------------------------------
# MAIN API
# ----------------------------------------
@frappe.whitelist()
def get_record(for_excel=False, for_pdf=False, **kwargs):
    filters = frappe.parse_json(kwargs or {})

    assessment_year = (
        filters.get("ass_year")
        or get_fiscal_year(today(), as_dict=True)["name"]
    )

    ulb = filters.get("ulb")
    ward = filters.get("ward")

    if not ulb or not assessment_year:
        frappe.throw(_("ULB and Assessment Year are required"))

    results = get_collection_data(ulb, assessment_year, ward)

    if not results:
        frappe.msgprint(_("No data found"))
        return []

    # Maintain compatibility with existing structure
    for r in results:
        r["total_connection"] = r["total_consumers"]
        r["current_year_demand"] = r["current_year_demand"]
        r["arrear_demand"] = r["arrear_demand"]
        r["demand"] = r["total_demand"]
        r["current_year_collection"] = r["current_year_collection"]
        r["arrear_collection"] = r["arrear_collection"]
        r["collection"] = r["total_collection"]
        r["collection_percentage"] = r["collection_efficiency"]

    if for_excel:
        return generate_excel(
            results,
            "D2D Demand VS Collection Report",
            "collection_summary",
            assessment_year,
            ulb
        )

    if for_pdf:
        return generate_pdf(
            results,
            assessment_year,
            ulb,
            "D2D Demand VS Collection Report",
            "collection_summary",
        )

    return results


# ----------------------------------------
# CORE QUERY (FAST)
# ----------------------------------------
def get_collection_data(ulb, assessment_year, ward=None):
    filters = {
        "ulb": ulb,
        "assessment_year": assessment_year
    }

    ward_condition = ""
    if ward:
        ward_condition = "AND dc.ward = %(ward)s"
        filters["ward"] = ward

    query = f"""
        WITH demand AS (
            SELECT 
                dc.ward,
                COALESCE(w.ward_name, dc.ward) AS ward_name,

                COUNT(DISTINCT dm.d2did) AS total_consumers,

                SUM(dm.amount) AS total_demand,
                SUM(CASE 
                    WHEN dm.ass_year = %(assessment_year)s 
                    THEN dm.amount ELSE 0 END) AS current_year_demand

            FROM `tabD2D Demand Master` dm
            JOIN `tabD2D Connection` dc ON dm.d2did = dc.name
            LEFT JOIN `tabWard` w ON dc.ward = w.name

            WHERE dm.ulb = %(ulb)s
            AND dm.ass_year <= %(assessment_year)s
            AND dm.delete_demand = 0
            {ward_condition}

            GROUP BY dc.ward
        ),

        collection AS (
            SELECT 
                dc.ward,

                SUM(cm.amount) AS total_collection,
                SUM(CASE 
                    WHEN cm.year_ass = %(assessment_year)s 
                    THEN cm.amount ELSE 0 END) AS current_year_collection

            FROM `tabD2D Credit Master` cm
            JOIN `tabD2D Connection` dc ON cm.d2did = dc.name

            WHERE cm.ulb = %(ulb)s
            AND cm.year_ass <= %(assessment_year)s
            AND cm.delete_credit = 0
            AND cm.is_reverse = 0
            {ward_condition}

            GROUP BY dc.ward
        )

        SELECT 
            d.ward,
            d.ward_name,
            d.total_consumers,

            COALESCE(d.total_demand, 0) AS total_demand,
            COALESCE(d.current_year_demand, 0) AS current_year_demand,

            COALESCE(c.total_collection, 0) AS total_collection,
            COALESCE(c.current_year_collection, 0) AS current_year_collection

        FROM demand d
        LEFT JOIN collection c ON d.ward = c.ward

        ORDER BY d.ward
    """
    data = frappe.db.sql(query, filters, as_dict=True)

    # Post-processing
    for d in data:
        d["arrear_demand"] = d["total_demand"] - d["current_year_demand"]
        d["arrear_collection"] = d["total_collection"] - d["current_year_collection"]

        d["collection_efficiency"] = (
            (d["total_collection"] / d["total_demand"]) * 100
            if d["total_demand"] else 0
        )

    return data


# ----------------------------------------
# TOTAL CALCULATION
# ----------------------------------------
def calculate_totals(results):
    totals = {
        "connections": 0,
        "curr_demand": 0,
        "arr_demand": 0,
        "demand": 0,
        "curr_collection": 0,
        "arr_collection": 0,
        "collection": 0,
    }

    for r in results:
        totals["connections"] += r.get("total_connection", 0)
        totals["curr_demand"] += r.get("current_year_demand", 0)
        totals["arr_demand"] += r.get("arrear_demand", 0)
        totals["demand"] += r.get("demand", 0)
        totals["curr_collection"] += r.get("current_year_collection", 0)
        totals["arr_collection"] += r.get("arrear_collection", 0)
        totals["collection"] += r.get("collection", 0)

    totals["percentage"] = (
        (totals["collection"] / totals["demand"]) * 100
        if totals["demand"] else 0
    )

    return totals


# ----------------------------------------
# EXCEL EXPORT
# ----------------------------------------
def generate_excel(results, report_title, type_of_report, assessment_year, ulb):
    data = []

    ulb_name = frappe.db.get_value("ULB", ulb, "ulb_name") or ulb
    totals = calculate_totals(results)

    # Title
    data.append([f"{ulb_name} - Demand Vs Collection Report ({assessment_year})"])
    data.append([])

    headers = [
        _("Ward No."),
        _("Ward Name"),
        _("Total D2D Connection"),
        _("Current Year Demand"),
        _("Arrear Demand"),
        _("Total Demand"),
        _("Current Year Collection"),
        _("Arrear Collection"),
        _("Total Collection"),
        _("Percentage"),
    ]
    data.append(headers)

    for r in results:
        data.append([
            r.get("ward"),
            r.get("ward_name"),
            r.get("total_connection"),
            r.get("current_year_demand"),
            r.get("arrear_demand"),
            r.get("demand"),
            r.get("current_year_collection"),
            r.get("arrear_collection"),
            r.get("collection"),
            round(r.get("collection_percentage", 0), 2),
        ])

    data.append([
        "Total",
        "",
        totals["connections"],
        totals["curr_demand"],
        totals["arr_demand"],
        totals["demand"],
        totals["curr_collection"],
        totals["arr_collection"],
        totals["collection"],
        round(totals["percentage"], 2),
    ])

    xlsx = make_xlsx(data, report_title)

    frappe.local.response.filename = f"DemandVsCollection_{ulb_name}_{assessment_year}.xlsx"
    frappe.local.response.filecontent = xlsx.getvalue()
    frappe.local.response.type = "download"

    return frappe.local.response


# ----------------------------------------
# PDF EXPORT
# ----------------------------------------
def generate_pdf(results, assessment_year, ulb, report_title, title):
    ulb_name = frappe.db.get_value("ULB", ulb, "ulb_name") or ulb
    totals = calculate_totals(results)

    html = frappe.render_template(
        "door_to_door/templates/pdf/d2d_demand_vs_collection.html",
        {
            "transactions": results,
            "report_time": datetime.now(),
            "assessment_year": assessment_year,
            "title": title,
            "report_title": report_title,
            "logo_url": get_logo(),
            "ulb": ulb,
            "ulb_name": ulb_name,
            "total_connections": totals["connections"],
            "total_demand": totals["demand"],
            "total_collection": totals["collection"],
            "total_outstanding": totals["demand"] - totals["collection"],
            "overall_percentage": round(totals["percentage"], 2),
        },
    )

    pdf = get_pdf(html, {"orientation": "Landscape"})

    frappe.local.response.filename = f"{report_title}_{ulb_name}_{assessment_year}.pdf"
    frappe.local.response.filecontent = pdf
    frappe.local.response.type = "download"

    return frappe.local.response