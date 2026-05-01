import frappe
import json
import zipfile
import shutil
import os
import traceback
from frappe import _
from frappe.utils import now_datetime, get_files_path, random_string
from door_to_door.utils.common import d2d_log_error, is_bulk_user
# from door_to_door.utils.decorator import timed
from frappe.utils.pdf import get_pdf
from frappe.utils.xlsxutils import make_xlsx
from frappe.utils.file_manager import save_file

PDF_CHUNK_SIZE = 200        # safer for wkhtmltopdf
EXCEL_CHUNK_SIZE = 2000     # stable memory usage
MAX_RECORDS_PER_FILE = 2000 # align with chunk size

EXCEL_IMMEDIATE_LIMIT = 500   
PDF_IMMEDIATE_LIMIT = 50      

BG_SESSION_TIMEOUT = 288000   

VALID_FILTER_KEYS = {"ulb", "ward", "zone"}


# ─────────────────────────────────────────────
# Filter function
# ─────────────────────────────────────────────

# @timed
def _build_base_filters(filters_raw=None):
    if isinstance(filters_raw, str):
        try:
            filters_raw = json.loads(filters_raw) if filters_raw else {}
        except (json.JSONDecodeError, TypeError):
            filters_raw = {}
    elif not isinstance(filters_raw, dict):
        filters_raw = {}

    filters_dict = {"docstatus": 0}

    for key in VALID_FILTER_KEYS:
        val = filters_raw.get(key)
        if val:
            filters_dict[key] = val

    try:
        if is_bulk_user():
            filters_dict["bulk_property_type"] = 1
    except Exception:
        pass

    return filters_dict


# @timed
def _build_where_clause(filters_dict):
    conditions = []
    params = {}
    if filters_dict.get("ulb"):
        conditions.append("conn.ulb = %(ulb)s")
        params["ulb"] = filters_dict["ulb"]

    if filters_dict.get("ward"):
        conditions.append("conn.ward = %(ward)s")
        params["ward"] = filters_dict["ward"]

    if filters_dict.get("zone"):
        conditions.append("conn.zone = %(zone)s")
        params["zone"] = filters_dict["zone"]

    if is_bulk_user():
        conditions.append("conn.bulk_property_type = 1")
        params["bulk_property_type"] = 1

    where = " AND ".join(conditions) if conditions else "1=1"
    return where, params


# @timed
def _fetch_connections_sql(filters_dict, start=0, page_length=0):
    try:
        where_clause, params = _build_where_clause(filters_dict)
        limit_clause = ""
        if page_length and page_length > 0:
            limit_clause = "LIMIT %(limit)s OFFSET %(offset)s"
            params["limit"] = int(page_length)
            params["offset"] = int(start)

        sql = """
            SELECT
                conn.name,
                conn.ulb,
                CASE
                    WHEN conn.bulk_property_type = 0 AND conn.firm_name IS NOT NULL AND conn.firm_name != ''
                    THEN CONCAT(conn.firm_name, ' C/O ', conn.applicant_name_in_english)
                    ELSE conn.applicant_name_in_english
                END AS applicant_name_in_english,
                conn.ward AS ward_id,
                w.ward_name as ward,
                conn.zone AS zone_id,
                z.zone_name as zone,
                conn.colony AS colony_id,
                col.colony as colony,
                conn.mobile_number,
                conn.old_door_to_door_id,
                conn.property_id,
                conn.start_date,
                pt.connection_type_text as property_type,
                conn.rate_zone,
                conn.usage_factor AS usage_factor_id,
                uf.usage_factor_test AS usage_factor,
                conn.firm_name,
                conn.bulk_property_type,
                conn.full_address,
                conn.indore_or_quantity_rate_type as quantity_rate_type,
                conn.quantity_rate_type as rate_type
            FROM `tabD2D Connection` conn
            LEFT JOIN `tabWard` w ON w.name = conn.ward
            LEFT JOIN `tabZone` z ON z.name = conn.zone
            LEFT JOIN `tabColony` col ON col.name = conn.colony
            LEFT JOIN `tabD2D Usage Factor` uf ON uf.name = conn.usage_factor
            LEFT JOIN `tabD2D Property Type` pt ON pt.name = conn.property_type
            WHERE {where_clause}
            ORDER BY conn.modified DESC
            {limit_clause}
        """.format(where_clause=where_clause, limit_clause=limit_clause)

        results = frappe.db.sql(sql, params, as_dict=True)
        return results
    except Exception as e:
        d2d_log_error("Error fetching connections with SQL", frappe.get_traceback())
        raise


