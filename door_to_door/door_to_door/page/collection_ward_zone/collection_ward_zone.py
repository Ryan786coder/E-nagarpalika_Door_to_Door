import math
import json
from door_to_door.utils.common import get_logo, is_bulk_user
# from door_to_door.utils.decorator import timed
import frappe
from frappe.utils import getdate, now, cstr
from datetime import datetime
import io
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.utils import get_column_letter
from frappe.utils.background_jobs import enqueue
from frappe.utils.file_manager import save_file
from frappe.utils.pdf import get_pdf
from frappe.desk.reportview import get_match_cond



PDF_IMMEDIATE_THRESHOLD = 10
EXCEL_IMMEDIATE_THRESHOLD = 10


@frappe.whitelist()
# @timed(label="Collection ward wise report")
def get_cashdesk_data(filters=None, start=0, limit=20):
    try:

        if isinstance(filters, str):
            filters = json.loads(filters)
        filters = filters or {}
        start = int(start or 0)
        limit = int(limit or 20)    
        if isinstance(filters, str):
            filters = json.loads(filters)
        filters = filters or {}

        start = int(start or 0)
        limit = int(limit or 20)
        

        match_cond_cd = get_match_cond("Cash Desk") or ""
        match_cond_d2d = get_match_cond("D2D Connection") or ""

        if match_cond_cd:
            match_cond_cd = match_cond_cd.replace("`tabCash Desk`", "cd")
            match_cond_cd = match_cond_cd.lstrip().lstrip("and ").lstrip("AND ")

        if match_cond_d2d:
            match_cond_d2d = match_cond_d2d.replace("`tabD2D Connection`", "conn")
            match_cond_d2d = match_cond_d2d.lstrip().lstrip("and ").lstrip("AND ")


        # ------------------------------------------------------------
        # COMMON FILTERS
        # ------------------------------------------------------------
        where_cd = [
            "cd.payment_status = 'Completed'",
            "cd.delete_bill_payment_receipt = 0"
        ]

        where_cm = [
            "cm.delete_credit = 0",
            "cm.is_reverse = 0",
            "cm.cashdesk_id is null"
        ]
        
        # Role-based filter 
        user_roles = frappe.get_roles()

        if "D2D Bulk User" not in user_roles:
            where_cd.append("conn1.bulk_property_type = 0")
            where_cm.append("conn.bulk_property_type = 0")

        if match_cond_cd:
            where_cd.append(match_cond_cd)

        if match_cond_d2d:
            where_cm.append(match_cond_d2d)

        args = {}

        from_date = filters.get("from_date")
        to_date = filters.get("to_date")

        if from_date and to_date:
            fd = frappe.utils.getdate(from_date)
            td = frappe.utils.getdate(to_date)
            if fd > td:
                frappe.throw("From Date cannot be greater than To Date.")


        if filters.get("ulb"):
            where_cd.append("cd.ulb = %(ulb)s")
            where_cm.append("cm.ulb = %(ulb)s")
            args["ulb"] = filters.get("ulb")


        if filters.get("from_date"):
            args["from_date"] = getdate(filters.get("from_date"))
            where_cd.append("cd.posting_date >= %(from_date)s")
            where_cm.append("cm.posting_date >= %(from_date)s")

        if filters.get("to_date"):
            args["to_date"] = getdate(filters.get("to_date"))
            where_cd.append("cd.posting_date <= %(to_date)s")
            where_cm.append("cm.posting_date <= %(to_date)s")

        if filters.get("collected_by"):
            where_cd.append("cd.owner = %(collected_by)s")
            where_cm.append("cm.owner = %(collected_by)s")
            args["collected_by"] = filters.get("collected_by")

        if filters.get("ward"):
            where_cd.append("conn1.ward = %(ward)s")
            where_cm.append("conn.ward = %(ward)s")
            args["ward"] = filters.get("ward")

        if filters.get("zone"):
            where_cd.append("conn1.zone = %(zone)s")
            where_cm.append("conn.zone = %(zone)s")
            args["zone"] = filters.get("zone")

        where_cd_sql = " AND ".join(where_cd)
        where_cm_sql = " AND ".join(where_cm)

        
        # ------------------------------------------------------------
        # COUNT QUERY
        # ------------------------------------------------------------
        count_sql = f"""
            SELECT
                (
                    SELECT COUNT(*)
                    FROM `tabCash Desk` cd
                    LEFT JOIN `tabD2D Connection` conn1 ON conn1.name = cd.d2d_id
                    LEFT JOIN `tabWard` w ON w.name = conn1.ward
                    LEFT JOIN `tabZone` z ON z.name = conn1.zone
                    WHERE {where_cd_sql}
                )
                +
                (
                    SELECT COUNT(*)
                    FROM `tabD2D Credit Master` cm
                    LEFT JOIN `tabD2D Connection` conn ON conn.name = cm.d2did
                    LEFT JOIN `tabWard` w2 ON w2.name = conn.ward
                    LEFT JOIN `tabZone` z2 ON z2.name = conn.zone
                    WHERE {where_cm_sql}
                ) AS total
        """

        total = frappe.db.sql(count_sql, args, as_dict=1)[0].total or 0
        if limit == 0:
            limit = total if total else 1

        total_pages = max(1, math.ceil(total / limit))
        # ------------------------------------------------------------
        # MAIN QUERY (UNION ALL)
        # ------------------------------------------------------------
        main_sql = f"""
            SELECT *
            FROM (

                SELECT
                    cd.name AS receipt_no,
                    u.ulb_code AS ulb_code,
                    u.ulb_name AS ulb_name,
                    cd.d2d_id AS d2d_id,
                    cd.old_d2d_id AS old_d2d_id,
                    conn1.start_date AS connection_start_date,
                    conn1.quantity_rate_type AS quantity_rate_type,
                    uf.usage_factor_test AS usage_factor_test,
                    conn1.firm_name AS organisation_name,
                    conn1.indore_or_quantity_rate_type as indore_rate_type,
                    conn1.bulk_property_type,
                    COALESCE(
                        NULLIF(conn1.applicant_name_in_english, ''),
                        conn1.applicant_name_in_hindi
                    ) AS consumer_name,
                    cd.mobile_number AS mobile_number,
                    cd.address AS address,
                    cd.total_payable AS total_payable,
                    cd.posting_date AS posting_date,
                    cd.owner AS owner,
                    w.name AS ward,
                    z.name AS zone,
                    w.ward_name AS ward_name,
                    z.zone_name AS zone_name,
                    CASE
                        WHEN cd.other_payment_method = 1 THEN cd.payment_method
                        ELSE TRIM(TRAILING ', ' FROM CONCAT(
                            IF(cd.cash = 1, 'Cash, ', ''),
                            IF(cd.cheque = 1, 'Cheque, ', ''),
                            IF(cd.pos = 1, 'POS, ', ''),
                            IF(cd.upi = 1, 'UPI, ', '')
                        ))
                    END AS collection_type,
                    cd.mode_of_collection AS mode_of_payment,
                    'Completed' AS payment_status,
                    cd.remarks AS remarks,
                    1 AS sort_order
                FROM `tabCash Desk` cd
                LEFT JOIN `tabD2D Connection` conn1 ON conn1.name = cd.d2d_id
                LEFT JOIN `tabD2D Usage Factor` uf ON uf.name = conn1.usage_factor
                LEFT JOIN `tabULB` u ON u.name = cd.ulb
                LEFT JOIN `tabWard` w ON w.name = conn1.ward
                LEFT JOIN `tabZone` z ON z.name = conn1.zone
                WHERE {where_cd_sql}

                UNION ALL

                SELECT
                    cm.receipt_no AS receipt_no,
                    u.ulb_code AS ulb_code,
                    u.ulb_name AS ulb_name,
                    cm.d2did AS d2d_id,
                    cm.oldid AS old_d2d_id,
                    conn.start_date AS connection_start_date,
                    conn.quantity_rate_type AS quantity_rate_type,
                    uf.usage_factor_test AS usage_factor_test,
                    conn.firm_name AS organisation_name,
                    conn.indore_or_quantity_rate_type as indore_rate_type,
                    conn.bulk_property_type,
                    COALESCE(
                        NULLIF(conn.applicant_name_in_english, ''),
                        conn.applicant_name_in_hindi
                    ) AS consumer_name,
                    conn.mobile_number AS mobile_number,
                    CONCAT_WS(', ',
                        conn.house_number_in_english,
                        conn.colony_name,
                        conn.city,
                        conn.postal_code
                    ) AS address,
                    cm.amount AS total_payable,
                    cm.posting_date AS posting_date,
                    cm.cashier_id AS owner,
                    w.name AS ward,
                    z.name AS zone,
                    w.ward_name AS ward_name,
                    z.zone_name AS zone_name,
                    cm.credit_type AS collection_type,
                    cm.credit_type AS mode_of_payment,
                    'Completed' AS payment_status,
                    cm.remark AS remarks,
                    2 AS sort_order
                FROM `tabD2D Credit Master` cm
                LEFT JOIN `tabD2D Connection` conn ON conn.name = cm.d2did
                LEFT JOIN `tabD2D Usage Factor` uf ON uf.name = conn.usage_factor
                LEFT JOIN `tabULB` u ON u.name = cm.ulb
                LEFT JOIN `tabWard` w ON w.name = conn.ward
                LEFT JOIN `tabZone` z ON z.name = conn.zone
                WHERE {where_cm_sql}

            ) data
            ORDER BY ward ASC, sort_order ASC, posting_date DESC
            LIMIT %(start)s, %(limit)s
        """

        args["start"] = start
        args["limit"] = limit

        rows = frappe.db.sql(main_sql, args, as_dict=1, debug=1)
        # ------------------------------------------------------------
        # FINAL OUTPUT
        # ------------------------------------------------------------
        records = []
        for r in rows:
            ct = (r.get("collection_type") or "").rstrip(", ")
            owner = frappe.db.get_value("User", r.get("owner"), "full_name") or r.get("owner")   
            r["consumer_name"] = format_consumer(r)
            
            records.append({
                "receipt_no": r.get("receipt_no"),
                "ulb_code": r.get("ulb_code"),
                "ulb_name": r.get("ulb_name"),
                "d2d_id": r.get("d2d_id"),
                "old_d2d_id": r.get("old_d2d_id"),
                "connection_start_date": r.get("connection_start_date"),
                "quantity_rate_type": r.get("quantity_rate_type"),
                "indore_rate_type": r.get("indore_rate_type"),
                "consumer_name": r["consumer_name"],
                "organisation_name": r.get("organisation_name"),
                "usage_factor": r.get("usage_factor_test"),
                "mobile_number": r.get("mobile_number"),
                "address": r.get("address"),
                "total_payable": r.get("total_payable"),
                "posting_date": r.get("posting_date").strftime("%Y-%m-%d") if r.get("posting_date") else "",
                "collection_type": ct,
                "mode_of_payment": r.get("mode_of_payment"),
                "payment_status": "Completed",
                "owner": owner,
                "ward_name": r.get("ward_name"),
                "zone_name": r.get("zone_name"),
                "ward": r.get("ward"),
                "zone": r.get("zone"),
                "remarks": r.get("remarks"),
                "bulk_property_type": r.get("bulk_property_type"),
            })
            

        return {
            "records": records,
            "total": total,
            "total_pages": total_pages
        }
        
    except Exception as e:
        frappe.log_error(str(e), "Collection Ward Zone")
        frappe.throw(f"Error fetching data: {str(e)}")


