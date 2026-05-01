import frappe
from frappe import _
from frappe.utils.dashboard import cache_source
from datetime import date

@frappe.whitelist()
@cache_source
def get(
    chart_name=None,
    chart=None,
    no_cache=None,
    filters=None,
    from_date=None,
    to_date=None,
    timespan=None,
    time_interval=None,
    heatmap_year=None,
):
    labels, datapoints = [], []
    filters = frappe.parse_json(filters)
    current_user = frappe.session.user
    user_doc = frappe.get_doc("User", current_user)
    role_names = [role.role for role in user_doc.roles]
    
    today = date.today()
    user_filters = []
    if today.month >= 4:
        fiscal_year_start = date(today.year, 4, 1) 
        fiscal_year_end = date(today.year + 1, 3, 31)  
    else:
        fiscal_year_start = date(today.year - 1, 4, 1)  
        fiscal_year_end = date(today.year, 3, 31) 


    tax_codes = ["CS", "PS", "CQ", "ON"]
    labels = ["Cash", "POS", "Cheque", "UPI"]
    
    raw_datapoints = []
    for tax_code in tax_codes:
        if "D2D Dashboard" in role_names:
            count = frappe.get_all(
                'D2D Credit Master',
                fields=['name', 'creation'],
                filters={"tax_code": tax_code} 
            )
            filtered_connections = [
                conn for conn in count
                if conn.get('creation') is not None and fiscal_year_start <= conn['creation'].date() <= fiscal_year_end
            ]
            count = len(filtered_connections)
            raw_datapoints.append(count)
        else:
            count = frappe.get_all(
                'D2D Credit Master',
                fields=['name', 'creation', 'owner'],
                filters={"tax_code": tax_code}
            )
            filtered_connections = [
                conn for conn in count
                if conn.get('creation') is not None
                and fiscal_year_start <= conn['creation'].date() <= fiscal_year_end
                and conn.get('owner') == frappe.session.user
            ]
            count = len(filtered_connections)
            raw_datapoints.append(count)
    return {
        "labels": labels,
        "datasets": [
            {
                "name": _("D2D Chart"),
                "values": raw_datapoints,  
                "colors": ["#14B8A6"]
            }
        ],
        "type": "Bar",
    }
