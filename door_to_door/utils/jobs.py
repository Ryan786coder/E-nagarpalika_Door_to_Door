import frappe
from door_to_door.utils.settlement import PaymentSettlement
# from door_to_door.door_to_door.page.bill_reverse.bill_reverse import bill_reverse_count, reschedule_demand_generation_time_taking

# @frappe.whitelist()
# def trigger_settlement(doc, method):
#     """Trigger settlement process when a new credit or debit entry is created."""
#     try:
#         d2d_id = doc.d2did
#         frappe.enqueue(
#             'door_to_door.utils.jobs.run_settlement',
#             d2d_id=d2d_id,
#             queue='long',  
#             timeout=10000,  #100 mins
#             is_async=True
#         )
#     except Exception as e:
#         frappe.log_error(message=str(e), title="Error in trigger_settlement")
#         # print(f"Error in trigger_settlement: {str(e)}")

# @frappe.whitelist()
# def run_settlement(d2d_id):
#     """Run the settlement process."""
#     try:
#         settlement = PaymentSettlement(d2d_id)
#         settlement.settle_arrears_and_fees()
#     except Exception as e:
#         frappe.log_error(message=str(e), title="Error in run_settlement")
#         # print(f"Error in run_settlement: {str(e)}")

# @frappe.whitelist()
# def reschedule_demand_generation(filters):
#     frappe.enqueue(
#         'door_to_door.utils.jobs.run_reschedule_demand',  # Use the function name directly
#         filters=filters,  # Pass the filters to the enqueued function
#         queue="long",
#         timeout=43200,
#         is_async=True
#     )
#     frappe.msgprint("Time Taking Process Assigned To A Queue", alert=True)
        
#     return {
#         "status": "success"
#     }

# @frappe.whitelist()
# def run_reschedule_demand(filters):
#     """Run the settlement process."""
#     try:
#         reschedule_demand_generation_time_taking(filters)
#     except Exception as e:
#         frappe.log_error(message=str(e), title="Error in run_settlement")
#         print(f"Error in run_billverese: {str(e)}")



# @frappe.whitelist()
# def bill_reverse(filters):
#     try:
#         frappe.enqueue(
#             'door_to_door.utils.jobs.run_billreverse',
#             filters=filters,
#             queue='long',
#             timeout=86400,  #24 Hours
#             is_async=True
#         )
#     except Exception as e:
#         frappe.log_error(message=str(e), title="Error in trigger_settlement")
#         print(f"Error in trigger_settlement: {str(e)}")

# @frappe.whitelist()
# def run_billreverse(filters):
#     """Run the settlement process."""
#     try:
#         bill_reverse_count(filters)
#     except Exception as e:
#         frappe.log_error(message=str(e), title="Error in run_settlement")
#         print(f"Error in run_billverese: {str(e)}")



# @frappe.whitelist()
# def enqueue_update_arrear_fees(filters=None):
#     """Enqueue the update of arrear fees as a long-running job."""
#     try:
#         frappe.enqueue(
#             'door_to_door.utils.arrear.update_arrear_fees',  # Function to enqueue
#             queue='long',
#             timeout=10000,
#             filters=filters
#         )
#         return {
#             "status": "success",
#             "message": "Arrear fees update job has been enqueued successfully."
#         }
#     except Exception as e:
#         frappe.log_error(message=str(e), title="Error in enqueue_update_arrear_fees")
#         return {
#             "status": "error",
#             "message": f"An error occurred: {str(e)}"
#         } 
    

# @frappe.whitelist()
# def enqueue_fix_demand_record(d2did):
#     """Enqueue the fix record process as a long-running job."""
#     try:
#         frappe.enqueue(
#             'door_to_door.utils.datautility.fix_demand_record',  # Method to enqueue
#             queue='long',
#             timeout=6000,  # 100 mins
#             d2did=d2did  # Pass the d2did as an argument
#         )
#         return {
#             "status": "success",
#             "message": "Fix record job has been enqueued successfully."
#         }
#     except Exception as e:
#         frappe.log_error(message=str(e), title="Error in enqueue_fix_record")
#         return {
#             "status": "error",
#             "message": f"An error occurred: {str(e)}"
#         }

