import frappe
from frappe.core.doctype.user_permission.user_permission import get_user_permissions
import math
from datetime import datetime, timedelta, date
import json
from frappe.query_builder import Order, Case
from frappe.query_builder.functions import Cast
from frappe import _
from enp_integration.sms import send_sms
from door_to_door.controllers.queries import mask_sensitive_data
from frappe.utils import (
  pdf, nowdate, formatdate,getdate, format_date,
  getdate, now_datetime, get_files_path,
    flt )
from frappe.utils.print_format import get_pdf
from erpnext.accounts.utils import get_fiscal_year

# def default_logged_in_user_permissions(user=frappe.session.user):
# 	user_permissions = get_user_permissions(user)

# 	# Extract ULB, Ward, and Zone from the user permissions
# 	permissions = {
# 		'ulb_list': [ulb_city_code.get('doc') for ulb_city_code in user_permissions.get('ULB', [])],
# 		'ward_list': [ward.get('doc') for ward in user_permissions.get('Ward', [])],
# 		'zone_list': [zone.get('doc') for zone in user_permissions.get('Zone', [])],
# 	}

# 	return permissions
import inspect

def settle_door_to_door_demand(d2d_id, ulb=None):
    """Create d2d demand documents based on calculated demands"""
    try:
        if check_settled_id(d2d_id):
            return True
        parent = inspect.stack()[1].function
        d2d_data = get_d2d_demand_and_credit(d2d_id)
        d2d_demand_settlement = frappe.new_doc("Door To Door Demand Settlement Log")
        d2d_demand_settlement.d2d_id = d2d_id
        d2d_demand_settlement.ulb_city_code= ulb
        d2d_demand_settlement.method_call= parent
        d2d_demand_settlement.update(d2d_data)
        d2d_demand_settlement.flags.ignore_permissions = True
        d2d_demand_settlement.save()
        frappe.db.set_value(
            "D2D Connection",
            d2d_id,
            "is_settled",
            1
        )
        frappe.db.commit()
        return True
    except Exception as e:
        d2d_log_error("settle_door_to_door_demand", frappe.get_traceback(), str(d2d_id))

def check_settled_id(d2d_id=None):
    already_Settled_id = frappe.db.exists(
        "D2D Connection",
        {
            "name": str(d2d_id),
            "is_settled": 1
        }
    )
    if already_Settled_id:
        return True
    
    return False

def settle_uncleared_d2d_demands(cashdesk,credit_doc=None):
    try:
        d2d_id = cashdesk.get("d2d_id")
        credit_amount = credit_doc.amount if credit_doc else 0

        if not d2d_id or credit_amount <= 0:
            return

        total_pending = frappe.db.sql("""
            SELECT IFNULL(SUM(amount), 0)
            FROM `tabD2D Demand Master`
            WHERE d2did=%s
                AND delete_demand=0
                AND clear=0
        """, (str(d2d_id),))[0][0]
        if total_pending > credit_amount:
            set_settlement_flag(d2d_id,0)
            settle_door_to_door_demand(d2d_id)
            return
        demands = frappe.db.get_all(
            "D2D Demand Master",
            filters={
                "d2did": str(d2d_id),
                "delete_demand": 0,
                "clear": 0
            },
            fields=["name"],
        )

        for d in demands:
            frappe.db.set_value(
                "D2D Demand Master",
                d.name,
                {
                    "clear": 1,
                    "clearing_date": cashdesk.get("posting_date")
                }
            )
            frappe.db.commit()
    except Exception as e:
        d2d_log_error("settle_uncleared_d2d_demands", frappe.get_traceback(), str(d2d_id))

def set_settlement_flag(d2d_id, flag_value=0):
    frappe.db.set_value(
                "D2D Connection",
                d2d_id,
                "is_settled",
                flag_value
            )
    frappe.db.commit()  
    return


def get_d2d_demand_and_credit(d2d_id):
    try:
        # Fetch demands from the database
        demands = fetch_demands(d2d_id)
        total_collection = get_credit_amount(d2d_id)

        return {
            "total_demand_amount": 0,
            "total_collection": total_collection,
            "d2d_demands": frappe.as_json(demands),
        }
    except Exception as e:
        d2d_log_error("get_d2d_demand_and_credit",frappe.get_traceback(),d2d_id)

