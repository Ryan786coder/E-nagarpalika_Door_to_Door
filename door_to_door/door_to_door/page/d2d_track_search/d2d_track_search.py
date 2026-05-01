import frappe
import json

@frappe.whitelist()
def get_filtered_data(filters):
    try:
        if isinstance(filters, str):
            filters = json.loads(filters)
        
        connections = get_noc_applications(filters)
        return {
            'connections': connections
        }
    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "Error in get_filtered_data")
        return {'error': 'Something went wrong while fetching filtered data.'}


def get_noc_applications(filters):
    try:
        if isinstance(filters, str):
            filters = json.loads(filters)

        noc_filters = {}

        if filters.get('ulb'):
            noc_filters['ulb1'] = filters['ulb']

        if filters.get('ward'):
            ward_id = frappe.db.get_value('Ward', {'ward_name': filters['ward']}, 'ward')
            if ward_id:
                noc_filters['ward1'] = ward_id

        if filters.get('zone'):
            zone_id = frappe.db.get_value('Zone', {'zone_name': filters['zone']}, 'zone')
            if zone_id:
                noc_filters['zone1'] = zone_id

        if filters.get('colony'):
            colony_id = frappe.db.get_value('Colony', {'colony': filters['colony']}, 'colony_code')
            if colony_id:
                noc_filters['colony1'] = colony_id

        if filters.get('d2d_id'):
            noc_filters['d2d_id'] = filters['d2d_id']

        if filters.get('old_door_to_door_id'):
            noc_filters['old_door_to_door_id'] = filters['old_door_to_door_id']

        if filters.get('property_id'):
            noc_filters['property_id'] = filters['property_id']

        if filters.get('old_property_id'):
            noc_filters['old_property_id'] = filters['old_property_id']

        if filters.get('samagra_id'):
            noc_filters['samagra_id'] = filters['samagra_id']

        if filters.get('application_number'):
            application_number = filters['application_number']
            noc_filters['name'] = ['like', f'%{application_number}%']

        if filters.get('status'):
            noc_filters['workflow_state'] = filters['status']

        if filters.get('mobile_number'):
            partial_mobile_number = filters['mobile_number']
            noc_filters['mobile_number_1'] = ['like', f'%{partial_mobile_number}%']

        filtered_connections = frappe.get_all(
            'Door to Door Apply for NOC',
            fields=[
                'name',
                'workflow_state',
                'creation',
                'owner',
                'applied_by',
                'door_to_door_id',
                'ward1',
                'zone1',
                'colony1',
                'mobile_number_1'
            ],
            filters=noc_filters
        )

        for connection in filtered_connections:
            if connection.get('ward1'):
                connection['ward_name'] = frappe.db.get_value('Ward', connection['ward1'], 'ward_name')
            if connection.get('zone1'):
                connection['zone_name'] = frappe.db.get_value('Zone', connection['zone1'], 'zone_name')
            if connection.get('colony1'):
                connection['colony_name'] = frappe.db.get_value('Colony', connection['colony1'], 'colony')

        return filtered_connections

    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "Error in get_noc_applications")
        return []
