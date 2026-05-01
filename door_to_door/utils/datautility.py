import frappe

import json
# from door_to_door.door_to_door.doctype.d2d_demand_master.d2d_demand_master import generate_d2d_demand_entries

@frappe.whitelist()
def get_bad_demand(d2did):
    query = """
        SELECT name, d2did, penalty_amount, amount, fees_amount
        FROM `tabD2D Demand Master`
        WHERE d2did = %s 
    """
    d2d_demand_master = frappe.db.sql(query, (d2did,), as_dict=True)

    # print("Fetched data:", d2d_demand_master)

    filtered_data = []
    for record in d2d_demand_master:
        # print("Record:", record)
        if record.get('penalty_amount') not in (0, 0.00, None) or record.get('amount') not in (0, 0.00, None):
            filtered_data.append(record)

    return filtered_data

def get_missing_balance_bad_demand(d2did):
    query = """
        SELECT name, d2did, penalty_amount, amount, fees_amount, balance_fees, settlement_fees
        FROM `tabD2D Demand Master`
        WHERE d2did = %s 
    """
    d2d_demand_master = frappe.db.sql(query, (d2did,), as_dict=True)

    # Update balance_fees with fees_amount
    for record in d2d_demand_master:
        if record.get('fees_amount') not in (0, 0.00, None):
            record['balance_fees'] = record['fees_amount']  # Set balance_fees to match fees_amount

            # Update the record in the database
            frappe.db.set_value(
                "D2D Demand Master",
                record['name'],
                "balance_fees",
                record['fees_amount']
            )

    return d2d_demand_master
# @frappe.whitelist()
# def fix_demand_record(d2did):
#     # Retrieve bad demands
#     bad_demands = get_bad_demand(d2did)
#     bad_missing_banace=get_missing_balance_bad_demand(d2did)
#     # print("bad_missing_banace :", bad_missing_banace)

#     if not bad_demands:
#         return {
#             "status": "error",
#             "message": f"No bad demands found for D2D ID {d2did}."
#         }

#     # Iterate over each bad demand and fix it
#     for record in bad_demands:
#         # Calculate new fees_amount using get to avoid KeyError
#         new_fees_amount = (record.get('penalty_amount', 0) or 0) + (record.get('amount', 0) or 0)
        
#         # Update the fields
#         frappe.db.set_value("D2D Demand Master", record['name'], {
#             'fees_amount': new_fees_amount,
#             'balance_fees': new_fees_amount,
#             'cleared': 0,
#             'penalty_amount': 0,
#             'amount': 0
#         })
    
#     frappe.db.commit()
    
#     return {
#         "status": "success",
#         "message": f"All records for D2D ID {d2did} have been successfully fixed."
#     }

def fix_demand_record_list(d2did=[]):
    for id in d2did:
        fix_demand_record(id)
    return {
        "status": "success",
        "message": f"All records have been successfully fixed."
    }
@frappe.whitelist()
def fix_demand_record(d2did):

    bad_demands = get_bad_demand(d2did)
    # Retrieve demands with missing balance
    missing_balance_demands = get_missing_balance_bad_demand(d2did)

    # Combine both sets of records
    all_records_to_fix = {record['name']: record for record in bad_demands}
    all_records_to_fix.update({record['name']: record for record in missing_balance_demands})

    if not all_records_to_fix:
        return {
            "status": "error",
            "message": f"No demands found for D2D ID {d2did} that need fixing."
        }

    # Iterate over each record and fix it individually
    for record in all_records_to_fix.values():
        # Use fees_amount for balance_fees
        fees_amount = record.get('fees_amount', 0) or 0
        
        # Update the fields for each individual entry
        frappe.db.set_value("D2D Demand Master", record['name'], {
            'balance_fees': fees_amount,
            'settlement_fees': 0,
            'cleared': 0,
            'clear': False,
            'arrear_fees': 0,
            'arrear_balance': 0,
            'settlement_arrear': 0
        })
    
    return {
        "status": "success",
        "message": f"All records for D2D ID {d2did} have been successfully fixed."
    }


@frappe.whitelist()
def get_credit_data(d2did):
    query = """
        SELECT name, d2did, amount, balance_credit,cleared
        FROM `tabD2D Credit Master`
        WHERE d2did = %s 
    """
    d2d_credit_master = frappe.db.sql(query, (str(d2did),), as_dict=True)

    # print("Fetched Credit data:", d2d_credit_master)
    return d2d_credit_master

