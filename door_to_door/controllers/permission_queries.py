import frappe

def get_permission_query_conditions(user):
    if not user:
        user = frappe.session.user
    
    # Admin should see everything - return empty string (no filters)
    if user == "Administrator":
        return ""

    roles = frappe.get_roles(user)

    # Return conditions WITHOUT "where" keyword
    if "D2D Bulk User" in roles:
        return "bulk_property_type = 1"
    else:
        return ""
    
def get_bulk_permission_query_conditions_cashdesk(user):
    if not user:
        user = frappe.session.user
    
    if user == "Administrator":
        return ""

    roles = frappe.get_roles(user)

    if "D2D Bulk User" in roles:
        return """`tabCash Desk`.`d2d_id` IN (
            SELECT name FROM `tabD2D Connection` 
            WHERE bulk_property_type = 1
        )"""
    else:
        return ""
    
def get_bulk_permission_query_conditions_credit_master(user):
    if not user:
        user = frappe.session.user
    
    if user == "Administrator":
        return ""

    roles = frappe.get_roles(user)

    if "D2D Bulk User" in roles:
        return """`tabD2D Credit Master`.`d2did` IN (
            SELECT name FROM `tabD2D Connection` 
            WHERE bulk_property_type = 1
        )"""
    else:
        return ""
    
def get_bulk_permission_query_conditions_demand_master(user):
    if not user:
        user = frappe.session.user
    
    if user == "Administrator":
        return ""

    roles = frappe.get_roles(user)

    if "D2D Bulk User" in roles:
        return """`tabD2D Demand Master`.`d2did` IN (
            SELECT name FROM `tabD2D Connection` 
            WHERE bulk_property_type = 1
        )"""
    else:
        return ""

def get_bulk_permission_query_conditions_demand_modification(user):
    if not user:
        user = frappe.session.user
    
    if user == "Administrator":
        return ""

    roles = frappe.get_roles(user)
    if "D2D Bulk User" in roles:
        return """`tabD2D Demand Modification`.`d2d_id` IN (
            SELECT name FROM `tabD2D Connection` 
            WHERE `tabD2D Connection`.bulk_property_type = 1
        )"""
    