# @timed
def _get_total_count(filters_dict):
    """Get total count using same filter logic."""
    where_clause, params = _build_where_clause(filters_dict)

    sql = """
        SELECT COUNT(*) as cnt
        FROM `tabD2D Connection` conn
        WHERE {where_clause}
    """.format(where_clause=where_clause)

    result = frappe.db.sql(sql, params, as_dict=True)
    return result[0].cnt if result else 0



def _resolve_missing_addresses(connections):
    if not connections:
        return connections

    from door_to_door.utils.common import get_formatted_address_from_d2d_id

    ids = [c["name"] for c in connections if not (c.get("full_address") or "").strip()]
    addr_map = {}

    if ids:
        try:
            # Replace with actual address table if exists
            addr_data = frappe.db.get_all(
                "D2D Connection",
                filters={"name": ["in", ids]},
                fields=["name", "full_address"]
            )
            addr_map = {a["name"]: a.get("full_address") for a in addr_data}
        except Exception:
            pass

    for c in connections:
        c["address"] = c.get("full_address") or addr_map.get(c["name"], "")
        if not c["address"]:
            try:
                c["address"] = get_formatted_address_from_d2d_id(c["name"])
            except Exception:
                c["address"] = ""

    return connections
    
    
def get_consumer_data_chunk_fast(filters_dict, start, page_length):
    connections = _fetch_connections_sql(filters_dict, start=start, page_length=page_length)
    return _resolve_missing_addresses(connections)


def process_single_chunk(
    filters_dict,
    start,
    chunk_size,
    file_type,
    download_doc_name,
    idx,
):
    try:
        data = get_consumer_data_chunk_fast(filters_dict, start, chunk_size)
        if not data:
            return

        if file_type == "Excel":
            content = generate_excel_content(data)
            ext = "xlsx"
        else:
            content = generate_pdf_content(data, filters_dict)
            ext = "pdf"

        filename = f"d2d_consumer_mis_chunk_{idx}.{ext}"

        # Save directly (NO disk)
        save_file(
            fname=filename,
            content=content,
            dt="D2D Download Report Log",
            dn=download_doc_name,
            is_private=1
        )

    except Exception as e:
        frappe.logger().error(f"d2d_consumer_mis_Chunk {idx} failed: {e}")
        raise

import io
import zipfile

def merge_chunks_to_zip(download_doc_name):
    try:
        files = frappe.get_all(
            "File",
            filters={
                "attached_to_doctype": "D2D Download Report Log",
                "attached_to_name": download_doc_name,
                "is_private": 1
            },
            fields=["file_name", "file_url"]
        )

        if not files:
            raise Exception("No chunk files found")

        zip_buffer = io.BytesIO()

        with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zf:
            for f in files:
                file_doc = frappe.get_doc("File", {"file_url": f["file_url"]})
                content = file_doc.get_content()
                zf.writestr(f["file_name"], content)

        zip_buffer.seek(0)

        zip_name = f"D2D_Consumer_List_{now_datetime().strftime('%Y%m%d_%H%M%S')}.zip"

        file_url = save_download_file(
            download_doc_name,
            zip_name,
            zip_buffer.getvalue()
        )

        # Cleanup chunk files
        for f in files:
            try:
                frappe.delete_doc("File", {"file_url": f["file_url"]})
            except Exception:
                pass

        update_download_status(download_doc_name, "Completed", "", file_url)

    except Exception as e:
        update_download_status(download_doc_name, "Failed", str(e))
        frappe.logger().error(f"ZIP merge failed: {e}")
        
        
        
