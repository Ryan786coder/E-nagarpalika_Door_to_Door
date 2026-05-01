import frappe
import json
from door_to_door.utils.common import d2d_log_error


@frappe.whitelist()
def get_d2d_freeze_connections(filters):
    try:
        filters = json.loads(filters)
        page = int(filters.get('page', 1))
        page_size = int(filters.get('page_size', 25))

        # Base filters
        query_filters = {}

        # Freeze/Unfreeze logic
        if filters.get("action_type") == "Freeze":
            query_filters["freeze_connection"] = 1   # Show only unfrozen connections to freeze
        elif filters.get("action_type") == "Unfreeze":
            query_filters["freeze_connection"] = 0   # Show only frozen connections to unfreeze

        if filters.get('ulb'):
            query_filters['ulb'] = filters['ulb']
        if filters.get('d2d_id'):
            query_filters['name'] = filters['d2d_id']
        if filters.get('ward'):
            query_filters['ward'] = filters['ward']
        if filters.get('zone'):
            query_filters['zone'] = filters['zone']
        if filters.get('colony'):
            query_filters['colony'] = filters['colony']
        if filters.get('property_id'):
            query_filters['property_id'] = filters['property_id']
        if filters.get('mobile_number'):
            query_filters['mobile_number'] = filters['mobile_number']

        # Total count
        total_records = frappe.db.count("D2D Connection", filters=query_filters)
        offset = (page - 1) * page_size
        connections = []

        if offset < total_records:
            fetch_count = min(page_size, total_records - offset)
            connections = frappe.get_list(
                'D2D Connection',
                filters=query_filters,
                fields=[
                    'name', 'ulb', 'ward', 'zone', 'colony',
                    'rate_zone', 'old_door_to_door_id', 'applicant_name_in_english',
                    'mobile_number', 'usage_factor', 'property_type',
                    'usage_factor_quantity', 'house_number_in_english',
                    'postal_code', 'city'
                ],
                limit_page_length=fetch_count,
                limit_start=offset,
                order_by='colony ASC, ward ASC, zone ASC'
            )

            # Enrich data
            for c in connections:
                c['ward'] = frappe.db.get_value('Ward', c.get('ward'), 'ward_name') if c.get('ward') else None
                c['zone'] = frappe.db.get_value('Zone', c.get('zone'), 'zone_name') if c.get('zone') else None
                c['colony'] = frappe.db.get_value('Colony', c.get('colony'), 'colony') if c.get('colony') else None
                c['usage_factor'] = frappe.db.get_value('D2D Usage Factor', c.get('usage_factor'), 'usage_factor_test') if c.get('usage_factor') else None
                c['rate_zone'] = frappe.db.get_value('Rate Zone', c.get('rate_zone'), 'rate_zone_name') if c.get('rate_zone') else None

                # Build address properly
                c['address'] = ", ".join(filter(None, [
                    c.get('house_number_in_english'),
                    c.get('ward'),
                    c.get('zone'),
                    c.get('postal_code'),
                    c.get('city')
                ]))

        return {
            "results": connections,
            "total_results": total_records
        }

    except Exception as e:
        d2d_log_error("get_d2d_freeze_connections", frappe.get_traceback(), filters.get('d2d_id'))

