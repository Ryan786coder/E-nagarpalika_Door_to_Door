from datetime import datetime
import json
import frappe
import logging
from frappe.utils import now, getdate, get_last_day, add_months, nowtime
from frappe.model.document import Document
# from door_to_door.controllers.queries import get_fiscal_year_end
from door_to_door.utils.common import d2d_log_error, send_sms_template_d2d, get_formatted_address_from_d2d_id

class D2DDemandMaster(Document):
	def validate(self):
		"""
		Validate and handle time fields based on status:
		- clearing_time: Set when demand is cleared
		- reversed_time: Set when demand is reversed
		"""
		# Handle clearing_time
		if self.clear and not self.clearing_time:
			self.clearing_time = nowtime()
		elif not self.clear:
			self.clearing_time = None
			
		# Handle reversed_time
		if self.document_reversed and not self.reversed_time:
			self.reversed_time = nowtime()
		elif not self.document_reversed:
			self.reversed_time = None

# logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
# logger = logging.getLogger(__name__)

# # Configure the logger
# logger = logging.getLogger("d2d_demand_logs")
# log_file_handler = logging.FileHandler(frappe.utils.cstr(frappe.utils.get_site_path("logs", "d2d_demand_master_errors.log")))
# formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
# log_file_handler.setFormatter(formatter)
# logger.setLevel(logging.INFO) 
# # logger.setLevel(logging.ERROR) 
# logger.addHandler(log_file_handler)

# def test():
#     logger.info("Inside the generate_yearly_demand function...")
def create_demand_error_entry(ulb, d2d_id, fiscal_year, month, error_message):
    """Helper function to log demand errors in the Demand Error Doctype."""
    try:
        error_entry = frappe.get_doc({
            'doctype': 'Demand Error',
            'ulb': ulb,
            'd2d_id': d2d_id,
            'fiscal_year': fiscal_year,
            'month': month,
            'error': error_message,
            'demand_generated': 0
        })
        error_entry.insert()
        frappe.db.commit()
    except Exception as e:
        d2d_log_error("create_demand_error_entry", frappe.get_traceback(),ulb)
        # logger.error

@frappe.whitelist()
def reschedule_demand_generation(filter):
    """
    Reschedules the demand generation process for D2D connections based on billing period mappings.
    """
    try:
        ulb = "0223"
        connections = frappe.get_all('Demand Error', fields=['*'], filters=filter)
        # logger.info('Connections from Demand Error: %s', connections)

        if not connections:
            # logger.info("No connections found in Demand Error. Exiting.")
            return

        # Fetch Billing Period Mapping
        billing_period_data = frappe.get_all(
            'D2D Billing Period Mapping',
            fields=['billing_period'],
            filters={'ulb': ulb}
        )
        if not billing_period_data:
            frappe.throw(f"No billing period mapping found for ULB: {ulb}")

        billing_period = billing_period_data[0].get('billing_period')
        new_demand_created = False

        for connection in connections:
            d2d_id = connection['d2d_id']

            # Fetch D2D Connection details
            d2d_connection = frappe.get_all('D2D Connection', fields=['*'], filters={"name": d2d_id})
            if not d2d_connection:
                # logger.warning("No D2D Connection found for ID: %s. Skipping.", d2d_id)
                continue

            d2d_connection = d2d_connection[0]  # Take the first entry if multiple exist

            fiscal_year = connection['fiscal_year']
            fiscal_start_year, fiscal_end_year = map(int, fiscal_year.split('-'))
            fiscal_end_year += 2000
            fiscal_start = getdate(f"{fiscal_start_year}-04-01")
            fiscal_end = getdate(f"{fiscal_end_year}-03-31")

            today = getdate()
            existing_demand = frappe.db.exists('D2D Demand Master', {
                'd2did': d2d_id,
                'zmonth': connection['month'],
                'ass_year': fiscal_year,
                'delete_demand':False
            })
            if existing_demand:
                # logger.info("Demand for connection %s for month %d already exists. Skipping.", d2d_id, connection['month'])
                continue
            demand_month=connection.month
            if billing_period == "Y":
                generate_yearly_demand(d2d_connection, ulb, fiscal_start, fiscal_end, fiscal_year, today)
                new_demand_created = True
                delete_demand_demand(connection)

            elif billing_period == "M":
                current_date = d2d_connection.start_date
                rate_data = (
                    fetch_quantity_rate_data(d2d_connection, current_date, fiscal_end)
                    if d2d_connection.is_quantity_ulb == "1" or d2d_connection.is_quantity_ulb == 1
                    else fetch_rate_data(d2d_connection, current_date, fiscal_end)
                )

                if not rate_data:
                    continue

                monthly_rate = int(rate_data)
                posting_date = now()
                if not existing_demand:
                    create_demand=create_demand_entry(
                        d2d_connection,
                        ulb,
                        fiscal_year,
                        monthly_rate,
                        posting_date,
                        month=demand_month,
                        year=current_date.year
                    )
                    if create_demand:
                        new_demand_created = True
                        delete_demand_demand(connection)
                else:
                    #  logger.error("Demand already exists")
                    pass

        frappe.db.commit()
        
        if new_demand_created:
            return {"status": "success", "message": "Demands created successfully"}
        else:
            return {"status": "exists", "message": "All demands already exist for the selected D2D ID and fiscal year."}

    except Exception as e:
        frappe.log_error(message=str(e), title="Error in reschedule_demand_generation")
        # logger.error("Error creating D2D Demand Master entry: %s", str(e))
        return {"status": "error", "message": str(e)}