def format_consumer(row):
    consumer = row.get("consumer_name") or ""
    firm = row.get("organisation_name") or ""

    is_bulk = str(row.get("bulk_property_type")) == "0"

    if is_bulk and firm:
        if consumer and "C/O" not in consumer:
            return f"{firm} C/O {consumer}".strip()
        if not consumer:
            return firm

    return consumer

# ----------------------- D2D DOWNLOAD REPORT LOG FUNCTIONS -----------------------
def create_download_log(file_type, ulb_code=None, report_name="", status="Pending", total_records=0):
    """
    Create a record in D2D Download Report Log doctype - ONLY for enqueue jobs
    """
    try:
        # Check if D2D Download Report Log doctype exists
        if not frappe.db.exists("DocType", "D2D Download Report Log"):
            return None
        
        # Create the log document
        log_doc = frappe.get_doc({
            "doctype": "D2D Download Report Log",
            "file_type": file_type,
            "ulb_code": ulb_code,
            "report_name": report_name,
            "status": status,
            "total_records": total_records,
            "owner": frappe.session.user
        })
        log_doc.insert(ignore_permissions=True)
        frappe.db.commit()
        
        return log_doc
        
    except Exception as e:
        frappe.log_error(f"Failed to create download log: {str(e)}", "D2D Download Report Log")
        return None

