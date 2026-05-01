import frappe
import json
from frappe import _
from frappe.utils.pdf import get_pdf
from frappe.utils import getdate, format_date, nowdate
from door_to_door.utils.common import get_formatted_address_from_d2d_id, d2d_log_error, get_logo

@frappe.whitelist()
def get_all_cash_desk_entries(filters=None, start=0, page_length=20):
    try:
        filters = json.loads(filters) if isinstance(filters, str) else (filters or {})
        start = int(start) if start else 0
        page_length = int(page_length) if page_length else 20
        
        # Limit page_length to prevent excessive data loading
        page_length = min(page_length, 100)

        if not filters.get('ulb'):
            return {'connections': [], 'total_count': 0, 'error': 'ULB is required'}

        # Build filters for D2D Bill doctype
        bill_filters = {}
        if filters.get('ulb'):
            bill_filters['ulb'] = filters['ulb']
        if filters.get('fiscal_year'):
            bill_filters['assessment_year'] = filters['fiscal_year']
        if filters.get('mobile_number'):
            bill_filters['mobile_number'] = filters['mobile_number']
        if filters.get('door_to_door_id'):
            bill_filters['d2d_id'] = filters['door_to_door_id']
            
        if filters.get('ward'):
            ward_name = frappe.db.get_value("Ward", filters['ward'], "ward_name")
            if ward_name:
                bill_filters['ward'] = ward_name

        if filters.get('zone'):
            zone_name = frappe.db.get_value("Zone", filters['zone'], "zone_name")
            if zone_name:
                bill_filters['zone'] = zone_name
                
                
        user_roles = frappe.get_roles()

        bulk_d2d_ids = None

        if "D2D Bulk User" in user_roles:
            bulk_d2d_ids = frappe.db.sql("""
                SELECT name FROM `tabD2D Connection`
                WHERE bulk_property_type = 1
            """, pluck=True)

            if not bulk_d2d_ids:
                return {'connections': [], 'total_count': 0}

            bill_filters["d2d_id"] = ["in", bulk_d2d_ids]

        # Get total count first (separate query for performance)
        total_count = frappe.db.count("D2D Bill", filters=bill_filters)

        if total_count == 0:
            return {'connections': [], 'total_count': 0}

        # Get D2D Bills with all required fields
        d2d_bill_entries = frappe.get_list(
            "D2D Bill",
            filters=bill_filters,
            fields=[
                "name", "d2d_id", "ulb", "month", "assessment_year", "bill_date", "due_date",
                "consumer_name", "mobile_number", "aadhar_number", "property_type", "rate_zone",
                "rate_type", "usage_factor", "colony", "ward", "zone", "connection_date",
                "address", "billing_type", "active", "reversed", "creation", "modified"
            ],
            start=start,
            page_length=page_length,
            order_by="creation desc"
        )

        if not d2d_bill_entries:
            return {'connections': [], 'total_count': total_count}

        # Batch fetch ward and zone names to avoid N+1 queries
        ward_ids = [entry.get('ward') for entry in d2d_bill_entries if entry.get('ward')]
        zone_ids = [entry.get('zone') for entry in d2d_bill_entries if entry.get('zone')]
        
        ward_names = {}
        zone_names = {}
        
        if ward_ids:
            ward_data = frappe.get_all("Ward", filters={"name": ["in", ward_ids]}, fields=["name", "ward_name"])
            ward_names = {w["name"]: w["ward_name"] for w in ward_data}
        
        if zone_ids:
            zone_data = frappe.get_all("Zone", filters={"name": ["in", zone_ids]}, fields=["name", "zone_name"])
            zone_names = {z["name"]: z["zone_name"] for z in zone_data}

        # Process each bill entry
        filtered_entries = []
        for entry in d2d_bill_entries:
            # Set connection_name to d2d_id for consistency with frontend
            entry['d2did'] = entry.get('d2d_id', '')

            # Add fiscal_year from filters
            entry['fiscal_year'] = filters.get('fiscal_year', '')

            # Format dates
            if entry.get('creation'):
                entry['creation'] = format_date(entry['creation'], "dd-MM-yyyy")
            if entry.get('bill_date'):
                entry['bill_date'] = format_date(entry['bill_date'], "dd-MM-yyyy")
            if entry.get('due_date'):
                entry['due_date'] = format_date(entry['due_date'], "dd-MM-yyyy")

            # Use pre-fetched ward and zone names
            if entry.get('ward') and entry['ward'] in ward_names:
                entry['ward'] = ward_names[entry['ward']]
            if entry.get('zone') and entry['zone'] in zone_names:
                entry['zone'] = zone_names[entry['zone']]

            # Get address from D2D ID if not available in bill (only if needed)
            if not entry.get('address') and entry.get('d2d_id'):
                try:
                    entry['address'] = get_formatted_address_from_d2d_id(entry.get('d2d_id')) or "Address not available"
                except Exception:
                    entry['address'] = "Address not available"

            # Calculate amount from D2D Demand Master data
            if entry.get('d2d_id') and entry.get('ulb'):
                try:
                    d2d_connection_data = frappe.db.get_value("D2D Connection",entry.get("d2d_id"),["trade_id", "property_id"],as_dict=True)
                    entry["trade_id"] = d2d_connection_data.trade_id if d2d_connection_data else ""
                    entry["property_id"] = d2d_connection_data.property_id if d2d_connection_data else ""

                    demand_data = get_demand_master_data(entry.get('d2d_id'), entry.get('ulb'), filters.get('fiscal_year'))
                    entry['amount'] = demand_data.get('amount', 0)
                    # Add additional amount details for potential future use
                    entry['fees_amount'] = demand_data.get('fees_amount', 0)
                    entry['penalty'] = demand_data.get('penalty', 0)
                    entry['fees_amount_arrear'] = demand_data.get('fees_amount_arrear', 0)
                    entry['penalty_arrear'] = demand_data.get('penalty_arrear', 0)
                    entry['total_current_amount'] = demand_data.get('total_current_amount', 0)
                    entry['total_current_amount_arrear'] = demand_data.get('total_current_amount_arrear', 0)
                except Exception:
                    entry['amount'] = 0
            else:
                entry['amount'] = 0

            filtered_entries.append(entry)

        return {
            'total_count': total_count,
            'connections': filtered_entries
        }

    except Exception as e:
        d2d_log_error("get_cash_desk_entries_error", frappe.get_traceback(), d2d_id=None)
        return {
            'connections': [],
            'total_count': 0,
            'error': f"Failed to fetch cash desk entries: {str(e)}"
        }


