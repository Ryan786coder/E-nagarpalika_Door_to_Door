# Copyright (c) 2025, SRIT India Pvt Ltd and contributors
# For license information, please see license.txt

# import frappe

import frappe
from frappe.model.document import Document
from door_to_door.utils.common import d2d_log_error
from frappe.utils import now, getdate
from erpnext.accounts.utils import get_fiscal_year
from frappe import _
from door_to_door.door_to_door.doctype.d2d_demand_master.d2d_demand_master import (
    fetch_rate_data,
    create_demand_entry,
    parse_fiscal_year_start,
    get_current_fiscal_year,
    fetch_quantity_rate_data,
    format_fiscal_year,
    generate_demand_response
)

class DoorToDoorDemandGenerationTool(Document):
    
    
	@frappe.whitelist()
	def d2d_demand_generate(self):
		if self.indore_bulk:
			if self.specific_demands:
				self.generate_demand_indore_bulk()
			else:
				self.generate_demand_bulk_rq()
		else:
			self.d2d_demand_generation_job()
   
   
	@frappe.whitelist()
	def generate_demand_bulk_rq(self):
		try:
			frappe.enqueue(
				"door_to_door.door_to_door.doctype.door_to_door_demand_generation_tool.door_to_door_demand_generation_tool.bulk_generate_yearly_demand",
				queue="long",
				timeout=600000,
				doc_name=self.name,
				posting_date=self.posting_date
			)

			frappe.msgprint("Demand generation started in background.")

		except Exception:
			d2d_log_error("generate_demand_bulk", frappe.get_traceback(), self.name)
   
	@frappe.whitelist()
	def generate_demand_indore_bulk(self):
		try:
			fiscal_year = self.assessment_year
			fiscal_start_year, fiscal_end_year = map(int, fiscal_year.split('-'))
			fiscal_end_year += 2000

			# Fetch billing period (monthly or yearly)
			billing_period_data = frappe.get_all(
				'D2D Billing Period Mapping', 
				fields=['billing_period'], 
				filters={'ulb': self.ulb}
			)
			if not billing_period_data:
				frappe.throw(f"No billing period mapping found for ULB: {self.ulb}")
			
			billing_period = billing_period_data[0].get('billing_period')
			
			
			# Fetch D2D Connection details
			d2d_connection = frappe.get_doc('D2D Connection', self.d2d_id)
			if not d2d_connection.start_date:
				frappe.throw("Start Date is not defined for the connection.")

			today = getdate()

			fiscal_start = getdate(f"{fiscal_start_year}-04-01")
			fiscal_end = getdate(f"{fiscal_end_year}-03-31")
			demand_type = "FEES"

			if billing_period == "Y":
				return generate_yearly_demand(d2d_connection, self.ulb, self.posting_date, fiscal_start, fiscal_end, fiscal_year, today, demand_type,self.billing_type,self.bill_date,self.due_date)
			else:
				frappe.throw(f"Unsupported billing period: {billing_period}")

		except Exception as e:
			d2d_log_error("generate_demand_indore_bulk", frappe.get_traceback(), self.d2d_id)
     
    
    
    

	@frappe.whitelist()
	def d2d_demand_generation_job(self):
		try:
			required_fields_for_ulb = frappe.get_doc(
				"D2D Rate Configuration Master", {'ulb': self.ulb}
			)

			check_fields = ["usage_factor", "property_type", "rate_zone", "rate_type"]
			required_field = []

			for field in check_fields:
				value= getattr(required_fields_for_ulb, field, None)  # check if value exists
				if value == 1 or value == "1":
					required_field.append(field)
			# return required_field
			billing_period=ulb_billing_period(self.ulb)
			self.demand_data(required_field)
			self.generate_bill_creator()

			return "Penalty generation jobs enqueued."
		except Exception:
			d2d_log_error("penalty_generation_job", frappe.get_traceback(), self.ulb)

	@frappe.whitelist()
	def demand_data(self,required_field):

		if self.create_job:
			conditions = {}
			if self.ulb:
				conditions["ulb"]=self.ulb
			if self.ward:
				conditions["ward"]=self.ward
			if self.zone:
				conditions["zone"]=self.zone

			connection_details = frappe.get_list(
				"D2D Connection",
				filters=conditions,
				fields=["name"]
			)
			batch_size = 100
			for i in range(0, len(connection_details), batch_size):
				batch = connection_details[i:i+batch_size]

				frappe.enqueue(
					process_demand_batch,	
					ulb=self.ulb,
					required_field=required_field,
					fiscal_year=self.assessment_year,
					demand_batch=batch,
					posting_date=self.posting_date,
					tool_name=self.name,		
					queue="default",
					timeout=6000
				)
				# batch=[{'name': 'D0000000141'}, {'name': 'D0000000136'}, {'name': 'D0000000135'}, {'name': 'D0000000134'}, {'name': 'D0000000133'}]
				# process_demand_batch(self.ulb, required_field, self.assessment_year, batch)
				# break

		elif self.d2d_id:
			d2d_connection_demand(self.ulb, required_field, self.posting_date, self.assessment_year, self.d2d_id, self.name)


	def generate_bill_creator(self):
		bill = frappe.new_doc("Door To Door Bill Creator")
		bill.ulb = self.ulb
		bill.assessment_year = self.assessment_year
		bill.billing_type = self.billing_type
		bill.bill_date = self.bill_date
		bill.due_date = self.due_date

		if self.month:
			bill.month = self.month

		if self.ward:
			bill.ward = self.ward

		if self.zone:
			bill.zone = self.zone

		if self.d2d_id:
			bill.d2d_id = self.d2d_id

		bill.insert(ignore_permissions=True)

