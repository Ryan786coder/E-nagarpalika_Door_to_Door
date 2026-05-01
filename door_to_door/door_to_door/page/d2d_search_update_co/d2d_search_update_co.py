import frappe
import json


@frappe.whitelist()
def get_d2d_update_connections(filters):
    filters = json.loads(filters)
    
    
    # Define filters
    query_filters = {}
    if filters.get('ulb'):
        query_filters['ulb'] = filters['ulb']
    if filters.get('door_to_door_id'):
        query_filters['name'] = filters['door_to_door_id']
    if filters.get('property_id'):
        query_filters['property_id'] = filters['property_id']
    if filters.get('consumer_name'):
        query_filters['applicant_name_in_english'] = filters['consumer_name']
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


    query_filters['freeze_connection'] = 0
    connections = frappe.get_all('D2D Connection', fields=['*'], filters=query_filters)
    
    for connection in connections:
        if connection.get('colony'):
            connection['colony'] = frappe.db.get_value('Colony', {'name': connection['colony']}, 'colony')
        if connection.get('ward'):
            connection['ward_name'] = frappe.db.get_value('Ward', {'ward': connection['ward']}, 'ward_name')
        if connection.get('zone'):
            connection['zone_name'] = frappe.db.get_value('Zone', {'zone': connection['zone']}, 'zone_name')
        if connection.get('usage_factor'):
            connection['usage_factor'] = frappe.db.get_value('D2D Usage Factor', {'name': connection['usage_factor']}, 'usage_factor_test')
        address = ', '.join(filter(None, [
            connection.get('house_number_in_english', None), 
            connection.get('colony', None),
            connection.get('ward_name', None),
            connection.get('city', None),
            connection.get('postal_code', None)
        ]))
        connection['address'] = address if address else None
    return {'data': connections}
