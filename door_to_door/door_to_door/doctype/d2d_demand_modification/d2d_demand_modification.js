
// Copyright (c) 2024, ulb and contributors
// For license information, please see license.txt

frappe.ui.form.on("D2D Demand Modification", {
    refresh(frm) {
        frm.disable_save()
        if (!frm.doc.d2d_id) {
			frappe.throw(__("Registration ID not found."));
		}

        // Hide Add Demand and Delete Demand buttons when document is saved
        if (!frm.doc.__islocal) {
            frm.set_df_property("add_demand", "hidden", 1);
            frm.set_df_property("delete_demand", "hidden", 1);
            frm.set_df_property("add_demand_button", "hidden", 1);
            frm.set_df_property("delete_demand_button", "hidden", 1);
        } else {
            frm.set_df_property("add_demand", "hidden", 0);
            frm.set_df_property("delete_demand", "hidden", 0);
            frm.set_df_property("add_demand_button", "hidden", 0);
            frm.set_df_property("delete_demand_button", "hidden", 0);
        }

        frm.fields_dict.add_demand_button.$input.addClass('btn-primary btn-md px-5').removeClass("btn-xs btn-default");
        demand_data(frm)
      

        frappe.run_serially([
			() =>	frm.set_df_property("demand_list", "cannot_add_rows", true),
			() =>	frm.set_df_property("demand_list", "cannot_delete_rows", true),
            () =>	frm.set_df_property("table_mwpe", "cannot_add_rows", true),
			() =>	frm.set_df_property("table_mwpe", "cannot_delete_rows", true),
		]);
    },

    AddDemand(frm){
		frm.save();
	},
	// for check button functionalty
    add_demand: function(frm) {
        if (frm.doc.add_demand) {
            frm.set_value('add_demand_modi', '');  // Uncheck the other checkbox
            frm.set_value('table_lcpz', '');
            frm.set_value('delete_demand', 0);  // Uncheck the other checkbox
            frm.set_value('demand_list', '')
            frm.set_value('total_amount', 0)
            frm.set_value('year', '')
            year_month_table(frm);
            year_mandatory_conditional(frm);
        }
    },
    delete_demand: function(frm) {
        if (frm.doc.delete_demand) {
            frm.set_value('add_demand', 0);  // Uncheck the other checkbox
            frm.set_value('add_demand_modi', '');  // Uncheck the other checkbox
            frm.set_value('table_lcpz', '');
            frm.set_df_property('add_demand_yearly', 'hidden', 1);
            frm.set_value('total_amount', 0)
            frm.set_value('demand_list', '')
            frm.set_value('year', '')
            frm.set_value('table_mwpe', '');
            year_month_table_delete(frm);
            get_demand_delete_yearly_data(frm);
            year_mandatory_conditional(frm);

            frm.fields_dict.delete_demand_button.$input.addClass('btn-outline-danger border border-danger btn-md px-5').removeClass("btn-xs btn-default");;
        }
    },

    year: function(frm) {

        frm.set_value('add_demand_modi', '');
        frm.set_value('total_amount', 0)
        frm.set_value('demand_list', '')

        if (frm.doc.delete_demand) {

            frappe.call({
                method: "set_delete_demand_details",
                doc: frm.doc,
                freeze: true,
                freeze_message: __("Fetching modification data..."),
                callback: function(r){
                    frm.refresh_field('demand_list')
                    
                }
            })

        }
    },

    d2d_id: function (frm) {
        
        frappe.call({
            method: "get_modification_data",
            doc: frm.doc,
            freeze: true,
            freeze_message: __("Fetching modification data..."),
            callback: function(r){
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

    add_demand_button: function (frm) {
        
		frm.call({
			method: "modify_demand_corrections",
			doc: frm.doc,
			freeze: true,
            freeze_message: __("Updating....."),
			callback: function (r) {
				if (r.message) {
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

    delete_demand_button: function (frm) {
        if (frm.doc.year) {
                frm.call({
                method: "delete_arrear_modi_demand_monthly",
                doc: frm.doc,
                freeze: true,
                freeze_message: __("Updating....."),
                callback: function (r) {
                    if (r.message) {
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
        }else{
            frm.call({
                method: "delete_arrear_modi_demand_yearly",
                doc: frm.doc,
                freeze: true,
                freeze_message: __("Updating....."),
                callback: function (r) {
                    if (r.message) {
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
        }
        
		
	},
});


function getMonthIndex(shortMonth) {
    const months = {
        apr: 4,
        may: 5,
        jun: 6,
        jul: 7,
        aug: 8,
        sep: 9,
        oct: 10,
        nov: 11,
        dec: 12,    
        jan: 1,
        feb: 2,
        mar: 3
    };

    const lowerCaseMonth = shortMonth.toLowerCase(); // Ensure case insensitivity
    return months[lowerCaseMonth] || "Invalid month abbreviation";
}
function demand_data(frm){
    frappe.call({
        method: "get_modification_data",
        doc: frm.doc,
        freeze: true,
        freeze_message: __("Fetching modification data..."),
        callback: function(r){
            if (r.message) {
                // Set values manually 
                frm.set_value('ulb', r.message.ulb);
                frm.set_value('consumer_name', r.message.consumer_name);
                frm.set_value('zone', r.message.zone);
                frm.set_value('ward', r.message.ward);
                frm.set_value('colony', r.message.colony);
                frm.set_value('address', r.message.address);
                year_month_table(frm)
                year_mandatory_conditional(frm);
            }
        }
    })
}

function get_demand_delete_yearly_data(frm) {
     frappe.call({
                method: "set_delete_demand_details_yearly",
                doc: frm.doc,
                freeze: true,
                freeze_message: __("Fetching modification data..."),
                callback: function(r){
                    frm.refresh_field('table_mwpe')
                    
                }
            })
}

function year_month_table(frm) {
    frappe.call({
        method: "get_year_month_data",
        doc: frm.doc,
        freeze: true,
        callback: function(r){
            if (r.message) {
                let is_yearly = r.message === "Y";
                if (r.message=="Y") {
                    frm.set_df_property('add_demand_yearly', 'hidden', 0);
                    frm.set_df_property('year', 'hidden', 1);
                    frm.set_df_property('add_demand_section', 'hidden', 1);

                    let mandatory_fields = [
                        "year",
                        "posting_date",
                        "amount",
                        "type"
                    ];

                    let grid = frm.fields_dict["table_lcpz"].grid;

                    mandatory_fields.forEach(fieldname => {
                        grid.update_docfield_property(
                            fieldname,
                            "reqd",
                            is_yearly ? 1 : 0
                        );
                    });

                    frm.refresh_field("table_lcpz");
                }else{
                    frm.set_df_property('add_demand_yearly', 'hidden', 1);
                    frm.set_df_property('year', 'hidden', 0);
                    frm.set_df_property('add_demand_section', 'hidden', 0);

                    let mandatory_fields = [
                        "month",
                        "posting_date",
                        "amount",
                        "type"
                    ];

                    let grid = frm.fields_dict["add_demand_modi"].grid;

                    mandatory_fields.forEach(fieldname => {
                        grid.update_docfield_property(
                            fieldname,
                            "reqd",
                            is_yearly ? 0 : 1
                        );
                    });

                    frm.refresh_field("add_demand_modi");
                }
            }
        }
    })
}

function year_mandatory_conditional(frm) {
    frappe.call({
        method: "get_year_month_data",
        doc: frm.doc,
        freeze: true,
        callback: function(r){
            if (r.message) {
                if (r.message=="Y") {
                    frm.set_df_property('year', 'reqd', 0);
                }else{
                    frm.set_df_property('year', 'reqd', 1);
                }
            }
        }
    })
}

function year_month_table_delete(frm) {
    frappe.call({
        method: "get_year_month_data",
        doc: frm.doc,
        freeze: true,
        callback: function(r){
            if (r.message) {
                if (r.message=="Y") {
                    frm.set_df_property('delete_demand_yearly', 'hidden', 0);
                    frm.set_df_property('demand_list_section', 'hidden', 1);
                }else{
                    frm.set_df_property('delete_demand_yearly', 'hidden', 1);
                    frm.set_df_property('demand_list_section', 'hidden', 0);
                }
            }
        }
    })
}

frappe.ui.form.on('Add Demand Modification List', {
	amount: async function (frm) {
		frm.call({
			method: "demand_calculation_detail",
			doc: frm.doc,
			freeze: true,
            freeze_message: __("Updating....."),
		});
	},
})	

frappe.ui.form.on('Add Yearly Demand Modification', {
	amount: async function (frm) {
		frm.call({
			method: "demand_calculation_detail",
			doc: frm.doc,
			freeze: true,
            freeze_message: __("Updating....."),
		});
	},
})	