@frappe.whitelist()
def process_demand_batch(ulb, required_field, fiscal_year, demand_batch, posting_date, tool_name=None):

    failed_ids = []
    excluded_ids = []

    posting_date = getdate(posting_date)

    # parse fiscal year safely (once, not inside loop)
    parts = fiscal_year.split('-')
    fiscal_start_year = int(parts[0])
    fiscal_end_year = int(parts[1])

    if fiscal_end_year < 100:
        fiscal_end_year += 2000

    fy_start_date = getdate(f"{fiscal_start_year}-04-01")
    fiscal_end = getdate(f"{fiscal_end_year}-03-31")

    for demand_info in demand_batch:

        d2d_id = demand_info['name']

        try:
            d2d_connection = frappe.get_doc('D2D Connection', d2d_id)

            # Validate required fields
            missing = []
            for field in (required_field or []):
                if not d2d_connection.meta.get_field(field):
                    missing.append(f"{field} (field not found)")
                    continue

                val = d2d_connection.get(field)
                if val is None or (isinstance(val, str) and not val.strip()):
                    missing.append(field)

            if missing:
                failed_ids.append(f"{d2d_id} -> Missing fields: {', '.join(missing)}")
                continue

            # use connection start date
            connection_start_date = getdate(d2d_connection.start_date)

            # align within FY
            effective_start = max(connection_start_date, fy_start_date)

            # month calculation (May → March = 11)
            remaining_months = (
                (fiscal_end.year - effective_start.year) * 12
                + (fiscal_end.month - effective_start.month)
                + 1
            )

            if remaining_months < 0:
                remaining_months = 0

            demand_type = "FEES"

            # fetch rate using correct dates
            rate_data = fetch_rate_data(d2d_connection, effective_start, fiscal_end)

            if rate_data is None:
                failed_ids.append(f"{d2d_id} -> Rate data not found")
                d2d_log_error(
                    "fetch_rate_data_custom",
                    f"d2d_id: {d2d_connection.name}, start: {effective_start}, end: {fiscal_end}",
                    d2d_connection.name
                )
                continue

            try:
                rate_data = float(rate_data)
            except Exception:
                failed_ids.append(f"{d2d_id} -> Invalid rate data: {rate_data}")
                continue

            if not rate_data:
                failed_ids.append(f"{d2d_id} -> Rate data missing or zero")
                continue

            yearly_rate = rate_data * remaining_months

            if not yearly_rate:
                continue

            # create demand
            if not frappe.db.exists(
                'D2D Demand Master',
                {
                    'd2did': d2d_connection.name,
                    'ass_year': fiscal_year,
                    'system_generated': True
                }
            ):
                create_demand_entry(
                    d2d_connection,
                    ulb,
                    fiscal_year,
                    yearly_rate,
                    posting_date,
                    '',
                    effective_start.year,
                    "Door To Door Demand Generation Tool",
                    "",
                    demand_type
                )

                excluded_ids.append(f"Demand created -> {d2d_id}")
            else:
                excluded_ids.append(f"Demand already exists -> {d2d_id}")

        except Exception as e:
            failed_ids.append(f"{d2d_id} -> {str(e)}")

    # update tool log
    if tool_name:
        tool_doc = frappe.get_doc("Door To Door Demand Generation Tool", tool_name)

        if failed_ids:
            tool_doc.failed_d2d_id = "\n".join(failed_ids)

        if excluded_ids:
            tool_doc.exclude_d2d_id = "\n".join(excluded_ids)

        tool_doc.save(ignore_permissions=True)
        frappe.db.commit()
        
        
