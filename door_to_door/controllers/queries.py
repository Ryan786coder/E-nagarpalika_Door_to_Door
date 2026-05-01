import frappe
import json
from frappe.query_builder.functions import Cast_
# from door_to_door.utils.common import default_logged_in_user_permissions
from datetime import datetime
from frappe.utils import now, getdate

# permissions = default_logged_in_user_permissions()

@frappe.whitelist()
def get_ward_list(doctype=None, txt="", searchfield=None, start=0, page_len=20, filters=None):
    filters = frappe._dict(filters)
    ulb_mapping = frappe.qb.DocType("ULB Ward Zone Mapping")
    ward_table = frappe.qb.DocType("Ward")
    query = (
        frappe.qb.from_(ulb_mapping)
        .join(ward_table)
        .on(ulb_mapping.ward == ward_table.ward)
        .select(ulb_mapping.ward, ward_table.ward_name)
        .distinct()
        # .where(ulb_mapping.ulb == filters.ulb)
        .where(ulb_mapping.ulb_city_code == filters.ulb)
        .where(ulb_mapping.ward.like(f"%{txt}%"))
        .where(ulb_mapping.ward.isnotnull())
        .where(ulb_mapping.ward != "")
        .orderby(Cast_(ulb_mapping.ward, "unsigned"), order=frappe.qb.asc)
    )

    data = query.run()
    # if not data:
    #     frappe.msgprint("No wards are mapped for the selected ULB.")
    return data

@frappe.whitelist()
def get_zone_list(doctype=None, txt="", searchfield=None, start=0, page_len=20, filters=None):
    filters = frappe._dict(filters)
    ulb_mapping = frappe.qb.DocType("ULB Ward Zone Mapping")
    zone_table = frappe.qb.DocType("Zone")

    # Query to fetch distinct zones with names for the given ULB
    query = (
        frappe.qb.from_(ulb_mapping)
        .join(zone_table)
        .on(ulb_mapping.zone == zone_table.name)  # Assuming `name` in Zone table maps to `zone` in ULB Ward Zone Mapping
        .select(ulb_mapping.zone, zone_table.zone_name)
        .distinct()
        .where(ulb_mapping.ulb_city_code == filters.ulb)
        .where(ulb_mapping.ward == filters.ward)
        .where(ulb_mapping.zone.like(f"%{txt}%"))
        .where(ulb_mapping.zone.isnotnull())
        .where(ulb_mapping.zone != "")
        .orderby(Cast_(ulb_mapping.zone, "unsigned"), order=frappe.qb.asc)
    )

    data = query.run()
    if not data:
        frappe.msgprint("No zones are mapped for the selected ULB.")
    return data

@frappe.whitelist()
def get_colony_list(doctype=None, txt="", searchfield=None, start=0, page_len=20, filters=None):
    filters = frappe._dict(filters)
    print("Colony filters :", filters)

    ulb_mapping = frappe.qb.DocType("ULB Ward Zone Mapping")
    colony_table = frappe.qb.DocType("Colony")

    # Query to fetch distinct colonies with names for the given ULB, Ward, and Zone
    query = (
        frappe.qb.from_(ulb_mapping)
        .join(colony_table)
        .on(ulb_mapping.colony == colony_table.name)  # Assuming `name` in Colony table maps to `colony` in ULB Ward Zone Mapping
        .select(ulb_mapping.colony, colony_table.colony)
        .distinct()
        .where(ulb_mapping.ulb_city_code == filters.ulb)
        .where(ulb_mapping.ward == filters.ward)
        .where(ulb_mapping.zone == filters.zone)
        .where(ulb_mapping.colony.like(f"%{txt}%"))
        .where(ulb_mapping.colony.isnotnull())
        .where(ulb_mapping.colony != "")
        .orderby(Cast_(ulb_mapping.colony, "unsigned"), order=frappe.qb.asc)
    )

    data = query.run()
    if not data:
        frappe.msgprint("No colonies are mapped for the selected ULB, Ward, and Zone.")
    return data

