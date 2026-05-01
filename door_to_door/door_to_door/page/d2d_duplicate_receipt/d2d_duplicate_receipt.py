import frappe
import json
from frappe import _
from door_to_door.utils.common import get_formatted_address_from_d2d_id, d2d_log_error, is_bulk_user


@frappe.whitelist()
def get_all_cash_desk_entries(filters=None, start=0, results_per_page=20):
    try:
        filters = json.loads(filters) if filters else {}
        receipt_filters = {}
        
        if filters.get('ulb'):
            receipt_filters['ulb'] = filters['ulb']
        if filters.get('door_to_door_id'):
            receipt_filters['d2d_id'] = filters['door_to_door_id']
        if filters.get('receipt_number'):
            receipt_filters['name'] = filters['receipt_number']
        if filters.get('mobile_number'):
            receipt_filters['mobile_number'] = filters['mobile_number']
        receipt_filters['payment_status'] = ["!=", "Failed"]
        receipt_filters['delete_bill_payment_receipt'] = 0
        receipts = frappe.get_list(
            "Cash Desk",
            filters=receipt_filters,
            fields=["*"],
            start=start,
            page_length=results_per_page,
            order_by="modified desc"
        )

        user_is_bulk = is_bulk_user()
        if user_is_bulk and receipts:
            d2d_ids = [receipt.get('d2d_id') for receipt in receipts if receipt.get('d2d_id')]
            
            if d2d_ids:
                d2d_connections = frappe.get_all(
                    "D2D Connection",
                    filters={"name": ["in", d2d_ids]},
                    fields=["name", "bulk_property_type"]
                )
                
                d2d_bulk_map = {d2d['name']: d2d.get('bulk_property_type', 0) 
                               for d2d in d2d_connections}
                
                filtered_receipts = []
                for receipt in receipts:
                    d2d_id = receipt.get('d2d_id')
                    if d2d_id and d2d_bulk_map.get(d2d_id) == 1:
                        filtered_receipts.append(receipt)                
                receipts = filtered_receipts
        for receipt in receipts:
            if receipt.cheque:
                receipt["credit_type"] = 'Cheque'
            elif receipt.cash:
                receipt["credit_type"] = 'Cash'
            elif receipt.pos:
                receipt["credit_type"] = 'POS'
            elif receipt.upi:
                receipt["credit_type"] = 'UPI'
            elif receipt.other_payment_method:
                if receipt.payment_method:
                    receipt["credit_type"] = receipt.payment_method
            else:
                receipt["credit_type"] = 'Other'
            
            receipt['ward'] = frappe.db.get_value("Ward", receipt['ward'], "ward_name") if receipt.get('ward') else ""
            receipt['zone'] = frappe.db.get_value("Zone", receipt['zone'], "zone_name") if receipt.get('zone') else ""
            receipt['address'] = get_formatted_address_from_d2d_id(receipt['d2d_id'])
            receipt["duplicate"] = True
        
        return {
            'total_count': len(receipts),
            'connections': receipts
        }

    except Exception as e:
        d2d_log_error("Error in get_all_cash_desk_entries", frappe.get_traceback())
        return {
            'total_count': 0,
            'connections': [],
            'error': str(e)
        }