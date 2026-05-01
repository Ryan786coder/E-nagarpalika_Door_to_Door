# Copyright (c) 2024, ulb and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document
from door_to_door.utils.common import d2d_log_error
from datetime import datetime
from frappe import _
from frappe.utils import getdate
from door_to_door.utils.common import settle_door_to_door_demand, set_settlement_flag

class D2DDemandModification(Document):
	def validate(self):
		records = frappe.get_all(
			"D2D Billing Period Mapping",
			filters={"ulb": self.ulb},
			fields=["billing_period"],
			limit=1
		)

		period = records[0].billing_period if records else None
  
		if period == "Y":
			self.validate_yearly()
			
		elif period == "M":
			self.validate_monthly()
     


	def validate_yearly(self):
		for row in self.table_lcpz:

			if not (row.posting_date or row.year or row.amount or row.type):
				continue

			if not row.posting_date:
				frappe.throw(_("Row {0}: Posting Date is mandatory").format(row.idx))
			if not row.year:
				frappe.throw(_("Row {0}: Year is mandatory").format(row.idx))
			if not row.amount:
				frappe.throw(_("Row {0}: Amount is mandatory").format(row.idx))
			if not row.type:
				frappe.throw(_("Row {0}: Type is mandatory").format(row.idx))

			#if not frappe.db.exists("Fiscal Year", row.year):
			#	frappe.throw(
			#		_("Row {0}: Fiscal Year {1} does not exist")
			#		.format(row.idx, row.year)
			#	)

			#fy = frappe.get_doc("Fiscal Year", row.year)
			#posting_date = getdate(row.posting_date)  

			#if not (fy.year_start_date <= posting_date <= fy.year_end_date):
			#	frappe.throw(
			#		_("Row {0}: Posting Date must be within the selected Year")
			#		.format(
			#			row.idx
			#		)
			#	)

                
	

	def validate_monthly(self):
		MONTH_MAP = {
			"Jan": 1, "Feb": 2, "Mar": 3,
			"Apr": 4, "May": 5, "Jun": 6,
			"Jul": 7, "Aug": 8, "Sep": 9,
			"Oct": 10, "Nov": 11, "Dec": 12,
		}

		for row in self.add_demand_modi:
			if not row.posting_date:
				frappe.throw(_("Row {0}: Posting Date is mandatory").format(row.idx))

			if not row.month:
				frappe.throw(_("Row {0}: Month is mandatory").format(row.idx))

			if not row.amount:
				frappe.throw(_("Row {0}: Amount is mandatory").format(row.idx))

			if not row.type:
				frappe.throw(_("Row {0}: Type is mandatory").format(row.idx))

			#if not frappe.db.exists("Fiscal Year", self.year):
			#	frappe.throw(_("Fiscal Year {0} does not exist").format(self.year))

			#fy = frappe.get_doc("Fiscal Year", self.year)
			#posting_date = getdate(row.posting_date)

			#if not (fy.year_start_date <= posting_date <= fy.year_end_date):
			#	frappe.throw(
			#		_("Row {0}: Posting Date must be within the selected Year")
			#		.format(row.idx)
			#	)

			# Month vs Posting Date validation
			#posting_month = posting_date.month
			#selected_month = MONTH_MAP.get(row.month)

			#if posting_month != selected_month:
			#	frappe.throw(
			#		_("Row {0}: Posting Date month ({1}) does not match selected Month ({2})")
			#		.format(
			#			row.idx,
			#			posting_date.strftime("%b"),
			#			row.month
			#		)
			#	)

		

	@frappe.whitelist(allow_guest=True)
	def get_modification_data(self):
		d2d_connection_doc = frappe.get_doc('D2D Connection', self.d2d_id)
		ward_name= frappe.db.get_value('Ward', d2d_connection_doc.ward, 'ward_name') if d2d_connection_doc.ward else ""
		zone_name= frappe.db.get_value('Zone', d2d_connection_doc.zone, 'zone_name') if d2d_connection_doc.zone else ""
		colony_name = frappe.db.get_value('Colony', d2d_connection_doc.colony, 'colony') if d2d_connection_doc.colony else ""
		ward= d2d_connection_doc.ward
		zone= d2d_connection_doc.zone
		address = " ".join(filter(None, [ward_name, zone_name, colony_name]))
		return {
			"ulb": d2d_connection_doc.ulb,
			"consumer_name": d2d_connection_doc.applicant_name_in_english,
			"zone": zone,
			"ward": ward,
			"colony": colony_name,
			"old_id": d2d_connection_doc.old_door_to_door_id,
			"address": address,
		}
  
	@frappe.whitelist(allow_guest=True)
	def get_year_month_data(self):
		records = frappe.get_all(
			"D2D Billing Period Mapping",
			filters={"ulb": self.ulb},
			fields=["billing_period"],
			limit=1
		)

		return records[0].billing_period if records else None



	@frappe.whitelist()
	def set_delete_demand_details(self):

		month_map = {
        		1: "Jan",
				2: "Feb",
				3: "Mar",
				4: "Apr",
				5: "May",
				6: "Jun",
				7: "Jul",
				8: "Aug",
				9: "Sep",
				10: "Oct",
				11: "Nov",
				12: "Dec"
			}
		demand_details=frappe.db.get_list('D2D Demand Master', 
			filters={'d2did': self.d2d_id,'ass_year': self.year, 'delete_demand':0 },
			fields=["name","amount", "fees_type","clear", "zmonth"]
		)
		for d2d_demand in demand_details:
			if d2d_demand['zmonth']:
				month_name = month_map.get(int(d2d_demand['zmonth']), " ")
			else:
				month_name=""
			self.append(
				"demand_list",
				{
					"month":month_name,
					"type": d2d_demand['fees_type'],
					"amount":d2d_demand['amount'],
					"door_to_door_id": self.d2d_id,
					"is_paid":d2d_demand['clear'],
					"demand_id":d2d_demand['name']
				}
			)
		return True


	@frappe.whitelist()
	def set_delete_demand_details_yearly(self):
		demand_details=frappe.db.get_list('D2D Demand Master', 
			filters={'d2did': self.d2d_id, 'delete_demand':0 },
			fields=["name","amount", "fees_type","clear", "zmonth","ass_year"]
		)
		for d2d_demand in demand_details:
			if d2d_demand['ass_year']:
				year = d2d_demand['ass_year']
			else:
				year=""
			self.append(
				"table_mwpe",
				{
					"year":year,
					"type": d2d_demand['fees_type'],
					"amount":d2d_demand['amount'],
					"door_to_door_id": self.d2d_id,
					"is_paid":d2d_demand['clear'],
					"demand_id":d2d_demand['name']
				}
			)
		return True

	@frappe.whitelist()
	def modify_demand_corrections(self):
		try:
			if self.year:     											 #monthly wise demand
				lic_mst_doc = frappe.get_doc("D2D Connection",self.d2d_id)
				if self.total_amount <= 0:
					frappe.throw(_("Amount is required. Please enter a value greater than 0."))
				self.save()
							
				for demand_type_row in self.add_demand_modi:
					posting_date = getdate(demand_type_row.posting_date) if demand_type_row.posting_date else datetime.today().date()
					d2d_demand = frappe.new_doc("D2D Demand Master")
					d2d_demand.ulb = self.ulb
					d2d_demand.d2did = self.d2d_id
					d2d_demand.posting_date = demand_type_row.posting_date or datetime.today()
					d2d_demand.ass_year = self.year
					d2d_demand.fees_type = demand_type_row.type
					d2d_demand.zmonth = posting_date.month
					d2d_demand.amount = demand_type_row.amount
					d2d_demand.remark = self.remark
					d2d_demand.bill_year =  posting_date.year
					d2d_demand.status = "Active"
					d2d_demand.payment_mode = "Cash"
					d2d_demand.demand_generation_method = "D2D Demand Modification"
					d2d_demand.zone = lic_mst_doc.zone
					d2d_demand.ward =  lic_mst_doc.ward
					d2d_demand.ref_no = self.name
					d2d_demand.reference_document_type = self.doctype

					d2d_demand.flags.ignore_permissions = True
					d2d_demand.save()
				set_settlement_flag(self.d2d_id)
				settle_door_to_door_demand(self.d2d_id)
			else:   														#yearly wise demand
				lic_mst_doc = frappe.get_doc("D2D Connection",self.d2d_id)
				if self.total_amount <= 0:
					frappe.throw(_("Amount is required. Please enter a value greater than 0."))
				self.save()
							
				for demand_type_row in self.table_lcpz:
					posting_date = getdate(demand_type_row.posting_date) if demand_type_row.posting_date else datetime.today().date()
					d2d_demand = frappe.new_doc("D2D Demand Master")
					d2d_demand.ulb = self.ulb
					d2d_demand.d2did = self.d2d_id
					d2d_demand.posting_date = demand_type_row.posting_date or datetime.today()
					d2d_demand.ass_year = demand_type_row.year
					d2d_demand.fees_type = demand_type_row.type
					d2d_demand.zmonth = posting_date.month
					d2d_demand.amount = demand_type_row.amount
					d2d_demand.remark = self.remark
					d2d_demand.bill_year =  posting_date.year
					d2d_demand.status = "Active"
					d2d_demand.payment_mode = "Cash"
					d2d_demand.demand_generation_method = "D2D Demand Modification"
					d2d_demand.zone = lic_mst_doc.zone
					d2d_demand.ward =  lic_mst_doc.ward
					d2d_demand.ref_no = self.name
					d2d_demand.reference_document_type = self.doctype

					d2d_demand.flags.ignore_permissions = True
					d2d_demand.save()
				set_settlement_flag(self.d2d_id)
				settle_door_to_door_demand(self.d2d_id)

			return {"status": "success", "message": _("Demand created successfully.")}
		except Exception as e:
			d2d_log_error("D2D Modify Arrear Create Demand Error", frappe.get_traceback())
   

	@frappe.whitelist()
	def delete_arrear_modi_demand_monthly(self):
		try:
			if self.year:
				checked_rows = []
				unchecked_rows = []

				for row in self.demand_list:
					if row.get("__checked"):
						demand_doc = frappe.get_doc("D2D Demand Master", row.demand_id)
						demand_doc.delete_demand = 1
						demand_doc.reversed_remark = self.remark
						demand_doc.reversed_by = self.owner
						demand_doc.document_reversed = "Deleted To Demand Modification"
						demand_doc.reversed_date = datetime.today()
						demand_doc.reversed_time = datetime.now().time()
						demand_doc.save()
						checked_rows.append(row)
					else:
						unchecked_rows.append(row)
				
				if not checked_rows:
					frappe.throw(_("Please select at least one demand to delete."))
					
				# Remove unchecked rows from child table
				self.set("demand_list", checked_rows)
				self.save()
				set_settlement_flag(self.d2d_id)
				settle_door_to_door_demand(self.d2d_id)
    
			return{"status": "success", "message": _("Selected demand deleted successfully.")}
		
		except Exception as e:
			d2d_log_error("D2D Demand Modification Delete Demand Error", frappe.get_traceback())
   
   
	@frappe.whitelist()
	def delete_arrear_modi_demand_yearly(self):
		try:
			checked_rows = []
			unchecked_rows = []

			for row in self.table_mwpe:
				if row.get("__checked"):
					demand_doc = frappe.get_doc("D2D Demand Master", row.demand_id)
					demand_doc.delete_demand = 1
					demand_doc.reversed_remark = self.remark
					demand_doc.reversed_by = self.owner
					demand_doc.document_reversed = "Deleted To Demand Modification"
					demand_doc.reversed_date = datetime.today()
					demand_doc.reversed_time = datetime.now().time()
					demand_doc.save()
					checked_rows.append(row)
				else:
					unchecked_rows.append(row)

			if not checked_rows:
				frappe.throw(_("Please select at least one demand to delete."))

			# Remove unchecked rows from child table
			self.set("table_mwpe", checked_rows)
			self.save()
			set_settlement_flag(self.d2d_id)
			settle_door_to_door_demand(self.d2d_id)

			return {"status": "success", "message": _("Selected demand deleted successfully.")}

		except Exception as e:
			d2d_log_error("D2D Demand Modification Delete Demand Error", frappe.get_traceback())



	@frappe.whitelist()
	def demand_calculation_detail(self):
		try:
			if self.year:
				self.total_amount = sum(row.get("amount", 0) for row in self.add_demand_modi if isinstance(row.get("amount"), (int, float)))
			else:
				self.total_amount = sum(row.get("amount", 0) for row in self.table_lcpz if isinstance(row.get("amount"), (int, float)))
		except Exception as e:
			d2d_log_error("demand_calculation_detail function error", frappe.get_traceback())
			