@frappe.whitelist()
def delete_demand_demand(connection):
	try:
		frappe.delete_doc('Demand Error', connection['name'], force=True)
		# logger.info("Deleted Demand Error entry for connection: %s", connection['d2d_id'])
	except Exception as delete_error:
		# logger.error("Failed to delete Demand Error entry: %s", str(delete_error))
          d2d_log_error("delete_demand_demand", frappe.get_traceback(),connection['name'])


@frappe.whitelist()
def update_arrear_fees(filters):
	"""Scheduled job to update arrear fees in D2D Demand Master."""
	if isinstance(filters, str):
		filters = json.loads(filters)
	
	current_date = frappe.utils.getdate()
	current_year = current_date.year
	cutoff_date = frappe.utils.getdate(f"{current_year}-04-01")
	
	# Fetch all demands that are not cleared
	demands = frappe.get_all(
		'D2D Demand Master',
		filters={'cleared': '0', 'ulb': filters.get('ulb'), 'd2did': filters.get('d2d_id')},
		fields=["name", "balance_fees", "bill_year", "arrear_fees"]
	)
	
	messages = []  

	if not demands:
		messages.append("No demands found for the given filters.")
	
	for demand in demands:
		bill_year = int(demand['bill_year'])
		messages.append(f"Processing demand: {demand['name']} with bill year: {bill_year}")
		
		if bill_year < current_year:
			# Get the current balance fees
			balance_fee = float(demand['balance_fees'] or 0.0)
			messages.append(f"Current balance fee for demand {demand['name']}: {balance_fee}")
			
			# Only update arrear fees if they are currently 0
			if float(demand['arrear_fees'] or 0.0) == 0.0:
				# Update arrear fees in the demand record
				frappe.db.set_value('D2D Demand Master', demand['name'], {
					'arrear_fees': balance_fee,
					'arrear_balance': balance_fee
				})
				messages.append(f"Updated arrear fees for demand {demand['name']} to {balance_fee}.")
			else:
				messages.append(f"Arrear fees for demand {demand['name']} are already set to {demand['arrear_fees']}. No update performed.")
			
			# Set balance fees to 0
			frappe.db.set_value('D2D Demand Master', demand['name'], 'balance_fees', 0.0)
			# messages.append(f"Set balance fees for demand {demand['name']} to 0.")
		else:
			messages.append(f"Demand {demand['name']} is not eligible for arrear fee update (bill year is current or future).")
	
	# Commit changes
	frappe.db.commit()
	messages.append("Arrear fees updated and balance fees set to 0 successfully.")
	
	return {"status": "success", "messages": messages}  
  

@frappe.whitelist()
def generate_d2d_demand_entries(filters):
 
    try:
        filters = json.loads(filters)
        ulb = filters.get('ulb')
        d2d_id = filters.get('d2d_id')
        fiscal_year = filters.get('fiscal_year')
        reference_document_type = filters.get('reference_document_type')
        ref_no = filters.get('ref_no')

        if not fiscal_year:
            frappe.throw("Fiscal year is required.")

        fiscal_start_year, fiscal_end_year = map(int, fiscal_year.split('-'))
        fiscal_end_year += 2000

        # Fetch billing period (monthly or yearly)
        billing_period_data = frappe.get_all(
            'D2D Billing Period Mapping', 
            fields=['billing_period'], 
            filters={'ulb': ulb}
        )
        if not billing_period_data:
            frappe.throw(f"No billing period mapping found for ULB: {ulb}")
        
        billing_period = billing_period_data[0].get('billing_period')

        # Fetch D2D Connection details
        d2d_connection = frappe.get_doc('D2D Connection', d2d_id)
        if not d2d_connection.start_date:
            frappe.throw("Start Date is not defined for the connection.")

        today = getdate()

        fiscal_start = getdate(f"{fiscal_start_year}-04-01")
        fiscal_end = getdate(f"{fiscal_end_year}-03-31")
        demand_type = "FEES"
        if billing_period == "Y":
            return generate_yearly_demand(d2d_connection, ulb, fiscal_start, fiscal_end, fiscal_year, today, reference_document_type, ref_no, demand_type)
            # return generate_yearly_demand(d2d_connection, ulb, fiscal_start, fiscal_end)
        elif billing_period == "M":	
            return generate_monthly_demand(d2d_connection, ulb, fiscal_start, fiscal_end, fiscal_year, today, d2d_connection.is_quantity_ulb, reference_document_type, ref_no, demand_type)
        else:
            frappe.throw(f"Unsupported billing period: {billing_period}")

    except Exception as e:
        d2d_log_error("generate_d2d_demand_entries", frappe.get_traceback(), filters.get('d2d_id'))

