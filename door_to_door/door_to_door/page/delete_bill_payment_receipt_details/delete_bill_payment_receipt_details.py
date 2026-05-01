import frappe

@frappe.whitelist()
def get_d2d_connection_detail(door_to_door_id):

    # Fetch the latest 5 payment records based on creation date, determining payment mode using SQL
        # Get the data from the `Cash Desk` table with the necessary filters
    payment_data = frappe.get_all(
        'Cash Desk',
        fields=['*'],
        filters={
            'd2d_id': door_to_door_id,
            'delete_bill_payment_receipt': 0
        },
        order_by='creation desc',
        limit_page_length=5
    )

    for entry in payment_data:
       if entry.get('upi') in ('1', 1, True):
           entry['payment_mode'] = 'UPI'
       elif entry.get('pos') in ('1', 1, True):
           entry['payment_mode'] = 'POS'
       elif entry.get('cash') in ('1', 1, True):
           entry['payment_mode'] = 'Cash'
       elif entry.get('cheque') in ('1', 1, True):
           entry['payment_mode'] = 'Cheque'
       else:
           entry['payment_mode'] = 'Unknown'

    

    connection_dicts = []

    # Get current user info
    current_user_email = frappe.session.user
    current_user = frappe.get_doc("User", current_user_email)
    current_user_fullname = current_user.full_name if current_user else ''

    # Loop through each payment record
    for payment in payment_data:
        connection = frappe.get_doc('D2D Connection', door_to_door_id)
        creation_datetime = payment.get('creation')
        creation_date = creation_datetime.date() if creation_datetime else None
        creation_time = creation_datetime.time() if creation_datetime else None

        connection_dict = {
            "d2d_id": connection.name,
            "old_door_to_door_id": connection.old_door_to_door_id,
            "consumer_id": door_to_door_id,
            "owner_name": connection.applicant_name_in_english,
            "owner_name_in_hindi": connection.applicant_name_in_hindi,
            "address": connection.house_number_in_english,
            "mobile_no": connection.mobile_number,
            "zone": connection.zone,
            "ward": connection.ward,
            "colony": connection.colony,
            "email": connection.email_id,
            "receipt_number": payment.get("name"),
            "remark": payment.get("remark"),
            "receipt_date": creation_date,
            "transaction_time": creation_time,
            "paid_amount": payment.get("amount"),
            "payment_mode": payment.get("payment_mode"),  # Use payment_mode from SQL
            "rebate": payment.get("rebate", ''),
            "lok_adalat_discount": payment.get("lok_adalat_discount", ''),
            "cheque_status": payment.get("cheque_status", ''),
            "user_id": f"{current_user_email} | {current_user_fullname}"
        }
    
        connection_dicts.append(connection_dict)
    return connection_dicts

@frappe.whitelist()
def fetch_and_display_data_receipt_id(door_to_door_id, receipt_id):
    # Fetch the latest payment record based on creation date, determining payment mode using SQL
     # Get the data from the `Cash Desk` table with the necessary filters
    payment_data = frappe.get_all(
        'Cash Desk',
        fields=['*'],
        filters={
            'd2d_id': door_to_door_id,
            'delete_bill_payment_receipt': 0,
            'name':receipt_id
        },
        order_by='creation desc',
        limit_page_length=5
    )

    # Add the `payment_mode` field based on the conditions
    for entry in payment_data:
        if entry.upi == '1':
            entry.payment_mode = 'UPI'
        elif entry.pos == '1':
            entry.payment_mode = 'POS'
        elif entry.cash == '1':
            entry.payment_mode = 'Cash'
        elif entry.cheque == '1':
            entry.payment_mode = 'Cheque'
        else:
            entry.payment_mode = 'Unknown'
    
    connection_dicts = []

    # Get current user info
    current_user_email = frappe.session.user
    current_user = frappe.get_doc("User", current_user_email)
    current_user_fullname = current_user.full_name if current_user else ''

    # Loop through the single payment record
    for payment in payment_data:
        connection = frappe.get_doc('D2D Connection', door_to_door_id)
        creation_datetime = payment.get('creation')
        creation_date = creation_datetime.date() if creation_datetime else None
        creation_time = creation_datetime.time() if creation_datetime else None

        connection_dict = {
            "d2d_id": connection.name,
            "old_door_to_door_id": connection.old_door_to_door_id,
            "consumer_id": door_to_door_id,
            "owner_name": connection.applicant_name_in_english,
            "owner_name_in_hindi": connection.applicant_name_in_hindi,
            "address": connection.house_number_in_english,
            "mobile_no": connection.mobile_number,
            "zone": connection.zone,
            "ward": connection.ward,
            "colony": connection.colony,
            "email": connection.email_id,
            "receipt_number": payment.get("name"),
            "remark": payment.get("payment_remarks"),
            "receipt_date": creation_date,
            "transaction_time": creation_time,
            "paid_amount": payment.get("total_current_amount"),
            "payment_mode": payment.get("payment_mode"),
            "rebate": payment.get("rebate", ''),
            "lok_adalat_discount": payment.get("lok_adalat_discount", ''),
            "cheque_status": payment.get("cheque_status", ''),
            "user_id": f"{current_user_email} | {current_user_fullname}"
        }

        connection_dicts.append(connection_dict)
    return connection_dicts




@frappe.whitelist()
def delete_bill_payment_receipt_from_cash_desk(receiptNo):
    # Fetch the Cash Desk document by docname (receipt_no)
    try:
        record = frappe.get_doc('Cash Desk', receiptNo)
        
        # Set the delete flag to 1
        record.delete_bill_payment_receipt = 1
        record.save()
        frappe.db.commit()  # Commit the changes
        
        return {'message': 'Record marked as deleted successfully.'}
    except frappe.DoesNotExistError:
        frappe.throw('No record found with the specified receipt number.')
    except Exception as e:
        frappe.throw(f'An error occurred: {str(e)}')


