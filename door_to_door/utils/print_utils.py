import frappe
from frappe.utils.file_manager import save_file,save_file_on_filesystem
from frappe.utils.pdf import get_pdf
import zipfile, io, json
from frappe import _
from frappe.utils import now_datetime, random_string
import base64
from datetime import datetime, timedelta, date
from door_to_door.utils.common import get_formatted_address_from_d2d_id, d2d_log_error, get_logo
from frappe.utils import getdate, format_date, nowdate


@frappe.whitelist()
def get_all_print_zip_as_pdf(filters, print_format, lang):
    frappe.enqueue(
        method=enqueue_get_all_print_zip_as_pdf,
        queue='long',
        timeout=30000,
        filters=filters,
        print_format=print_format,
        lang=lang
    )
    
def enqueue_get_all_print_zip_as_pdf(filters, print_format, lang):
    from door_to_door.door_to_door.page.d2d_bill_download.d2d_bill_download import get_all_cash_desk_entries

    if isinstance(filters, str):
        filters = json.loads(filters)
        
        
    ulb = filters.get("ulb")
    fiscal_year = filters.get("fiscal_year")
    ward = filters.get("ward")
    zone = filters.get("zone")
    mobile_number = filters.get("mobile_number")
    door_to_door_id = filters.get("door_to_door_id")

    if lang:
        frappe.local.lang = lang
    print_path = get_print_path(print_format)

    all_connections = []
    start = 0
    page_length = 100

    while True:
        response = get_all_cash_desk_entries(
            filters={
                "ulb": ulb,
                "fiscal_year": fiscal_year,
                "ward": ward,
                "zone": zone,
                "mobile_number": mobile_number,
                "door_to_door_id": door_to_door_id,
            },
            start=start,
            page_length=page_length
        )

        data = response.get("connections", [])
        
        if not data:
            break

        all_connections.extend(data)
        start += page_length

    bill_data_details = all_connections
    
    frappe.logger().info(f"Bill Data Details: {bill_data_details}")

    bill_print_log =  sc_get_bill_print_log_doc(ulb, fiscal_year, print_format, len(bill_data_details))
    ulb_name = frappe.db.get_value("ULB", ulb, "ulb_name")

    _get_all_print_zip_as_pdf(bill_data_details, print_path, bill_print_log, lang, ulb, ulb_name)



def _get_all_print_zip_as_pdf(all_bill_data, print_path, bill_print_log, lang, ulb, ulb_name):
    zip_buffer = io.BytesIO()
    pdf_files = []

    try:
        chunk_size = 10

        for i in range(0, len(all_bill_data), chunk_size):
            chunk = all_bill_data[i:i + chunk_size]

            combined_html = ""

            for idx, data in enumerate(chunk):
                html = frappe.render_template(
                    print_path,
                    {
                        "doc": data,
                        "logo_url": get_logo(),
                        "nowdate": format_date(getdate()),
                        "lang": lang,
                    },
                    is_path=True
                )

                
                page_break = "page-break-after: always;" if idx < len(chunk) - 1 else ""

                combined_html += f"""
                    <div style="{page_break}">
                        {html}
                    </div>
                """

            
            full_html = f"""
                <html>
                <head>
                    <style>
                        @page {{
                            size: A4;
                            margin: 10mm;
                        }}
                        body {{
                            margin: 0;
                            padding: 0;
                        }}
                    </style>
                </head>
                <body>
                    {combined_html}
                </body>
                </html>
            """

            pdf_bytes = get_pdf(
                full_html,
                options={
                    "quiet": "",
                    "disable-javascript": "",
                    "disable-external-links": "",
                    "enable-local-file-access": "",
                    "no-stop-slow-scripts": "",
                    "load-error-handling": "ignore",
                    "load-media-error-handling": "ignore",
                }
            )

            pdf_files.append(
                (f"Bill_{i+1}_to_{i+len(chunk)}.pdf", pdf_bytes)
            )

        
        timestamp = now_datetime().strftime("%Y%m%d%H%M%S")
        unique_id = random_string(6)
        zip_filename = f"Bill-Print-{timestamp}-{unique_id}.zip"

        with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as final_zip:
            for filename, pdf_data in pdf_files:
                final_zip.writestr(filename, pdf_data)

        zip_file_data = zip_buffer.getvalue()

        
        create_bill_print_logs(bill_print_log, zip_file_data, zip_filename)

    except Exception:
        bill_print_log.reload()
        bill_print_log.status = "Failed"
        bill_print_log.error = frappe.get_traceback()
        bill_print_log.save()



def create_bill_print_logs(bill_print_log, file, filename):
    try: 
        file = save_file_on_filesystem(filename,file)
        # file = save_file(filename, file, bill_print_log.doctype, bill_print_log.name)

        bill_print_log.reload()
        bill_print_log.set("bill_prints", file.get("file_url"))
        bill_print_log.status = "Completed"
        bill_print_log.save()

        frappe.publish_realtime(
            "download_bill_print_zip",
            {"download_link": file.get("file_url"), "status": "completed", "user": frappe.session.user},
        )
    except Exception as e:
        bill_print_log.status = "Failed"
        bill_print_log.error = frappe.get_traceback()
        bill_print_log.save()

def sc_get_bill_print_log_doc(ulb, fiscal_year, print_format, total_records):
    bill_print_log = frappe.new_doc("D2D Bill Print Log")
    bill_print_log.ulb = ulb
    bill_print_log.user = frappe.session.user
    bill_print_log.selected_year = fiscal_year
    bill_print_log.bill_type = print_format
    bill_print_log.total_records_processed = total_records

    bill_print_log.flags.ignore_links = True
    bill_print_log.flags.ignore_mandatory = True
    bill_print_log.insert()

    return bill_print_log

def get_print_path(print_format):
    if print_format == "173":
        print_path = "door_to_door/templates/pdf/ddm_bill_flat_173.html"
    elif print_format == "174":
        print_path  = "door_to_door/templates/pdf/ddm_bill_flat_174.html"
    return print_path

@frappe.whitelist()
def sc_get_bill_print_logs(ulb):
    logs = frappe.get_all("D2D Bill Print Log", filters={"ulb":ulb, "user": frappe.session.user}, fields = ["*"])
    return logs


    