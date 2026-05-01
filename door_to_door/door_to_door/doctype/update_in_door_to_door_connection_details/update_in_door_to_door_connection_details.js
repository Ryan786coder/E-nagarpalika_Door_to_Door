// Copyright (c) 2024, srit and contributors
// For license information, please see license.txt

frappe.ui.form.on("Update in Door To Door Connection Details", {

	onload(frm) {

        let ulb = '';  // Initialize as empty
        var door_to_door_id = "";
        
        console.log("con_ward :", frm.doc.ward1);
        
        // Set query for ward1 field
        frm.set_query("ward1", () => {
            return {
                query: "door_to_door.door_to_door.doctype.update_in_door_to_door_connection_details.update_in_door_to_door_connection_details.wardulb",
                filters: {
                    ulb: ulb
                }
            };
        });
        
        // Set query for ward2 field
        frm.set_query("ward2", () => {
            return {
                query: "door_to_door.door_to_door.doctype.update_in_door_to_door_connection_details.update_in_door_to_door_connection_details.wardulb",
                filters: {
                    ulb: ulb
                }
            };
        });

        // Set query for zone1 field
        frm.set_query("zone1", () => {
            if (!frm.doc.ward1) {
                frappe.msgprint(__("Please select Ward first."));
                return;
            }
            return {
                query: "door_to_door.door_to_door.doctype.update_in_door_to_door_connection_details.update_in_door_to_door_connection_details.zoneulb",
                filters: {
                    ulb: ulb,
                    ward: frm.doc.ward1
                }
            };
        });

        // Set query for zone2 field
        frm.set_query("zone2", () => {
            if (!frm.doc.ward2) {
                frappe.msgprint(__("Please select Ward first."));
                return;
            }
            return {
                query: "door_to_door.door_to_door.doctype.update_in_door_to_door_connection_details.update_in_door_to_door_connection_details.zoneulb",
                filters: {
                    ulb: ulb,
                    ward: frm.doc.ward2
                }
            };
        });
        

        frm.set_query("colony1", () => {
            if (!ulb) {
                frappe.msgprint(__("Please select ULB first."));
                return;
            }
            if (!frm.doc.ward1) {
                frappe.msgprint(__("Please select Ward first."));
                return;
            }
            if (!frm.doc.zone1) {
                frappe.msgprint(__("Please select Zone first."));
                return;
            }
            return {
                query: "door_to_door.door_to_door.doctype.update_in_door_to_door_connection_details.update_in_door_to_door_connection_details.colonyulb",
                filters: {
                    ward: frm.doc.ward1,
                    zone: frm.doc.zone1,
                    ulb: ulb
                }
            };
        });

        frm.set_query("colony2", () => {
            if (!ulb) {
                frappe.msgprint(__("Please select ULB first."));
                return;
            }
            if (!frm.doc.ward2) {
                frappe.msgprint(__("Please select Ward first."));
                return;
            }
            if (!frm.doc.zone2) {
                frappe.msgprint(__("Please select Zone first."));
                return;
            }
            return {
                query: "door_to_door.door_to_door.doctype.update_in_door_to_door_connection_details.update_in_door_to_door_connection_details.colonyulb",
                filters: {
                    ward: frm.doc.ward2,
                    zone: frm.doc.zone2,
                    ulb: ulb
                }
            };
        });
        // Check if door_to_door_id is available
        var door_to_door_id="";
        if (frm.doc.door_to_door_id){
            door_to_door_id = frm.doc.door_to_door_id;
        }      

        // Fetch applicant details  
        frappe.call({
            method: "door_to_door.door_to_door.doctype.update_in_door_to_door_connection_details.update_in_door_to_door_connection_details.applicant_details",
            args: {
                door_to_door_id: door_to_door_id,
            },
            callback: function(r) {
                ulb=r.message[0]['ulb']
                
                frm.set_value('name1', r.message[1]['p_name']);
                frm.set_value('father_name', r.message[1]['fatherhusband_name']);
                frm.set_value('mobile_number_1', r.message[2]['mobile_number']);
                frm.set_value('email_id', r.message[2]['email']);
                frm.set_value('samagra_id_1', r.message[2]['samargra_id']);
                frm.set_value('aadhar_number', r.message[2]['aadhar_number']);
                frm.set_value('property_id_1', "demo data");
                // frm.set_value('water_id', "demo data");
                frm.set_value('old_property_id_1', r.message[2]['property_old_id']);
                
                frm.set_value('house_number', r.message[0]['house_number_in_english']);
                frm.set_value('ward1', r.message[0]['ward']);
                frm.set_value('zone1', r.message[0]['zone']);
                frm.set_value('colony1', r.message[0]['colony']);
                frm.set_value('locality', r.message[0]['localityin_english']);
                frm.set_value('city', r.message[0]['city']);
                frm.set_value('postal_code', r.message[0]['postal_code']);

                frm.set_value('house_number1', r.message[0]['corresondence_house_no']);
                frm.set_value('ward2', r.message[0]['corresondence_ward']);
                frm.set_value('zone2', r.message[0]['corresondence_zone']);
                frm.set_value('colony2', r.message[0]['corresondence_colony']);
                frm.set_value('locality1', r.message[0]['corresondence_locality']);
                frm.set_value('city2', r.message[0]['corresondence_city']);
                frm.set_value('postal_code1', r.message[0]['corresondence_postal_code']);

                frm.set_value('property_type', r.message[0]['property_type']);
                frm.set_value('rate_zone', r.message[0]['rate_zone']);
                frm.set_value('connection_type', r.message[0]['connection_type']);
                frm.set_value('usage_factor', r.message[0]['usage_factor']);
                frm.set_value('usage_factor_quantityintonarea', r.message[0]['usage_factor_quantity']);
                frm.set_value('rate', 1500);
                // frm.set_value('rate', r.message[0]['rate']);
                frm.set_value('multiple_household', r.message[0]['multiple_household']);
                frm.set_value('no_of_household', r.message[0]['no_of_household']);


                frm.set_value('remark', r.message[0]['remark']);
                frm.set_value('attechment', r.message[0]['other_document']);

                frm.docfield.tab.set_active('details_of_applicant_tab');

                }
            });
        },
        save(frm){
            frm.save();
        }
});

