// Copyright (c) 2024, SRIT India Pvt Ltd and contributors
// For license information, please see license.txt

frappe.ui.form.on('D2D Usage Factor', {
    refresh(frm) {
        frm.set_query("bhavan_type", function() {
            return {
                filters: [
         
                    ["D2D Property Type","ulb","=",frm.doc.ulb]
                ]
            }; 
        });
	},
    before_save: function(frm) {
        
        frm.set_value('custom_title', `${frm.doc.usage_factor}- ${frm.doc.usage_factor_test}`);
    }
});

