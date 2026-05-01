import frappe
import json
from door_to_door.utils.common import d2d_log_error, is_bulk_user
from frappe import _
from frappe.query_builder import DocType
from frappe.query_builder.functions import Count
from frappe.desk.reportview import get_match_cond

TOTAL_RESULTS = 500

@frappe.whitelist()
def get_d2d_cashdesk_records(filters):
    try:
        filters = json.loads(filters or "{}")

        page = int(filters.get("page", 1))
        page_size = int(filters.get("page_size", 20))
        offset = (page - 1) * page_size

        conditions = []
        values = []
        # Mandatory
        if not filters.get("ulb"):
            frappe.throw("ULB is required")

        conditions.append("ulb = %s")
        values.append(filters["ulb"])

        conditions.append("freeze_connection = 0")
        bulk_user = is_bulk_user()
        # Bulk user restriction (ALWAYS)
        if bulk_user:
            conditions.append("bulk_property_type = 1")


        if filters.get("d2d_id"):
            conditions.append("name = %s")
            values.append(filters["d2d_id"])

        else:
            if filters.get("old_door_to_door_id"):
                conditions.append("old_door_to_door_id = %s")
                values.append(filters["old_door_to_door_id"])

            if filters.get("property_id"):
                conditions.append("property_id = %s")
                values.append(filters["property_id"])

            if filters.get("old_property_id"):
                conditions.append("old_property_id = %s")
                values.append(filters["old_property_id"])

            if filters.get("samagra_id"):
                conditions.append("samagra_id = %s")
                values.append(filters["samagra_id"])

            if filters.get("mobile_number"):
                conditions.append("mobile_number = %s")
                values.append(filters["mobile_number"])

            if filters.get("ward"):
                conditions.append("ward = %s")
                values.append(filters["ward"])

            if filters.get("zone"):
                conditions.append("zone = %s")
                values.append(filters["zone"])

            if filters.get("colony"):
                conditions.append("colony = %s")
                values.append(filters["colony"])
            # Commenting this field for Lok adalat 
            if filters.get("consumer_name"):
                conditions.append("applicant_name_in_english LIKE %s")
                values.append(f"{filters['consumer_name']}%")

            if filters.get("trade_id"):
                conditions.append("trade_id = %s")
                values.append(filters["trade_id"])

        where_clause = " AND ".join(conditions)

        # --------------------------------------------------
        # Permissions
        # --------------------------------------------------
        match_conditions = get_match_cond("D2D Connection")

        if offset >= TOTAL_RESULTS :
            return {
                "results": [],
                "total_results": TOTAL_RESULTS
            }


        data_query = f"""
            SELECT
                name,
                ulb,
                ward,
                zone,
                colony,
                rate_zone,
                old_door_to_door_id,
                applicant_name_in_english,
                mobile_number,
                property_type,
                connection_type,
                house_number_in_english,
                usage_factor,
                postal_code,
                city,
                alternate_mobile,
                property_owner_name,
                firm_name,
                bulk_property_type,
                trade_id
            FROM `tabD2D Connection`
            WHERE {where_clause}
            {match_conditions}
            ORDER BY ward, zone
            LIMIT %s OFFSET %s
        """

        connections = frappe.db.sql(
            data_query,
            values + [page_size, offset],
            as_dict=True
        )

        ward_ids = set()
        zone_ids = set()
        colony_ids = set()
        property_type_ids = set()
        rate_zone_ids = set()
        d2d_names = []

        for c in connections:
            if c.get("ward"):
                ward_ids.add(c["ward"])
            if c.get("zone"):
                zone_ids.add(c["zone"])
            if c.get("colony"):
                colony_ids.add(c["colony"])
            if c.get("property_type"):
                property_type_ids.add(c["property_type"])
            if c.get("rate_zone"):
                rate_zone_ids.add(c["rate_zone"])
            if c.get("name"):
                d2d_names.append(c["name"])


        ward_map = dict(frappe.db.get_all(
            "Ward",
            filters={"name": ["in", list(ward_ids)]},
            fields=["name", "ward_name"],
            as_list=True
        ))

        zone_map = dict(frappe.db.get_all(
            "Zone",
            filters={"name": ["in", list(zone_ids)]},
            fields=["name", "zone_name"],
            as_list=True
        ))

        colony_map = dict(frappe.db.get_all(
            "Colony",
            filters={"name": ["in", list(colony_ids)]},
            fields=["name", "colony"],
            as_list=True
        ))

        property_type_map = dict(frappe.db.get_all(
            "D2D Property Type",
            filters={"name": ["in", list(property_type_ids)]},
            fields=["name", "connection_type"],
            as_list=True
        ))

        rate_zone_map = dict(frappe.db.get_all(
            "Rate Zone",
            filters={"name": ["in", list(rate_zone_ids)]},
            fields=["name", "rate_zone_name"],
            as_list=True
        ))

        # --------------------------------------------------
        # Correction required lookup
        # --------------------------------------------------
        correction_required_lookup = {}

        if d2d_names:
            rows = frappe.db.sql(
                """
                SELECT d2d_id_registration_number
                FROM `tabDoor To Door Master Values To Be Corrected`
                WHERE d2d_id_registration_number IN %s
                AND ulb_city_code = %s
                AND (new_value = '' OR new_value IS NULL)
                AND d2d_child_table_record_deleted = 0
                """,
                (tuple(d2d_names), filters["ulb"]),
                as_dict=True
            )

            correction_required_lookup = {
                r["d2d_id_registration_number"]: True for r in rows
            }

        # --------------------------------------------------
        # Final enrichment
        # --------------------------------------------------
        for c in connections:
            c["ward"] = ward_map.get(c.get("ward"))
            c["zone"] = zone_map.get(c.get("zone"))
            c["colony"] = colony_map.get(c.get("colony"))
            c["property_type"] = property_type_map.get(c.get("property_type"))
            c["rate_zone"] = rate_zone_map.get(c.get("rate_zone"))

            c["address"] = (
                f"{c.get('house_number_in_english') or ''}, "
                f"{c.get('ward') or ''}, "
                f"{c.get('zone') or ''}, "
                f"{c.get('postal_code') or ''}, "
                f"{c.get('city') or ''}"
            )
            remark = frappe.db.get_value(
                "D2D Credit Master",
                {"d2did": c["name"], "delete_credit": 0},
                "remark",
                order_by="remark desc"
            ) or ""

            c["remark"] = remark
            c["correction_required"] = correction_required_lookup.get(
                c["name"], False
            )

        return {
            "is_bulk_user" : bulk_user,
            "results": connections,
            "total_results": TOTAL_RESULTS
        }
    except Exception as e:
        d2d_log_error(f"Error fetching Cashdesk Page", str(e))
        frappe.throw("Something went wrong while fetching connections")




