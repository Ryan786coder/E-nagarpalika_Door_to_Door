import frappe
import json
import traceback
from door_to_door.logs.d2d_workflow_log import log_workflow_details

@frappe.whitelist()
def get_filtered_data(filters):
    try:
        filters = json.loads(filters)
        connections = get_connections(filters)
        return {'connections': connections}
    except Exception as e:
        log_workflow_details(f"Error in get_filtered_data: {type(e).__name__} - {e}\n{traceback.format_exc()}")
        return {'connections': [], 'error': 'Failed to fetch filtered data.'}



@frappe.whitelist()
def get_connections(filters):
    try:
        filters_dict = {}
        if filters.get('ulb'):
            filters_dict['ulb'] = filters['ulb']

        if filters.get('application_number'):
            filters_dict['name'] = filters['application_number']

        if filters.get('ward'):
            filters_dict['ward'] = filters['ward']

        if filters.get('zone'):
            filters_dict['zone'] = filters['zone']

        if filters.get('colony'):
            filters_dict['colony'] = filters['colony']

        if filters.get('mobile_number'):
            filters_dict['mobile_number'] = ['like', '%' + filters['mobile_number'] + '%']

        if filters.get('status'):
            filters_dict['connection_status'] = filters['status']

        from_date = filters.get('from_date')
        to_date = filters.get('to_date')

        if from_date and to_date:
            filters_dict['creation'] = ['between', [from_date, to_date]]
        elif from_date:
            filters_dict['creation'] = ['>=', from_date]
        elif to_date:
            filters_dict['creation'] = ['<=', to_date]

        filters_dict['connection_created_by'] = "Citizen"
     
        filtered_connections = frappe.get_list(
            'D2D Create New Connection',
            filters=filters_dict,
            fields=[
                'name', 'connection_status', 'ward', 'zone', 'colony',
                'mobile_number', 'creation', 'owner', 'modified',
                'name as application_number', 'applicant_name_in_english as consumer_name', 'name as d2d_connection_id'
            ],
            order_by='creation desc',
        )

        return filtered_connections


    except Exception as e:
        log_workflow_details(f"Error in get_connections: {type(e).__name__} - {e}\n{traceback.format_exc()}")
        return []


@frappe.whitelist()
def create_or_fetch_action_item(d2d_application_id):

    try:
        d2d_doc = frappe.get_doc("D2D Create New Connection", d2d_application_id)
        current_status = d2d_doc.connection_status

        existing = frappe.get_list(
            "Citizen Side Action Item",
            filters={"application_number": d2d_doc.name},
            fields=["name"],
            limit=1,
            order_by="creation desc"
        )

        if existing:
            return {"success": True, "name": existing[0].name, "message": "Existing entry found"}

        action_item = frappe.new_doc("Citizen Side Action Item")

        field_mapping = {
            "ulb": ["ulb", "city_ulb"], 
            "old_property_id": ["old_property_id"],
            "colony": ["colony1"],
            "aadhaar_number": ["adhaar_number"],
            "mobile_number": ["mobile_num1"],
            "property_id": ["property_id"],
            "d2d_connection_id": ["d2d_connection_id"],
            "applicant_name_in_english": ["consumer_name"],
            "connection_type": ["connection_type"],
            "property_type": ["property_type"],
            "samagra_id": ["samagra_id"],
            "ward": ["ward1"],
            "email_id": ["email_id"],
            "zone": ["zone1"],
            "start_date": ["start_date"],
            # "usage_factor": ["usage_factor"],
            "applicant_name_in_english": ["applied_by","consumer_name"],  
            "remark": ["remark"],
            "attachment": ["attachment"]
        }

        for source_field, target_fields in field_mapping.items():
            value = d2d_doc.get(source_field)
            if value:
                for target in target_fields:
                    action_item.set(target, value)

        action_item.application_number = d2d_doc.name
        action_item.status = current_status
        action_item.document_status = current_status
        action_item.check_action_item = 0

        action_item.insert()
        frappe.db.commit()

        log_workflow_details(f"Created new Citizen Side Action Item: {action_item.name}")

        return {"success": True, "name": action_item.name, "message": "Created new entry successfully"}

    except Exception as e:
        import traceback
        log_workflow_details(f"Error in create_or_fetch_action_item: {str(e)}\n{traceback.format_exc()}")
        return {"success": False, "message": f"Error: {str(e)}"}