# --------------------------------------------code by pranjal july 7 =============================================

def get_logo():
    logo_url = frappe.db.get_value("Website Settings", "Website Settings", "app_logo")
    if not logo_url:
        frappe.throw(_("App Logo Not Defined in Website Settings"))

    return logo_url


def get_formatted_address_from_d2d_id(d2d_doc):
    try:
        fields = [
            "house_number_in_english", "localityin_english", "postal_code", 
            "ward", "zone", "city", "colony",
        ]
        conn = frappe.get_cached_doc("D2D Connection", d2d_doc, fields=fields)
        ward_name = frappe.get_value("Ward", conn.get("ward"), "ward_name") or ""
        zone_name = frappe.get_value("Zone", conn.get("zone"), "zone_name") or ""
        colony_name = frappe.get_value("Colony", conn.get("colony"), "colony") or ""

        address_parts = [
            conn.get("house_number_in_english", ""),
            colony_name,
            ward_name,
            zone_name,
            conn.get("city", ""),
            conn.get("postal_code", "")
        ]
        return ', '.join(filter(None, address_parts))
    
    except frappe.DoesNotExistError:
        return ""




# --------------------------------------------code by pranjal july 7 =============================================

def get_credit_amount(d2d_id):
    query = """
		SELECT SUM(amount)
		FROM `tabD2D Credit Master`
		WHERE d2did = %s
            AND delete_credit = 0
            AND amount > 0
            AND is_reverse = 0
	"""
    result = frappe.db.sql(query, (str(d2d_id),))
    return result[0][0] if result and result[0][0] else 0

def fetch_demands(d2d_id):
    from erpnext.accounts.utils import get_fiscal_year
    current_fy = get_fiscal_year().name
    sql = """SELECT
            wd.amount,
            wd.name,
            wd.due_date,
            wd.posting_date,
            wd.fees_type,
            wd.ass_year,
            fy.year_start_date
        FROM
            `tabD2D Demand Master` wd
        INNER JOIN
            `tabFiscal Year` fy
            ON wd.ass_year = fy.name
        WHERE
            wd.d2did = %(d2d_id)s
            AND wd.delete_demand = 0
        ORDER BY
            CASE
                WHEN wd.fees_type = 'PENALTY' AND fy.name < %(current_fy)s THEN 1
                WHEN wd.fees_type = 'PENALTY' AND fy.name = %(current_fy)s THEN 2
                WHEN wd.fees_type = 'FEES'   AND fy.name < %(current_fy)s THEN 3
                WHEN wd.fees_type = 'FEES'   AND fy.name = %(current_fy)s THEN 4
                ELSE 5
            END,

            fy.year_start_date,

            wd.posting_date;
        """
    results = frappe.db.sql(sql,{
        "d2d_id": str(d2d_id),
        "current_fy": current_fy
    },
    as_dict=True)
    return results


@frappe.whitelist()
def d2d_log_error(method=None, error=None, d2d_id=None, error_type= "Method"):
	"""Log error to Property Error Log"""

	d2d_log_error = frappe.get_doc(
		doctype="Door To Door Error Log",
		error=error,
		method=method,
		d2d_id=d2d_id,
		error_type=error_type
	)

	d2d_log_error.flags.ignore_permissions = True
	d2d_log_error.insert()

@frappe.whitelist()
def send_sms_template_d2d(mobile_number,sms_content,sms_template_id,error_log):
        try:
            if mobile_number:
                return send_sms(mobile_number, sms_content, sms_template_id)
        except Exception:
            d2d_log_error(f"{error_log}",frappe.get_traceback())