def get_master_field_mapped_doc(field_name):
	fieldDocMapping = {
		"ward": "Ward",
		"zone": "Zone",
		"property_type": "D2D Property Type",
		"usage_factor": "D2D Usage Factor",
        "rate_zone": "Rate Zone",
        "rate_type": "D2D Rate Type"
	}
	if field_name in fieldDocMapping:
		return fieldDocMapping[field_name]

def get_field_name(field_name):
	fieldNameMapping = {
		"ward": "ward_name",
		"zone": "zone_name",
		"property_type": "connection_type",
		"usage_factor": "usage_factor",
        "rate_zone": "zone",
        "rate_type": "rate_type"
	}
	if field_name in fieldNameMapping:
		return fieldNameMapping[field_name]


def get_field_name_value(field_name, doc_name, ulb):
    mapped_doc = get_master_field_mapped_doc(field_name)
    if mapped_doc:
        doc_field_name = get_field_name(field_name)
        if doc_field_name:
            return frappe.get_value(mapped_doc, doc_name, doc_field_name)

@frappe.whitelist()
def get_red_flagged_fields(reference_doctype, d2d_id_registration_number, ulb_city_code=None):
    try:
        red_flagged_fields = []
        filters = {"reference_doctype": reference_doctype, "d2d_id_registration_number": d2d_id_registration_number, 'd2d_child_table_record_deleted': 0, 'new_value': ['in', ['', None]],}
        if ulb_city_code:
            filters.update({"ulb_city_code": ulb_city_code})
        records = frappe.get_all("Door To Door Master Values To Be Corrected", filters, ["*"])

        for record in records:
            if not record.get("new_value"):
                field_name_value = get_field_name_value(record.get("field_name"), record.get("current_value"), ulb_city_code)
                    
                red_flagged_fields.append({
                    "ulb_city_code": record.get("ulb_city_code"),
                    "field_name": record.get("field_name"),
                    "current_value": record.get("current_value"),
                    "new_value": record.get("new_value"),
                    "d2d_child_table_number": record.get("d2d_child_table_number"),
                    "reference_doctype": record.get("reference_doctype"),
                    "d2d_id_registration_number": record.get("d2d_id_registration_number"),
                    "current_field_name_value": field_name_value if field_name_value else None
                })
        return red_flagged_fields

    except Exception as e:
        d2d_log_error(f"Error fetching red flagged fields", str(e), d2d_id_registration_number)
        frappe.throw(_("An error occurred while fetching red flagged fields."))