@frappe.whitelist()
def test_process_demand_batch(ulb, required_field, fiscal_year, demand_batch, posting_date,tool_name=None):
		
		failed_ids = []
		excluded_ids = []
		for demand_info in demand_batch:

			d2d_id = demand_info['name']

			try:
				d2d_connection = frappe.get_doc('D2D Connection', d2d_id)

				posting_date = getdate(posting_date)

				missing = []
				for field in (required_field or []):
					# skip if field doesn't exist on the DocType
					if not d2d_connection.meta.get_field(field):
						missing.append(f"{field} (field not found)")
						continue

					val = d2d_connection.get(field)
					if val is None or (isinstance(val, str) and not val.strip()):
						missing.append(field)

				if missing:
					error_msg = f"Missing fields for {d2d_id}: {', '.join(missing)}"
					failed_ids.append(f"{d2d_id} -> {error_msg}")
					continue  # skip demand creation

				current_fiscal_year=get_fiscal_year()
				fiscal_start_year, fiscal_end_year = map(int, fiscal_year.split('-'))
				fiscal_end_year += 2000
				fiscal_start = getdate(f"{fiscal_start_year}-04-01")
				if current_fiscal_year == fiscal_year:
					fiscal_end = getdate(f"{fiscal_end_year}-03-31")
					start_date = getdate()
				else:
					fiscal_end = posting_date
					start_date = posting_date
				demand_type = "FEES"
				rate_data = fetch_rate_data(d2d_connection, start_date, fiscal_end)

				if rate_data is None:
					failed_ids.append(f"{d2d_id} -> Rate data not found")
					error_details = (
						f"Rate data is None.\n"
						f"d2d_id: {d2d_connection.name}\n"
						f"start_date: {start_date}\n"
						f"fiscal_end: {fiscal_end}"
					)

					d2d_log_error("fetch_rate_data_custom", error_details, d2d_connection.name)
					continue

				try:
					rate_data = float(rate_data)
				except Exception:
					failed_ids.append(f"{d2d_id} -> Invalid rate data: {rate_data}")
					continue
 
				

				if current_fiscal_year == fiscal_year:
					remaining_months = (fiscal_end.year - start_date.year) * 12 + (fiscal_end.month - start_date.month) + 1
				else:
					remaining_months=12
				if not rate_data:
					failed_ids.append(f"{d2d_id} -> Rate data missing or zero")
					continue

				yearly_rate = float(rate_data) * remaining_months
				if not yearly_rate:
					continue

				if not frappe.db.exists('D2D Demand Master', {'d2did': d2d_connection.name, 'ass_year': fiscal_year, 'system_generated':True}):
					# frappe.throw("Demand created")
					create_demand_entry(d2d_connection, ulb, fiscal_year, yearly_rate, posting_date,'', start_date.year, "Door To Door Demand Generation Tool", "", demand_type)
					excluded_ids.append(d2d_id)
				else:
					succ_msg=f"Demand already created -> {d2d_id}"
					excluded_ids.append(succ_msg)

			except Exception as e:
				error_msg = f"{d2d_id} -> {str(e)}"
				failed_ids.append(error_msg)

		if tool_name:
			tool_doc = frappe.get_doc("Door To Door Demand Generation Tool", tool_name)
			if failed_ids:
				tool_doc.failed_d2d_id = "\n".join(failed_ids)
			if excluded_ids:
				tool_doc.exclude_d2d_id = "\n".join(excluded_ids)
			tool_doc.save(ignore_permissions=True)
			frappe.db.commit()
   
   
