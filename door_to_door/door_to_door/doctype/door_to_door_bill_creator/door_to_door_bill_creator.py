# Copyright (c) 2025, SRIT India Pvt Ltd and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document
from frappe.utils import now, get_datetime_str, time_diff_in_seconds
from door_to_door.schedule_events.door_to_door_event import batch_process
from door_to_door.utils.d2d_bill_calculation import bulk_d2d_bill_create_with_logging


class DoorToDoorBillCreator(Document):
    def validate(self):
        # Validate billing type and month relationship
        if self.billing_type == "Monthly" and not self.month:
            frappe.throw("Month is required for Monthly billing type")
        elif self.billing_type == "Yearly":
            self.month = None  # Clear month for yearly billing
    
    def after_insert(self):
        # Initialize logging fields
        self.processing_status = "In Progress"
        self.processing_start_time = now()
        self.processing_log = "Bill generation process started...\n"
        self.error_log = ""
        self.bills_created = 0
        self.bills_updated = 0
        self.error_count = 0

        try:
            # Case 1: Process single D2D connection
            if self.d2d_id:
                self.processing_log += f"Processing single D2D ID: {self.d2d_id}\n"

                d2d_connections = frappe.get_all(
                    "D2D Connection",
                    filters={"name": self.d2d_id},
                    fields=["name", "ulb", "ward", "zone", "colony","applicant_name_in_english","mobile_number","start_date",
                            "property_type","rate_zone","usage_factor","rate_type"]
                )

                self.total_connections = len(d2d_connections)

            else:
                # Case 2: Bulk processing
                filters = {"ulb": self.ulb}

                if self.ward:
                    filters["ward"] = self.ward
                    self.processing_log += f"Filtering by Ward: {self.ward}\n"

                if self.zone:
                    filters["zone"] = self.zone
                    self.processing_log += f"Filtering by Zone: {self.zone}\n"

                d2d_connections = batch_process(filters_d2d=filters)

                self.total_connections = len(d2d_connections) if d2d_connections else 0
                self.processing_log += f"Found {self.total_connections} D2D connections for ULB: {self.ulb}\n"

            if self.total_connections == 0:
                self.processing_status = "Completed"
                self.processing_end_time = now()
                self.processing_log += "No D2D connections found. Process completed.\n"
                self.save(ignore_permissions=True)
                return

            self.save(ignore_permissions=True)

            frappe.enqueue(
                bulk_d2d_bill_create_with_logging,
                creator_name=self.name,
                batch=d2d_connections,
                bill_date=self.bill_date,
                due_date=self.due_date,
                month=self.month,
                year=self.assessment_year,
                billing_type=self.billing_type or "Monthly",
                timeout=100000,
                queue="long",
            )

        except Exception as e:
            self.processing_status = "Failed"
            self.processing_end_time = now()
            self.error_count = 1
            self.error_log = f"Error during initialization: {str(e)}\n"
            self.processing_log += f"Process failed during initialization: {str(e)}\n"
            self.save(ignore_permissions=True)

            frappe.log_error(f"Door To Door Bill Creator initialization failed: {str(e)}")
    
    def update_processing_status(self, status, bills_created=0, bills_updated=0, error_count=0, 
                               processing_log="", error_log=""):
        """Update processing status and logs"""
        self.processing_status = status
        self.bills_created = bills_created
        self.bills_updated = bills_updated
        self.error_count = error_count
        
        if processing_log:
            self.processing_log = (self.processing_log or "") + processing_log
        if error_log:
            self.error_log = (self.error_log or "") + error_log
            
        if status in ["Completed", "Failed", "Partially Completed"]:
            self.processing_end_time = now()
            if self.processing_start_time:
                duration_seconds = time_diff_in_seconds(self.processing_end_time, self.processing_start_time)
                minutes = int(duration_seconds // 60)
                seconds = int(duration_seconds % 60)
                self.processing_duration = f"{minutes}m {seconds}s"
        
        self.save(ignore_permissions=True)
        frappe.db.commit()  # Ensure database transaction is committed