@frappe.whitelist()
def fix_credit_record(d2did):
    # Retrieve bad credit data
    bad_credit_data = get_credit_data(d2did)

    if not bad_credit_data:
        return {
            "status": "error",
            "message": f"No bad credit data found for D2D ID {d2did}."
        }
    
    # Calculate total balance_credit
    balance_credit = sum(record.get('amount', 0) for record in bad_credit_data)
    # print("Balance credit:", balance_credit)
    last_doc = frappe.get_last_doc("D2D Credit Master", filters={"d2did": str(d2did)})
    # print("Last doc:", last_doc)
    
    # Update the last document's balance_credit
    if last_doc:
        frappe.db.set_value("D2D Credit Master", last_doc.name, {
            'balance_credit': balance_credit,
            'cleared': 0
        })

    # Set balance_credit to 0 for all other records, excluding last_doc
    for record in bad_credit_data:
        if record['name'] != last_doc.name:  # Skip the last_doc
            frappe.db.set_value("D2D Credit Master", record['name'], {
                'balance_credit': 0,
                'cleared': 1
            })
    frappe.db.commit()

    return {
        "status": "success",
        "message": f"Credit records for D2D ID {d2did} have been successfully fixed."
    }






######--------------------------Demand Utility for ULB and Ward--------------------------######


@frappe.whitelist()
def get_bad_demand_ulb_and_ward(ulb, ward):
    query = """
        SELECT name, d2did, penalty_amount, amount, fees_amount
        FROM `tabD2D Demand Master`
        WHERE ulb = %s AND ward = %s 
    """
    d2d_demand_master = frappe.db.sql(query, (ulb, ward), as_dict=True)

    # print("Fetched data:", d2d_demand_master)

    filtered_data = []
    for record in d2d_demand_master:
        # print("Record:", record)
        if record.get('penalty_amount') not in (0, 0.00, None) or record.get('amount') not in (0, 0.00, None):
            filtered_data.append(record)

    return filtered_data

def get_missing_balance_bad_demand_ulb_and_ward(ulb, ward):
    query = """
        SELECT name, d2did, penalty_amount, amount, fees_amount, balance_fees, settlement_fees
        FROM `tabD2D Demand Master`
        WHERE ulb = %s AND ward = %s 
          
         
    """
    d2d_demand_master = frappe.db.sql(query, (ulb, ward), as_dict=True)

    # Update balance_fees with fees_amount
    for record in d2d_demand_master:
        if record.get('fees_amount') not in (0, 0.00, None):
            record['balance_fees'] = record['fees_amount']  # Set balance_fees to match fees_amount

            # Update the record in the database
            frappe.db.set_value(
                "D2D Demand Master",
                record['name'],
                "balance_fees",
                record['fees_amount']
            )

    return d2d_demand_master


@frappe.whitelist()
def fix_demand_record_ulb_and_ward(ulb, ward):
    # Retrieve bad demands
    bad_demands = get_bad_demand_ulb_and_ward(ulb, ward)
    # Retrieve demands with missing balance
    missing_balance_demands = get_missing_balance_bad_demand_ulb_and_ward(ulb, ward)

    # Combine both sets of records
    all_records_to_fix = {record['name']: record for record in bad_demands}
    all_records_to_fix.update({record['name']: record for record in missing_balance_demands})

    if not all_records_to_fix:
        return {
            "status": "error",
            "message": f"No demands found for ULB {ulb} and Ward {ward} that need fixing."
        }

    # Iterate over each record and fix it individually
    for record in all_records_to_fix.values():
        # Use fees_amount for balance_fees
        fees_amount = record.get('fees_amount', 0) or 0
        
        # Update the fields for each individual entry
        frappe.db.set_value("D2D Demand Master", record['name'], {
            'balance_fees': fees_amount,
            'settlement_fees': 0,
            'cleared': 0,
            'clear': False,
            'arrear_fees': 0,
            'arrear_balance': 0,
            'settlement_arrear': 0
        })
    
    frappe.db.commit()
    
    return {
        "status": "success",
        "message": f"All records for ULB {ulb} and Ward {ward} have been successfully fixed."
    }

######--------------------------Credit Utility for ULB and Ward--------------------------######