def generate_yearly_demand(d2d_connection, ulb, fiscal_start, fiscal_end, fiscal_year,today, reference_document_type, ref_no, demand_type):

    """
    Generate yearly demand entries based on D2D connection details.
    """
    try:
        demands_created = 0
        current_date = d2d_connection.start_date
        start_fy = parse_fiscal_year_start(fiscal_year)
        current_fy_start = parse_fiscal_year_start(get_current_fiscal_year(today))
        posting_date = now()
        # rate_data=fetch_rate_data(d2d_connection, current_date, fiscal_end)

        if d2d_connection.is_quantity_ulb == "1" or d2d_connection.is_quantity_ulb == 1:
            rate_data=fetch_quantity_rate_data(d2d_connection, current_date, fiscal_end)
        else:
            rate_data = fetch_rate_data(d2d_connection, current_date, fiscal_end)

        try:
            if rate_data is None or rate_data == "":
                rate_data = 0
            else:
                rate_data = float(str(rate_data).replace(",", ""))
        except (ValueError, TypeError):
            rate_data = 0  # fallback if conversion fails
        yearly_rate = int(rate_data) * int(d2d_connection.usage_factor_quantity)
        if not d2d_connection.is_area_per_sq_ft: 
            remaining_months = (fiscal_end.year - current_date.year) * 12 + (fiscal_end.month - current_date.month) + 1
            yearly_rate = int(rate_data) * int(remaining_months)
            if d2d_connection.bulk_property_type == "1" or d2d_connection.bulk_property_type == 1:
                yearly_rate = int(rate_data) * int(remaining_months)
            
        if not yearly_rate:
            pass
        if d2d_connection.is_quantity_ulb == "1" or d2d_connection.is_quantity_ulb == 1:
            if d2d_connection.is_area_per_sq_ft: 
                 for fy_start in range(start_fy, current_fy_start + 1):
                    fiscal_year_str = format_fiscal_year(fy_start)
                    if not frappe.db.exists('D2D Demand Master', {'d2did': d2d_connection.name, 'ass_year': fiscal_year_str, 'delete_demand':False}):
                        create_demand_entry(
                            d2d_connection,
                            ulb,
                            fiscal_year_str,
                            yearly_rate,
                            posting_date,
                            '',
                            fy_start,
                            reference_document_type,
                            ref_no,
                            demand_type
                        )
                        demands_created += 1
            if not d2d_connection.is_area_per_sq_ft:
                for fy_start in range(start_fy, current_fy_start + 1):
                    fiscal_year_str = format_fiscal_year(fy_start)

                    if frappe.db.exists(
                        'D2D Demand Master',
                        {'d2did': d2d_connection.name, 'ass_year': fiscal_year_str, 'delete_demand': False}
                    ):
                        continue

                    if fy_start == start_fy:
                        # First fiscal year → from start_date to March
                        fy_end_month = 3  # March
                        fy_end_year = fy_start + 1

                        remaining_months = (
                            (fy_end_year - current_date.year) * 12
                            + (fy_end_month - current_date.month)
                            + 1
                        )
                    else:
                        # Full fiscal year
                        remaining_months = 12

                    # yearly_rate = int(rate_data) * remaining_months

                    # if d2d_connection.bulk_property_type in ("1", 1):
                    #     yearly_rate *= int(d2d_connection.usage_factor_quantity)

                    create_demand_entry(
                        d2d_connection,
                        ulb,
                        fiscal_year_str,
                        yearly_rate,
                        posting_date,
                        '',
                        fy_start,
                        reference_document_type,
                        ref_no,
                        demand_type
                    )

                    demands_created += 1

        else:
            if not frappe.db.exists('D2D Demand Master', {'d2did': d2d_connection.name, 'ass_year': fiscal_year, 'delete_demand':False}):
                create_demand_entry(d2d_connection, ulb, fiscal_year, yearly_rate, posting_date, '', current_date.year, reference_document_type, ref_no, demand_type)
                demands_created += 1
        return generate_demand_response(demands_created)
    except Exception as e:
        d2d_log_error("generate_yearly_demand", frappe.get_traceback(), d2d_connection.name)
        
