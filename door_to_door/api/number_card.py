# import frappe
# from frappe.utils import cint
# from frappe.utils import format_datetime, get_datetime
# from datetime import datetime

# @frappe.whitelist()
# def get_action_type_and_method_mapping_d2d(roles):
#     """Return the mapping of action types to their corresponding methods and count functions."""
#     data= {
#         "New Application": {
#             # "method": get_new_d2d_applications,
#             # "role_conditions": get_workflow_state(roles),
#             "count": get_new_d2d_connection_count
#         }
#     }
#     print("data :", data)
#     return data

# @frappe.whitelist()
# def get_combined_d2d_action_counts():
#     """Get combined counts of D2D applications based on user roles."""
#     result = {}
#     roles = frappe.get_roles(frappe.session.user)
#     merged_states = get_workflow_state(roles)
    
#     if merged_states:
#         counts = fetch_d2d_combined_counts(merged_states)
#         result = {state: counts.get(state, 0) for state in merged_states}
        
#         # Add any additional role-based counts here
#         if "D2D HOD" in roles:
#             # Example of adding role-specific counts
#             pass
            
#     return result

# def get_workflow_state(roles):
#     """Determine workflow states based on the user's roles."""
#     if "System Manager" in roles:
#         return [
#             "Pending", "Approved by Clerk", "Field Inspection Done", 
#             "Approved by HOD", "Rejected by HOD"
#         ]
#     elif "D2D Clerk" in roles:
#         return ["Pending", "Approved by Clerk"]
#     elif "D2D Inspector" in roles:
#         return ["Approved by Clerk", "Field Inspection Done"]
#     elif "D2D HOD" in roles:
#         return ["Field Inspection Done", "Approved by HOD", "Rejected by HOD"]
#     else:
#         return []

# def fetch_d2d_combined_counts(states):
#     """Fetch counts of D2D applications based on workflow state."""
#     doc_types = [
#         "D2D Application"
#     ]
    
#     d2d_counts = {}
#     total_count = 0
    
#     for doctype in doc_types:
#         # Fetch counts grouped by workflow_state
#         counts = frappe.get_all(
#             doctype,
#             filters={"connection_status": ["in", states]},
#             fields=["connection_status", "count(name) as state_count"],
#             group_by="connection_status",
#         )
#         total_count += frappe.db.count(doctype)
        
#         for row in counts:
#             state = row["connection_status"]
#             d2d_counts[state] = d2d_counts.get(state, 0) + cint(row["state_count"])

#     d2d_counts["Rejected Applications"] = d2d_counts.get("Rejected by HOD", 0)
#     d2d_counts["Total Applications"] = total_count
    
#     return d2d_counts

# @frappe.whitelist()
# def get_new_d2d_applications(role_conditions=None, **filters):
#     """Get paginated list of D2D applications based on user role and filters."""
#     page = int(filters.get("page", 1))
#     page_size = int(filters.get("page_size", 20))
#     start = (page - 1) * page_size
    
#     roles = set(frappe.get_roles(frappe.session.user))

#     role_state_map = {
#         "ULB": ["Approved"],
#         "Citizen": ["In Progress"],
#     }

#     if roles & set(role_state_map.keys()):
#         states = list({
#             state for role, role_states in role_state_map.items() 
#             if role in roles for state in role_states
#         })
#         trade_license_condition = [["workflow_state", "in", states]]
#     else:
#         all_states = [s for states in role_state_map.values() for s in states]
#         trade_license_condition = [["workflow_state", "in", all_states]]


# @frappe.whitelist()
# def get_new_d2d_connection_count(group_by=None, ulb_list=None, **filters):
#     """Get count of new D2D connections with optional grouping and filtering."""
#     # Default filters - only show draft documents
#     base_filters = {"docstatus": 0}
    
#     # Add ULB filter if provided
#     if ulb_list:
#         if not isinstance(ulb_list, list):
#             ulb_list = [ulb_list]
#         base_filters["ulb"] = ["in", ulb_list]
    
#     # Add any additional filters from the request
#     # print("filters :", filters)
#     # if filters:
#     #     base_filters.update(filters)
    
#     print("group_by ", group_by)
#     print("base_filters ", base_filters)
#     if group_by:
#         # Group by the specified field
#         # try:
#             result = frappe.get_all(
#                 "D2D Create New Connection",
#                 filters=base_filters,
#                 group_by=group_by,
#                 fields=[group_by, "count(*) as count"],
#                 as_list=True
#             )
#             return dict(result) if result else {}
#         # except Exception as e:
#         #     frappe.log_error(f"Error in get_new_d2d_connection_count: {str(e)}")
#         #     return {}
#     else:
#         # Return total count
#         # try:
#             count = frappe.db.count("D2D Create New Connection", filters=base_filters)
#             print("count ", count)
#             return count
#         # except Exception as e:
#         #     frappe.log_error(f"Error in get_new_d2d_connection_count: {str(e)}")
#         #     return 0

# result=get_new_d2d_applications()
# print("result",result)