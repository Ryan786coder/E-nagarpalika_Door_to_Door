import frappe
import json
from frappe.query_builder.functions import Count
from frappe.utils import cint
from door_to_door.door_to_door.page.d2d_action_search.d2d_action_search import create_view_action_item

# Define role categories
ROLE_CATEGORIES = {
    "D2D": [
        "D2D Accountant",
        "D2D Administrator",
        "D2D Clerk",
        "D2D CMO",
        "D2D Dashboard",
        "D2D HOD",
        "System Manager"
    ]
}

def has_role(user_roles, category):
    """Check if the user has any role in the specified category."""
    return any(role in ROLE_CATEGORIES.get(category, []) for role in user_roles)

def get_matching_roles(user_roles, category):
    """Return the roles that match the specified category."""
    return [role for role in user_roles if role in ROLE_CATEGORIES.get(category, [])]




@frappe.whitelist()
def get_transitions_for_matching_roles():
    # Get roles for the current session user
    roles = frappe.get_roles(frappe.session.user)

    # Check for matching D2D roles
    if has_role(roles, "D2D"):
        matching_roles = get_matching_roles(roles, "D2D")

        # Query the Workflow Transition table
        transitions = frappe.get_all(
            "Workflow Transition",
            fields=["state", "action", "next_state", "allowed"]
        )

        # Filter transitions based on matching roles
        matching_transitions = [
            transition for transition in transitions
            if transition['allowed'] in matching_roles
        ]

        return matching_transitions
    else:
        return []

@frappe.whitelist()
def get_pending_action():
    # Get transitions for the current user's matching roles
    transitions = get_transitions_for_matching_roles()

    # Extract unique workflow states from the transitions
    workflow_states = set(transition['state'] for transition in transitions)

    # Define conditions based on the allowed workflow states
    door_to_door_register_conditions = [["workflow_state", "in", list(workflow_states)]]

    def get_full_docs(doctype, conditions, fields):
        # Fetch document names based on conditions and order by creation date descending
        doc_names = frappe.get_all(
            doctype,
            or_filters=conditions,
            pluck="name",
            limit=5,
            order_by="creation desc"
        )
        
        # Fetch each document and filter the fields
        documents = []
        for name in doc_names:
            doc = frappe.get_doc(doctype, name)
            doc_dict = {field: doc.get(field) for field in fields}
            documents.append(doc_dict)
        
        return documents

    # Specify the fields you want to retrieve
    fields_to_fetch = ["name", "creation", "workflow_state", "door_to_door_id", "ulb1", "consumer_name", "property_type", "old_property_id_1", "colony1", "aadhar_number", "mobile_number_1"]

    door_to_door_registers = get_full_docs("Door to Door Apply for NOC", door_to_door_register_conditions, fields_to_fetch)

    # Integrate with create_view_action_item
    action_items = []
    for register in door_to_door_registers:
        noc_application_id = register['name']
        action_item_result = create_view_action_item(noc_application_id)
        if action_item_result.get("success"):
            action_items.append({
                "noc_application_id": noc_application_id,
                "action_item_name": action_item_result.get("name"),
                "message": action_item_result.get("message")
            })
       
            
    return door_to_door_registers, action_items


@frappe.whitelist()
def get_combined_action_counts():
    result = {}

    roles = frappe.get_roles(frappe.session.user)
    logged_in_user = frappe.session.user

    allowed_states = get_states_based_on_role(roles)

    filters = {}
    if allowed_states:
        filters["status"] = ["in", allowed_states]

    counts = frappe.db.get_list(
        "Action item",
        filters=filters,
        fields=["status", "count(name) as count"],
        group_by="status",
        as_list=False
    )

    for row in counts:
        result[row["status"]] = cint(row["count"])

    return result


def get_states_based_on_role(roles):
    """(Optional) Return only the relevant workflow states based on roles."""
    if "Door To Door Application Reviewer" in roles and "System Manager" in roles:
        return ["Pending", "Approved", "Completed"]
    elif "Door To Door Application Reviewer" in roles:
        return ["Pending"]
    elif "System Manager" in roles:
        return ["Approved"]
    else:
        return []  # fallback if needed



def fetch_combined_counts(states, user):
	"""Fetch counts for both pending actions and user actions using frappe.get_list."""

	property_counts = frappe.db.get_list(
		"Door to Door Apply for NOC",
		filters={"workflow_state": ["in", states]},
		fields=["workflow_state", "count(name) as state_count"],
		group_by="workflow_state",
		as_list=False
	)
# Step 3: Process results into a structured dictionary
	counts = {}

	for row in property_counts:
		state = row["workflow_state"]
		counts[state] = counts.get(state, 0) + cint(row["state_count"])

	return counts