@frappe.whitelist()
def d2d_connection_demand(ulb, required_field, posting_date, fiscal_year, d2d_id, tool_name=None):
    failed_ids = []
    excluded_ids = []

    try:
        d2d_connection = frappe.get_doc('D2D Connection', d2d_id)
        posting_date = getdate(posting_date)

        # Validate required fields
        missing = []
        for field in (required_field or []):
            if not d2d_connection.meta.get_field(field):
                missing.append(f"{field} (field not found)")
                continue

            val = d2d_connection.get(field)
            if val is None or (isinstance(val, str) and not val.strip()):
                missing.append(field)

        if missing:
            error_msg = f"Missing fields for {d2d_id}: {', '.join(missing)}"
            failed_ids.append(f"{d2d_id} -> {error_msg}")
            return

        # Fiscal year parsing (safe)
        parts = fiscal_year.split('-')
        fiscal_start_year = int(parts[0])
        fiscal_end_year = int(parts[1])

        # handle "2024-25" vs "2024-2025"
        if fiscal_end_year < 100:
            fiscal_end_year += 2000

        fy_start_date = getdate(f"{fiscal_start_year}-04-01")
        fiscal_end = getdate(f"{fiscal_end_year}-03-31")

        # Use connection start date (IMPORTANT)
        connection_start_date = getdate(d2d_connection.start_date)

        # Align within FY
        effective_start = max(connection_start_date, fy_start_date)

        # Month calculation (inclusive → gives 11 for May–March)
        remaining_months = (
            (fiscal_end.year - effective_start.year) * 12
            + (fiscal_end.month - effective_start.month)
            + 1
        )

        # Safety
        if remaining_months < 0:
            remaining_months = 0

        demand_type = "FEES"

        # Fetch rate using correct dates
        rate_data = fetch_rate_data(d2d_connection, effective_start, fiscal_end)

        if rate_data is None:
            failed_ids.append(f"{d2d_id} -> Rate data not found")
            d2d_log_error(
                "fetch_rate_data_custom",
                f"d2d_id: {d2d_connection.name}, start: {effective_start}, end: {fiscal_end}",
                d2d_connection.name
            )
            return

        try:
            rate_data = float(rate_data)
        except Exception:
            failed_ids.append(f"{d2d_id} -> Invalid rate data: {rate_data}")
            return

        if not rate_data:
            failed_ids.append(f"{d2d_id} -> Rate data missing or zero")
            return

        # Final yearly rate
        yearly_rate = rate_data * remaining_months

        if not yearly_rate:
            return

        # Create demand only if not exists
        if not frappe.db.exists(
            'D2D Demand Master',
            {
                'd2did': d2d_connection.name,
                'ass_year': fiscal_year,
                'system_generated': True
            }
        ):
            create_demand_entry(
                d2d_connection,
                ulb,
                fiscal_year,
                yearly_rate,
                posting_date,
                '',
                effective_start.year,
                "Door To Door Demand Generation Tool",
                "",
                demand_type
            )

            excluded_ids.append(f"Demand created -> {d2d_id}")
        else:
            excluded_ids.append(f"Demand already created -> {d2d_id}")

    except Exception as e:
        failed_ids.append(f"{d2d_id} -> {str(e)}")

    # Update tool log
    if tool_name:
        tool_doc = frappe.get_doc("Door To Door Demand Generation Tool", tool_name)

        if failed_ids:
            tool_doc.failed_d2d_id = "\n".join(failed_ids)

        if excluded_ids:
            tool_doc.exclude_d2d_id = "\n".join(excluded_ids)

        tool_doc.save(ignore_permissions=True)
        frappe.db.commit()   
   
   
