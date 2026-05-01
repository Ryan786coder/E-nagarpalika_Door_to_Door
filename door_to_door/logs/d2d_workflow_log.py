

import frappe
import os

def log_workflow_details(message):
    """
    Log workflow details to a custom log file.
    """
    log_directory = frappe.get_site_path('logs')
    log_file_path = os.path.join(log_directory, 'd2d_workflow.log')

    with open(log_file_path, 'a') as log_file:
        log_file.write(f"{frappe.utils.now()}: {message}\n")