def process_bulk_download_optimized(filters_dict, file_type, download_doc_name):
    try:
        frappe.db.sql(f"SET SESSION wait_timeout = {BG_SESSION_TIMEOUT}")
        frappe.db.sql(f"SET SESSION interactive_timeout = {BG_SESSION_TIMEOUT}")

        update_download_status(download_doc_name, "Processing", "Starting export...")

        total_count = _get_total_count(filters_dict)

        chunk_size = EXCEL_CHUNK_SIZE if file_type == "Excel" else 300  # smaller PDF chunks

        num_chunks = (total_count + chunk_size - 1) // chunk_size

        frappe.logger().info(f"Total chunks: {num_chunks}")

        #  Enqueue all chunk jobs (parallel)
        for idx in range(num_chunks):
            start = idx * chunk_size

            frappe.enqueue(
                method=process_single_chunk,
                queue="long",
                timeout=BG_SESSION_TIMEOUT,
                job_name=f"chunk_{download_doc_name}_{idx}",
                filters_dict=filters_dict,
                start=start,
                chunk_size=chunk_size,
                file_type=file_type,
                download_doc_name=download_doc_name,
                idx=idx,
            )

        # Final merge job (depends on chunks)
        frappe.enqueue(
            method=merge_chunks_to_zip,
            queue="long",
            timeout=BG_SESSION_TIMEOUT,
            job_name=f"merge_{download_doc_name}",
            download_doc_name=download_doc_name,
            enqueue_after_commit=True,
        )

    except Exception as e:
        update_download_status(download_doc_name, "Failed", str(e))
        frappe.logger().error(f"Bulk export failed: {e}")
        
        
# @timed
def get_consumer_data_chunk(filters_dict, start, page_length):
    """Get a chunk of consumer data (paginated) for background jobs."""
    try:
        connections = _fetch_connections_sql(filters_dict, start=start, page_length=page_length)
        return _resolve_missing_addresses(connections)
    except Exception as e:
        frappe.logger().error(f"Error getting consumer data chunk: {e}")
        return []


# @timed
def get_all_consumer_data(filters_dict):
    """Get all consumer data (no pagination)."""
    try:
        connections = _fetch_connections_sql(filters_dict)
        return _resolve_missing_addresses(connections)
    except Exception as e:
        frappe.logger().error(f"Error getting consumer data: {e}")
        return []


# @timed
def _build_columns(data):
    """Build column definitions for Excel export."""
    bulk = False
    try:
        bulk = is_bulk_user()
    except Exception:
        pass

    name_label = "Proprietor Name" if bulk else "Consumer Name"

    columns = [
        ("ULB Code", "ulb"),
        ("Connection ID", "name"),
        (name_label, "applicant_name_in_english"),
        ("Connection Start Date", "start_date"),
        ("Ward", "ward"),
        ("Zone", "zone"),
        ("Colony", "colony"),
        ("Address", "address"),
        ("Mobile No.", "mobile_number"),
        ("Old ID", "old_door_to_door_id"),
        ("Property ID", "property_id"),
        ("Property Type", "property_type"),
    ]
    
    if not bulk:
        columns.append(("Rate Zone", "rate_zone"))
        
    columns.append(("Usage Factor", "usage_factor"))

    if data and any(d.get("bulk_property_type") == 1 for d in data):
        columns.extend([
            ("Organization Name", "firm_name"),
            ("Bulk Generator", "bulk_property_type"),
            ("Quantity Rate Type", "quantity_rate_type"),
            ("Rate Type", "rate_type"),
        ])

    return columns


# ─────────────────────────────────────────────
# Content Generators
# ─────────────────────────────────────────────

# @timed
def generate_excel_content(data):
    """Generate Excel bytes from data."""
    try:
        columns = _build_columns(data)
        rows = [[col[0] for col in columns]]
        for record in data:
            rows.append([record.get(col[1], "") for col in columns])
        return make_xlsx(rows, "Consumer Data").getvalue()
    except Exception:
        d2d_log_error("Consumer Excel Export Failed", frappe.get_traceback())
        return None