@frappe.whitelist()
def test_d2d_connection_demand(ulb, required_field, posting_date,fiscal_year, d2d_id, tool_name=None):
		failed_ids = []
		excluded_ids = []
		try:
			d2d_connection = frappe.get_doc('D2D Connection', d2d_id)

			posting_date = getdate(posting_date)

			missing = []
			for field in (required_field or []):
				# skip if field doesn't exist on the DocType
				if not d2d_connection.meta.get_field(field):
					missing.append(f"{field} (field not found)")
					continue

				val = d2d_connection.get(field)
				if val is None or (isinstance(val, str) and not val.strip()):
					missing.append(field)

				if missing:
					error_msg = f"Missing fields for {d2d_id}: {', '.join(missing)}"
					failed_ids.append(f"{d2d_id} -> {error_msg}")
					continue  # skip demand creation

				current_fiscal_year=get_fiscal_year()
				fiscal_start_year, fiscal_end_year = map(int, fiscal_year.split('-'))
				fiscal_end_year += 2000
				fiscal_start = getdate(f"{fiscal_start_year}-04-01")
				if current_fiscal_year == fiscal_year:
					fiscal_end = getdate(f"{fiscal_end_year}-03-31")
					start_date = getdate()
				else:
					fiscal_end = posting_date
					start_date = posting_date
				demand_type = "FEES"
				rate_data = fetch_rate_data(d2d_connection, start_date, fiscal_end)

				if rate_data is None:
					failed_ids.append(f"{d2d_id} -> Rate data not found")
					error_details = (
						f"Rate data is None.\n"
						f"d2d_id: {d2d_connection.name}\n"
						f"start_date: {start_date}\n"
						f"fiscal_end: {fiscal_end}"
					)

					d2d_log_error("fetch_rate_data_custom", error_details, d2d_connection.name)
					continue

				try:
					rate_data = float(rate_data)
				except Exception:
					failed_ids.append(f"{d2d_id} -> Invalid rate data: {rate_data}")
					continue
 
				
				yearly_rate = 0
				if current_fiscal_year == fiscal_year:
					remaining_months = (fiscal_end.year - start_date.year) * 12 + (fiscal_end.month - start_date.month) + 1
				else:
					remaining_months=12
				if not rate_data:
					failed_ids.append(f"{d2d_id} -> Rate data missing or zero")
					continue

				yearly_rate = float(rate_data) * remaining_months
				if not yearly_rate:
					continue

			if not frappe.db.exists('D2D Demand Master', {'d2did': d2d_connection.name, 'ass_year': fiscal_year, 'system_generated':True}):
				# frappe.throw("Demand created")
				create_demand_entry(d2d_connection, ulb, fiscal_year, yearly_rate, posting_date,'', start_date.year, "Door To Door Demand Generation Tool", "", demand_type)
				succ_msg=f"Demand created -> {d2d_id}"
				excluded_ids.append(succ_msg)
			else:
				succ_msg=f"Demand already created -> {d2d_id}"
				excluded_ids.append(succ_msg)

		except Exception as e:
			error_msg = f"{d2d_id} -> {str(e)}"
			failed_ids.append(error_msg)

		if tool_name:
			tool_doc = frappe.get_doc("Door To Door Demand Generation Tool", tool_name)
			if failed_ids:
				tool_doc.failed_d2d_id = "\n".join(failed_ids)
			if excluded_ids:
				tool_doc.exclude_d2d_id = "\n".join(excluded_ids)
			tool_doc.save(ignore_permissions=True)
			frappe.db.commit()