def get_current_fiscal_year(today):
    start_year = today.year if today.month >= 4 else today.year - 1
    return format_fiscal_year(start_year)

def format_fiscal_year(start_year):
    return f"{start_year}-{str(start_year + 1)[-2:]}"


def parse_fiscal_year_start(fiscal_year):
    if isinstance(fiscal_year, int):
        return fiscal_year

    if isinstance(fiscal_year, str):
        fiscal_year = fiscal_year.replace("–", "-").strip()
        return int(fiscal_year.split("-")[0])

    raise ValueError("Invalid fiscal year format")


        
def generate_yearly_demand_connection_update(d2d_connection, ulb, fiscal_start_year,fiscal_start, fiscal_end, fiscal_year,bill_date, reference_document_type, ref_no, demand_type):

    """
    Generate yearly demand entries based on D2D connection details.
    """
    try:
        demands_created = 0
        current_date = d2d_connection.start_date
        rate_data = fetch_rate_data_connection_update(d2d_connection, current_date, fiscal_end)

        try:
            if rate_data is None or rate_data == "":
                rate_data = 0
            else:
                rate_data = float(str(rate_data).replace(",", ""))
        except (ValueError, TypeError):
            rate_data = 0  # fallback if conversion fails
        yearly_rate = int(rate_data) * 12
            
        if not yearly_rate:
            pass
        if not frappe.db.exists('D2D Demand Master', {'d2did': d2d_connection.name, 'ass_year': fiscal_year, 'delete_demand':False}):
            create_demand_entry_connection_update(d2d_connection, ulb, fiscal_start_year, bill_date, fiscal_start, fiscal_year, yearly_rate, current_date.year, reference_document_type, ref_no, demand_type)
            demands_created += 1
        return generate_demand_response(demands_created)
    except Exception as e:
        d2d_log_error("generate_yearly_demand_connection_update", frappe.get_traceback(), d2d_connection.name)
        
        
def generate_monthly_demand(d2d_connection, ulb, fiscal_start, fiscal_end, fiscal_year, today, is_quantity_ulb, reference_document_type, ref_no, demand_type):
    """
    Generate monthly demand entries based on D2D connection details.
    """
    try:
        demands_created = 0
        current_date = d2d_connection.start_date
        posting_date = now()
        # remaining_months = (fiscal_end.year - current_date.year) * 12 + (fiscal_end.month - current_date.month) + 1
        while current_date <= fiscal_end:
            if d2d_connection.is_quantity_ulb == "1" or d2d_connection.is_quantity_ulb == 1:
                rate_data=fetch_quantity_rate_data(d2d_connection, current_date, fiscal_end)
            else:
                rate_data = fetch_rate_data(d2d_connection, current_date, fiscal_end)
            if not rate_data:
                break
            monthly_rate = int(rate_data)
            if not frappe.db.exists('D2D Demand Master', {'d2did': d2d_connection.name, 'zmonth': current_date.month, 'bill_year': current_date.year, 'delete_demand':False}):
                create_demand_entry(
                    d2d_connection,
                    ulb,
                    fiscal_year,
                    monthly_rate,
                    posting_date,
                    # month=current_date.month,
                    year=current_date.year,
                    reference_document_type=reference_document_type,
                    ref_no=ref_no,
                    demand_type=demand_type
                )
                demands_created += 1

            current_date = add_months(current_date, 1)
        return generate_demand_response(demands_created)
    except Exception as e:
        d2d_log_error("generate_monthly_demand", frappe.get_traceback(), d2d_connection.name)
@frappe.whitelist()
def fetch_rate_data(d2d_connection, start_date, end_date):
    """
    Fetch rate configuration data for a D2D connection within a specified date range.
    """
    try:
        # d2d_connection=frappe.get_doc("D2D Connection", "1000683741")
        # start_date='2026-04-05'
        # end_date='2027-03-31'
        parent_records = frappe.db.get_all(
        'D2D Rate Configuration Master',
        filters={'ulb': d2d_connection.ulb},
        fields=['name','property_type','usage_factor','rate_zone','rate_type']
        )
        rate_zone=''
        usage_factor=''
        rate_type=''
        if d2d_connection.property_type:
            property_type=d2d_connection.property_type
        if d2d_connection.rate_zone:
            rate_zone = d2d_connection.rate_zone
        if d2d_connection.usage_factor:
            usage_factor =  d2d_connection.usage_factor
        if d2d_connection.rate_type:
            rate_type =  d2d_connection.rate_type
        parent_names = [record['name'] for record in parent_records]

        child_filters = {
            'parent': ['in', parent_names],
            'start_date': ['<=', start_date],
            'end_date': ['>=', end_date]
        }

        if parent_records[0].get('property_type'):
            child_filters['connection_type'] = property_type
        if parent_records[0].get('rate_zone'):
            child_filters['rate_zone'] = rate_zone
        if parent_records[0].get('usage_factor'):
            child_filters['usage_factor_code'] = usage_factor
        if parent_records[0].get('rate_type'):
            child_filters['rate_type'] = rate_type
            
        child_records = frappe.db.get_all(
            'Rate Config Child',
            filters=child_filters,
            fields=['rate', 'start_date', 'end_date'],
            order_by='start_date'
        )
        
        rates = [record['rate'] for record in child_records if 'rate' in record]
        if not rates:
            return None   
        return rates[-1]

    except Exception as e:
        d2d_log_error("fetch_rate_data", frappe.get_traceback(), d2d_connection.name)