@frappe.whitelist()
def get_postal_code_list(filters):
    if isinstance(filters, str):
        try:
            filters = json.loads(filters)
        except json.JSONDecodeError:
            frappe.throw("Filters parameter is not a valid JSON string.")

    filters = frappe._dict(filters)

    ulb_mapping = frappe.qb.DocType("ULB Ward Zone Mapping")
    colony_table = frappe.qb.DocType("Colony")
    # Query to fetch distinct colonies with names for the given ULB, Ward, and Zone
    query = (
        frappe.qb.from_(ulb_mapping)# Assuming `name` in Colony table maps to `colony` in ULB Ward Zone Mapping
        .join(colony_table)
        .on(ulb_mapping.colony == colony_table.name)  # Assuming `name` in Colony table maps to `colony` in ULB Ward Zone Mapping
        .select(colony_table.postal_code)
        .distinct()
        .where(ulb_mapping.ulb_city_code == filters.ulb)
        .where(ulb_mapping.ward == filters.ward)
        .where(ulb_mapping.zone == filters.zone)
        .where(colony_table.postal_code)
        .where(colony_table.postal_code.isnotnull())
        .where(colony_table.postal_code != "")
        .orderby(Cast_(colony_table.postal_code, "unsigned"), order=frappe.qb.asc)
    )

    data = query.run()
    postal_codes = [row[0] for row in data if row]
    if not postal_codes:
        frappe.msgprint("No PinCode are mapped for the selected ULB, Ward, and Zone.")
    return postal_codes


@frappe.whitelist()
def get_connections_from_mappings(filters, start=0):

    filters = json.loads(filters)
    frappe.log("Input Filters: {}".format(filters))  

    query_filters = {"freeze_connection": 0}  

    if filters.get('d2d_id'):
        query_filters['name'] = filters['d2d_id']
    if filters.get('old_door_to_door_id'):
        query_filters['old_door_to_door_id'] = filters['old_door_to_door_id']
    if filters.get('property_id'):
        query_filters['property_id'] = filters['property_id']
    if filters.get('old_property_id'):
        query_filters['old_property_id'] = filters['old_property_id']
    if filters.get('samagra_id'):
        query_filters['samagra_id'] = filters['samagra_id']
    if filters.get('mobile_number'):
        query_filters['mobile_number'] = filters['mobile_number']
    if filters.get('ward'):
        query_filters['ward'] = filters['ward']
    if filters.get('zone'):
        query_filters['zone'] = filters['zone']
    if filters.get('colony'):
        query_filters['colony'] = filters['colony']
    if filters.get('ulb'):
        query_filters['ulb'] = filters['ulb']

    # Fetch connections
    connections = frappe.get_list(
        'D2D Connection',
        filters=query_filters,
        fields=[
            'name', 'ulb', 'ward', 'zone', 'colony',
            'rate_zone', 'old_door_to_door_id', 'applicant_name_in_english',
            'mobile_number', 'property_type', 'connection_type',
            'house_number_in_english','usage_factor',
        ],
        limit=60,
        start=start,
        order_by='colony ASC, ward ASC, zone ASC'
    )

    # Append `colony_id` to each connection and print it
    for connection in connections:
        colony_name = connection.get('colony')
        property_type = connection.get('property_type')
        ward = connection.get('ward')
        zone = connection.get('zone')
        if ward:
            ward_name = frappe.db.get_value('Ward', {'ward': ward}, 'ward_name')
            connection['ward'] = ward_name if ward_name else None
        if zone:
            zone_name = frappe.db.get_value('Zone', {'zone': zone}, 'zone_name')
            connection['zone'] = zone_name if zone_name else None
        if colony_name:
            colony_doc = frappe.db.get_value('Colony', {'name': colony_name}, 'colony')
            connection['colony'] = colony_doc if colony_doc else None
        if property_type:
            property_type_doc = frappe.db.get_value('D2D Property Type',{'name': property_type},'connection_type')           
            connection['property_type'] = property_type_doc if property_type_doc else None
    
    frappe.log("Length of connections: {}".format(len(connections)))

    return {
        'total_count': len(connections),  
        'connections': connections
    }



