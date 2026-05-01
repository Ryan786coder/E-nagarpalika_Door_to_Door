import frappe
import json

@frappe.whitelist()
def get_all_Billing_related_data(filters=None):
    filters = json.loads(filters)

    # Base filters
    connection_filters = {}
    if filters.get('ulb'):
        connection_filters['ulb'] = filters['ulb']
    if filters.get('year'):
        connection_filters['assessment_year'] = filters['year']
    connection_filters['billing_type'] = "Yearly"
    
    # Get the most recent Door To Door Bill Creator record
    latest_bill_creator = frappe.get_all(
        'Door To Door Bill Creator',
        filters=connection_filters,  # Only consider submitted documents
        fields=['name', 'total_connections', 'bills_created', 'bills_updated', 'error_count', 'creation'],
        order_by='creation desc',
        limit=1
    )


    if latest_bill_creator:
        bill_creator = latest_bill_creator[0]
        result = {
            "d2d_connection_count": bill_creator.get("total_connections", 0),
            "d2d_demand_master_bill_done_count": (bill_creator.get("bills_created", 0) or 0) + 
                            (bill_creator.get("bills_updated", 0) or 0),
            "d2d_demand_master_bill_not_done_count": bill_creator.get("error_count", 0)
        }
    else:
        result = {
            "d2d_connection_count": 0,
            "d2d_demand_master_bill_done_count": 0,
            "d2d_demand_master_bill_not_done_count": 0
        }

    return result