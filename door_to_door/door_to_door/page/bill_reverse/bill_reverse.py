import frappe
import json
from frappe.utils import now
from datetime import datetime
from door_to_door.door_to_door.doctype.d2d_demand_master.d2d_demand_master import generate_d2d_demand_entries
# Helper function to convert month name to month number
def get_month_number(month_name):
    month_mapping = {
        "January": 1,
        "February": 2,
        "March": 3,
        "April": 4,
        "May": 5,
        "June": 6,
        "July": 7,
        "August": 8,
        "September": 9,
        "October": 10,
        "November": 11,
        "December": 12
    }
    return month_mapping.get(month_name)


@frappe.whitelist()
def get_d2d_error(filters):
    if isinstance(filters, str):
        filters = frappe.parse_json(filters)
        
        month_number = get_month_number(filters.get("month"))
        
        # Constructing base filters for demand records
        demand_filters = {
            "ass_year": filters.get("year"),
            "zmonth": month_number,
            "delete_demand": 0
        }
        if filters.get("door_to_door_id"):
            demand_filters["d2did"] = filters["door_to_door_id"]
        if filters.get("ward"):
            demand_filters["ward"] = filters["ward"]
        if filters.get("zone"):
            demand_filters["zone"] = filters["zone"]
        if filters.get("ulb"):
            demand_filters["ulb"] = filters["ulb"]

        # Initialize results
        demand_results = []
        connection_count = 0
        
        # If mobile number is provided, filter by it
        if filters.get("mobile_number"):
            mobile_number = filters["mobile_number"]
            
            # Fetch D2D Connection names linked to the mobile number and freeze_connection = 0
            connected_d2d_ids = frappe.get_all(
                "D2D Connection", 
                filters={
                    "mobile_number": mobile_number,
                    "freeze_connection": 0  # Add this condition
                }, 
                fields=["name"]
            )
            d2d_ids = [result["name"] for result in connected_d2d_ids]
            
            # Update filters to include only matching D2D IDs
            if d2d_ids:
                demand_filters["d2did"] = ["in", d2d_ids]
                connection_count = len(d2d_ids)
        
        # Fetch demand records based on updated filters
        connection_count = frappe.db.count(
            "D2D Demand Master", 
            filters=demand_filters, 
        )
  
        return {
            "message": f"Successfully retrieved the count: {connection_count}",
            "count": connection_count
        }

@frappe.whitelist()
def bill_reverse_count(filters):
      frappe.log_error(title="Bill Reverse Count",message="Bill Reverse Function Run")
      if isinstance(filters, str):
        filters = frappe.parse_json(filters)
        
        month_number = get_month_number(filters.get("month"))
        
        # Constructing base filters for demand records
        demand_filters = {
            "ass_year": filters.get("year"),
            "zmonth": month_number,
            "delete_demand": 0
        }
        if filters.get("door_to_door_id"):
            demand_filters["d2did"] = filters["door_to_door_id"]
        if filters.get("ward"):
            demand_filters["ward"] = filters["ward"]
        if filters.get("zone"):
            demand_filters["zone"] = filters["zone"]
        if filters.get("ulb"):
            demand_filters["ulb"] = filters["ulb"]

        # Initialize results
        demand_results = []
 
        # If mobile number is provided, filter by it
        if filters.get("mobile_number"):
            mobile_number = filters["mobile_number"]
            
            # Fetch D2D Connection names linked to the mobile number and freeze_connection = 0
            connected_d2d_ids = frappe.get_all(
                "D2D Connection", 
                filters={
                    "mobile_number": mobile_number,
                    "freeze_connection": 0  # Add this condition
                }, 
                fields=["name"]
            )
            d2d_ids = [result["name"] for result in connected_d2d_ids]
            
            # Update filters to include only matching D2D IDs
            if d2d_ids:
                demand_filters["d2did"] = ["in", d2d_ids]
        
        
        # Fetch demand records based on updated filters
        demand_results = frappe.get_all(
            "D2D Demand Master", 
            filters=demand_filters, 
            fields=["name","d2did", "ulb", "ass_year", "zmonth"]
        )
        successful_reversals = 0
        error_count = 0

       # Initialize a list to store error details
        error_details = []

        # Reversing the demands
        for record in demand_results:
            try:
                demand_doc = frappe.get_doc("D2D Demand Master", record["name"])
                demand_doc.delete_demand = 1
                demand_doc.document_reversed = "Yes"
                demand_doc.reversed_by = frappe.session.user
                demand_doc.reversed_date = datetime.now().date()
                demand_doc.reversed_time = datetime.now().strftime('%H:%M:%S')
                demand_doc.reversed_remark = "This document reversed"
                demand_doc.save()
                successful_reversals += 1  # Increment success counter
                result = generate_d2d_demand_entries(json.dumps({
                    "ulb": record["ulb"],
                    "d2d_id": record["d2did"],
                    "fiscal_year": record["ass_year"]
                }))

                if result.get("status") == "error":
                    raise Exception(result.get("message")) 

            except Exception as e:
                try:

                    error_doc = frappe.get_doc({
                        "doctype": "Demand Error",
                        "ulb": record["ulb"],
                        "d2d_id": record["d2did"],
                        "error": str(e),
                        "fiscal_year": record["ass_year"],
                        "month": record["zmonth"],
                        "remark": "Bill reverse error"
                    })
                    error_doc.insert(ignore_permissions=True)

                    error_details.append({
                        "error_docname": error_doc.name,
                        "d2d_id": record["d2did"]
                    })
                    error_count += 1  # Increment error counter
                except Exception as error_creation_exception:
                    frappe.log_error(
                        message=str(error_creation_exception), 
                        title="Failed to Create Demand Error Record"
                    )

        # Return counts and error details
        return {
            "successful_reversals": successful_reversals,
            "error_count": error_count,
            "error_details": error_details
        }


