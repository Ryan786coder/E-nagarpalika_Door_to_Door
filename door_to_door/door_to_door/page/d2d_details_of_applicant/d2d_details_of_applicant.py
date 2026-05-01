import frappe

@frappe.whitelist()
def get_zones(ulb, ward):
    query = """
        SELECT DISTINCT zone
        FROM `tabULB Ward Zone Mapping`
        WHERE ulb = %s And ward = %s
    """
    return frappe.db.sql(query, (ulb, ward), as_dict=True)

@frappe.whitelist()
def get_wards(ulb):
    query = """
        SELECT DISTINCT ward
        FROM `tabULB Ward Zone Mapping`
        WHERE ulb = %s
    """
    return frappe.db.sql(query, (ulb), as_dict=True)

@frappe.whitelist()
def get_colonies(ulb, zone, ward):
    query = """
        SELECT DISTINCT colony
        FROM `tabULB Ward Zone Mapping`
        WHERE ulb = %s AND zone = %s AND ward = %s
    """
    return frappe.db.sql(query, (ulb, zone, ward), as_dict=True)


@frappe.whitelist()
def search_Door_to_Door(**filters):
	conditions = {}
	door_fields = ['ulb', 'name', 'p_name','old_id', 'mobile_number', 'zone','ward', 'colony', 'old_property_id', 'samagra_id', 'aadhaar_id']
	owner_details_fields = ['owner_address', 'property_type']

	for field, value in filters.items():
		if value:
			if field == 'mobile_number':
				conditions[field] = ['like', f"%{value}%"]
			elif (field in door_fields) or (field in owner_details_fields):
				conditions[field] = value  # Change to dict format for proper filtering

	details = frappe.get_all('D2D Connection', filters=conditions, fields=['*'])

	demo_disc=[]
	for i in details:
		owner = frappe.get_doc('D2D Property Details List', {'parent': i.name})
		details_of_applicant = frappe.get_doc('D2D Details of Applicant List', {'parent': i.name})
		demo_disc.append({
			'consumer_id': i['name'],
			'old_id': '',
			'p_name': owner.p_name,
			'address': owner.address,
			'ward': i.ward,
			'zone': i.zone,
			'colony': i.colony,
			'mobile_number': details_of_applicant.mobile_number,
			'connection_type': ' ',
			'usage_type': ' ',
			'rate_zone': ' ',
			'quantityin_tonkgarea': ' ',
			'ulb':i.ulb
		})
	return demo_disc