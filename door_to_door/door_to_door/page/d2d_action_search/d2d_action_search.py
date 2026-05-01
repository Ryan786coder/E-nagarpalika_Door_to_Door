import frappe
import json
import traceback
from door_to_door.logs.d2d_workflow_log import log_workflow_details

@frappe.whitelist()
def get_filtered_data(filters):
    try:
        filters = json.loads(filters)
        connections = get_connections(filters)
        return { 'connections': connections }
    except Exception as e:
        log_workflow_details(f"Error in get_filtered_data: {type(e).__name__} - {e}\n{traceback.format_exc()}")
        return { 'connections': [], 'error': 'Failed to fetch filtered data.' }

@frappe.whitelist()
def get_connections(filters):
    try:
        filters_dict = {}

        if filters.get('ulb'):
            filters_dict['ulb1'] = frappe.db.get_value('ULB', filters['ulb'], 'name')

        if filters.get('application_number'):
            filters_dict['name'] = filters['application_number']

        if filters.get('ward'):
            ward_name = frappe.db.get_value('Ward', {'ward': filters['ward']}, 'ward_name')
            filters_dict['ward1'] = ward_name

        if filters.get('zone'):
            zone_name = frappe.db.get_value('Zone', {'zone': filters['zone']}, 'zone_name')
            filters_dict['zone1'] = zone_name

        if filters.get('colony'):
            colony_name = frappe.db.get_value('Colony', {'colony_code': filters['colony']}, 'colony')
            filters_dict['colony1'] = colony_name

        if filters.get('mobile_number'):
            filters_dict['mobile_number_1'] = ['like', '%' + filters['mobile_number'] + '%']

        if filters.get('status'):
            filters_dict['workflow_state'] = filters['status']

        if filters.get('from_date') and filters.get('to_date'):
            from_datetime = filters['from_date'] + ' 00:00:00'
            to_datetime = filters['to_date'] + ' 23:59:59'
            filters_dict['creation'] = ['between', [from_datetime, to_datetime]]

        filtered_connections = frappe.get_list(
            'Door to Door Apply for NOC',
            filters=filters_dict,
            fields=[
                'name', 'workflow_state', 'ward1', 'zone1', 'colony1',
                'mobile_number_1', 'creation', 'owner', 'modified'
            ],
            order_by='creation desc',
        )

        return filtered_connections
    except Exception as e:
        log_workflow_details(f"Error in get_connections: {type(e).__name__} - {e}\n{traceback.format_exc()}")
        return []

@frappe.whitelist()
def create_view_action_item(noc_application_id):
    try:
        noc_doc = frappe.get_doc("Door to Door Apply for NOC", noc_application_id)
        current_status = noc_doc.workflow_state
        existing = frappe.get_list(
            "Action item",
            filters={"application_number": noc_doc.name, "check_action_item": 1},
            fields=["name"],
            limit=1,
            order_by="creation desc"
        )
        if existing:
            return { "success": True, "name": existing[0].name }

        existing = frappe.get_list(
            "Action item",
            filters={"application_number": noc_doc.name, "check_action_item": 0},
            fields=["name"],
            limit=1,
            order_by="creation desc"
        )
        if existing:
            log_workflow_details(f"Existing check_action_item=0: {existing[0].name}")
            return { "success": True, "name": existing[0].name }

        action_item = frappe.new_doc("Action item")

        field_mapping = {
            "ulb1": ["ulb", "city_ulb", "city_ulb1"],
            "old_property_id_1": ["old_property_id"],
            "colony1": ["colony1"],
            "aadhar_number": ["adhaar_number"],
            "mobile_number_1": ["mobile_num1"],
            "door_to_door_id": ["d2d_connection_id"],
            "consumer_name": ["consumer_name"],
            "property_type": ["property_type"],
            "samagra_id_1": ["samagra_id"],
            "property_id_1": ["property_id"],
            "ward1": ["ward1"],
            "connection_type": ["connection_type"],
            "email_id": ["email_id"],
            "zone1": ["zone1"],
            "usage_factor": ["usage_factor"],
            "applied_by": ["applied_by", "applied_by01"],
            "workflow_state": ["status"],
            "name": ["app_numb1"],
            "old_door_to_door_id_1": ["old_door_to_door_id"],
            "attach_recipts": ["attachment"],
            "description1": ["remark"]
        }

        for source_field, target_fields in field_mapping.items():
            value = noc_doc.get(source_field)
            if value:
                for target in target_fields:
                    action_item.set(target, value)

        action_item.application_number = noc_doc.name
        action_item.status = current_status
        action_item.check_action_item = 0
        action_item.save()

        log_workflow_details(f"Created new Action Item: {action_item.name}")

        return {
            "success": True,
            "message": "Created successfully",
            "name": action_item.name
        }

    except Exception as e:
        log_workflow_details(f"Error in create_view_action_item: {type(e).__name__} - {e}\n{traceback.format_exc()}")
        return {
            "success": False,
            "message": f"Error: {str(e)}"
        }