@frappe.whitelist()
def fetch_rate_data_connection_update(d2d_connection, start_date, end_date):
    """
    Fetch rate configuration data for a D2D connection within a specified date range.
    """
    try:
        parent_records = frappe.db.get_all(
        'D2D Rate Configuration Master',
        filters={'ulb': d2d_connection.ulb},
        fields=['name']
        )
        
        usage_factor=''
       
        if d2d_connection.property_type:
             property_type=d2d_connection.property_type
        if d2d_connection.usage_factor:
            usage_factor =  d2d_connection.usage_factor
        parent_names = [record['name'] for record in parent_records]
        child_records = frappe.db.get_all(
            'Rate Config Child',
            filters={
                'parent': ['in', parent_names],
                'connection_type': property_type,
                'usage_factor_code': usage_factor,
                'start_date': ['<=', start_date],
                'end_date': ['>=', end_date]
            },
            fields=['rate', 'start_date', 'end_date'],
            order_by='start_date'
        )

        rates = [record['rate'] for record in child_records if 'rate' in record]

        return rates[-1]
    except Exception as e:
        d2d_log_error("fetch_rate_data_connection_update", frappe.get_traceback(), d2d_connection.name)

def fetch_quantity_rate_data(d2d_connection, start_date, end_date):
    try:
        
        # Handle both string and date objects
        if isinstance(start_date, str):
            start_date_obj = datetime.strptime(start_date, "%d-%m-%Y")
            formatted_start = start_date_obj.strftime("%Y-%m-%d")
        else:
            # If it's already a date/datetime object
            formatted_start = start_date.strftime("%Y-%m-%d")
            
        if isinstance(end_date, str):
            end_date_obj = datetime.strptime(end_date, "%d-%m-%Y")
            formatted_end = end_date_obj.strftime("%Y-%m-%d")
        else:
            # If it's already a date/datetime object
            formatted_end = end_date.strftime("%Y-%m-%d")
        
        result = frappe.db.sql("""
            SELECT child.rate
            FROM `tabD2D Quantity Rate Master` AS parent
            JOIN `tabQuantity Rate Child` AS child ON parent.name = child.parent
            WHERE parent.ulb = %(ulb)s
            AND child.quantity_rate_type = %(rate_type)s
            AND child.start_date <= %(start_date)s
            AND child.end_date >= %(end_date)s
            ORDER BY child.start_date
            LIMIT 1
        """, {
            'ulb': d2d_connection.ulb,
            'rate_type': d2d_connection.indore_or_quantity_rate_type,
            'start_date': formatted_start,
            'end_date': formatted_end
        })
        
        val = result[0][0] if result and result[0] and result[0][0] is not None else 0
        val = float(val.replace(",", "")) if isinstance(val, str) else float(val)
        val = int(val)
        return val
    except Exception as e:
        print("Error in fetch_quantity_rate_data:", frappe.get_traceback())
        d2d_log_error("fetch_quantity_rate_data", frappe.get_traceback(), d2d_connection.name)
# def calculate_total_amount(rate, start_date, end_date):
#     start_date = datetime.strptime(start_date, "%Y-%m-%d")
#     end_date = datetime.strptime(end_date, "%Y-%m-%d")
    
#     total_months = (end_date.year - start_date.year) * 12 + (end_date.month - start_date.month) + 1
#     total_amount = total_months * rate    
#     return total_amount