@frappe.whitelist()
def fetch_connection_details(d2d_connection_id):
    d2d_connection_doc = frappe.get_doc('D2D Connection', d2d_connection_id)
    colony_name = frappe.db.get_value("Colony", d2d_connection_doc.get('colony'), "colony") or ""
    ward_name = frappe.db.get_value("Ward", d2d_connection_doc.get('ward'), "ward_name") or ""
    zone_name = frappe.db.get_value("Zone", d2d_connection_doc.get('zone'), "zone_name") or ""
    ulb_name = frappe.db.get_value("ULB", d2d_connection_doc.get('ulb'), "concatenation_name") or ""
    rate_zone_name = frappe.db.get_value("Rate Zone", d2d_connection_doc.get('rate_zone'), "rate_zone_name") or ""

    connection_details = {
        "d2d_id": d2d_connection_doc.name,
        "old_door_to_door_id": d2d_connection_doc.old_door_to_door_id,
        "property_id":d2d_connection_doc.property_id,
        "old_property_id": d2d_connection_doc.old_property_id,
        "property_type": d2d_connection_doc.property_type,
        "rate_zone_name": rate_zone_name,
        "connection_type": d2d_connection_doc.connection_type,
        "usage_factor_qualityin_tonkg": d2d_connection_doc.usage_factor_quantity,
        "usage_factor": d2d_connection_doc.usage_factor,
        "rate": d2d_connection_doc.rate,
        "address_details": {
            "ulb": ulb_name,
            "ulb_code":d2d_connection_doc.ulb,
            "connection_address": {
                "ward": ward_name,
                "zone": zone_name,
                "house_number": d2d_connection_doc.house_number_in_english,
                "locality": d2d_connection_doc.localityin_english,
                "colony": colony_name,
                "city": d2d_connection_doc.city,
                "postal_code": d2d_connection_doc.postal_code,
            },
            "correspondence_address": {
                "c_ward": ward_name,
                "c_zone": zone_name,
                "c_house_number": d2d_connection_doc.corresondence_house_no,
                "c_locality": d2d_connection_doc.corresondence_locality,
                "c_colony": colony_name,
                "c_city": d2d_connection_doc.corresondence_city,
                "c_postal_code": d2d_connection_doc.corresondence_postal_code,
            }
        },
        "details_of_applicant": {
            "owner_name": d2d_connection_doc.applicant_name_in_english,
            "email": d2d_connection_doc.email_id,
            "mobile": d2d_connection_doc.mobile_number,
            "samagra_id": mask_sensitive_data(d2d_connection_doc.samagra_id),
            "aadhar_no": mask_sensitive_data(d2d_connection_doc.aadhaar_number),
            "father_name": d2d_connection_doc.fathershusband_name_in_english,
        }
    }
    return connection_details

@frappe.whitelist()
def download_monthly_ledger(d2d_id=None,section=None,lang=None):
    try:
        if not all([d2d_id, lang]):
            d2d_log_error("download_monthly_ledger", "Missing required parameters: d2d_id and lang are required", d2d_id)
            return

        if lang not in ['en', 'hi']:
            d2d_log_error("download_monthly_ledger", f"Invalid language specified: {lang}", d2d_id)
            return

        frappe.local.lang = lang

        d2d_doc = frappe.get_doc("D2D Connection", d2d_id)
        if not d2d_doc:
            d2d_log_error("download_monthly_ledger", f"No D2D Connection found for ID {d2d_id}", d2d_id)
            return
        ulb = frappe.get_doc("ULB", d2d_doc.ulb)
        D2D_property = frappe.get_value("D2D Property Type", d2d_doc.property_type)

        ulb_name = frappe.db.get_value("ULB", ulb.name, "ulb_name") or " "
        colony_name = frappe.db.get_value("Colony", d2d_doc.colony, "colony") or ""
        ward_name = frappe.db.get_value("Ward", d2d_doc.ward, "ward_name") or ""

        # address = get_formatted_address_from_d2d_id(d2d_id)
        address = d2d_doc.full_address or get_formatted_address_from_d2d_id(d2d_id)
        summary_data = get_summary_data_monthly(d2d_id)
        if not summary_data:
            d2d_log_error("download_monthly_ledger", f"No ledger data found for D2D ID {d2d_id}", d2d_id)
            return
        total_demand = summary_data.get("meta").get("total_debit", 0)
        total_credit = summary_data.get("meta").get("total_credit", 0)
        total_balance = summary_data.get("meta", {}).get("closing_balance", 0)

        logo_url = frappe.db.get_value("Website Settings", "Website Settings", "app_logo")

        context = {
            "prop_type": D2D_property,
            "ulb_name": ulb_name,
            "doc": d2d_doc,
            "summary_data": summary_data.get("data", {}),
            "address1": address or "",
            "colony_name": colony_name,
            "ward_name": ward_name,
            "total_demand": total_demand,
            "total_credit": total_credit,
            "total_balance": total_balance,
            "nowdate": format_date(getdate()),
            "lang": lang,
            "logo_url": logo_url,
        }
        template_path = "door_to_door/templates/pdf/monthly_ledger.html"
        html = frappe.render_template(template_path, context)

        options = {
            "margin-left": "5mm",
            "margin-right": "5mm",
            "page-size": "A4",
            "orientation": "Portrait",
        }

        pdf_content = get_pdf(html, options)
        filename = f"monthly_ledger_{d2d_doc.name}_{frappe.local.lang}.pdf"
        frappe.local.response.update({
            "filename": filename,
            "filecontent": pdf_content,
            "type": "download",
            "content_type": "application/pdf",
        })

    except Exception as e:
        d2d_log_error("download_monthly_ledger", frappe.get_traceback(), d2d_id)

