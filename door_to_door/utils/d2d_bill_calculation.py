from door_to_door.utils.common import get_formatted_address_from_d2d_id
import frappe
from frappe.utils import today, getdate, cint, cstr, now, time_diff_in_seconds
from rental.utils.demand import _get_current_fiscal_year
from rental.utils import _get_last_fiscal_year
from erpnext.accounts.utils import get_fiscal_year
from door_to_door.controllers.queries import mask_sensitive_data

def get_tax_amount_v2(d2d_connection, ulb, only_arrear=False):
    # Get the current period months and fiscal year
    ulb_map = frappe.get_cached_value(
        "D2D Billing Period Mapping", {"ulb": ulb}, ["billing_period", "ulb"], as_dict=1
    )
    current_month, current_fiscal_year = get_current_month_and_fiscal_year()
    current_period_months, current_fiscal_years = get_period_months(
        current_month, ulb_doc=ulb_map, current_fiscal_year=current_fiscal_year
    )
    # Get current fees and arrears fees using SQL queries
    arrears_fees_data = get_arrears_fees(
        d2d_connection, current_period_months, current_fiscal_years, ulb_map
    )
    if only_arrear:
        return arrears_fees_data, current_period_months, current_fiscal_years
    current_fees_data = get_current_fees(
        d2d_connection, current_period_months, current_fiscal_years, ulb=ulb
    )
    return {
        "current_fees_data": current_fees_data,
        "arrears_fees_data": arrears_fees_data,
    }


def get_current_month_and_fiscal_year():
    current_month = getdate(today()).month
    current_fiscal_year = _get_current_fiscal_year(today())
    return current_month, current_fiscal_year


def get_period_months(month, ulb_doc, current_fiscal_year):
    """Returns the applicable months and fiscal years based on billing period and demand generation settings."""
    month = cint(month)
    demand_generate = "End of Period"
    billing_period = ulb_doc.billing_period

    if billing_period == "Monthly":
        return _get_monthly_periods(month, demand_generate, current_fiscal_year)
    else:  # Default to Yearly
        return _get_annual_periods(demand_generate, current_fiscal_year)


def _get_monthly_periods(month, demand_generate, current_fiscal_year):
    """Handles monthly periods."""
    if demand_generate == "End of Period":
        if month == 4:  # Special handling for April
            last_fiscal_year = _get_last_fiscal_year()
            return [cstr(month - 1)], [current_fiscal_year, last_fiscal_year]
        if cint(month) == 1:
            return [cstr(month), "12"], [current_fiscal_year]
        else:
            return [cstr(month), cstr(month - 1)], [current_fiscal_year]
    return [cstr(month)], [current_fiscal_year]


def _get_annual_periods(demand_generate, current_fiscal_year):
    """Handles annual periods."""
    months = [cstr(i) for i in range(1, 13)]
    if demand_generate == "End of Period":
        last_fiscal_year = _get_last_fiscal_year()
        return months, [current_fiscal_year, last_fiscal_year]
    return months, [current_fiscal_year]


# Fetch fees for the current period
def get_current_fees(d2d_id, current_period_months, current_fiscal_year, ulb=None):
    d2d_demand_table_name = get_demand_table_name(ulb, table_name=True)
    query = f"""
		SELECT type, SUM(amount) AS total_amount
		FROM `{d2d_demand_table_name}`
		WHERE d2d_id = %s AND month IN %s AND assessment_year IN %s AND cleared = 0 AND cancelled = 0
		GROUP BY type
	"""
    return frappe.db.sql(
        query,
        (d2d_id, tuple(current_period_months), tuple(current_fiscal_year)),
        as_dict=True,
    )


