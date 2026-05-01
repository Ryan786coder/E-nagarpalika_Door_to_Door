import frappe

@frappe.whitelist()
def search_Door_to_Door(**filters):
	conditions = []
	door_fields = ['name', 'c_zone','c_ward', 'c_colony']
	owner_details_fields = ['owner_address', 'property_type', 'rate', 'area','p_name','mobile_no']

	for field, value in filters.items():
		if value:
			if field in door_fields:
				conditions.append(f"tp.{field} = '{value}'")
			elif field in owner_details_fields:
				conditions.append(f"pod.{field} = '{value}'")
	condition_str = " AND ".join(conditions) if conditions else "tp.docstatus = 0"
	results = frappe.db.sql(f"""
		SELECT 
			tp.name,
			tp.c_zone,
			tp.c_ward,
			tp.c_colony,
			pod.address,
			pod.name1,
			pod.rate,
			pod.area,
			pod.p_name,
			pod.mobile_no
		FROM `tabD2D Create New Connection` tp
		LEFT JOIN `tabD2D Property Detail  List` pod ON tp.name = pod.parent
		WHERE {condition_str}
	""", as_dict=True)
	return results
 