def get_summary_data_monthly(d2d_id):
    try:
        
        # --- Fetch demand (debit) data ---
        demand_data = frappe.db.sql(
            """
            SELECT
                fees_type,
                posting_date as posting_date,
                ass_year,
                COALESCE(SUM(amount), 0) AS debit,
                remark
            FROM `tabD2D Demand Master`
            WHERE d2did = %s AND delete_demand = 0
            GROUP BY fees_type, posting_date, ass_year, remark
            ORDER BY ass_year ASC,posting_date ASC;
            """,
            (str(d2d_id),),
            as_dict=True
        )

        # --- Fetch credit data ---
        credit_data = frappe.db.sql(
            """
            SELECT
                "Credit" AS fees_type,
                COALESCE(posting_date, receipt_date) AS posting_date,
                year_ass AS ass_year,
                amount AS credit,
                remark
            FROM `tabD2D Credit Master`
            WHERE d2did = %s 
                AND is_reverse = 0 
                AND delete_credit = 0
            
            ORDER BY ass_year,posting_date ASC;  
            """,
            (str(d2d_id),),
            as_dict=True
        )

        # --- Build unified rows (timeline) ---
        rows = []

        # Add debits
        for d in demand_data:
            rows.append({
                "tax_type": d.get("fees_type"),
                "billing_date": getdate(d.get("posting_date")),
                "debit_amt": flt(d.get("debit", 0)),
                "credit_amt": 0.0,
                "remark": d.get("remark") or "",
                "ass_year": d.get("ass_year") or ""
            })

        # Add credits
        for c in credit_data:
            rows.append({
                "tax_type": c.get("fees_type"),
                "billing_date": getdate(c.get("posting_date")),
                "debit_amt": 0.0,
                "credit_amt": flt(c.get("credit", 0)),
                "remark": c.get("remark") or "",
                "ass_year": c.get("ass_year") or ""
            })

        # Sort by date, then by tax type to keep output stable    
        rows.sort(
            key=lambda r: (
                r["ass_year"] or "",
                r["billing_date"] or getdate("1900-01-01")
            )
        )
        
        # --- Compute running balance ---
        running_balance = 0.0
        for r in rows:
            running_balance += flt(r["debit_amt"]) - flt(r["credit_amt"])
            r["balance"] = running_balance
            # Format date for the report (e.g., 01-06-2018)
            r["billing_date_formatted"] = formatdate(r["billing_date"], "dd-mm-yyyy")
        
        # --- Final shape for report/print format ---
        columns = [
            {"label": "Year", "fieldname": "year", "fieldtype": "Data", "width": 150},
            {"label": "Tax Type", "fieldname": "tax_type", "fieldtype": "Data", "width": 150},
            {"label": "Billing Date", "fieldname": "billing_date_formatted", "fieldtype": "Data", "width": 120},
            {"label": "Debit Amt", "fieldname": "debit_amt", "fieldtype": "Currency", "width": 120},
            {"label": "Credit Amt", "fieldname": "credit_amt", "fieldtype": "Currency", "width": 120},
            {"label": "Balance", "fieldname": "balance", "fieldtype": "Currency", "width": 120},
            {"label": "Remark", "fieldname": "remark", "fieldtype": "Small Text", "width": 200},
        ]

        data = [{
            "year": r["ass_year"],
            "tax_type": r["tax_type"],
            "billing_date_formatted": r["billing_date_formatted"],
            "debit_amt": flt(r["debit_amt"]),
            "credit_amt": flt(r["credit_amt"]),
            "balance": flt(r["balance"]),
            "remark": r["remark"],
        } for r in rows]

        meta = {
            "d2d_id": str(d2d_id),
            "total_debit": sum(flt(r["debit_amt"]) for r in rows),
            "total_credit": sum(flt(r["credit_amt"]) for r in rows),
            "closing_balance": running_balance
        }

        return {
            "columns": columns,
            "data": data,
            "meta": meta
        }


    except Exception as e:
        print("Error in get_summary_data_monthly:", str(e))
        d2d_log_error("get_summary_data_monthly", frappe.get_traceback(), d2d_id)
        return []
    
