import frappe


@frappe.whitelist()
def get_credit_data(d2did):
    print(f"D2D ID: {d2did} inside the function")
    query = """
        SELECT name, d2did, amount, balance_credit,cleared
        FROM `tabD2D Credit Master`
        WHERE d2did = %s 
    """
    d2d_credit_master = frappe.db.sql(query, (str(d2did),), as_dict=True)

    print("Fetched Credit data:", d2d_credit_master)
    return d2d_credit_master

@frappe.whitelist()
def get_credit_data_with_delete_flag(d2did):
    query = """
        SELECT name, d2did, amount, balance_credit,cleared
        FROM `tabD2D Credit Master`
        WHERE d2did = %s 
    """
    d2d_credit_master = frappe.db.sql(query, (str(d2did),), as_dict=True)
    print(f"Delete credit data retrieved: {d2d_credit_master}")
    return d2d_credit_master

@frappe.whitelist()
def fix_credit_record_after_insert(d2did):
    print(f"Triggered after insert for D2D ID: {d2did}")

    # Access the d2did from the document
    # print(f"Processing D2D ID: {d2did}")

    # Retrieve bad credit data
    bad_credit_data = get_credit_data(d2did)
    print(f"Bad credit data retrieved: {bad_credit_data}")

    if not bad_credit_data:
       
        frappe.msgprint({
            "status": "error",
            "message": f"No  payment data found for D2D ID {d2did}."
        })
        return
    
    # Calculate total balance_credit
    balance_credit = sum(record.get('amount', 0) for record in bad_credit_data)
    print(f"Calculated total balance_credit: {balance_credit}")
    
    # Get the last document based on a specific order, e.g., year_ass
    last_doc = frappe.get_last_doc("D2D Credit Master", filters={"d2did": str(d2did)}, order_by="year_ass desc")
    print(f"Last document fetched: {last_doc}")

    # Update the last document's balance_credit
    if last_doc:
        print(f"Updating last document {last_doc.name} with balance_credit: {balance_credit}")
        frappe.db.set_value("D2D Credit Master", last_doc.name, {
            'balance_credit': balance_credit,
            'cleared': 0
        })

    # Set balance_credit to 0 for all other records, excluding last_doc
    for record in bad_credit_data:
        if record['name'] != last_doc.name:  # Skip the last_doc
            print(f"Setting balance_credit to 0 for record {record['name']}")
            frappe.db.set_value("D2D Credit Master", record['name'], {
                'balance_credit': 0,
                'cleared': 1
            })

    # delete_credit_data = get_credit_data_with_delete_flag(d2did)
    # print(f"Delete credit data retrieved: {delete_credit_data}")

    # for record in delete_credit_data:
    #     print(f"Deleting record {record['name']}")
    #     frappe.db.set_value("D2D Credit Master", record['name'], {
    #         'balance_credit': 0,
    #         'cleared': 0,
    #     })
    
    frappe.db.commit()
    # print("Database changes committed.")

    return {
        "status": "success",
        "message": f"Payment records for D2D ID {d2did} have been successfully updated.",
        "title": "Success",
        "indicator": "green"
    }
    # print(f"Credit records for D2D ID {d2did} have been successfully updated.")



# @frappe.whitelist()
# def get_credit_data_without_delete_flag(d2did):
#     query = """
#         SELECT name, d2did, amount, balance_credit, cleared, delete_credit
#         FROM `tabD2D Credit Master`
#         WHERE d2did = %s AND delete_credit = 'No'
#     """
#     d2d_credit_master = frappe.db.sql(query, (d2did,), as_dict=True)
#     return d2d_credit_master

# @frappe.whitelist()
# def fix_credit_record_after_delete(d2did):
#     # Retrieve credit data with delete flag
#     credit_data_without_delete_flag = get_credit_data_without_delete_flag(d2did)
#     print(f"Credit data without delete flag retrieved: {credit_data_without_delete_flag}")

#     if not credit_data_without_delete_flag:
#         print(f"No credit data without delete flag found for D2D ID {d2did}.")
#         return {
#             "status": "error",
#             "message": f"No credit data with delete flag found for D2D ID {d2did}."
#         }
    
#     # Calculate total balance_credit
#     balance_credit = sum(record.get('amount', 0) for record in credit_data_without_delete_flag)
#     # print(f"Calculated total balance_credit: {balance_credit}")
    
#     # Get the last document based on a specific order, e.g., year_ass
#     last_doc = frappe.get_last_doc("D2D Credit Master", filters={"d2did": d2did, "delete_credit": "No"}, order_by="year_ass desc")
#     # print(f"Last document fetched with delete flag: {last_doc}")

#     # Update the last document's balance_credit
#     if last_doc:
#         # print(f"Updating last document {last_doc.name} with balance_credit: {balance_credit}")
#         frappe.db.set_value("D2D Credit Master", last_doc.name, {
#             'balance_credit': balance_credit,
#             'cleared': 0
#         })

#     # Set balance_credit to 0 for all other records, excluding last_doc
#     for record in credit_data_without_delete_flag:
#         if record['name'] != last_doc.name:  # Skip the last_doc
#             # print(f"Setting balance_credit to 0 for record {record['name']}")
#             frappe.db.set_value("D2D Credit Master", record['name'], {
#                 'balance_credit': 0,
#                 'cleared': 1
#             })
#     frappe.db.commit()
#     # print("Database changes committed.")

#     return {
#         "status": "success",
#         # "message": f"Credit records for D2D ID {d2did} without delete flag have been successfully updated."
#     }