def update_download_log(log_id, status, total_records=None, file_url=None, error_message=None):
    """
    Update existing download log record
    """
    try:
        if log_id and frappe.db.exists("D2D Download Report Log", log_id):
            log_doc = frappe.get_doc("D2D Download Report Log", log_id)
            
            if status:
                log_doc.status = status
            
            if total_records is not None:
                log_doc.total_records = total_records
            
            if file_url:
                log_doc.attach_file = file_url
            
            if error_message:
                log_doc.error = error_message[:500]  # Limit error message length
            
            log_doc.save(ignore_permissions=True)
            frappe.db.commit()
            
            return True
        return False
            
    except Exception as e:
        frappe.log_error(f"Failed to update download log: {str(e)}", "D2D Download Report Log")
        return False

# ----------------------- EXCEL GENERATION -----------------------
@frappe.whitelist()
def download_receipts_excel(filters=None):
    """
    Generate Excel file - use immediate download for < 10k records, background for >= 10k
    """
    try:
        if isinstance(filters, str):
            filters = json.loads(filters)
        
        # First get total record count
        data = get_cashdesk_data(filters=filters, start=0, limit=99999999)  # Just get total count
        total_records = data.get("total", 0)
        
        frappe.logger().info(f"Excel download request - Total records: {total_records}")
        
        # Check if records are less than threshold
        if total_records < EXCEL_IMMEDIATE_THRESHOLD:
            # Use immediate download for small datasets - NO LOG CREATION
            return download_excel_immediate(filters)
        
        # For large datasets, use background job WITH LOG
        # Create initial download log record
        history_doc = create_download_log(
            file_type="Excel",
            ulb_code=filters.get("ulb") if filters else None,
            report_name="Ward_Zone_Collection_Report",
            status="Processing",
            total_records=total_records
        )
        
        if not history_doc:
            return {
                "success": False,
                "message": "Failed to create download log. Please contact administrator."
            }
        
        # Start background job for large datasets
        frappe.enqueue(
            method=generate_excel_background,
            queue='long',
            timeout=30000,
            filters=filters,
            log_id=history_doc.name,
            job_name=f"Excel Export - {filters.get('ulb', 'Unknown')}"
        )
        
        return {
            "success": True,
            "status": "queued",
            "message": f"Generating Excel for {total_records:,} records (large file - this may take a moment)...",
            "log_id": history_doc.name,
            "background_job": True,
            "total_records": total_records
        }
        
    except Exception as e:
        frappe.log_error(f"Excel download error: {str(e)}", "Collection Ward Zone Excel")
        return {
            "success": False,
            "message": f"Failed to start Excel generation: {str(e)}"
        }