def get_fiscal_year_end():
    today = datetime.today()
    current_year = today.year

    if today.month < 4:
        return getdate(f"{current_year}-03-31") 
    else:
        return getdate(f"{current_year + 1}-04-01") 

@frappe.whitelist()
def track_incomplete_d2d_connection(d2d_id=None):

    data = frappe.get_all(
        'D2D Connection',
        filters={'name': d2d_id},
        fields=['name', 'ulb', 'ward', 'zone', 'usage_factor']
    )

    if not data:
        frappe.throw("D2D Connection not found.")

    missing_fields = []

    record = data[0]
    if not record.get('ward'):
        missing_fields.append('Ward')
    if not record.get('zone'):
        missing_fields.append('Zone')
    if record.get('ulb') == "0223" and not record.get('usage_factor'):
        missing_fields.append('Usage Factor')

    if missing_fields:
        missing_fields_str = ", ".join(missing_fields)
        frappe.msgprint(
            f"Please update the profile and add the following missing fields: {missing_fields_str}",
            title="Incomplete Profile",
            indicator="red"
        )
        return {"status": "incomplete", "missing_fields": missing_fields}

    return {"status": "complete", "message": "All required fields are present."}

@frappe.whitelist()
def create_d2d_connection_from_property(property_id=None):
    
    property_doc = frappe.get_doc("Property", property_id)
    if not property_doc:
        frappe.throw("Property not found.")
    return property_doc


@frappe.whitelist()
def get_usage_factor_filter(doctype, txt, searchfield, start, page_len, filters):
    filters = frappe._dict(filters)
    ConnectionType=frappe.qb.DocType('D2D Usage Factor')
    query = (
        frappe.qb
        .from_(ConnectionType)
        .select(ConnectionType.name, ConnectionType.usage_factor_test)
        .where(
            (
                (ConnectionType.usage_factor_test.like(f"%{txt}%")) |
                (ConnectionType.usage_factor.like(f"%{txt}%"))
            )  &
            (ConnectionType.ulb == filters['ulb'])&
            (ConnectionType.bhavan_type == filters['connection_type'])
        )
    )
    return query.run()
    

@frappe.whitelist()
def get_rate_type_filter(doctype, txt, searchfield, start, page_len, filters):
    filters = frappe._dict(filters)
    ConnectionType=frappe.qb.DocType('Rate Config Child')
    query = (
        frappe.qb
        .from_(ConnectionType)
        .select(ConnectionType.rate_type)
        .where(
            (ConnectionType.ulb == filters['ulb'])&
            (ConnectionType.connection_type == filters['connection_type'])
        )
    )
    return query.run()

@frappe.whitelist()
def get_rate_zone_filter(doctype, txt, searchfield, start, page_len, filters):
    filters = frappe._dict(filters)
    ConnectionType=frappe.qb.DocType('Rate Config Child')
    query = (
        frappe.qb
        .from_(ConnectionType)
        .select(ConnectionType.rate_zone)
        .where(
            (ConnectionType.ulb == filters['ulb'])&
            (ConnectionType.connection_type == filters['connection_type'])
        )
    )
    return query.run()

@frappe.whitelist()
def get_connection_type_filter(doctype, txt, searchfield, start, page_len, filters):
    filters = frappe._dict(filters)
    ConnectionType=frappe.qb.DocType('D2D Property Type')
    query = (
        frappe.qb
        .from_(ConnectionType)
        .select(ConnectionType.name,ConnectionType.connection_type_text)
        .where(
            (
                (ConnectionType.connection_type.like(f"%{txt}%")) |
                (ConnectionType.connection_type_text.like(f"%{txt}%"))
            )  &
            (ConnectionType.ulb == filters['ulb'])
        )
    )
    return query.run()


@frappe.whitelist()
def mask_sensitive_data(data, visible_digits=4, mask_char='*'):

    if not data:
        return ""
        
    data_str = str(data).strip()
    data_len = len(data_str)
    
    if data_len <= visible_digits:
        return data_str
    
    mask_length = data_len - visible_digits
    return f"{mask_char * mask_length}{data_str[-visible_digits:]}"