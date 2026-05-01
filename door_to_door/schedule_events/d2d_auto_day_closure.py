import frappe
from frappe.utils import nowdate
from door_to_door.utils.common import d2d_log_error
from frappe.utils.background_jobs import enqueue

def initiate_d2d_day_closure_via_scheduler():
	try:
		initiate_d2d_day_closure()
	except Exception:
		d2d_log_error(f"Error in initiate_d2d_day_closure_via_scheduler", frappe.get_traceback())
		
def initiate_d2d_day_closure(assessment_year=None, ulb=None, ward = None, zone = None, user=None):
	try:
		collection_filters = {"delete_credit": False, "is_day_closed": False}

		if assessment_year:
			collection_filters["year_ass"] = assessment_year
		if ulb:
			collection_filters["ulb"] = ulb
		if ward:
			collection_filters["ward"] = ward
		if zone:
			collection_filters["zone"] = zone
		if user:
			collection_filters["owner"] = user

		total_collection = frappe.db.count("D2D Credit Master", collection_filters)

		batch_size = 500

		for start in range(0, total_collection, batch_size):
			enqueue(
				process_d2d_day_closure,
				start=start,
				batch_size=batch_size,
				collection_filters=collection_filters,
				queue="short",
				timeout=3000
			)

		return total_collection

	except Exception:
		d2d_log_error(f"Error in initiate_d2d_day_closure", frappe.get_traceback(), None, "Day Closure")


def process_d2d_day_closure(start, batch_size, collection_filters):
	try:
		all_d2d_credit = frappe.db.get_all(
			"D2D Credit Master",
			filters=collection_filters,
			fields=["name", "d2did"],
			limit_start=start,
			limit_page_length=batch_size,
		)

		for d2d_credit in all_d2d_credit:
			try:
				frappe.db.set_value("D2D Credit Master", d2d_credit.name, {
					"is_day_closed": True,
					"day_closure_date": nowdate(),
					"day_closure_by": frappe.session.user,
					# "created_by": frappe.session.user,
					"auto_day_closed": True,
					"reference": "Auto Day Closed Via Scheduled Job"

				})

			except Exception:
				d2d_log_error(
					f"Error single process_d2d_day_closure",
					frappe.get_traceback(),
					d2d_credit.d2did,
					"Day Closure"
				)

	except Exception:
		d2d_log_error(
			"Error process_d2d_day_closure",
			frappe.get_traceback(),
			None,
			"Day Closure"
		)

	try:
		collection_filters = {"delete_bill_payment_receipt": False, "is_day_closed": False}

		all_d2d_cash_desk = frappe.db.get_all(
			"Cash Desk",
			filters=collection_filters,
			fields=["name", "d2d_id"],
			limit_start=start,
			limit_page_length=batch_size,
		)

		for d2d_cash in all_d2d_cash_desk:
			try:
				frappe.db.set_value("Cash Desk", d2d_cash.name, {
					"is_day_closed": True,
				})

			except Exception:
				d2d_log_error(
					f"Error single process_d2d_day_closure",
					frappe.get_traceback(),
					d2d_cash.name,
					"Day Closure"
				)

	except Exception:
		d2d_log_error(
			"Error process_d2d_day_closure",
			frappe.get_traceback(),
			None,
			"Day Closure"
		)