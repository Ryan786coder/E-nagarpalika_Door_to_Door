// Copyright (c) 2024, SRIT India Pvt Ltd and contributors
// For license information, please see license.txt

frappe.ui.form.on("D2D Credit Modification", {
    refresh(frm) {
        frm.disable_save()
        if (!frm.doc.d2d_id) {
			frappe.throw(__("Registration ID not found."));
		}

        // Hide Add Credit and Delete Credit checkboxes when document is saved
        if (!frm.doc.__islocal) {
            frm.set_df_property("add_credit", "hidden", 1);
            frm.set_df_property("delete_credit", "hidden", 1);
        } else {
            frm.set_df_property("add_credit", "hidden", 0);
            frm.set_df_property("delete_credit", "hidden", 0);
            frm.fields_dict.add_credit_button.$input.addClass('btn-primary btn-md px-5').removeClass("btn-xs btn-default");
            frm.fields_dict.delete_credit_button.$input.addClass('btn-primary btn-md px-5').removeClass("btn-xs btn-default");
        }
        
        frappe.run_serially([
			() =>	frm.set_df_property("credit_list_delete_table", "cannot_add_rows", true),
			() =>	frm.set_df_property("credit_list_delete_table", "cannot_delete_rows", true),
		]);
    },

    add_credit: function(frm) {
        if (frm.doc.add_credit) {
            frm.set_value('delete_credit', 0);  // Uncheck the other checkbox
            frm.set_value('credit_list_add_table', '');  // Uncheck the other checkbox
            frm.set_value('credit_list_delete_table', '')
            frm.set_value('total_amount', 0)
        }
    },
    delete_credit: function(frm) {
        if (frm.doc.delete_credit) {

            frm.set_value('add_credit', 0)
            frm.set_value('total_amount', 0)

            frm.fields_dict.delete_credit_button.$input.addClass('btn-outline-danger border border-danger btn-md px-5').removeClass("btn-xs btn-default");;
                
                frm.call({
                    method: "set_delete_credit_details",
                    doc: frm.doc,
                    freeze: true,
                    freeze_message: __("Fetching modification data..."),
                    callback: function(r){
                        
                    }
                })
    
        }
    },

    d2d_id: function (frm) {
        
        frappe.call({
            method: "get_credit_modification_data",
            doc: frm.doc,
            freeze: true,
            freeze_message: __("Fetching modification data..."),
            callback: function(r){
                frm.refresh()
            }
        })
    },

    attach_document: function (frm) {
        if (frm.doc.attach_document) {
            if (frm.__file_validation_in_progress) return;
            frm.__file_validation_in_progress = true;

            frappe.call({
                method: "frappe.client.get",
                args: {
                    doctype: "File",
                    filters: { file_url: frm.doc.attach_document }
                },
                callback: function (r) {
                    if (r.message && r.message.file_size) {
                        let file_size = r.message.file_size;
                        let max_size = 10 * 1024 * 1024; // 10 MB in bytes
                        if (file_size > max_size) {
                            frappe.msgprint({
                                title: __("File Too Large"),
                                message: __("The file exceeds the 10 MB size limit. Please upload a smaller file."),
                                indicator: "red",
                            });
                            frm.set_value("attach_document", null);
                        }
                    }
                    frm.__file_validation_in_progress = false;
                }
            });
        }
    },

    add_credit_button: function (frm) {
        
		frm.call({
			method: "modify_credit_corrections",
			doc: frm.doc,
			freeze: true,
            freeze_message: __("Updating....."),
			callback: function (r) {
                
				if (r.message) {

                    frm.set_df_property("payment_method_section", "hidden", true);
                    frm.refresh_field("payment_method_section");
                    frm.set_df_property("add_demand_button", "hidden", true);
                    frm.refresh_field("add_demand_button");
                    
					door_to_door.show_completion_dialog(
						__('Success'),
						__(`
							<div style="text-align: center;">
								<p style="margin: 0;">${__(r.message.message)}</p>
							</div>
						`),
						'Ok',
						() => frappe.set_route('/app/door-to-door')
					);
				}
			}
		});
	},

    delete_credit_button: function (frm) {
        
		frm.call({
			method: "delete_arrear_modi_credit",
			doc: frm.doc,
			freeze: true,
            freeze_message: __("Updating....."),
			callback: function (r) {
				if (r.message) {

                    frm.set_df_property("payment_method_section", "hidden", true);
                    frm.refresh_field("payment_method_section");
                    frm.set_df_property("delete_demand_button", "hidden", true);
                    frm.refresh_field("delete_demand_button");

					door_to_door.show_completion_dialog(
						__('Success'),
						__(`
							<div style="text-align: center;">
								<p style="margin: 0;">${__(r.message.message)}</p>
							</div>
						`),
						'Ok',
						() => frappe.set_route('/app/door-to-door')
					);
				}
			}
		});
	},
});

frappe.ui.form.on('D2D Add Credit Modification List', {
    
	fees_amount: async function (frm) {
		frm.call({
			method: "demand_calculation_detail",
			doc: frm.doc,
			freeze: true,
            freeze_message: __("Updating....."),
		});
	},
    receipt_date: async function (frm, cdt, cdn) {
        let row = locals[cdt][cdn];
        
        if (row.receipt_date) {
            const receipt_date = new Date(row.receipt_date);
            const month = receipt_date.getMonth() + 1; // getMonth() returns 0-11, so add 1
            
            // Set the month
            frappe.model.set_value(cdt, cdn, 'month', month);
            
            // Calculate fiscal year based on receipt date
            let fiscal_year;
            const year = receipt_date.getFullYear();
            
            if (month >= 4) {
                // April to March fiscal year (current year to next year)
                fiscal_year = `${year}-${(year + 1).toString().slice(-2)}`;
            } else {
                // January to March (previous year to current year)
                fiscal_year = `${year - 1}-${year.toString().slice(-2)}`;
            }
            
            // Set the fiscal year
            frappe.model.set_value(cdt, cdn, 'fiscal_year', fiscal_year);
        }
    }
})	
