// Copyright (c) 2024, SRIT India Pvt Ltd and contributors
// For license information, please see license.txt

frappe.ui.form.on("D2D Rate Configuration Master", {
	refresh(frm) {
        frm.set_query("connection_type","table_zeym", function(_doc, cdt, cdn) {
            var d = locals[cdt][cdn];
            return {
                filters: {
                    "ulb":frm.doc.ulb,
                }
            };
        });
        // console.log("inside the d2d rate_configration.....", frm.doc.ulb);
        
        // frm.set_query('usage_factor_code', 'table_zeym', () => {
        //     return {
        //         query: 'door_to_door.door_to_door.doctype.d2d_rate_configuration_master.d2d_rate_configuration_master.get_usage_factore_code',
        //         filters: {
        //             ulb: frm.doc.ulb
        //         }
        //     }
        // })
        
    },
});
