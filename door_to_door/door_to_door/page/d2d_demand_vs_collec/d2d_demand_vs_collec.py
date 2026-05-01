# Add these functions to your existing collection_ward_zone.py file

import frappe
from door_to_door.utils.common import  get_logo, is_bulk_user

from erpnext.accounts.utils import get_fiscal_year
from frappe.utils import today
from frappe import _
from frappe.utils.xlsxutils import make_xlsx
from frappe.utils.pdf import get_pdf
from door_to_door.utils.common import get_logo, is_bulk_user
from datetime import datetime
import frappe

@frappe.whitelist()
def get_record(for_excel=False, for_pdf=False, **kwargs):
    """
    Get demand vs collection data from D2D ULB Demand Collection Summary
    """
    applied_filters = frappe.parse_json(kwargs or {})

    assessment_year = (
        applied_filters.get("ass_year")
        or get_fiscal_year(today(), as_dict=True)["name"]
    )
    
    ulb = applied_filters.get("ulb")
    ward = applied_filters.get("ward")
    property_type = applied_filters.get("property_type")
    
    if not ulb or not assessment_year:
        frappe.throw(_("ULB and Assessment Year are required"))
    
    # Check if summary exists for this ULB and year
    summary_name = f"D2D-ULB-{assessment_year.split('-')[0]}-{ulb}"
    
    if not frappe.db.exists("D2D ULB Demand Collection Summary", summary_name):
        # Generate summary if it doesn't exist
        try:
            from door_to_door.door_to_door.doctype.d2d_ulb_demand_collection_summary.d2d_ulb_demand_collection_summary import generate_summary
            
            frappe.msgprint(_("Generating summary for the first time. Please wait..."))
            summary_name = generate_summary(ulb, assessment_year)
            
            if not summary_name:
                frappe.throw(_("Failed to generate summary. Please try again."))
        except Exception as e:
            frappe.log_error(f"Error generating summary: {str(e)}", "Demand Collection Report")
            frappe.throw(_("Summary not available for selected ULB and Year. Please generate it first."))
    
    # Fetch summary document
    summary_doc = frappe.get_doc("D2D ULB Demand Collection Summary", summary_name)
    
    # Get ward-wise data from child table
    results = []
    
    for ward_row in summary_doc.ward_wise_summary:
        # Apply ward filter if specified
        if ward and ward_row.ward != ward:
            continue
        
        # Apply property type filter if needed
        # Note: Property type filtering would need to be added to the summary generation
        # For now, we'll include all wards
        
        ward_data = {
            "ward": ward_row.ward,
            "ward_name": ward_row.ward_name,
            "total_connection": ward_row.total_consumers,
            "current_year_demand": ward_row.current_demand,
            "arrear_demand": ward_row.arrear_demand,
            "demand": ward_row.total_demand,
            "current_year_collection": ward_row.current_collection,
            "arrear_collection": ward_row.arrear_collection,
            "collection": ward_row.total_collection,
            "collection_percentage": ward_row.collection_efficiency
        }
        
        results.append(ward_data)
    
    # If no ward filter and no results, return message
    if not results:
        if ward:
            frappe.msgprint(_("No data found for the selected ward"))
        else:
            frappe.msgprint(_("No ward data available in the summary"))
        return []
    
    # Sort by ward
    results = sorted(results, key=lambda x: x['ward'])
    print("Results: ", results)
    # Handle Excel export
    if for_excel:
        return generate_excel(
            results,
            "D2D Demand VS Collection Report",
            "collection_summary",
            assessment_year,
            ulb
        )
    
    # Handle PDF export
    if for_pdf:
        return generate_pdf(
            results,
            assessment_year,
            ulb,
            "D2D Demand VS Collection Report",
            "collection_summary",
        )
    
    return results


@frappe.whitelist()
def regenerate_summary_for_report(ulb, assessment_year):
    """
    Regenerate the summary if user wants fresh data
    """
    try:
        from door_to_door.door_to_door.doctype.d2d_ulb_demand_collection_summary.d2d_ulb_demand_collection_summary import (
            generate_summary,
            regenerate_summary
        )
        
        summary_name = f"D2D-ULB-{assessment_year.split('-')[0]}-{ulb}"
        
        if frappe.db.exists("D2D ULB Demand Collection Summary", summary_name):
            # Regenerate existing summary
            result = regenerate_summary(summary_name)
            return {
                "success": True,
                "message": "Summary regenerated successfully"
            }
        else:
            # Generate new summary
            new_summary = generate_summary(ulb, assessment_year)
            return {
                "success": True,
                "message": "Summary generated successfully",
                "summary_name": new_summary
            }
    except Exception as e:
        frappe.log_error(f"Error regenerating summary: {str(e)}", "Demand Collection Report")
        return {
            "success": False,
            "message": f"Failed to regenerate summary: {str(e)}"
        }