# @timed
def generate_pdf_content(data, filters_dict=None):
    """Generate PDF bytes from data."""
    try:
        filters_dict = filters_dict or {}
        ulb_code = filters_dict.get("ulb")
        ulb_name = frappe.db.get_value("ULB", ulb_code, "ulb_name") if ulb_code else ""
        ulb_display = f"{ulb_code} : {ulb_name}" if ulb_name else (ulb_code or "")
        logo_url = frappe.db.get_value("Website Settings", "Website Settings", "app_logo")

        html = frappe.render_template(
            "door_to_door/templates/pdf/consumer_report_with_arrers.html",
            {
                "ulb_name": ulb_display,
                "logo_url": logo_url,
                "from_date": filters_dict.get("from_date"),
                "to_date": filters_dict.get("to_date"),
                "generated_on": now_datetime().strftime("%d-%m-%Y %H:%M:%S"),
                "generated_by": frappe.session.user,
                "data": data,
            }
        )

        return get_pdf(html, options={
            "orientation": "Landscape",
            "page-size": "A4",
            "margin-top": "10mm",
            "margin-right": "10mm",
            "margin-bottom": "10mm",
            "margin-left": "10mm",
            "encoding": "UTF-8",
        })
    except Exception as e:
        frappe.logger().error(f"Error generating PDF: {e}")
        raise


# ─────────────────────────────────────────────
# D2D Download Report Log
# ─────────────────────────────────────────────

# @timed
def create_download_log(filters_dict, file_type, total_count):
    """Create a D2D Download Report Log entry."""
    try:
        doc = frappe.new_doc("D2D Download Report Log")
        doc.ulb_code = filters_dict.get("ulb")
        doc.report_name = "consumer_list_report"
        doc.file_type = file_type
        doc.status = "Pending"
        doc.total_records = total_count
        doc.insert(ignore_permissions=True)
        frappe.db.commit()
        return doc
    except Exception as e:
        frappe.logger().error(f"Error creating download log: {e}")
        raise


# @timed
def update_download_status(docname, status, error="", file_url=""):
    """Update download log status safely."""
    try:
        doc = frappe.get_doc("D2D Download Report Log", docname)
        doc.status = status
        if error:
            doc.error = error[:500]
        if file_url:
            doc.attach_file = file_url
        doc.save(ignore_permissions=True)
        frappe.db.commit()
    except Exception as e:
        frappe.logger().error(f"Failed to update status for {docname}: {e}")


# @timed
def save_download_file(docname, filename, file_content):
    """Save generated file and return its URL."""
    try:
        file_doc = save_file(
            fname=filename,
            content=file_content,
            dt="D2D Download Report Log",
            dn=docname,
            is_private=0
        )
        return file_doc.file_url
    except Exception as e:
        frappe.logger().error(f"Error saving file: {e}")
        raise


# ─────────────────────────────────────────────
# Immediate Export (small datasets)
# ─────────────────────────────────────────────

# @timed
def _export_immediate(filters_dict, file_type):
    """
    Unified immediate export for both Excel and PDF.
    
    JS expects response: {
        file_url: "...",
        file_name: "...",
        bulk_download: false
    }
    """
    data = get_all_consumer_data(filters_dict)
    if not data:
        frappe.throw(_("No data to export"))

    timestamp = now_datetime().strftime("%Y-%m-%d_%H-%M-%S")

    if file_type == "Excel":
        content = generate_excel_content(data)
        ext = "xlsx"
    else:
        content = generate_pdf_content(data, filters_dict)
        ext = "pdf"

    file_name = f"consumer_data_{timestamp}.{ext}"
    file_doc = save_file(
        fname=file_name,
        content=content,
        dt="D2D Connection",
        dn="D2D Connection",
        is_private=0
    )

    return {
        "file_url": file_doc.file_url,
        "file_name": file_name,
        "bulk_download": False,
    }


# ─────────────────────────────────────────────
# Chunked Export (large datasets, background)
# ─────────────────────────────────────────────

