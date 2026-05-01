import frappe
import json
from frappe.query_builder import DocType
from pypika.functions import Count
from door_to_door.utils.common import d2d_log_error


@frappe.whitelist(allow_guest=True)
def check_door_to_door_credit_match(filters):
    try:
        filters = json.loads(filters)
        page = int(filters.get('page', 1))
        page_size = int(filters.get('page_size', 25))

        # Base filters
        query_filters = {"freeze_connection": 0}
        if filters.get('ulb'):
            query_filters['ulb'] = filters['ulb']

        if filters.get('door_to_door_id'):
            query_filters['name'] = filters['door_to_door_id']
        if filters.get('property_id'):
            query_filters['property_id'] = filters['property_id']
        if filters.get('old_door_to_door_id'):
            query_filters['old_door_to_door_id'] = filters['old_door_to_door_id']
        if filters.get('old_property_id'):
            query_filters['old_property_id'] = filters['old_property_id']
        if filters.get('mobile_number'):
            query_filters['mobile_number'] = filters['mobile_number']
        if filters.get('ward'):
            query_filters['ward'] = filters['ward']
        if filters.get('zone'):
            query_filters['zone'] = filters['zone']
        if filters.get('colony'):
            query_filters['colony'] = filters['colony']
        if filters.get('consumer_name'):
            name = filters['consumer_name']
            query_filters['applicant_name_in_english'] = ['like', f'{name}%']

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
                    'property_id', 'old_door_to_door_id',
                    'applicant_name_in_english', 'mobile_number',
                    'property_type'
                ],
                limit_page_length=fetch_count,
                limit_start=offset,
                order_by='colony ASC, ward ASC, zone ASC'
            )

            # Enrich data (like cashdesk code)
            for c in connections:
                c['ward'] = frappe.db.get_value('Ward', c.get('ward'), 'ward_name') if c.get('ward') else None
                c['zone'] = frappe.db.get_value('Zone', c.get('zone'), 'zone_name') if c.get('zone') else None
                c['colony'] = frappe.db.get_value('Colony', c.get('colony'), 'colony') if c.get('colony') else None
                c['property_type'] = frappe.db.get_value('D2D Property Type', c.get('property_type'), 'connection_type') if c.get('property_type') else None

        return {
            "results": connections,
            "total_results": total_records
        }

    except Exception as e:
        d2d_log_error("check_door_to_door_credit_match", frappe.get_traceback(), filters.get('door_to_door_id'))