@frappe.whitelist()
def download_custom_pdf(doc=None, section=None, lang=None):
    try:
        if not all([doc, section, lang]):
            frappe.throw("Missing required parameters")

        if section not in ['173', '174']:
            frappe.throw("Invalid section specified")

        if lang not in ['en', 'hi']:
            frappe.throw("Invalid language specified")

        frappe.local.lang = lang

        if isinstance(doc, str):
            doc = json.loads(doc)

        if not isinstance(doc, dict) or not doc.get('name'):
            frappe.throw("Invalid document data")

        # Get the D2D Bill document (corrected DocType)
        bill_doc = frappe.get_doc("D2D Bill", doc.get('name'))
        if not bill_doc:
            frappe.throw(f"D2D Bill with name {doc.get('name')} not found")

        # Log duplicate download attempt if bill exists
        d2d_log_error("duplicate_bill_download_attempt", f"Bill {doc.get('name')} has been downloaded.", d2d_id=doc.get('name'))

        template_path = {
            '173': "door_to_door/templates/pdf/ddm_bill_flat_173.html",
            '174': "door_to_door/templates/pdf/ddm_bill_flat_174.html"
        }.get(section) or frappe.throw("Invalid section")

        # Use the doc data directly as it already contains calculated fields
        context = {
            "doc": doc,
            "logo_url": get_logo(),
            "nowdate": format_date(getdate()),
            "lang": lang
        }

        html = frappe.render_template(template_path, context, is_path=True)
        pdf_content = get_pdf(html)

        frappe.local.response.filename = f"bill_{doc.get('name')}.pdf"
        frappe.local.response.filecontent = pdf_content
        frappe.local.response.type = "download"
        frappe.local.response["Content-Type"] = "application/pdf"
        frappe.local.response["Content-Disposition"] = f"attachment; filename=bill_{doc.get('name')}.pdf"

    except Exception as e:
        d2d_log_error("pdf_download_error", frappe.get_traceback(), d2d_id=doc.get('name') if doc else None)
        frappe.throw(f"Failed to generate PDF: {str(e)}")



def get_demand_master_data(d2d_id, ulb, current_fiscal_year):
    """Fetch aggregated demand master data """
    try:
        # Helper function to extract year from fiscal year string (e.g., "2023-24" -> 2023)
        def extract_year(fiscal_year):
            if not fiscal_year or '-' not in fiscal_year:
                return None
            return int(fiscal_year.split('-')[0])

        # Initialize the required fields to 0
        fees_amount = 0
        penalty = 0
        fees_amount_arrear = 0
        penalty_arrear = 0

        # Get current year from fiscal year
        current_year = extract_year(current_fiscal_year)

        # Define filters
        filters = {
            'ulb': ulb,
            'd2did': d2d_id,
            'clear': 0,
            'delete_demand': 0
        }

        d2d_demand_list = frappe.get_list(
            'D2D Demand Master',
            filters=filters,
            fields=['amount', 'ass_year', 'fees_type']
        )

        for demand in d2d_demand_list:
            if demand.amount is not None and demand.amount >= 0 and demand.fees_type:
                demand_year = extract_year(demand.ass_year)

                if demand_year == current_year:
                    # Current year amounts
                    if demand.fees_type == "Penalty" or demand.fees_type == "PENALTY":
                        penalty += demand.amount
                    else:
                        fees_amount += demand.amount
                elif demand_year and demand_year < current_year:
                    # Arrear amounts (before current fiscal year)
                    if demand.fees_type == "Penalty" or demand.fees_type == "PENALTY":
                        penalty_arrear += demand.amount
                    else:
                        fees_amount_arrear += demand.amount
                # Ignore future years or invalid years

        total_current_amount = fees_amount + penalty
        total_current_amount_arrear = fees_amount_arrear + penalty_arrear
        total_amount = total_current_amount + total_current_amount_arrear

        return {
            'fees_amount': fees_amount,
            'penalty': penalty,
            'fees_amount_arrear': fees_amount_arrear,
            'penalty_arrear': penalty_arrear,
            'total_current_amount': total_current_amount,
            'total_current_amount_arrear': total_current_amount_arrear,
            'amount': total_amount
        }

    except Exception as e:
        d2d_log_error("get_demand_master_data", frappe.get_traceback(), d2d_id)
        return {
            'fees_amount': 0,
            'penalty': 0,
            'fees_amount_arrear': 0,
            'penalty_arrear': 0,
            'total_current_amount': 0,
            'total_current_amount_arrear': 0,
            'amount': 0
        }
    