@frappe.whitelist()
def create_demand_entry(d2d_connection, ulb, fiscal_year_label, amount, posting_date, month=None, year=None, reference_document_type=None, ref_no=None, demand_type=None):
    if reference_document_type == "Door To Door Demand Generation Tool":
        remarks = "SWM Charges, Year:" + fiscal_year_label
    else:
        remarks = "New Connection Demand Created"
        
    try:
        posting_date = posting_date or now()

        demand_entry = {
            'doctype': 'D2D Demand Master',
            'd2did': d2d_connection.name,
            'oldid' : d2d_connection.old_door_to_door_id,
            'ulb': ulb,
            'ass_year': fiscal_year_label,
            'amount': amount,
            'reference_document_type': reference_document_type,
            'ref_no':ref_no,
            'system_generated': 1,
            'zone': d2d_connection.zone,
            'ward': d2d_connection.ward,
            'remark': remarks,
            'fees_type': demand_type,
            'posting_date': posting_date,
            "clearing_time": None,
            "reversed_time": None,
            'bill_year': getdate(posting_date).year
        }
        
        try:
            new_demand = frappe.get_doc(demand_entry)
            new_demand.insert()
            frappe.db.commit()

            try:
                d2d_url = "https://enagarpalika.mp.gov.in"
                # ulb_name=frappe.db.get_value("ULB", self.ulb, "ulb_name") if self.ulb else None
                sms_content=f"प्रिय नागरिक, सिस्टम द्वारा जनरेट की गई मांग राशि अनुसार आपके डोर-टू-डोर कनेक्शन क्र. {d2d_connection.name} हेतु देय शुल्क राशि रु.{amount} है। अधिक जानकारी के लिए {d2d_url} पर क्लिक करें। नगरीय विकास एवं आवास विभाग द्वारा सूचनार्थ|"
                sms_template_id="1007499179071660802"
                send_sms_template_d2d(d2d_connection.mobile_number,sms_content,sms_template_id,"Error Send SMS Template for Demand Amount")
            except Exception as e:
                d2d_log_error(" create_demand_entry SMS .", frappe.get_traceback(),ulb)		

            # logger.info("Demand generate successfully..")
            # create_jv_entry_for_demand(new_demand.name)
        except Exception as e:
            frappe.log_error(message=str(e), title="Error Creating Demand Entry")
    except Exception as e:
        d2d_log_error("create_demand_entry", frappe.get_traceback(), d2d_connection.name)
        
        
@frappe.whitelist()
def create_demand_entry_connection_update(d2d_connection, ulb, fiscal_start_year, bill_date,fiscal_start,fiscal_year_label, amount, year=None, reference_document_type=None, ref_no=None, demand_type=None):
    try:
        demand_entry = {
            'doctype': 'D2D Demand Master',
            'd2did': d2d_connection.d2d_id,
            'oldid' : d2d_connection.old_door_to_door_id,
            'ulb': ulb,
            'ass_year': fiscal_year_label,
            'amount': amount,
            'zmonth': 4,
            'reference_document_type': reference_document_type,
            'ref_no':ref_no,
            'system_generated': 1,
            'zone': d2d_connection.zone,
            'ward': d2d_connection.ward,
            'bill_year': fiscal_start_year,
            'remark': 'From Connection Update Demand Created',
            'fees_type': demand_type,
            'posting_date': now(),
            "clearing_time": None,
            "reversed_time": None,
        }
        
        try:
            existing_filters = {
                    "ass_year": fiscal_year_label,
                    "d2did": d2d_connection.d2d_id,
                    "ulb": ulb,
                    "delete_demand": 0,
                }

                # Check if a D2D Demand Master record already exists
            d2d_bill = frappe.db.get_value("D2D Demand Master", existing_filters, "name")

            if d2d_bill:
                # If it exists, skip further execution
                return

            # If not, create a new demand
            new_demand = frappe.get_doc(demand_entry)
            new_demand.insert()
            frappe.db.commit()
            

                
            try:
                d2d_url = "https://enagarpalika.mp.gov.in"
                # ulb_name=frappe.db.get_value("ULB", self.ulb, "ulb_name") if self.ulb else None
                sms_content=f"प्रिय नागरिक, सिस्टम द्वारा जनरेट की गई मांग राशि अनुसार आपके डोर-टू-डोर कनेक्शन क्र. {d2d_connection.d2d_id} हेतु देय शुल्क राशि रु.{amount} है। अधिक जानकारी के लिए {d2d_url} पर क्लिक करें। नगरीय विकास एवं आवास विभाग द्वारा सूचनार्थ|"
                sms_template_id="1007499179071660802"
                send_sms_template_d2d(d2d_connection.mobile_number,sms_content,sms_template_id,"Error Send SMS Template for Demand Amount")
            except Exception as e:
                d2d_log_error(" create_demand_entry SMS .", frappe.get_traceback(),ulb)	

            # logger.info("Demand generate successfully..")
            # create_jv_entry_for_demand(new_demand.name)
        except Exception as e:
            frappe.log_error(message=str(e), title="Error Creating Demand Entry")
    except Exception as e:
        d2d_log_error("create_demand_entry", frappe.get_traceback(), d2d_connection.name)

def generate_demand_response(demands_created):
    """
    Generate a response based on the number of demands created.
    """
    if demands_created:
        return {"status": "success", "message": f"{demands_created} demands created successfully."}
    else:
        return {"status": "no_action", "message": "No new demands created."}