def generate_excel_background(filters, log_id):
    """
    Optimized background job to generate Excel for large datasets
    """
    try:
        frappe.logger().info(f"Starting Excel generation: {log_id}")
        update_download_log(log_id, "Processing")

        # Get ULB name
        ulb_name = "Unknown"
        if filters and filters.get("ulb"):
            ulb = frappe.db.get_value("ULB", filters.get("ulb"), "ulb_name", cache=True)
            if ulb:
                ulb_name = ulb

        # Create write-only workbook (CRITICAL)
        from openpyxl import Workbook
        wb = Workbook(write_only=True)
        #ws = wb.create_sheet(title="Collection Report")
        safe_title = clean_excel_sheet_name("Collection Report")
        ws = wb.create_sheet(title=safe_title)
        
        consumer_label = "Consumer Name"

        # Check if user has role
        if "D2D Bulk User" in frappe.get_roles():
            consumer_label = "Proprietor Name"

        # Headers
        headers = [
            "S.No", "Receipt No", "ULB Code", "ULB Name", "D2D ID", "Old D2D ID",
            consumer_label,"Connection Date","Quantity Rate Type", "Rate Type", "Usage Factor","Organisation Name" ,"Mobile Number", "Address", "Total Payable",
            "Collection Date", "Collection Type", "Mode of Payment",
            "Payment Status", "Collected By", "Ward", "Ward Name",
            "Zone", "Zone Name", "Remarks"
        ]

        ws.append(headers)

        # Batch fetching
        start = 0
        batch_size = 10000
        total_records = 0
        row_index = 1

        while True:
            data = get_cashdesk_data(filters=filters, start=start, limit=batch_size)
            records = data.get("records", [])

            if not records:
                break

            for row in records:
                ws.append([
                    row_index,
                    row.get("receipt_no", ""),
                    row.get("ulb_code", ""),
                    row.get("ulb_name", ""),
                    row.get("d2d_id", ""),
                    row.get("old_d2d_id", ""),
                    row.get("consumer_name", ""),
                    row.get("connection_start_date", ""),
                    row.get("indore_rate_type", ""),
                    row.get("quantity_rate_type", ""),
                    row.get("usage_factor", ""),
                    row.get("organisation_name", ""),
                    row.get("mobile_number", ""),
                    row.get("address", ""),
                    row.get("total_payable", 0),
                    row.get("posting_date", ""),
                    row.get("collection_type", ""),
                    row.get("mode_of_payment", ""),
                    row.get("payment_status", ""),
                    row.get("owner", ""),
                    row.get("ward", ""),
                    row.get("ward_name", ""),
                    row.get("zone", ""),
                    row.get("zone_name", ""),
                    row.get("remarks", "")
                ])
                row_index += 1

            total_records += len(records)
            start += batch_size

            frappe.logger().info(f"Processed {total_records} records...")

            # Update progress in log
            update_download_log(log_id, "Processing", total_records)

        if total_records == 0:
            update_download_log(log_id, "Failed", 0, error_message="No data found")
            return

        # Save file
        import io
        from datetime import datetime
        from frappe.utils.file_manager import save_file

        file_content = io.BytesIO()
        wb.save(file_content)
        file_content.seek(0)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        #final_file_name = f"{ulb_name}_collection_{timestamp}.xlsx"
        final_file_name = clean_filename(f"{ulb_name}_collection_{timestamp}.xlsx")

        file_doc = save_file(
            fname=final_file_name,
            content=file_content.read(),
            dt="D2D Download Report Log",
            dn=log_id,
            folder="Home/Attachments",
            is_private=1
        )

        frappe.logger().info(f"Excel generated successfully: {final_file_name}")

        update_download_log(
            log_id,
            "Completed",
            total_records,
            file_doc.file_url
        )

    except Exception as e:
        frappe.log_error(f"Excel generation failed: {str(e)}", "Excel Export")
        frappe.logger().error(str(e), exc_info=True)

        update_download_log(
            log_id,
            "Failed",
            error_message=str(e)[:500]
        )

# ----------------------- PDF GENERATION -----------------------
@frappe.whitelist()
def download_pdf_report(filters=None, report_type="full"):
    """
    Generate PDF report - use immediate download for < 2000 records, background for >= 2000
    """
    try:
        if isinstance(filters, str):
            filters = json.loads(filters)
        
        # First get total record count
        data = get_cashdesk_data(filters=filters, start=0, limit=1)  # Just get total count
        total_records = data.get("total", 0)
        
        frappe.logger().info(f"PDF download request - Total records: {total_records}, Type: {report_type}")
        
        # Check if records are less than threshold
        if total_records < PDF_IMMEDIATE_THRESHOLD:
            # Use immediate download for small datasets - NO LOG CREATION
            return download_pdf_immediate(filters, report_type)
        
        # For large datasets, use background job WITH LOG
        report_name_for_log = "Ward_Zone_Collection_Report"
        
        history_doc = create_download_log(
            file_type="PDF",
            ulb_code=filters.get("ulb") if filters else None,
            report_name=report_name_for_log,
            status="Processing",
            total_records=total_records
        )
        
        if not history_doc:
            return {
                "success": False,
                "message": "Failed to create download log. Please contact administrator."
            }
        
        # Start background job for large datasets
        frappe.enqueue(
            method=generate_pdf_background,
            queue='long',
            timeout=30000,
            filters=filters,
            report_type=report_type,
            log_id=history_doc.name,
            job_name=f"PDF Export - {filters.get('ulb', 'Unknown')}"
        )
        
        report_display_name = "Ward Zone Collection Summary" if report_type == "ward_zone" else "Collection Ward Zone Report"
        
        return {
            "success": True,
            "status": "queued",
            "message": f"Generating {report_display_name} for {total_records:,} records (large file - this may take a moment)...",
            "log_id": history_doc.name,
            "background_job": True,
            "total_records": total_records
        }
        
    except Exception as e:
        frappe.log_error(f"PDF download error: {str(e)}", "Collection Ward Zone PDF")
        return {
            "success": False,
            "message": f"Failed to start PDF generation: {str(e)}"
        }