@frappe.whitelist()
def ulb_billing_period(ulb):
		billing_period_data = frappe.get_all(
			'D2D Billing Period Mapping', 
			fields=['billing_period'], 
			filters={'ulb': ulb}
		)
		if not billing_period_data:
			frappe.throw(f"No billing period mapping found for ULB: {ulb}")
		billing_period = billing_period_data[0].get('billing_period')
		return billing_period



def generate_yearly_demand(d2d_connection, ulb, posting_date, fiscal_start, fiscal_end, fiscal_year,today, demand_type,billing_type,bill_date,due_date):

	"""
	Generate yearly demand entries based on D2D connection details.
	"""
	try:
		demands_created = 0
		posting_date=getdate(posting_date)
		current_date = posting_date
		start_fy = parse_fiscal_year_start(fiscal_year)
		current_fy_start = parse_fiscal_year_start(get_current_fiscal_year(today))
		# rate_data=fetch_rate_data(d2d_connection, current_date, fiscal_end)
		
		
		
		rate_data=fetch_quantity_rate_data(d2d_connection, current_date, fiscal_end)
		
		if d2d_connection.is_area_per_sq_ft == 1: 
			yearly_rate = int(rate_data) * int(d2d_connection.usage_factor_quantity)
		else:
			remaining_months = (fiscal_end.year - current_date.year) * 12 + (fiscal_end.month - current_date.month) + 1	
			yearly_rate = int(rate_data) * int(remaining_months)
			
		if not yearly_rate:
			pass
		if d2d_connection.is_quantity_ulb == "1" or d2d_connection.is_quantity_ulb == 1:
			if d2d_connection.is_area_per_sq_ft: 
				fy_start = start_fy
				fiscal_year_str = format_fiscal_year(fy_start)

				if not frappe.db.exists(
					'D2D Demand Master',
					{'d2did': d2d_connection.name, 'ass_year': fiscal_year_str, 'delete_demand': False}
				):

					connection_start_date = getdate(d2d_connection.start_date)

					fy_start_date = getdate(f"{fy_start}-04-01")
					fy_end_date = getdate(f"{fy_start + 1}-03-31")

					effective_start = max(connection_start_date, fy_start_date)

					remaining_months = (
						(fy_end_date.year - effective_start.year) * 12
						+ (fy_end_date.month - effective_start.month)
						+ 1
					)

					if remaining_months < 0:
						remaining_months = 0

					yearly_rate = int(rate_data) * remaining_months

					generate_bill_creator_bulk(
						ulb,
						fiscal_year_str,
						billing_type,
						bill_date,
						due_date,
						d2d_connection.ward,
						d2d_connection.zone,
						d2d_connection.name
					)

					create_demand_entry(
						d2d_connection,
						ulb,
						fiscal_year_str,
						yearly_rate,
						posting_date,
						'',
						fy_start,
						'Door To Door Demand Generation Tool',
						'',
						demand_type
					)

					demands_created += 1
      
			if not d2d_connection.is_area_per_sq_ft:
				fy_start = start_fy
				fiscal_year_str = format_fiscal_year(fy_start)

				if not frappe.db.exists(
					'D2D Demand Master',
					{'d2did': d2d_connection.name, 'ass_year': fiscal_year_str, 'delete_demand': False}
				):

					connection_start_date = getdate(d2d_connection.start_date)

					fy_start_date = getdate(f"{fy_start}-04-01")
					fy_end_date = getdate(f"{fy_start + 1}-03-31")

					effective_start = max(connection_start_date, fy_start_date)

					remaining_months = (
						(fy_end_date.year - effective_start.year) * 12
						+ (fy_end_date.month - effective_start.month)
						+ 1
					)

					if remaining_months < 0:
						remaining_months = 0

					yearly_rate = int(rate_data) * remaining_months

					generate_bill_creator_bulk(
						ulb,
						fiscal_year_str,
						billing_type,
						bill_date,
						due_date,
						d2d_connection.ward,
						d2d_connection.zone,
						d2d_connection.name
					)

					create_demand_entry(
						d2d_connection,
						ulb,
						fiscal_year_str,
						yearly_rate,
						posting_date,
						'',
						fy_start,
						'Door To Door Demand Generation Tool',
						'',
						demand_type
					)

					demands_created += 1

		else:
			if not frappe.db.exists('D2D Demand Master', {'d2did': d2d_connection.name, 'ass_year': fiscal_year, 'delete_demand':False}):
				create_demand_entry(d2d_connection, ulb, fiscal_year, yearly_rate, posting_date, '', current_date.year, 'Door To Door Demand Generation Tool', '', demand_type)
				demands_created += 1
		return generate_demand_response(demands_created)
	except Exception as e:
		d2d_log_error("generate_yearly_demand", frappe.get_traceback(), d2d_connection.name)
  
  
  
  
  