# @frappe.whitelist()
# def create_jv_entry_for_demand(doc):
#     """Create a Journal Voucher entry when a demand is created."""
#     try:
#         demand_doc=frappe.get_all('D2D Demand Master', fields=['*'], filters={"name": doc})
#         demand_doc=demand_doc[0]
#         ulb = demand_doc.ulb
#         amount = demand_doc.amount
#         tax_code = demand_doc.fees_type
#         d2did = demand_doc.d2did

#         ulb_config = frappe.get_all(
#             'D2D Ulb wise charges config',
#             filters={'ulb': ulb},
#             fields=['name']
#         )

#         if not ulb_config:
#             frappe.throw(f"No ULB configuration found for ULB: {ulb}")

#         ulb_entry = ulb_config[0]

#         ulb_charges = frappe.get_all(
#             'D2D ULB Charges Child',
#             filters={'parent': ulb_entry.name},
#             fields=['debit_account', 'credit_account']
#         )

#         if not ulb_charges:
#             frappe.throw(f"No charges found for ULB: {ulb}")

#         charge_entry = ulb_charges[0]

#         jv_entry = frappe.get_doc({
#             'doctype': 'Journal Entry',
#             'voucher_type': 'Journal Entry',
# 			'company': ulb,
#             'posting_date': now(),
# 			'cheque_date': now(),
# 			'cheque_no': d2did,
#             'tax_code': tax_code,
#         })

#         jv_entry.append('accounts', {
# 			'account': charge_entry['debit_account'],
# 			'party_type': 'Customer',
# 			'party': d2did,
# 			'debit_in_account_currency': amount,
# 			'debit': amount,
# 			'user_remark': 'Test Debit JV entry'
# 		})

#         jv_entry.append('accounts', {
# 			'account': charge_entry['credit_account'],
# 			'debit_in_account_currency': 0,
# 			'credit_in_account_currency': amount,
# 			'credit_amount': amount,
# 			'user_remark': 'Test Debit JV entry'
# 		})

#         jv_entry.flags.ignore_permissions = True
#         jv_entry.insert()
#         jv_entry.submit()

#         return {"status": "success", "message": "Journal Voucher created successfully."}

#     except Exception as e:
#         frappe.log_error(message=str(e), title="Error creating Journal Voucher")
#         return {"status": "error", "message": str(e)}
	


# @frappe.whitelist()
# def create_jv_entry_for_credit(doc):
    # """Create a Journal Voucher entry when a Credit is created."""
    # try:
    #     credit_doc=frappe.get_all('D2D Credit Master', fields=['*'], filters={"name": doc})
    #     credit_doc=credit_doc[0]
    #     ulb = credit_doc.ulb
    #     amount = credit_doc.amount
    #     tax_code = credit_doc.fees_type
    #     d2did = credit_doc.d2did

    #     ulb_config = frappe.get_all(
    #         'D2D Ulb wise charges config',
    #         filters={'ulb': ulb},
    #         fields=['name']
    #     )

    #     if not ulb_config:
    #         frappe.throw(f"No ULB configuration found for ULB: {ulb}")

    #     ulb_entry = ulb_config[0]

    #     ulb_charges = frappe.get_all(
    #         'D2D ULB Charges Child',
    #         filters={'parent': ulb_entry.name},
    #         fields=['debit_account', 'credit_account']
    #     )

    #     if not ulb_charges:
    #         frappe.throw(f"No charges found for ULB: {ulb}")

    #     charge_entry = ulb_charges[0]

    #     jv_entry = frappe.get_doc({
    #         'doctype': 'Journal Entry',
    #         'voucher_type': 'Journal Entry',
	# 		'company': ulb,
    #         'posting_date': now(),
	# 		'cheque_date': now(),
	# 		'cheque_no': d2did,
    #         'tax_code': tax_code,
    #     })
    #     jv_entry.append('accounts', {
	# 		'account': charge_entry['debit_account'],
	# 		'party_type': 'Customer',
	# 		'party': d2did,
	# 		'credit_in_account_currency': amount,
	# 		'credit': amount,
	# 		'user_remark': 'Test Credit JV entry'
	# 	})

    #     jv_entry.append('accounts', {
	# 		'account': charge_entry['credit_account'],
	# 		'debit_in_account_currency': amount,
	# 		'debit': amount,
	# 		'user_remark': 'Test Credit JV entry'
	# 	})


    #     jv_entry.flags.ignore_permissions = True
    #     jv_entry.insert()
    #     jv_entry.submit()

    #     return {"status": "success", "message": "Journal Voucher created successfully."}

    # except Exception as e:
    #     frappe.log_error(message=str(e), title="Error creating Journal Voucher")
    #     return {"status": "error", "message": str(e)}
    
    