def generate_pdf_background(filters, report_type, log_id):
    """
    Background job to generate PDF file for large datasets - WITH LOG
    """
    try:
        frappe.logger().info(f"Starting PDF background generation with log_id: {log_id}")
        
        # Update log status to Processing
        update_download_log(log_id, "Processing")
        
        # Get ULB name for file naming
        ulb_name = "Unknown"
        ulb_code = None
        if filters and filters.get("ulb"):
            ulb_code = filters.get("ulb")
            ulb = frappe.db.get_value("ULB", ulb_code, "ulb_name", cache=True)
            if ulb:
                ulb_name = ulb
        
        # Get data
        data = get_cashdesk_data(filters=filters, start=0, limit=99999999)
        records = data.get("records", [])
        total_records = len(records)
        
        frappe.logger().info(f"Fetched {total_records} records for PDF export")
        
        # Update record count
        update_download_log(log_id, "Processing", total_records)
        
        if not records:
            frappe.logger().warning("No data found for PDF export")
            update_download_log(log_id, "Failed", 0, error_message="No data found")
            return
        
        # Generate HTML based on report type
        if report_type == "ward_zone":
            html_content = generate_ward_zone_html(records, filters)
            report_name_for_log = "Ward_Zone_Collection_Report"
            final_file_name = f"{ulb_name}_ward_zone_summary_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
        else:
            html_content = generate_full_report_html(records, filters)
            report_name_for_log = "Ward_Zone_Collection_Report"
            final_file_name = f"{ulb_name}_collection_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
        
        # Generate PDF
        pdf_content = get_pdf(html_content, {
            "orientation": "Landscape",
            "page-size": "A4",
            "margin-top": "15mm",
            "margin-right": "15mm",
            "margin-bottom": "15mm",
            "margin-left": "15mm"
        })
        
        # Save file in Frappe
        file_doc = save_file(
            fname=final_file_name,
            content=pdf_content,
            dt="D2D Download Report Log",
            dn=log_id,
            folder="Home/Attachments",
            is_private=1
        )
        
        frappe.logger().info(f"PDF file saved: {final_file_name}")
        
        # Update download log with success
        update_download_log(log_id, "Completed", total_records, file_doc.file_url)
        
    except Exception as e:
        frappe.log_error(f"PDF generation failed: {str(e)}", "Collection Ward Zone PDF")
        frappe.logger().error(f"PDF generation error details: {str(e)}", exc_info=True)
        
        # Update log with failure
        update_download_log(log_id, "Failed", error_message=str(e)[:500])

# ----------------------- IMMEDIATE DOWNLOAD FUNCTIONS (NO LOG) -----------------------
@frappe.whitelist()
def download_excel_immediate(filters=None):
    """
    Generate Excel file immediately (without background job) for small datasets - NO LOG
    """

    import json
    import io
    import math
    import base64
    from decimal import Decimal
    from datetime import date, datetime
    from openpyxl import Workbook
    from openpyxl.styles import Font
    from openpyxl.utils import get_column_letter

    try:
        # -----------------------------
        # Parse filters
        # -----------------------------
        if isinstance(filters, str):
            filters = json.loads(filters)

        # Get ALL data (careful!)
        data = get_cashdesk_data(filters, start=0, limit=99999999)
        records = data.get("records", [])
        total_records = len(records)

        if not records:
            return {
                "success": False,
                "message": "No data found for selected filters"
            }

        # Safety limit
        if total_records > 100000:
            return {
                "success": False,
                "message": "Too many records. Use background export."
            }

        frappe.logger().info(f"Generating Excel for {total_records} records")

        # -----------------------------
        # Safe Value Handler
        # -----------------------------
        def safe_value(value):
            if value is None:
                return ""

            if isinstance(value, Decimal):
                return float(value)

            if isinstance(value, (datetime, date)):
                return value.strftime("%Y-%m-%d")

            if isinstance(value, float):
                if math.isnan(value) or math.isinf(value):
                    return ""

            if isinstance(value, (dict, list)):
                return str(value)

            return value

        # -----------------------------
        # Workbook (write-only mode)
        # -----------------------------
        wb = Workbook(write_only=True)
        ws = wb.create_sheet("Collection Report")
        
        consumer_label = "Consumer Name"

        # Check if user has role
        if "D2D Bulk User" in frappe.get_roles():
            consumer_label = "Proprietor Name"


        # -----------------------------
        # Headers
        # -----------------------------
        headers = [
            "S.No", "Receipt No", "ULB Code", "ULB Name", "D2D ID", "Old D2D ID",
            consumer_label, "Connection Date", "Quantity Rate Type", "Rate Type", "Usage Factor","Organisation Name", "Mobile Number", "Address", "Total Payable",
            "Collection Date", "Collection Type", "Mode of Payment",
            "Payment Status", "Collected By", "Ward", "Ward Name",
            "Zone", "Zone Name", "Remarks"
        ]

        ws.append(headers)

        # -----------------------------
        # Data Rows (FAST)
        # -----------------------------
        for idx, row in enumerate(records, 1):

            ws.append([
                idx,
                safe_value(row.get("receipt_no")),
                safe_value(row.get("ulb_code")),
                safe_value(row.get("ulb_name")),
                safe_value(row.get("d2d_id")),
                safe_value(row.get("old_d2d_id")),
                safe_value(row.get("consumer_name")),
                safe_value(row.get("connection_start_date")),
                safe_value(row.get("indore_rate_type")),
                safe_value(row.get("quantity_rate_type")),
                safe_value(row.get("usage_factor")),
                safe_value(row.get("organisation_name")),
                safe_value(row.get("mobile_number")),
                safe_value(row.get("address")),
                safe_value(row.get("total_payable")),
                safe_value(row.get("posting_date")),
                safe_value(row.get("collection_type")),
                safe_value(row.get("mode_of_payment")),
                safe_value(row.get("payment_status")),
                safe_value(row.get("owner")),
                safe_value(row.get("ward")),
                safe_value(row.get("ward_name")),
                safe_value(row.get("zone")),
                safe_value(row.get("zone_name")),
                safe_value(row.get("remarks")),
            ])

        # -----------------------------
        # Save to memory
        # -----------------------------
        file_stream = io.BytesIO()
        wb.save(file_stream)
        file_stream.seek(0)

        # File name
        file_name = f"collection_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"

        # Encode for response
        file_content_base64 = base64.b64encode(file_stream.read()).decode("utf-8")

        return {
            "success": True,
            "file_name": file_name,
            "file_content": file_content_base64,
            "total_records": total_records,
            "direct_download": True
        }

    except Exception as e:
        frappe.log_error(str(e), "Immediate Excel Download Error")
        return {
            "success": False,
            "message": f"Failed to generate Excel: {str(e)}"
        }