def create_data_utility_log(reference_doctype, d2d_id_registration_number, old_doc, new_doc, dialog_data):
	old_object_json = json.dumps(old_doc, default=str)
	new_object_json = json.dumps(new_doc, default=str)
	data_changes_json = json.dumps(dialog_data) if isinstance(dialog_data, dict) else dialog_data
	log_entry = frappe.new_doc("D2D Data Utility Log")
	log_entry.update({
		"reference_doctype": reference_doctype,
		"reference_name": d2d_id_registration_number,
		"user": frappe.session.user,
		"old_object": old_object_json,
		"new_object": new_object_json,
		"data_changes": data_changes_json
	})

	log_entry.flags.ignore_permissions = True
	log_entry.insert()

def update_master_data(updates):
    for new_data in updates:
        field_name = new_data["field_name"]
        new_value = new_data["new_value"]
        doctype = new_data["reference_doctype"]
        docname = new_data["d2d_id_registration_number"]

        d2d_doc = frappe.get_cached_doc(doctype, docname)
        if hasattr(d2d_doc, field_name):
            try:
                frappe.db.set_value(doctype, docname, field_name, new_value)
            except Exception as e:
                d2d_log_error(f"Error updating field '{field_name}' in '{doctype}'", str(e), docname)
        else:
            d2d_log_error(f"Field '{field_name}' does not exist in '{doctype}' doctype.")

def update_master_values_to_be_corrected(updates):

    for update in updates:
        filters = {
            "ulb_city_code": update["ulb_city_code"],
            "reference_doctype": update["reference_doctype"],
            "d2d_id_registration_number": update["d2d_id_registration_number"],
            "field_name": update["field_name"]
        }
        existing_entry_name = frappe.get_value("Door To Door Master Values To Be Corrected", filters, "name")
        if existing_entry_name:
            frappe.db.set_value("Door To Door Master Values To Be Corrected", existing_entry_name, {
                "current_value": update["old_value"],
                "new_value": update["new_value"]
            })
        else:
            d2d_log_error(f"No existing record found for { update['d2d_id_registration_number']}, skipping update.")

@frappe.whitelist()
def update_garbage_data(data):
	try:
		frappe.db.savepoint("update_garbage_data")
		data = json.loads(data)
		updates = data["updates"]
		dialog_data = data["dialog_data"]
		reference_doctype = updates[0]["reference_doctype"]
		d2d_id_registration_number = updates[0]["d2d_id_registration_number"]
		old_doc = frappe.get_cached_doc(reference_doctype, d2d_id_registration_number)
		update_master_data(updates)
		new_doc = frappe.get_doc(reference_doctype, d2d_id_registration_number)
		create_data_utility_log(reference_doctype, d2d_id_registration_number, old_doc.as_dict(), new_doc.as_dict(), dialog_data)
        
		update_master_values_to_be_corrected(updates)
		frappe.db.commit()
		return {"status": "success"}
	except Exception:
		frappe.db.rollback(save_point="update_garbage_data")
		d2d_log_error(f"update_garbage_data", frappe.get_traceback(), d2d_id_registration_number)