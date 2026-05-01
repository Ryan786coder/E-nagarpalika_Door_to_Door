# Copyright (c) 2025, SRIT India Pvt Ltd and contributors
# For license information, please see license.txt

import frappe
import json
from frappe.utils import today, nowtime, flt, nowdate, cint
from frappe.model.document import Document
from door_to_door.utils.common import d2d_log_error

class DoorToDoorDemandSettlementLog(Document):
    
	def after_insert(self):
		try:
			self.process_demand_clearing()
		except Exception as e:
			d2d_log_error("d2d_demand_settlement_after_insert",frappe.get_traceback(),self.d2d_id)

	def process_demand_clearing(self):
		try:
			demand_data_json = self.d2d_demands
			demand_data = json.loads(demand_data_json)

			if demand_data:
				query = f"""
					UPDATE `tabD2D Demand Master`
					SET clear = 0, clearing_date = NULL
					WHERE delete_demand = 0 AND d2did = %s
				"""
				frappe.db.sql(query, (str(self.d2d_id)))
				self.initiate_demand_clearing_process(demand_data)
				frappe.db.commit()

		except Exception as e:
			d2d_log_error("process_demand_clearing",frappe.get_traceback(),self.d2d_id)

	def initiate_demand_clearing_process(self, demand_data):
		remaining_collection = self.total_collection
		clear_demands = []
		split_demands = []

		try:
			for demand in demand_data:
				if remaining_collection <= 0:
					break

				demand_amount = flt(demand.get("amount"))
				demand_name = demand.get("name")
				if demand_amount <= remaining_collection:
					remaining_collection -= demand_amount
					clear_demands.append(demand_name)
				else:
					split_demands.append(
						{"name": demand_name, "remaining_payable": remaining_collection}
					)
					remaining_collection = 0
					clear_demands.append(demand_name)

			self.batch_update_demands(clear_demands, remaining_collection)
			self.batch_split_and_clear_demands(split_demands)
		except Exception as e:
			d2d_log_error("initiate_demand_clearing_process",frappe.get_traceback(),self.d2d_id)

	def batch_update_demands(self, clear_demands, remaining_collection=0):
		if clear_demands:
			try:
				query = f"""
					UPDATE `tabD2D Demand Master`
					SET clear = 1, clearing_date = %s
					WHERE name IN %s
				"""
				frappe.db.sql(
					query,
					(nowdate(), tuple(clear_demands)),
				)

				self.cleared_d2d_demands = json.dumps(clear_demands)
				self.remaining_payable = remaining_collection
				self.flags.ignore_permissions = True
				self.flags.ignore_links = True
				self.save()
				frappe.db.commit()
			except Exception as e:
				d2d_log_error("batch_update_demands",frappe.get_traceback(),str(self.d2d_id))

	def batch_split_and_clear_demands(self, split_demands):
		if split_demands:
			try:
				for demand in split_demands:
					demand_doc = frappe.get_doc('D2D Demand Master', demand["name"])

					# Create a new demand for the remaining amount
					new_outstanding_amount = (
						demand_doc.get("amount") - demand["remaining_payable"]
					)
					if new_outstanding_amount > 0.000001:
						new_demand = frappe.copy_doc(demand_doc)
						new_demand.update(
							{
								"amount": new_outstanding_amount,
								"clear": 0,
								"reason": "Settlement split",
							}
						)
						new_demand.flags.ignore_links = True
						new_demand.insert(ignore_permissions=True)
						frappe.db.commit()

					# Update the current demand with the cleared amount
					if demand.get("remaining_payable", 0.00) > 0.000001:
						demand_doc.update(
							{
								"clear": 1,
								"clearing_date": today(),
								"clearing_time": nowtime(),
								"transaction_id": self.name,
								"amount": demand["remaining_payable"],
								"reason": "Settlement split",
							}
						)
						demand_doc.flags.ignore_links = True
						demand_doc.save(ignore_permissions=True)
						frappe.db.commit()
			except Exception as e:
				frappe.db.rollback()
				d2d_log_error("batch_split_and_clear_demands",frappe.get_traceback(),self.d2d_id)