@frappe.whitelist()
def download_pdf_immediate(filters=None, report_type="full"):
    """
    Generate PDF file immediately (without background job) for small datasets - NO LOG
    """
    try:
        if isinstance(filters, str):
            filters = json.loads(filters)
        
        # Get data
        data = get_cashdesk_data(filters, start=0, limit=99999999)
        records = data.get("records", [])
        total_records = len(records)
        
        if not records:
            return {
                "success": False,
                "message": "No data found for the selected filters"
            }
        
        frappe.logger().info(f"Generating immediate PDF for {total_records} records, Type: {report_type} - NO LOG")
        
        # Generate HTML based on report type
        if report_type == "ward_zone":
            html_content = generate_ward_zone_html(records, filters)
            final_file_name = f"ward_zone_summary_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
        else:
            html_content = generate_full_report_html(records, filters)
            final_file_name = f"collection_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
        
        # Generate PDF
        pdf_content = get_pdf(html_content, {
            "orientation": "Landscape",
            "page-size": "A4",
            "margin-top": "15mm",
            "margin-right": "15mm",
            "margin-bottom": "15mm",
            "margin-left": "15mm"
        })
        
        # Get ULB name for file naming
        ulb_name = "Unknown"
        if filters and filters.get("ulb"):
            ulb = frappe.db.get_value("ULB", filters.get("ulb"), "ulb_name", cache=True)
            if ulb:
                ulb_name = ulb
        
        # Generate final file name
        final_file_name = f"{ulb_name}_{final_file_name}"
        
        # For immediate download, we return the file content directly
        # Convert to base64 for sending in response
        import base64
        pdf_content_base64 = base64.b64encode(pdf_content).decode('utf-8')
        
        return {
            "success": True,
            "message": "PDF file generated successfully",
            "file_content": pdf_content_base64,
            "file_name": final_file_name,
            "background_job": False,
            "total_records": total_records,
            "direct_download": True  # Flag to indicate direct download
        }
        
    except Exception as e:
        frappe.log_error(f"Immediate PDF download error: {str(e)}", "Collection Ward Zone PDF")
        return {
            "success": False,
            "message": f"Failed to generate PDF: {str(e)}"
        }