@frappe.whitelist()
def get_credit_data_by_ulb_and_ward(ulb, ward):
    query = """
        SELECT name, d2did, amount, balance_credit, cleared, year_ass
        FROM `tabD2D Credit Master`
        WHERE ulb = %s AND ward = %s
    """
    d2d_credit_master = frappe.db.sql(query, (ulb, ward), as_dict=True)

    # Print fetched data for debugging
    # print(f"Fetched credit data for ULB {ulb} and ward {ward}:")
    # for record in d2d_credit_master:
    #     print(record)

    # Group data by d2did
    grouped_data = {}
    for record in d2d_credit_master:
        d2did = record['d2did']
        if d2did not in grouped_data:
            grouped_data[d2did] = []
        grouped_data[d2did].append(record)

    # print(f"Grouped data by d2did for ULB {ulb} and ward {ward}:")
    # for d2did, records in grouped_data.items():
    #     print(f"d2did: {d2did}, records: {records}")

    return grouped_data


@frappe.whitelist()
def fix_credit_records_by_ulb_and_ward(ulb, ward):
    # Retrieve all credit data for the ULB and ward
    grouped_data = get_credit_data_by_ulb_and_ward(ulb, ward)

    if not grouped_data:
        return {
            "status": "error",
            "message": f"No credit data found for ULB {ulb} and ward {ward}."
        }

    # print("grouped_data :", grouped_data)

    batch_size = 2500  # Define batch size

    d2did_list = list(grouped_data.keys())  # Extract d2did keys from grouped_data

    for i in range(0, len(d2did_list), batch_size):
        batch = d2did_list[i:i + batch_size]  # Get batch of d2did

        # Enqueue function to process each batch asynchronously
        frappe.enqueue(
            process_credit_fixes_batch,
            d2did_batch=batch,
            grouped_data=grouped_data,
            queue='long',
            timeout=10000
        )

    return {
        "status": "success",
        "message": f"Credit records for ULB {ulb} and ward {ward} have been enqueued for processing."
    }


@frappe.whitelist()
def process_credit_fixes_batch(d2did_batch, grouped_data):
    """
    Processes a batch of credit records by updating balance_credit.
    """
    for d2did in d2did_batch:
        records = grouped_data[d2did]

        # Calculate total balance_credit for each d2did
        balance_credit = sum(record.get('amount', 0) for record in records)
        # print("d2did :", d2did)
        # Get the last document for the current d2did
        last_doc = frappe.get_last_doc("D2D Credit Master", filters={"d2did": str(d2did)}, order_by="year_ass desc")

        if last_doc:
            frappe.db.set_value("D2D Credit Master", last_doc.name, {
                'balance_credit': balance_credit,
                'cleared': 0
            })

        # Set balance_credit to 0 for all other records, excluding last_doc
        for record in records:
            if record['name'] != last_doc.name:
                frappe.db.set_value("D2D Credit Master", record['name'], {
                    'balance_credit': 0,
                    'cleared': 1
                })

    frappe.db.commit()

# @frappe.whitelist()
# def set_demand_data_by_ulb_and_ward(ulb, ward, fiscal_year):
#     try:
#         # frappe.enqueue(get_demand_data_by_ulb_and_ward, 
#         #             ulb = ulb, ward = ward, fiscal_year = fiscal_year, timeout=10000,
#         #             queue='long')
#         get_demand_data_by_ulb_and_ward(ulb, ward, fiscal_year)
#     except Exception as e:
#         frappe.log_error(frappe.get_traceback(), "set_demand_data_by_ulb_and_ward")

#     frappe.msgprint("Demand Generation is in queue, comeback shortly")
    


@frappe.whitelist()
def get_demand_data_by_ulb_and_ward(ulb, ward, fiscal_year=0):
    try:
        d2did_list=get_d2did_by_ulb_and_ward(ulb, ward)
        batch_size=2500
        for i in range(0, len(d2did_list), batch_size):
            print("i :", i)
            # print("d2d_id , ulb, fiscal_year :", d2d_id, ulb, fiscal_year)
            batch = d2did_list[i:i + batch_size]
            print("batch :", type(batch))
            frappe.enqueue(fix_demand_record_list,
                d2did = batch, timeout=10000,
                queue='long')
            # result = fix_demand_record(d2d_id)
            # print("Result :", result)
        return {"status": "success", "message": f"For ULB {ulb} and Ward {ward} Demand has been created"}
    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "get_demand_data_by_ulb_and_ward")
    
def get_d2did_by_ulb_and_ward(ulb, ward):
    try:
        query = """
        SELECT name
        FROM `tabD2D Connection`
        WHERE ulb = %s AND ward = %s
        """
        d2d_deamnd_master = frappe.db.sql(query, (ulb, ward), as_dict=True)

        d2did_list = [record['name'] for record in d2d_deamnd_master]

        # Debugging: Print the list of d2did values
        # print(f"List of d2did for ULB {ulb} and ward {ward}: {d2did_list}")

        return d2did_list
    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "get_d2did_by_ulb_and_ward")
    