def generate_excel(results, report_title, type_of_report, assessment_year, ulb):
    """
    Generate Excel file from summary data
    """
    data = []
    
    # Get ULB name
    ulb_name = frappe.db.get_value("ULB", ulb, "ulb_name") or ulb

    if results and type_of_report == "collection_summary":
        # Add title rows
        title_row = [f"{ulb_name} - Demand Vs Collection Report ({assessment_year})"]
        data.append(title_row)
        data.append([])  # Empty row
        
        # Headers
        headers = [
            _("Ward No."),
            _("Ward Name"),
            _("Total D2D Connection"),
            _("Current Year Demand"),
            _("Arrear Demand"),
            _("Total Demand"),
            _("Current Year Collection"),
            _("Arrear Collection"),
            _("Total Collection"),
            _("Percentage"),
        ]
        data.append(headers)
        
        # Data rows
        total_connections = 0
        total_curr_demand = 0
        total_arr_demand = 0
        total_demand = 0
        total_curr_collection = 0
        total_arr_collection = 0
        total_collection = 0
        
        for result in results:
            row_data = [
                result.get("ward", ""),
                result.get("ward_name", ""),
                result.get("total_connection", 0),
                result.get("current_year_demand", 0),
                result.get("arrear_demand", 0),
                result.get("demand", 0),
                result.get("current_year_collection", 0),
                result.get("arrear_collection", 0),
                result.get("collection", 0),
                result.get("collection_percentage", 0),
            ]
            data.append(row_data)
            
            # Calculate totals
            total_connections += result.get("total_connection", 0)
            total_curr_demand += result.get("current_year_demand", 0)
            total_arr_demand += result.get("arrear_demand", 0)
            total_demand += result.get("demand", 0)
            total_curr_collection += result.get("current_year_collection", 0)
            total_arr_collection += result.get("arrear_collection", 0)
            total_collection += result.get("collection", 0)
        
        # Add total row
        overall_percentage = (total_collection / total_demand * 100) if total_demand > 0 else 0
        total_row = [
            "Total",
            "",
            total_connections,
            total_curr_demand,
            total_arr_demand,
            total_demand,
            total_curr_collection,
            total_arr_collection,
            total_collection,
            round(overall_percentage, 2)
        ]
        data.append(total_row)

    xlsx_file = make_xlsx(data, report_title or _("D2D Demand Vs Collection Report"))
    frappe.local.response.filename = f"DemandVsCollection_{ulb_name}_{assessment_year}.xlsx"
    frappe.local.response.filecontent = xlsx_file.getvalue()
    frappe.local.response.type = "download"
    return frappe.local.response


def generate_pdf(results, assessment_year, ulb, report_title, title):
    """
    Generate PDF from summary data
    """
    ulb_name = frappe.db.get_value("ULB", ulb, "ulb_name") or ulb
    
    # Calculate totals for summary section
    total_connections = sum(r.get("total_connection", 0) for r in results)
    total_demand = sum(r.get("demand", 0) for r in results)
    total_collection = sum(r.get("collection", 0) for r in results)
    total_outstanding = total_demand - total_collection
    overall_percentage = (total_collection / total_demand * 100) if total_demand > 0 else 0
    
    html_content = frappe.render_template(
        "door_to_door/templates/pdf/d2d_demand_vs_collection.html",
        {
            "transactions": results,
            "report_time": datetime.now(),
            "assessment_year": assessment_year,
            "title": title,
            "report_title": report_title,
            "logo_url": get_logo(),
            "ulb": ulb,
            "ulb_name": ulb_name,
            "total_connections": total_connections,
            "total_demand": total_demand,
            "total_collection": total_collection,
            "total_outstanding": total_outstanding,
            "overall_percentage": round(overall_percentage, 2)
        },
    )

    pdf = get_pdf(html_content, {"orientation": "Landscape"})
    frappe.local.response.filename = f"{report_title}_{ulb_name}_{assessment_year}.pdf"
    frappe.local.response.filecontent = pdf
    frappe.local.response.type = "download"
    return frappe.local.response