@frappe.whitelist()
def generate_demand_for_connection_update(filters):
 
    try:
        filters = json.loads(filters)
        ulb = filters.get('ulb')
        d2d_id = filters.get('d2d_id')
        fiscal_year = filters.get('fiscal_year')
        reference_document_type = filters.get('reference_document_type')
        ref_no = filters.get('ref_no')

        if not fiscal_year:
            frappe.throw("Fiscal year is required.")

        fiscal_start_year, fiscal_end_year = map(int, fiscal_year.split('-'))
        fiscal_end_year += 2000

        # Fetch billing period (monthly or yearly)
        billing_period_data = frappe.get_all(
            'D2D Billing Period Mapping', 
            fields=['billing_period'], 
            filters={'ulb': ulb}
        )
        if not billing_period_data:
            frappe.throw(f"No billing period mapping found for ULB: {ulb}")
        
        billing_period = billing_period_data[0].get('billing_period')

       
        doc_name = frappe.get_value(
            "Update Door To Door Connection",
            {"d2d_id": d2d_id},
            "name"
        )

        if doc_name:
            d2d_connection = frappe.get_doc("Update Door To Door Connection", doc_name)

            if not d2d_connection.start_date:
                frappe.throw("Start Date is not defined for the connection.")

            bill_date = filters.get('bill_date')

            fiscal_start = getdate(f"{fiscal_start_year}-04-01")
            fiscal_end = getdate(f"{fiscal_end_year}-03-31")
            demand_type = "FEES"
            if billing_period == "Y":
                return generate_yearly_demand_connection_update(d2d_connection, ulb,fiscal_start_year, fiscal_start, fiscal_end, fiscal_year, bill_date, reference_document_type, ref_no, demand_type)
            else:
                frappe.throw(f"Unsupported billing period: {billing_period}")

    except Exception as e:
        d2d_log_error("generate_demand_for_connection_update", frappe.get_traceback(), filters.get('d2d_id'))
        
        
@frappe.whitelist()	
def d2d_bill_create_connection_update(filters, billing_type="Yearly"):
    try:
        filters = json.loads(filters)
        bill_date = filters.get("bill_date")
        month = 4
        year = filters.get("fiscal_year")
        due_date = filters.get("due_date")
        
        if not filters.get("d2d_id"):
            frappe.throw("D2D ID is required for bill creation")
        
        if not filters.get("ulb"):
            frappe.throw("ULB is required for bill creation")
        
        existing_filters = {
            "assessment_year": year,
            "d2d_id": filters["d2d_id"],
            "ulb": filters["ulb"],
            "reversed": 0,
        }
        
        if billing_type == "Yearly" and month:
            existing_filters["month"] = month
        
        d2d_bill = frappe.db.get_value("D2D Bill", existing_filters, "name")
        
        if d2d_bill:
            
            frappe.logger().info(f"Updating existing D2D Bill: {d2d_bill} for D2D ID: {filters['d2d_id']}")
            return
        else:
            db = frappe.new_doc("D2D Bill")
            frappe.logger().info(f"Creating new D2D Bill for D2D ID: {filters['d2d_id']}")


        colony_name = get_name("Colony", "colony", filters.get("colony")) or ""
        ward_name = get_name("Ward", "ward_name", filters.get("ward")) or ""
        zone_name = get_name("Zone", "zone_name", filters.get("zone")) or ""
        update_data = {
            "naming_series": f"DB-.{filters['ulb']}.-.######.",
            "ulb": filters["ulb"],
            "d2d_id": filters["d2d_id"],
            "assessment_year": year,
            "bill_date": now(),
            "month": 4,
            "due_date": due_date,
            "property_type": filters.get("property_type") or "",
            "usage_factor": filters.get("usage_factor") or "",
            "colony": colony_name,
            "ward": ward_name,
            "zone": zone_name,
            "connection_date": filters.get("start_date"),
            "billing_type": billing_type,
            "active": 1,
            "reversed": 0,
        }
        
        consumer_details = {
            "consumer_name": filters.get("applicant_name_in_english") or filters.get("applicant_name") or "",
            "mobile_number": filters.get("mobile_number") or filters.get("mobile") or "",
            "aadhar_number": filters.get("aadhaar_number") or filters.get("aadhar_number") or "",
        }
        


        address =  get_formatted_address_from_d2d_id(filters["d2d_id"]) or "Address not available"
        consumer_details["address"] = address
        
        db.update(update_data)
        db.update(consumer_details)

        db.save(ignore_permissions=True)
        frappe.db.commit()
        
        return {
            "success": True,
            "bill_name": db.name,
            "message": f"D2D Bill {'updated' if d2d_bill else 'created'} successfully"
        }
    except Exception as e:
        d2d_log_error("d2d_bill_create_connection_update", frappe.get_traceback(),filters["ulb"])
        return {"status": "Error", "message": str(e)}


def get_name(doctype, name_field, value):
	return frappe.db.get_value(doctype, value, name_field) if value else ""