# @timed
def _process_chunked_export(filters_dict, download_doc_name, total_count, file_type):
    """Unified chunked export for both Excel and PDF into a ZIP."""
    chunk_size = EXCEL_CHUNK_SIZE if file_type == "Excel" else PDF_CHUNK_SIZE
    ext = "xlsx" if file_type == "Excel" else "pdf"
    generate_fn = (
        generate_excel_content
        if file_type == "Excel"
        else lambda d: generate_pdf_content(d, filters_dict)
    )

    temp_folder = get_files_path(f"temp_{download_doc_name}", is_private=True)
    os.makedirs(temp_folder, exist_ok=True)

    try:
        timestamp = now_datetime().strftime("%Y%m%d_%H%M%S")
        unique_id = random_string(6)
        part_files = []
        num_chunks = (total_count + chunk_size - 1) // chunk_size

        frappe.logger().info(
            f"Creating {num_chunks} {file_type} chunks for {total_count} records"
        )

        for idx in range(num_chunks):
            start = idx * chunk_size
            progress = int((idx / num_chunks) * 100)
            update_download_status(
                download_doc_name,
                "Processing",
                f"Processing chunk {idx + 1} of {num_chunks} ({progress}%)",
            )

            chunk_data = get_consumer_data_chunk(filters_dict, start, chunk_size)
            if not chunk_data:
                continue

            content = generate_fn(chunk_data)
            fname = f"D2D_Consumer_Part_{idx + 1}_{timestamp}_{unique_id}.{ext}"
            fpath = os.path.join(temp_folder, fname)

            with open(fpath, "wb") as f:
                f.write(content)
            part_files.append(fpath)

        # Create ZIP
        zip_name = f"D2D_Consumer_List_{timestamp}_{unique_id}.zip"
        zip_path = os.path.join(temp_folder, zip_name)

        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
            for fp in part_files:
                zf.write(fp, os.path.basename(fp))

        with open(zip_path, "rb") as f:
            return save_download_file(download_doc_name, zip_name, f)


    finally:
        if os.path.exists(temp_folder):
            shutil.rmtree(temp_folder, ignore_errors=True)


# ─────────────────────────────────────────────
# Background Job Processor
# ─────────────────────────────────────────────

# @timed
def process_bulk_download(filters_dict, file_type, download_doc_name):
    """Background job entry point for bulk exports."""
    try:
        frappe.db.sql(f"SET SESSION wait_timeout = {BG_SESSION_TIMEOUT}")
        frappe.db.sql(f"SET SESSION interactive_timeout = {BG_SESSION_TIMEOUT}")

        frappe.logger().info(f"Starting bulk download: {download_doc_name}")
        update_download_status(
            download_doc_name, "Processing", "Starting download process..."
        )

        total_count = _get_total_count(filters_dict)

        needs_chunking = (
            (file_type == "Excel" and total_count > MAX_RECORDS_PER_FILE)
            or (file_type == "PDF" and total_count > PDF_CHUNK_SIZE)
        )

        if needs_chunking:
            file_url = _process_chunked_export(
                filters_dict, download_doc_name, total_count, file_type
            )
        else:
            data = get_all_consumer_data(filters_dict)
            if not data:
                update_download_status(download_doc_name, "Failed", "No records found")
                return

            timestamp = now_datetime().strftime("%Y%m%d_%H%M%S")
            uid = random_string(6)

            if file_type == "PDF":
                content = generate_pdf_content(data, filters_dict)
                fname = f"D2D_Consumer_List_{timestamp}_{uid}.pdf"
            else:
                content = generate_excel_content(data)
                fname = f"D2D_Consumer_List_{timestamp}_{uid}.xlsx"

            file_url = save_download_file(download_doc_name, fname, content)

        update_download_status(download_doc_name, "Completed", "", file_url)
        frappe.logger().info(f"Bulk download completed: {download_doc_name}")

    except Exception as e:
        error_msg = f"Bulk download failed: {e}\n{traceback.format_exc()}"
        frappe.logger().error(error_msg)
        try:
            update_download_status(download_doc_name, "Failed", error_msg)
        except Exception:
            pass


def trigger_bulk_export(filters_dict, file_type, total_count):
    doc = create_download_log(filters_dict, file_type, total_count)

    frappe.enqueue(
        method=process_bulk_download_optimized,
        queue="long",
        timeout=BG_SESSION_TIMEOUT,
        job_name=f"bulk_export_{file_type}_{doc.name}",
        filters_dict=filters_dict,
        file_type=file_type,
        download_doc_name=doc.name,
    )

    return {
        "bulk_download": True,
        "message": _("Your export is being processed."),
        "download_id": doc.name,
    }


# ─────────────────────────────────────────────
# Public API Endpoints (called from JS)
# ─────────────────────────────────────────────

