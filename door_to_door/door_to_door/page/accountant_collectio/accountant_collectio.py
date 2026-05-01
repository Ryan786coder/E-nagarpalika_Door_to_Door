import frappe
from frappe.model.document import Document
from frappe.utils import nowdate
import json
import openpyxl
from io import BytesIO
from frappe.utils.pdf import get_pdf
from frappe import _

import frappe
@frappe.whitelist()
def get_d2d_connections(filters):
    filters = frappe.parse_json(filters)
    ulb = filters.get("ulb")

    # Query to get the latest 5 payments for each payment method (Cheque, UPI, Cash, POS)
    query = """
        (SELECT
            d2d_connection.ulb,
            d2d_connection.name AS d2d_id,
            d2d_connection.applicant_name_in_english,
            d2d_payment.transaction_id,
            d2d_payment.posting_date,
            d2d_payment.amount,
            'Cheque' AS payment_method
        FROM
            `tabD2D Connection` AS d2d_connection
        LEFT JOIN
            `tabD2D Payment` AS d2d_payment
        ON
            d2d_payment.document_id = d2d_connection.name
        WHERE
            d2d_connection.ulb = %s
            AND d2d_payment.cheque = 1
        ORDER BY
            d2d_payment.posting_date DESC
        LIMIT 5)
        
        UNION
        
        (SELECT
            d2d_connection.ulb,
            d2d_connection.name AS d2d_id,
            d2d_connection.applicant_name_in_english,
            d2d_payment.transaction_id,
            d2d_payment.posting_date,
            d2d_payment.amount,
            'UPI' AS payment_method
        FROM
            `tabD2D Connection` AS d2d_connection
        LEFT JOIN
            `tabD2D Payment` AS d2d_payment
        ON
            d2d_payment.document_id = d2d_connection.name
        WHERE
            d2d_connection.ulb = %s
            AND d2d_payment.upi = 1
        ORDER BY
            d2d_payment.posting_date DESC
        LIMIT 5)
        
        UNION
        
        (SELECT
            d2d_connection.ulb,
            d2d_connection.name AS d2d_id,
            d2d_connection.applicant_name_in_english,
            d2d_payment.transaction_id,
            d2d_payment.posting_date,
            d2d_payment.amount,
            'Cash' AS payment_method
        FROM
            `tabD2D Connection` AS d2d_connection
        LEFT JOIN
            `tabD2D Payment` AS d2d_payment
        ON
            d2d_payment.document_id = d2d_connection.name
        WHERE
            d2d_connection.ulb = %s
            AND d2d_payment.cash = 1
        ORDER BY
            d2d_payment.posting_date DESC
        LIMIT 5)
        
        UNION
        
        (SELECT
            d2d_connection.ulb,
            d2d_connection.name AS d2d_id,
            d2d_connection.applicant_name_in_english,
            d2d_payment.transaction_id,
            d2d_payment.posting_date,
            d2d_payment.amount,
            'POS' AS payment_method
        FROM
            `tabD2D Connection` AS d2d_connection
        LEFT JOIN
            `tabD2D Payment` AS d2d_payment
        ON
            d2d_payment.document_id = d2d_connection.name
        WHERE
            d2d_connection.ulb = %s
            AND d2d_payment.pos = 1
        ORDER BY
            d2d_payment.posting_date DESC
        LIMIT 5)
    """
    
    # Query to calculate total amounts for each payment method
    total_query = """
        SELECT
            'Cheque' AS payment_method, SUM(d2d_payment.amount) AS total_amount
        FROM
            `tabD2D Payment` AS d2d_payment
        LEFT JOIN
            `tabD2D Connection` AS d2d_connection
        ON
            d2d_payment.document_id = d2d_connection.name
        WHERE
            d2d_connection.ulb = %s
            AND d2d_payment.cheque = 1
        UNION
        SELECT
            'UPI' AS payment_method, SUM(d2d_payment.amount) AS total_amount
        FROM
            `tabD2D Payment` AS d2d_payment
        LEFT JOIN
            `tabD2D Connection` AS d2d_connection
        ON
            d2d_payment.document_id = d2d_connection.name
        WHERE
            d2d_connection.ulb = %s
            AND d2d_payment.upi = 1
        UNION
        SELECT
            'Cash' AS payment_method, SUM(d2d_payment.amount) AS total_amount
        FROM
            `tabD2D Payment` AS d2d_payment
        LEFT JOIN
            `tabD2D Connection` AS d2d_connection
        ON
            d2d_payment.document_id = d2d_connection.name
        WHERE
            d2d_connection.ulb = %s
            AND d2d_payment.cash = 1
        UNION
        SELECT
            'POS' AS payment_method, SUM(d2d_payment.amount) AS total_amount
        FROM
            `tabD2D Payment` AS d2d_payment
        LEFT JOIN
            `tabD2D Connection` AS d2d_connection
        ON
            d2d_payment.document_id = d2d_connection.name
        WHERE
            d2d_connection.ulb = %s
            AND d2d_payment.pos = 1
    """
    
    # Execute both queries
    records = frappe.db.sql(query, (ulb, ulb, ulb, ulb), as_dict=True)
    total_amounts = frappe.db.sql(total_query, (ulb, ulb, ulb, ulb), as_dict=True)
    
    # Structure the result dictionary
    total_dict = {total['payment_method']: total['total_amount'] or 0 for total in total_amounts}
    
    return {
        "data": records,
        "totals": total_dict
    }

import frappe
from frappe.utils.pdf import get_pdf

@frappe.whitelist(allow_guest=True)
def generate_pdf_report(html):
    # Generate PDF from HTML
    pdf_content = get_pdf(html)
    
    # Set the response properties
    frappe.local.response.filename = 'accountant_collection_report.pdf'
    frappe.local.response.filecontent = pdf_content
    frappe.local.response.type = 'pdf'