# @frappe.whitelist()
# def reschedule_demand_generation(filters):
#     frappe.enqueue(
#         reschedule_demand_generation_time_taking,  # Use the function name directly
#         filters=filters,  # Pass the filters to the enqueued function
#         queue="long",
#         timeout=43200,
#         is_async=True
#     )
#     frappe.msgprint("Time Taking Process Assigned To A Queue", alert=True)
        
#     return {
#         "status": "success"
#     }

@frappe.whitelist()
def reschedule_demand_generation_time_taking(filters):
    if isinstance(filters, str):
        filters = frappe.parse_json(filters)
    
    month_number = get_month_number(filters.get("month"))
    
    # Constructing base filters for demand records
    demand_filters = {
        "ass_year": filters.get("year"),
        "zmonth": month_number,
        "delete_demand": 1,
        "document_reversed": "Yes",
    }
    if filters.get("door_to_door_id"):
        demand_filters["d2did"] = filters["door_to_door_id"]
    if filters.get("ward"):
        demand_filters["ward"] = filters["ward"]
    if filters.get("zone"):
        demand_filters["zone"] = filters["zone"]
    if filters.get("ulb"):
        demand_filters["ulb"] = filters["ulb"]

    # Initialize results
    demand_results = []
    
    # If mobile number is provided, filter by it
    if filters.get("mobile_number"):
        mobile_number = filters["mobile_number"]
        
        # Fetch D2D Connection names linked to the mobile number and freeze_connection = 0
        connected_d2d_ids = frappe.get_all(
            "D2D Connection", 
            filters={
                "mobile_number": mobile_number,
                "freeze_connection": 0
            }, 
            fields=["name"]
        )
        d2d_ids = [result["name"] for result in connected_d2d_ids]
        
        # Update filters to include only matching D2D IDs
        if d2d_ids:
            demand_filters["d2did"] = ["in", d2d_ids]
    
    # Fetch demand records based on updated filters
    demand_results = frappe.get_all(
        "D2D Demand Master", 
        filters=demand_filters, 
        fields=["*"]  # Fetch all fields
    )
    new_entries = []
    
    for record in demand_results:
        # Remove fields to be excluded
        record.pop("reversed_time", None)
        record.pop("document_reversed", None)
        record.pop("reversed_by", None)
        record.pop("reversed_date", None)
        record.pop("reversed_remark", None)
        record["delete_demand"] = 0  # Ensure delete_demand is set to 0
        
        # Prepare new record data
        new_entry = frappe.get_doc({
            "doctype": "D2D Demand Master",
            **record
        })
        new_entries.append(new_entry)
        
        # Delete the original record
        frappe.delete_doc("D2D Demand Master", record["name"])
    
    # Insert all new records in bulk
    for new_entry in new_entries:
        new_entry.insert()
    
    frappe.db.commit()
    # Publish a real-time event to notify the frontend
    # frappe.publish_realtime(
    #     event="update_job_status",
    #     message={"status": "Successful"},  # Data for the field
    #     user=frappe.session.user  # Target user
    # )
    

