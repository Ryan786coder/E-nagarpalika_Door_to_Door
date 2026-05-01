import frappe
from frappe.model.mapper import get_mapped_doc
from frappe.model.document import Document


class CitizenSideActionItem(Document):
    pass

@frappe.whitelist()
def update_d2d_connection_fields(citizen_action_id, usage_factor, property_type):
    try:
        if not citizen_action_id:
            return {"success": False, "message": "Missing citizen_action_id"}
        d2d_connection = frappe.get_doc("D2D Create New Connection", citizen_action_id)

        if usage_factor:
            d2d_connection.usage_factor = usage_factor
        if property_type:
            d2d_connection.property_type = property_type
        d2d_connection.save(ignore_permissions=True)
        return {"success": True, "message": "Fields updated successfully"}

    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "update_d2d_connection_fields_error")
        return {"success": False, "message": str(e)}


@frappe.whitelist()
def create_d2d(citizen_action_id, new_status):
    try:
        if new_status == "Approved":
            if not frappe.db.exists("D2D Create New Connection", citizen_action_id):
                return {"success": False, "message": f"No document found for {citizen_action_id}"}

            d2d_doc = get_mapped_doc(
                "D2D Create New Connection",
                citizen_action_id,
                {
                    "D2D Create New Connection": {
                        "doctype": "D2D Connection",
                        "field_map": {"other_document": "other_attachment",
                                      "usage_factor": "usage_factor",
                                    "name": "application_number"
                                    },
                    },
                },
                None,
            )

            d2d_doc.connection_created_by = "Citizen"
            d2d_doc.insert(ignore_permissions=True)

            d2d_source = frappe.get_doc("D2D Create New Connection", citizen_action_id)
            d2d_source.connection_status = "Approved"
            d2d_source.save(ignore_permissions=True)

            frappe.db.commit()  
            
            return {
                "success": True,
                "message": "D2D Connection created successfully.",
                "citizen_action_id": citizen_action_id,
                "new_connection": d2d_doc.name,
            }
        else:
            if not frappe.db.exists("D2D Create New Connection", citizen_action_id):
                return {"success": False, "message": f"No document found for {citizen_action_id}"}
                
            d2d_source = frappe.get_doc("D2D Create New Connection", citizen_action_id)
            d2d_source.connection_status = "Rejected"
            d2d_source.save(ignore_permissions=True)
            
            frappe.db.commit()
            
            return {
                "success": True,
                "message": "Application rejected successfully.",
                "citizen_action_id": citizen_action_id,
                "new_connection": None, 
            }
            
    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "create_d2d Failed")
        frappe.db.rollback()
        return {"success": False, "message": str(e)}
    


@frappe.whitelist()
def ulb_quantity_rate_master(ulb, property_type = None):
    filter = {
        "ulb": ulb
    }

    if property_type:
        filter["property_type"] = property_type
    is_ulb_available = frappe.get_list(
        "D2D Quantity Rate Master",
        filters = filter,
        fields=["name"]
    )

    if is_ulb_available:
        return True, [], ["usage_factor", "rate_zone", "rate_type"]

    else:
        return ulb_wise_reqired_field(ulb)




def required_for_demand(ulb):
		required_fields_for_ulb = frappe.get_doc(
			"D2D Rate Configuration Master", {'ulb': ulb}
		)

		check_fields = ["usage_factor", "property_type", "rate_zone", "rate_type"]
		required_field = []

		for field in check_fields:
			value= getattr(required_fields_for_ulb, field, None)  # check if value exists
			if value == 1 or value == "1":
				required_field.append(field)

		return required_field




@frappe.whitelist()
def ulb_wise_reqired_field(ulb):
	required_field, not_required_field= required_for_demand(ulb)
	# is_ulb_available=frappe.get_list(
	# 		"D2D Quantity Rate Master",
	# 		filters={'ulb': ['in', ulb]},
	# )
	# if is_ulb_available:
	# 	return True, required_field, not_required_field
	# else:
	return False,required_field, not_required_field
	

def required_for_demand(ulb, connection_created_by=None):
		# If connection is created by ULB, all fields are not required
		if connection_created_by == "Citizen":
			return [], ["usage_factor", "property_type", "rate_zone", "rate_type"]
			
		required_fields_for_ulb = frappe.get_doc(
			"D2D Rate Configuration Master", {'ulb': ulb}
		)

		check_fields = ["usage_factor", "property_type", "rate_zone", "rate_type"]
		required_field = []
		not_required_field = []

		for field in check_fields:
			value = getattr(required_fields_for_ulb, field, None)  # check if value exists
			if value == 1 or value == "1":
				required_field.append(field)
			else:
				not_required_field.append(field)

		return required_field, not_required_field