# Fetch arrears fees
def get_arrears_fees(d2d_id, current_period_months, current_fiscal_year, ulb_doc):
    # Base query
    d2d_demand_table_name = get_demand_table_name(ulb_doc.get("ulb"), table_name=True)
    assessment_year = get_fiscal_year(today(), as_dict=True).name
    base_query = f"""
		SELECT type, SUM(amount) AS total_amount,
		SUM(CASE WHEN assessment_year = %s AND type = "Penalty" THEN amount ELSE 0 END) AS current_lok_adalat_penalty
		FROM `{d2d_demand_table_name}`
		WHERE d2d_id = %s AND cleared = 0 AND cancelled = 0
	"""

    params = (assessment_year,)
    # Additional conditions based on billing period
    if ulb_doc.get("billing_period") != "Yearly":
        conditions = "AND (month NOT IN %s OR assessment_year NOT IN %s)"
        params += (d2d_id, tuple(current_period_months), tuple(current_fiscal_year))
    else:
        conditions = "AND assessment_year NOT IN %s"
        params += (d2d_id, tuple(current_fiscal_year))

    query = f"{base_query} {conditions} GROUP BY type"
    return frappe.db.sql(query, params, as_dict=True)


def bulk_d2d_bill_create_with_logging(creator_name, batch, bill_date, due_date, month, year, billing_type="Monthly"):
    """
    Bulk create or update D2D bills with comprehensive logging back to Door To Door Bill Creator
    """
    if not batch:
        return
    
    # Initialize counters and logs
    created_count = 0
    updated_count = 0
    error_count = 0
    processing_log = ""
    error_log = ""
    
    try:
        # Get all D2D IDs from the batch
        d2d_ids = [conn["name"] for conn in batch]
        ulb = batch[0]["ulb"] if batch else None
        
        processing_log += f"Starting bulk bill processing for {len(batch)} connections...\n"
        
        # Build filters for existing bills check
        filters = {
            "assessment_year": year,
            "ulb": ulb,
            "reversed": 0,
            "d2d_id": ["in", d2d_ids]
        }
        
        # For monthly billing, include month in filter
        if billing_type == "Monthly" and month:
            filters["month"] = month
        
        # Get existing bills in one query
        existing_bills = frappe.get_all(
            "D2D Bill", 
            filters=filters, 
            fields=["name", "d2d_id"]
        )
        
        # Create a set of existing D2D IDs for quick lookup
        existing_d2d_ids = {bill["d2d_id"] for bill in existing_bills}
        
        processing_log += f"Found {len(existing_bills)} existing bills that will be updated.\n"
        
        # Process each connection with optimized logging for large datasets
        batch_size = len(batch)
        log_interval = max(100, batch_size // 100)  # Log every 1% or minimum 100 records
        failed_records = []
        
        for i, conn in enumerate(batch, 1):
            try:
                result = d2d_bill_create(conn, bill_date, due_date, month, year, billing_type)
                
                if conn["name"] in existing_d2d_ids:
                    updated_count += 1
                else:
                    created_count += 1
                
                # Only log progress at intervals for large datasets
                if i % log_interval == 0 or i == batch_size:
                    progress_percent = (i / batch_size) * 100
                    processing_log += f"Progress: {i}/{batch_size} ({progress_percent:.1f}%) - Created: {created_count}, Updated: {updated_count}, Errors: {error_count}\n"
                    
                    # Update status in real-time for large batches
                    if batch_size > 1000 and i % (log_interval * 5) == 0:
                        frappe.db.set_value("Door To Door Bill Creator", creator_name, {
                            "bills_created": created_count,
                            "bills_updated": updated_count,
                            "error_count": error_count,
                            "processing_log": (frappe.db.get_value("Door To Door Bill Creator", creator_name, "processing_log") or "") + processing_log
                        })
                        frappe.db.commit()
                        processing_log = ""  # Reset log to prevent memory buildup
                    
            except Exception as e:
                error_count += 1
                failed_records.append({"d2d_id": conn['name'], "error": str(e)})
                
                # Only log first 50 errors to prevent log overflow
                if len(failed_records) <= 50:
                    error_log += f"D2D ID {conn['name']}: {str(e)}\n"
                elif len(failed_records) == 51:
                    error_log += f"... and {error_count - 50} more errors (check system logs for details)\n"
                
                frappe.log_error(f"Error processing D2D connection {conn['name']}: {str(e)}")
        
        # Add summary of failed records if any
        if failed_records:
            processing_log += f"\nFailed Records Summary: {len(failed_records)} total failures\n"
            if len(failed_records) > 50:
                processing_log += f"First 50 errors logged above. Check Error Log in Frappe for complete details.\n"
        
        # Determine final status
        if error_count == 0:
            status = "Completed"
            processing_log += f"All bills processed successfully! Created: {created_count}, Updated: {updated_count}\n"
        elif error_count < len(batch):
            status = "Partially Completed"
            processing_log += f"Processing completed with some errors. Created: {created_count}, Updated: {updated_count}, Errors: {error_count}\n"
        else:
            status = "Failed"
            processing_log += f"Processing failed for all connections. Total errors: {error_count}\n"
        
        # Update the Door To Door Bill Creator with final results
        frappe.db.set_value("Door To Door Bill Creator", creator_name, {
            "processing_status": status,
            "bills_created": created_count,
            "bills_updated": updated_count,
            "error_count": error_count,
            "processing_log": (frappe.db.get_value("Door To Door Bill Creator", creator_name, "processing_log") or "") + processing_log,
            "error_log": (frappe.db.get_value("Door To Door Bill Creator", creator_name, "error_log") or "") + error_log,
            "processing_end_time": now() if status in ["Completed", "Failed", "Partially Completed"] else None
        })
        
        # Calculate and update duration if completed
        if status in ["Completed", "Failed", "Partially Completed"]:
            start_time = frappe.db.get_value("Door To Door Bill Creator", creator_name, "processing_start_time")
            if start_time:
                duration_seconds = time_diff_in_seconds(now(), start_time)
                minutes = int(duration_seconds // 60)
                seconds = int(duration_seconds % 60)
                frappe.db.set_value("Door To Door Bill Creator", creator_name, "processing_duration", f"{minutes}m {seconds}s")
        
        frappe.db.commit()
        
    except Exception as e:
        # Handle any critical errors during bulk processing
        error_msg = f"Critical error during bulk processing: {str(e)}\n"
        error_log += error_msg
        processing_log += error_msg
        
        try:
            frappe.db.set_value("Door To Door Bill Creator", creator_name, {
                "processing_status": "Failed",
                "bills_created": created_count,
                "bills_updated": updated_count,
                "error_count": error_count + 1,
                "processing_log": (frappe.db.get_value("Door To Door Bill Creator", creator_name, "processing_log") or "") + processing_log,
                "error_log": (frappe.db.get_value("Door To Door Bill Creator", creator_name, "error_log") or "") + error_log,
                "processing_end_time": now()
            })
            frappe.db.commit()
        except:
            frappe.log_error(f"Failed to update Door To Door Bill Creator status: {str(e)}")


def bulk_d2d_bill_create(batch, bill_date, due_date, month, year, billing_type="Monthly"):
    """
    Legacy bulk create function - kept for backward compatibility
    """
    if not batch:
        return
    
    # Get all D2D IDs from the batch
    d2d_ids = [conn["name"] for conn in batch]
    ulb = batch[0]["ulb"] if batch else None
    
    # Build filters for existing bills check
    filters = {
        "assessment_year": year,
        "ulb": ulb,
        "reversed": 0,
        "d2d_id": ["in", d2d_ids]
    }
    
    # For monthly billing, include month in filter
    if billing_type == "Monthly" and month:
        filters["month"] = month
    
    # Get existing bills in one query
    existing_bills = frappe.get_all(
        "D2D Bill", 
        filters=filters, 
        fields=["name", "d2d_id"]
    )
    
    # Create a set of existing D2D IDs for quick lookup
    existing_d2d_ids = {bill["d2d_id"] for bill in existing_bills}
    
    # Process each connection
    created_count = 0
    updated_count = 0
    
    for conn in batch:
        try:
            result = d2d_bill_create(conn, bill_date, due_date, month, year, billing_type)
            if conn["name"] in existing_d2d_ids:
                updated_count += 1
            else:
                created_count += 1
        except Exception as e:
            frappe.log_error(f"Error processing D2D connection {conn['name']}: {str(e)}")
    
    frappe.logger().info(f"Bulk D2D Bill processing completed: {created_count} created, {updated_count} updated")


def d2d_bill_create(d2d_fields, bill_date, due_date, month, year, billing_type="Monthly"):
    # Validate essential fields - only D2D ID and ULB are required
    if not d2d_fields.get("name"):
        raise frappe.ValidationError("D2D ID is required for bill creation")
    
    if not d2d_fields.get("ulb"):
        raise frappe.ValidationError("ULB is required for bill creation")
    
    # Check if bill already exists for this ULB, fiscal year, and D2D connection
    filters = {
        "assessment_year": year,
        "d2d_id": d2d_fields["name"],
        "ulb": d2d_fields["ulb"],
        "reversed": 0,
    }
    
    if billing_type == "Monthly" and month:
        filters["month"] = month
    
    d2d_bill = frappe.db.get_value("D2D Bill", filters, "name")
    
    if d2d_bill:
        # Bill already exists, update it
        db = frappe.get_doc("D2D Bill", d2d_bill)
        frappe.logger().info(f"Updating existing D2D Bill: {d2d_bill} for D2D ID: {d2d_fields['name']}")
    else:
        # Create new bill
        db = frappe.new_doc("D2D Bill")
        frappe.logger().info(f"Creating new D2D Bill for D2D ID: {d2d_fields['name']}")
    colony_name = get_name("Colony", "colony", d2d_fields.get("colony")) or ""
    ward_name = get_name("Ward", "ward_name", d2d_fields.get("ward")) or ""
    zone_name = get_name("Zone", "zone_name", d2d_fields.get("zone")) or ""
    db.update(
        {
            "naming_series": f"DB-.{d2d_fields['ulb']}.-.######.",
            "ulb": d2d_fields["ulb"],
            "d2d_id": d2d_fields["name"],
            "month": month,
            "assessment_year": year,
            "bill_date": bill_date,
            "due_date": due_date,
            "property_type": d2d_fields.get("property_type") or "",
            "rate_zone": d2d_fields.get("rate_zone") or "",
            "rate_type": d2d_fields.get("rate_type") or "",
            "usage_factor": d2d_fields.get("usage_factor") or "",
            "colony": colony_name,
            "ward": ward_name,
            "zone": zone_name,
            "connection_date": d2d_fields.get("start_date") or d2d_fields.get("connection_date"),
            "billing_type": billing_type,
            "active": 1,
            "reversed": 0,
        }
    )

    db.update(
        {
            "consumer_name": d2d_fields.get("applicant_name_in_english") or d2d_fields.get("applicant_name") or "",
            "mobile_number": d2d_fields.get("mobile_number") or d2d_fields.get("mobile") or "",
            "aadhar_number": mask_sensitive_data(d2d_fields.get("aadhaar_number")) or mask_sensitive_data(d2d_fields.get("aadhar_number")) or "",
        }
    )

    db.address = get_formatted_address_from_d2d_id(d2d_fields.get("name")) or "Address not available"

    db.save(ignore_permissions=True)
    return db

def get_name(doctype, name_field, value):
    return frappe.db.get_value(doctype, value, name_field) if value else ""

def get_d2d_bill_details(
    d2d_id=None, month=None, year=None, ward=None, zone=None, colony=None, ulb=None
):
    filters = []

    if d2d_id:
        filters.append(["d2d_id", "=", d2d_id])
    if month:
        filters.append(["month", "=", month])
    if year:
        filters.append(["year", "=", year])
    if ward:
        filters.append(["ward", "=", ward])
    if zone:
        filters.append(["zone", "=", zone])
    if colony:
        filters.append(["colony", "=", colony])
    if ulb:
        filters.append(["ulb", "=", ulb])

    d2d_bill_details = frappe.get_all("D2D Bill", filters=filters, fields=["*"])
    return d2d_bill_details