def bulk_generate_yearly_demand(doc_name,posting_date):
	try:
		doc = frappe.get_doc("Door To Door Demand Generation Tool", doc_name)

		fiscal_year = doc.assessment_year
		fiscal_start_year, fiscal_end_year = map(int, fiscal_year.split('-'))
		fiscal_end_year += 2000

		today = getdate()
		fiscal_start = getdate(f"{fiscal_start_year}-04-01")
		fiscal_end = getdate(f"{fiscal_end_year}-03-31")
		demand_type = "FEES"

		billing_period = frappe.db.get_value(
			'D2D Billing Period Mapping',
			{'ulb': doc.ulb},
			'billing_period'
		)

		if billing_period != "Y":
			frappe.log_error("Invalid billing period", "D2D BULK ERROR")
			return

		connections = frappe.get_all(
			'D2D Connection',
			filters={
				'ulb': doc.ulb,
				'start_date': ['is', 'set'],
				'bulk_property_type': 1
			},
			fields=['name']
		)

		total = len(connections)
		success = 0

		for i, conn in enumerate(connections, start=1):
			try:
				d2d_connection = frappe.get_doc('D2D Connection', conn.name)
				

				generate_yearly_demand(
					d2d_connection,
					doc.ulb,
					posting_date,
					fiscal_start,
					fiscal_end,
					fiscal_year,
					today,
					demand_type,
     				doc.billing_type,
					doc.bill_date,
					doc.due_date
				)

				success += 1

				if i % 50 == 0:
					frappe.publish_realtime(
						"demand_progress",
						{"current": i, "total": total}
					)

			except Exception:
				d2d_log_error(
					"bulk_generate_single_failure",
					frappe.get_traceback(),
					conn.name
				)

		frappe.log_error(
			f"Bulk Done: {success}/{total}",
			"D2D BULK SUCCESS"
		)

	except Exception:
		frappe.log_error(
			frappe.get_traceback(),
			"bulk_generate_yearly_demand FAILED"
		)
       
       
def generate_bill_creator_bulk(ulb,fiscal_year,billing_type,bill_date,due_date,ward,zone,d2d_id):
		bill = frappe.new_doc("Door To Door Bill Creator")
		bill.ulb = ulb
		bill.assessment_year = fiscal_year
		bill.billing_type = billing_type
		bill.bill_date = bill_date
		bill.due_date = due_date


		if ward:
			bill.ward = ward

		if zone:
			bill.zone = zone

		if d2d_id:
			bill.d2d_id = d2d_id

		bill.insert(ignore_permissions=True)