# # currently not using the below function but do not comment     
# @frappe.whitelist()
# def enqueue_fix_credit_record(d2did):
#     """Enqueue the fix record process as a long-running job."""
#     try:
#         frappe.enqueue(
#             'door_to_door.utils.datautility.fix_credit_record',
#             queue='long',
#             timeout=10000,
#             d2did=d2did
#         )
#         return {
#             "status": "success",
#             "message": "Fix record job has been enqueued successfully."
#         }
#     except Exception as e:
#         frappe.log_error(message=str(e), title="Error in enqueue_fix_record")
#         return {
#             "status": "error",
#             "message": f"An error occurred: {str(e)}"
#         }


# # @frappe.whitelist()
# # def run_payment_settlement(d2did):
# #     """Run the payment settlement process."""
# #     try:
# #         frappe.enqueue(
# #             'door_to_door.utils.settlement.PaymentSettlement',
# #             queue='long',
# #             timeout=6000,  # 100 mins
# #             d2did=d2did  # Pass the d2did as an argument
# #         )
# #     except Exception as e:
# #         frappe.log_error(message=str(e), title="Error in run_payment_settlement")
# #         print(f"Error in run_payment_settlement: {str(e)}")


# @frappe.whitelist()
# def fixscreen_run_settlement(doc):
#     """Run the settlement process."""
#     try:
#         settlement = PaymentSettlement(doc)
#         settlement.settle_arrears_and_fees()
        
#         return {"status": "success", "message": "Settlement process completed successfully."}
        
#     except Exception as e:
#         frappe.log_error(message=str(e), title="Error in run_settlement")
#         return {"status": "error", "message": str(e)}



# @frappe.whitelist()
# def fixscreen_run_settlement_ulb_ward(ulb, ward):
#     """Enqueue the settlement process for a specific ULB and Ward as a long-running job."""
#     try:
#         # Fetch all D2D IDs for the given ULB and Ward
#         d2d_records = frappe.db.sql("""
#             SELECT d2did FROM `tabD2D Demand Master`
#             WHERE ulb = %s AND ward = %s
#         """, (ulb, ward), as_dict=True)

#         d2d_ids = [record['d2did'] for record in d2d_records]

#         if not d2d_ids:
#             return {"status": "error", "message": f"No records found for ULB {ulb} and Ward {ward}."}

#         batch_size = 2500
#         for i in range(0, len(d2d_ids), batch_size):
#             batch = d2d_ids[i:i + batch_size]
#             frappe.enqueue(
#                 method=run_settlement_for_d2d_ids_ulb_ward,
#                 queue='long',
#                 timeout=10000,
#                 job_name=f"Settlement Batch {i//batch_size + 1} for ULB {ulb} Ward {ward}",
#                 d2d_ids=batch
#             )
#         return {"status": "success", "message": f"Settlement process for ULB {ulb} and Ward {ward} has been enqueued successfully."}
        
#     except Exception as e:
#         frappe.log_error(message=str(e), title="Error in fixscreen_run_settlement_ulb_ward")
#         return {"status": "error", "message": str(e)}

# @frappe.whitelist()
# def run_settlement_for_d2d_ids_ulb_ward(d2d_ids):
#     """Run the settlement process for a list of D2D IDs."""
#     try:
#         if not d2d_ids:
#             frappe.log_error("No D2D IDs provided.", "Error in run_settlement_for_d2d_ids")
#             return {"status": "error", "message": "No valid D2D IDs provided for settlement."}

#         for d2d_id in d2d_ids:
#             try:
#                 settlement = PaymentSettlement(d2d_id)
#                 settlement.settle_arrears_and_fees()
#             except Exception as e:
#                 frappe.log_error(f"Failed to process D2D ID {d2d_id}: {str(e)}", "Error in run_settlement_for_d2d_ids")

#         return {"status": "success", "message": "Settlement process completed successfully for all D2D IDs."}

#     except Exception as e:
#         frappe.log_error(frappe.get_traceback(), "Error in run_settlement_for_d2d_ids")
#         return {"status": "error", "message": f"An error occurred: {str(e)}"}
