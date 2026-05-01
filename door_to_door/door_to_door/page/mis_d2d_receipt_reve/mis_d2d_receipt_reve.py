import frappe
from frappe import _
from frappe.utils.pdf import get_pdf
import openpyxl
from io import BytesIO
from frappe.utils import get_datetime, formatdate, format_time
from door_to_door.utils.common import get_logo


@frappe.whitelist()
def get_reversereceipt_data(page=1, page_size=20, for_pdf=False, for_excel=False, **filters):
	page = int(page)
	page_size = int(page_size)
	start = 0 if for_pdf else (page - 1) * page_size
	limit_page_length = None if for_pdf else page_size

	filter_conditions = [
		["is_reverse", "=", 1],
		["delete_credit", "=", 1]
	]

	if filters.get("ulb"):
		filter_conditions.append(["ulb", "=", filters["ulb"]])

	if filters.get("ward"):
		filter_conditions.append(["ward", "=", filters["ward"]])

	from_date_str = filters.get("from_date")
	to_date_str = filters.get("to_date")

	if from_date_str and to_date_str and from_date_str != "undefined" and to_date_str != "undefined":
		from_date = get_datetime(from_date_str + " 00:00:00")
		to_date = get_datetime(to_date_str + " 23:59:59")
		filter_conditions.append(["modified", "between", [from_date, to_date]])

	recept_records = frappe.db.get_list(
		"D2D Credit Master",
		filters=filter_conditions,
		fields=[
			"receipt_no",
			"ulb",
			"d2did as d2d_id",
			"consumer_name",
			"amount",
			"ward",
			"modified",
			"modified_by",
			"reverse_remarks",
			"reverse_date",
		],
		order_by="creation desc",
		limit_start=start,
		limit_page_length=limit_page_length
	)

	if not recept_records:
		return {"results": [], "total_results": 0}

	ulb_name = {u["name"]: u["ulb_name"] for u in frappe.get_all("ULB", fields=["name", "ulb_name"])}

	for item in recept_records:
		if item:
			item["consumer_name"] = frappe.db.get_value("D2D Connection", item.get("d2d_id"), "applicant_name_in_english")
		if item.get("modified"):
			modified_dt = get_datetime(item["modified"])
			item["modified"] = formatdate(modified_dt, "dd/mm/yyyy")
			item["modified_time"] = format_time(modified_dt)

		if item.get("reverse_date"):
			rev = get_datetime(item["reverse_date"])
			item["reverse_date"] = formatdate(rev, "dd/mm/yyyy")
			item["reverse_time"] = format_time(rev)
		else:
			item["reverse_time"] = ""

		item["ulb_name"] = ulb_name.get(item["ulb"], None)
		item["user_name"] = frappe.db.get_value("User", item.get("modified_by"), "full_name")

	total_results = frappe.db.count("D2D Credit Master", filters=filter_conditions)

	if for_pdf:
		return generate_pdf(recept_records, filters.get("from_date"), filters.get("to_date"))

	if for_excel:
		return generate_excel(recept_records)
	return {
		"results": recept_records,
		"total_results": min(total_results, 500)
	}
def generate_pdf(results, from_date_str, to_date_str):
	html_content = frappe.render_template("door_to_door/templates/pdf/mis_d2d_receipt_reve.html", {
		"transactions": results,
		"from_date": from_date_str,
		"to_date": to_date_str,
		"logo_url": get_logo()
	})
	pdf = get_pdf(html_content, {"orientation": "Landscape"})

	frappe.local.response.filename = f"DoorToDoor_ReverseReceiptMIS.pdf"
	frappe.local.response.filecontent = pdf
	frappe.local.response.type = "download"
	return frappe.local.response


def generate_excel(results):
	workbook = openpyxl.Workbook()
	worksheet = workbook.active
	worksheet.title = "Door To Door Reverse Payment MIS"

	headers = [
		"ULB Code", "ULB Name", "Receipt No.",
		"Connection ID", "Consumer Name", "Amount",
		"Reversed By(ID)", "Reversed By(Name)",
		"Reversed Date", "Reversed Time", "Remarks"
	]
	worksheet.append(headers)

	for result in results:
		worksheet.append([
			result.get("ulb"),
			result.get("ulb_name"),
			result.get("receipt_no"),
			result.get("d2d_id"),
			result.get("consumer_name"),
			result.get("amount"),
			result.get("modified_by"),
			result.get("user_name"),
			result.get("modified"),
			result.get("modified_time"),
			result.get("reverse_remarks")
		])

	excel_file = BytesIO()
	workbook.save(excel_file)
	excel_file.seek(0)

	frappe.local.response.filename = "DoorToDoor_ReverseReceiptMIS.xlsx"
	frappe.local.response.filecontent = excel_file.getvalue()
	frappe.local.response.type = "download"
	return frappe.local.response