# ----------------------- HTML TEMPLATES -----------------------
def generate_full_report_html(records, filters):
    """
    Generate HTML for full detailed report matching the old design
    """
    # Get logo URL from Website Settings
    logo_url = get_logo()
    
    # Default ULB name
    ulb_name = filters.get("ulb") or "Unknown ULB"
    for record in records:
        if record.get("ulb_name"):
            ulb_name = record.get("ulb_name")
            break

    # Format dates for display
    from_date = filters.get('from_date', '')
    to_date = filters.get('to_date', '')
    
    # Calculate total collection
    total_collection = sum(float(record.get('total_payable', 0) or 0) for record in records)
    
    # Convert to user format (dd/mm/yyyy)
    if from_date:
        try:
            from_date_obj = datetime.strptime(from_date, '%Y-%m-%d')
            from_date = from_date_obj.strftime('%d/%m/%Y')
        except:
            pass
    
    if to_date:
        try:
            to_date_obj = datetime.strptime(to_date, '%Y-%m-%d')
            to_date = to_date_obj.strftime('%d/%m/%Y')
        except:
            pass

    rows_per_page = 25
    
    consumer_label = "Consumer Name"
    # Check if user has role
    if "D2D Bulk User" in frappe.get_roles():
        consumer_label = "Proprietor Name"


    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <title>Collection Ward Zone Report</title>
        <style>
            body {{ margin: 0; font-family: Arial, sans-serif; }}
            .header-logo {{ text-align: center; margin-bottom: 5px; }}
            .header-logo img {{ max-width: 50px; height: auto; }}
            .report-title {{ font-size: 14px; font-weight: bold; margin-bottom: 2px; text-align: center; }}
            .report-subtitle {{ font-size: 10px; margin-bottom: 5px; text-align: center; }}
            .total-collection {{ 
                text-align: center; 
                font-size: 12px; 
                font-weight: bold; 
                margin: 10px 0; 
                color: #000;
                background-color: #f8f9fa;
                padding: 8px;
                border: 1px solid #ddd;
                width: 300px;
                margin-left: auto;
                margin-right: auto;
            }}
            .summary-table {{ width: 360px; margin: 0 auto 10px auto; border-collapse: collapse; font-size: 10px; page-break-inside: avoid; }}
            .summary-table td {{ padding: 3px; border: 1px solid #000; text-align: left; white-space: nowrap; }}
            table {{ border-collapse: collapse; width: 100%; font-size: 9px; }}
            th, td {{ border: 1px solid #000; padding: 4px; text-align: center; }}
            th {{ background-color: #f2f2f2; }}
            tr {{ page-break-inside: avoid; }}
        </style>
    </head>
    <body>
        <div class="header-logo">
            <img src="{logo_url}" alt="Logo">
        </div>
        <div class="report-title">{ulb_name}</div>
        <div class="report-subtitle">Collection Ward Zone Report</div>
        
        <!-- Total Collection Field -->
        <div class="total-collection">
            Total Collection: ₹ {total_collection:,.2f}
        </div>

        <table class="summary-table">
            <tbody>
                <tr>
                    <td><strong>From Date</strong></td>
                    <td>{from_date}</td>
                    <td><strong>To Date</strong></td>
                    <td>{to_date}</td>
                </tr>
            </tbody>
        </table>

        <table>
            <thead>
                <tr>
                    <th>Sr</th>
                    <th>ULB Code</th>
                    <th>ULB Name</th>
                    <th>Receipt No</th>
                    <th>Connection ID</th>
                    <th>{ consumer_label }</th>
                    <th>Connection Date</th>
                    <th>Quantity Rate Type</th>
                    <th>Rate Type</th>
                    <th>Usage Factor</th>
                    <th>Organisation Name</th>
                    <th>Mobile</th>
                    <th>Amount</th>
                    <th>Mode</th>
                    <th>Collected By</th>
                    <th>Ward</th>
                    <th>Zone</th>
                    <th>Date</th>
                </tr>
            </thead>
            <tbody>
    """
    
    for idx, row in enumerate(records, 1):
        posting_date = row.get('posting_date', '')
        if posting_date:
            try:
                posting_date_obj = datetime.strptime(posting_date, '%Y-%m-%d')
                posting_date = posting_date_obj.strftime('%d/%m/%Y')
            except:
                pass
        
        page_break = ''
        if idx > 1 and (idx - 1) % rows_per_page == 0:
            page_break = 'style="page-break-before: always;"'
        
        html += f"""
            <tr {page_break}>
                <td>{idx}</td>
                <td>{row.get('ulb_code', '')}</td>
                <td>{row.get('ulb_name', '')}</td>
                <td>{row.get('receipt_no', '')}</td>
                <td>{row.get('d2d_id', '')}</td>
                <td>{row.get('consumer_name', '')}</td>
                <td>{row.get('connection_start_date', '')}</td>
                <td>{row.get('indore_rate_type', '')}</td>
                <td>{row.get('quantity_rate_type', '')}</td>
                <td>{row.get('usage_factor', '')}</td>
                <td>{row.get('organisation_name', '')}</td>
                <td>{row.get('mobile_number', '')}</td>
                <td>{float(row.get('total_payable', 0) or 0):,.2f}</td>
                <td>{row.get('mode_of_payment', '')}</td>
                <td>{row.get('owner', '')}</td>
                <td>{row.get('ward', '')}</td>
                <td>{row.get('zone', '')}</td>
                <td>{posting_date}</td>
            </tr>
        """
    
    html += """
            </tbody>
        </table>
    </body>
    </html>
    """
    
    return html

def generate_ward_zone_html(records, filters):
    """
    Generate HTML for ward/zone wise summary report matching the old design
    """
    if not records:
        return "<p>No data available</p>"
    
    # Default ULB name
    ulb_name = filters.get("ulb") or "Unknown ULB"
    for record in records:
        if record.get("ulb_name"):
            ulb_name = record.get("ulb_name")
            break

    logo_url = get_logo()
    
    # Format dates for display
    from_date = filters.get('from_date', '')
    to_date = filters.get('to_date', '')
    
    if from_date:
        try:
            from_date_obj = datetime.strptime(from_date, '%Y-%m-%d')
            from_date = from_date_obj.strftime('%d/%m/%Y')
        except:
            pass
    
    if to_date:
        try:
            to_date_obj = datetime.strptime(to_date, '%Y-%m-%d')
            to_date = to_date_obj.strftime('%d/%m/%Y')
        except:
            pass
    
    # Aggregate by Zone and Ward
    results = {}
    for row in records:
        zone = row.get('zone', '')
        ward = row.get('ward', '')
        key = f"{zone}_{ward}"
        
        if key not in results:
            results[key] = {'zone': zone, 'ward': ward, 'receipt_count': 0, 'collection_amount': 0.0}
        
        results[key]['receipt_count'] += 1
        results[key]['collection_amount'] += float(row.get('total_payable', 0) or 0)
    
    aggregated_results = list(results.values())
    
    # Calculate totals
    total_receipts = sum(r['receipt_count'] for r in aggregated_results)
    total_amount = sum(r['collection_amount'] for r in aggregated_results)
    
    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <title>Zone/Ward Wise Collection Report</title>
        <style>
            body {{ margin: 0; font-family: Arial, sans-serif; }}
            .header-logo {{ text-align: center; margin-bottom: 5px; }}
            .header-logo img {{ max-width: 50px; height: auto; }}
            .report-title {{ font-size: 14px; font-weight: bold; margin-bottom: 2px; text-align: center; }}
            .report-subtitle {{ font-size: 10px; margin-bottom: 5px; text-align: center; }}
            .total-collection {{ 
                text-align: center; 
                font-size: 12px; 
                font-weight: bold; 
                margin: 10px 0; 
                color: #000;
                background-color: #f8f9fa;
                padding: 8px;
                border: 1px solid #ddd;
                width: 300px;
                margin-left: auto;
                margin-right: auto;
            }}
            .summary-table {{ width: 360px; margin: 0 auto 10px auto; border-collapse: collapse; font-size: 10px; page-break-inside: avoid; }}
            .summary-table td {{ padding: 3px; border: 1px solid #000; text-align: left; white-space: nowrap; }}
            .table {{ width: 100%; border-collapse: collapse; margin-top: 10px; font-size: 10px; }}
            .table th, .table td {{ border: 1px solid #000; text-align: center; padding: 5px; }}
            .table th {{ background-color: #f2f2f2; }}
            .total-row td {{ font-weight: bold; }}
        </style>
    </head>
    <body>
        <div class="header-logo">
            <img src="{logo_url}" alt="Logo">
        </div>
        <div class="report-title">{ulb_name}</div>
        <div class="report-subtitle">Zone/Ward Wise Collection Report</div>
        
        <!-- Total Collection Field -->
        <div class="total-collection">
            Total Collection: ₹ {total_amount:,.2f}
        </div>

        <table class="summary-table">
            <tbody>
                <tr>
                    <td><strong>From Date</strong></td>
                    <td>{from_date}</td>
                    <td><strong>To Date</strong></td>
                    <td>{to_date}</td>
                </tr>
            </tbody>
        </table>

        <table class="table">
            <thead>
                <tr>
                    <th>Zone</th>
                    <th>Ward</th>
                    <th>Receipt Count</th>
                    <th>Collection Amount</th>
                </tr>
            </thead>
            <tbody>
    """
    
    for r in aggregated_results:
        html += f"""
                <tr>
                    <td>{r['zone']}</td>
                    <td>{r['ward']}</td>
                    <td>{r['receipt_count']}</td>
                    <td>{r['collection_amount']:,.2f}</td>
                </tr>
        """
    
    html += f"""
                <tr class="total-row">
                    <td colspan="2">Total</td>
                    <td>{total_receipts}</td>
                    <td>{total_amount:,.2f}</td>
                </tr>
            </tbody>
        </table>
    </body>
    </html>
    """
    
    return html

# ----------------------- DOWNLOAD HISTORY -----------------------
@frappe.whitelist()
def get_download_history(page=1, page_size=20, report_name=None, filters=None):
    """
    Get download history for current user from D2D Download Report Log
    Supports filtering by ULB, date range, ward, zone
    """
    try:
        import json

        page = int(page)
        page_size = int(page_size)

        if isinstance(filters, str):
            filters = json.loads(filters)

        filters = filters or {}

        # ---------------- Base conditions ----------------
        conditions = [
            ["owner", "=", frappe.session.user]
        ]

        if report_name:
            conditions.append(["report_name", "=", report_name])

        # ---------------- Apply UI filters ----------------
        if filters.get("ulb"):
            conditions.append(["ulb_code", "=", filters.get("ulb")])

        if filters.get("from_date") and filters.get("to_date"):
            conditions.append([
                "creation",
                "between",
                [filters.get("from_date"), filters.get("to_date")]
            ])

        if filters.get("ward"):
            conditions.append(["ward", "=", filters.get("ward")])

        if filters.get("zone"):
            conditions.append(["zone", "=", filters.get("zone")])

        # ---------------- Doctype safety check ----------------
        if not frappe.db.exists("DocType", "D2D Download Report Log"):
            return {
                "results": [],
                "total": 0,
                "page": page,
                "page_size": page_size
            }

        meta = frappe.get_meta("D2D Download Report Log")

        # ---------------- Fields to fetch (safe) ----------------
        fields_to_fetch = [
            "name",
            "creation",
            "file_type",
            "ulb_code",
            "total_records",
            "report_name",
            "status",
            "error"
        ]

        if meta.has_field("attach_file"):
            fields_to_fetch.append("attach_file")

        if meta.has_field("file_url"):
            fields_to_fetch.append("file_url")

        # ---------------- Fetch history ----------------
        history = frappe.get_list(
            "D2D Download Report Log",
            filters=conditions,
            fields=fields_to_fetch,
            order_by="creation desc",
            start=(page - 1) * page_size,
            page_length=page_size
        )

        total = frappe.db.count("D2D Download Report Log", filters=conditions)

        return {
            "results": history,
            "total": total,
            "page": page,
            "page_size": page_size
        }

    except Exception as e:
        frappe.log_error(
            title="Download History Error",
            message=frappe.get_traceback()
        )
        return {
            "results": [],
            "total": 0,
            "page": int(page),
            "page_size": int(page_size)
        }


@frappe.whitelist()
def cl_downloaded_pdfs(ulb):
    logs = frappe.get_all("D2D Download Report Log", filters={"ulb_code":ulb, "owner": frappe.session.user, "report_name": "Ward_Zone_Collection_Report"}, fields = ["*"])
    return logs


import re

def clean_excel_sheet_name(name):
    # Remove invalid characters
    name = re.sub(r'[:\\/*?\[\]]', '', name)
    
    # Max length 31 chars (Excel limit)
    return name[:31]


def clean_filename(name):
    return re.sub(r'[<>:"/\\|?*]', '', name)