@frappe.whitelist()
# @timed
def get_consumer_record(filters=None, start=0, limit=20):
    """
    JS calls with:
        filters: JSON.stringify({ ulb, zone, ward })
        start: (currentPage - 1) * page.limit
        limit: page.limit (default 20)
    
    JS expects: { total_count, data, is_bulk_user }
    """
    try:
        filters_dict = _build_base_filters(filters)

        total_count = _get_total_count(filters_dict)
        result = get_consumer_data_chunk(filters_dict, start=int(start), page_length=int(limit))

        return {
            "total_count": total_count,
            "data": result,
            "is_bulk_user": is_bulk_user(),
        }
    except Exception as e:
        d2d_log_error("Error in get_consumer_record", frappe.get_traceback())
        return {"total_count": 0, "data": [], "error": str(e)}


@frappe.whitelist()
# @timed
def export_to_excel(filters=None):
    """
    JS expects (immediate): { file_url, file_name, bulk_download: false }
    JS expects (background): { bulk_download: true, message, download_id }
    """
    try:
        filters_dict = _build_base_filters(filters)
        total_count = _get_total_count(filters_dict)

        if total_count == 0:
            frappe.throw(_("No data to export"))

        if total_count <= EXCEL_IMMEDIATE_LIMIT:
            return _export_immediate(filters_dict, "Excel")
        else:
            return trigger_bulk_export(filters_dict, "Excel", total_count)

    except Exception as e:
        d2d_log_error("Error in export_to_excel", frappe.get_traceback())
        frappe.throw(_("Error generating Excel file: {0}").format(str(e)))


@frappe.whitelist()
# @timed
def export_to_pdf(filters=None):
    """
    JS expects (immediate): { file_url, file_name, bulk_download: false }
    JS expects (background): { bulk_download: true, message, download_id }
    """
    try:
        filters_dict = _build_base_filters(filters)
        total_count = _get_total_count(filters_dict)

        if total_count == 0:
            frappe.throw(_("No data to export"))

        if total_count <= PDF_IMMEDIATE_LIMIT:
            return _export_immediate(filters_dict, "PDF")
        else:
            return trigger_bulk_export(filters_dict, "PDF", total_count)

    except Exception as e:
        d2d_log_error("Error in export_to_pdf", frappe.get_traceback())
        frappe.throw(_("Error generating PDF file: {0}").format(str(e)))


@frappe.whitelist()
# @timed
def get_download_history(page=1, page_size=20, report_name=None, **kwargs):
    """
    JS expects: { results: [...], total_count: int }
    """
    try:
        page = int(page)
        page_size = int(page_size)
        start = (page - 1) * page_size

        dl_filters = {"owner": frappe.session.user}

        raw_filters = kwargs.get("filters")
        if raw_filters:
            try:
                if isinstance(raw_filters, str):
                    raw_filters = json.loads(raw_filters)
                if isinstance(raw_filters, dict) and raw_filters.get("ulb"):
                    dl_filters["ulb_code"] = raw_filters["ulb"]
            except (json.JSONDecodeError, TypeError):
                pass

        if report_name:
            dl_filters["report_name"] = report_name

        total_count = frappe.db.count("D2D Download Report Log", filters=dl_filters)

        results = frappe.get_all(
            "D2D Download Report Log",
            filters=dl_filters,
            fields=[
                "name", "creation", "ulb_code", "file_type", "status",
                "attach_file", "total_records", "error", "owner"
            ],
            order_by="creation desc",
            start=start,
            page_length=page_size,
        )

        return {"results": results, "total_count": total_count}

    except Exception as e:
        d2d_log_error("Error in get_download_history", frappe.get_traceback())
        return {"results": [], "total_count": 0, "error": str(e)}


@frappe.whitelist()
# @timed
def check_queue_status():
    """Check if background workers are running."""
    try:
        from frappe.utils.background_jobs import get_workers

        workers = get_workers()
        return {
            "workers_running": len(workers) > 0,
            "worker_count": len(workers),
            "queues": list({w["queue"] for w in workers}) if workers else [],
            "status": "Active" if workers else "Inactive",
        }
    except Exception as e:
        return {"workers_running": False, "error": str(e), "status": "Error"}


def generate_saved_file(*args, **kwargs):
    """Placeholder for old RQ jobs — no-op."""
    frappe.logger().info("Old generate_saved_file job called (no-op placeholder).")
    
    
@frappe.whitelist()
def cl_downloaded_pdfs(ulb):
    logs = frappe.get_all("D2D Download Report Log", filters={"ulb_code":ulb, "owner": frappe.session.user, "report_name": "consumer_list_report"}, fields = ["*"])
    return logs