@frappe.whitelist()
def trade_owner_mobile_number(trade_id):
    try:
        trade_data = frappe.get_all(
            'Trade License Master',
            filters={'name': trade_id},
            fields=['name', 'owner_name', 'mobile']
        )
        return trade_data[0].get("mobile")
    except Exception as e:
        d2d_log_error("trade_owner_mobile_number", frappe.get_traceback())

from frappe.utils import nowdate, now

def get_penalty_config(ulb=None):
    today = nowdate()

    result = frappe.db.sql(
        """
        SELECT c.*
        FROM `tabDoor to Door Cheque Bounce Config` c
        INNER JOIN `tabD2D Ulb wise charges config` p
            ON c.parent = p.name
        WHERE p.ulb = %s
          AND %s BETWEEN c.from_date AND c.to_date
          AND c.parenttype = 'D2D Ulb wise charges config'
          AND c.parentfield = 'door_to_door_cheque_bounce_config'
        ORDER BY c.from_date DESC
        LIMIT 1
        """,
        (ulb, today),
        as_dict=True
    )

    return result[0] if result else None

def calculate_penalty_amount(penalty_config, amount):
    if not penalty_config or not amount:
        return 0.0

    fees_rate = flt(penalty_config.get("fees_rate"))
    fees_percentage = flt(penalty_config.get("fees_percentage"))

    percentage_amount = (fees_percentage * flt(amount)) / 100

    return max(fees_rate, percentage_amount)

@frappe.whitelist()
def create_demand_entry(d2d_connection, ulb, amount, month=None, year=None, reference_document_type=None, ref_no=None, demand_type=None,remarks=None):
    try:
        demand_entry = {
            'doctype': 'D2D Demand Master',
            'd2did': d2d_connection.get("name"),
            'oldid' : d2d_connection.get("old_door_to_door_id"),
            'ulb': ulb,
            'ass_year': get_fiscal_year().get("name"),
            'amount': amount,
            'reference_document_type': reference_document_type,
            'ref_no':ref_no,
            'system_generated': 1,
            'zone': d2d_connection.get("zone"),
            'ward': d2d_connection.get("ward"),
            'remark': remarks,
            'fees_type': demand_type,
            'posting_date':now(),
            "clearing_time": None,
            "reversed_time": None,
        }
        if year:
            demand_entry['bill_year'] = year
        if month:
            demand_entry['zmonth'] = month
        try:
            new_demand = frappe.get_doc(demand_entry)
            new_demand.insert()
            frappe.db.commit()
        except Exception as e:
            frappe.log_error(message=str(e), title="Error Creating Demand Entry")
    except Exception as e:
        d2d_log_error("create_demand_entry", frappe.get_traceback(), d2d_connection.get("name"))


@frappe.whitelist()
def is_bulk_user():
    user = frappe.session.user
    roles = set(frappe.get_roles(user))

    return (
        "D2D Bulk User" in roles
        and "Administrator" not in roles
        and "System Manager" not in roles
    )

def get_consumer_name(d2d_id):
    name = frappe.db.get_value(
        "D2D Connection",
        {"name": d2d_id},
        "applicant_name_in_english"
    )   
    return name


