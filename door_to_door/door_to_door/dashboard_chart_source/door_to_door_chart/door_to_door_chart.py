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

    if "D2D Dashboard" in role_names:
        user_filters = None
        all_connections = frappe.get_all('D2D Connection', fields=['name', 'creation', 'freeze_connection'])
        total_connections_count = 0
        freeze_connections_count = 0
        for conn in all_connections:
            if conn.get('creation') is not None:
                if fiscal_year_start <= conn['creation'].date() <= fiscal_year_end:
                    total_connections_count += 1 
                    if conn.get('freeze_connection') == 1:
                        freeze_connections_count += 1 


        total_noc_count = frappe.get_all('Door to Door Apply for NOC', fields=['name', 'creation','owner'])
        filtered_connections = [
            conn for conn in total_noc_count
            if conn.get('creation') is not None  
            and fiscal_year_start <= conn['creation'].date() <= fiscal_year_end  
        ]
        total_noc_count = len(filtered_connections)
    else:

        user_filters.append(["owner", "=", current_user])
        all_connections = frappe.get_all('D2D Connection', fields=['name', 'creation', 'owner', 'freeze_connection'])
        total_connections_count = 0
        freeze_connections_count = 0
        for conn in all_connections:
            if conn.get('creation') is not None and conn.get('owner') is not None:
                if fiscal_year_start <= conn['creation'].date() <= fiscal_year_end and conn['owner'] == frappe.session.user:
                    total_connections_count += 1  
                    if conn.get('freeze_connection') == 1:
                        freeze_connections_count += 1  

        total_noc_count = frappe.get_all('Door to Door Apply for NOC', fields=['name', 'creation','owner'])
        filtered_connections = [
            conn for conn in total_noc_count
            if conn.get('creation') is not None  
            and conn.get('owner') is not None
            and fiscal_year_start <= conn['creation'].date() <= fiscal_year_end  
            and conn['owner'] == frappe.session.user
        ]
        total_noc_count = len(filtered_connections)

    if freeze_connections_count is None:
        freeze_connections_count = 0
    if total_connections_count is None:
        total_connections_count = 0
    if total_noc_count is None:
        total_noc_count = 0

    labels = [_("New Connection"), _("Disconnection"), _("NOC")]
    
    total_count = total_connections_count + freeze_connections_count + total_noc_count

    if total_count == 0:
        total_count = 1 

    raw_datapoints = [
        total_connections_count,
        freeze_connections_count,
        total_noc_count
    ]

    min_threshold = 1
    if raw_datapoints[0] < min_threshold:
        raw_datapoints[0] = min_threshold
    if raw_datapoints[1] < min_threshold:
        raw_datapoints[1] = min_threshold
    if raw_datapoints[2] < min_threshold:
        raw_datapoints[2] = min_threshold

    return {
        "labels": labels,
        "datasets": [
            {
                "name": _("D2D Chart"),
                "values": raw_datapoints,  
                "colors": ["#14B8A6", "#164897", "#F59E0B"], 
            }
        ],
        "type": "donut",
    }
