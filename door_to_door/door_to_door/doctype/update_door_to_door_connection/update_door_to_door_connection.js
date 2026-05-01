// Copyright (c) 2025, SRIT India Pvt Ltd and contributors
// For license information, please see license.txt

frappe.ui.form.on("Update Door To Door Connection", {
    
	refresh: function (frm) {

        if (!frm.doc.__islocal) {
            frm.disable_form();
            frm.disable_save();
        }
        
        frm.page.set_title("Update Door To Door Connection")
        frappe.run_serially([

        () => door_to_door.set_ward_filter(frm, "ward", "ulb"),
        () => door_to_door.set_zone_filter(frm, "zone", "ulb"),
        () => door_to_door.set_colony_filter(frm, "colony", "ulb"),
        () => door_to_door.set_ward_filter(frm, "corresondence_ward", "ulb"),
        () => door_to_door.set_zone_filter(frm, "corresondence_zone", "ulb"),
        () => door_to_door.set_colony_filter(frm, "corresondence_colony", "ulb"),
        () => door_to_door.validate_pincode(frm),
        ]);

        frm.fields_dict.mobile_number.$wrapper.find('input').on('keypress', function (e) {
            if (this.value.length >= 10) {
                e.preventDefault();
            }
        });
        frm.fields_dict.aadhaar_number.$wrapper.find('input').on('keypress', function (e) {
            if (this.value.length >= 12) {
                e.preventDefault();
            }
        });
        frm.fields_dict.samagra_id.$wrapper.find('input').on('keypress', function (e) {
            if (this.value.length >= 8) {
                e.preventDefault();
            }
        });
        frm.fields_dict.property_id.$wrapper.find('input').on('keypress', function (e) {
            if (this.value.length >= 10) {
                e.preventDefault();
            }
        });
        frm.fields_dict.old_property_id.$wrapper.find('input').on('keypress', function (e) {
            if (this.value.length >= 10) {
                e.preventDefault();
            }
        });
        frm.fields_dict.old_door_to_door_id.$wrapper.find('input').on('keypress', function (e) {
            if (this.value.length >= 15) {
                e.preventDefault();
            }
        });
        
        // frm.disable_save(); 

        filter_property_type(frm);
        filter_usage_factor(frm);

       
        
        if (frm.doc.__islocal && frappe.session.user != "Administrator") {
            frappe.call({
                method: 'frappe.client.get_value',
                args: {
                    'doctype': 'User Permission',
                    'filters': { 'user': frappe.session.user, 'allow': "ULB" },
                    'fieldname': ['for_value']
                },
                callback: function(r) {
                    if (r.message) {
                        frm.set_value("ulb", r.message.for_value);
                        frm.refresh_field("ulb");
                    }
                }
            });
        }

        var fileLinks = document.querySelectorAll('.attached-file-link');
        fileLinks.forEach(function(link) {
            link.style.whiteSpace = 'normal';
            link.style.wordWrap = 'break-word';
        });    

    },

    onload: function(frm) {
        frm.page.set_title("Update Door To Door Connection")
        var d2d_id = frm.doc.d2d_id || "";
        if (d2d_id && frm.is_new()) {
            frm.call({
                method: "get_connection_update_d2d_connection_details",
                doc: frm.doc,
                freeze: true,
                freeze_message: "Loading Connection Details...",
                callback: function (r) {
                    if (r.message) {
                        
                        frm.set_df_property('usage_factor', 'hidden', 1);
                        frm.set_df_property('rate_zone', 'hidden', 1);
                        frm.set_df_property('rate_type', 'hidden', 1);
                        frm.refresh_fields();
                    }
                }
            }).then(() => {
                // call second API ONLY after first finishes
                return frm.call({
                    method: "set_bulk_property_type_check",
                    doc: frm.doc,
                    freeze: true
                });
            }).then(() => {
                property_type_read_only(frm);
                frm.refresh_field("bulk_property_type");
                if (frm.doc.bulk_property_type) {
                    frm.set_df_property('applicant_name_in_english', 'label', 'Proprietor Name');
                    frm.refresh_field("applicant_name_in_english");
                }
                frm.set_df_property('bulk_property_type', 'read_only', true);
                frm.refresh_field("bulk_property_type");
            });
        }
    },
     indore_or_quantity_rate_type(frm) {
        if(!frm.doc.indore_or_quantity_rate_type){
            return;
        }
        update_filter(frm);
        filter_usage_factor(frm);
        frm.set_df_property('usage_factor', 'read_only', 0);
        frm.set_df_property("usage_factor","hidden",0)
        frm.call({
            method: "set_indore_or_quantity",
            doc: frm.doc,
            freeze: true,
            freeze_message: __("Creating New D2D Connection..."),
            callback: function (r) {
                frm.set_df_property('usage_factor_quantity', 'reqd', 0);
                if (frm.doc.is_area_per_sq_ft) {
                    frm.set_df_property('usage_factor', 'reqd', 1);
                    // frm.set_df_property('is_area_per_sq_ft', 'reqd', 1);
                    cur_frm.set_df_property('usage_factor_quantity', 'reqd', 1);
                }
                frm.refresh_field("usage_factor_quantity");
                
            }
        })
    },
    property_type(frm) {
        
       update_filter(frm);
        frm.call({
            method: "ulb_quantity_rate_master",
            doc: frm.doc,
            freeze: true,
            freeze_message: __("Loading Data..."),
            callback: function (r) {
                frm.set_value({
                    usage_factor: "",
                    rate_zone: "",
                    rate_type: ""
                });

                frm.refresh_fields([
                    "usage_factor",
                    "rate_zone",
                    "rate_type"
                ]); 
                if (r.message && frm.doc.is_quantity_ulb == 1) {
                    r.message[2].forEach(fieldname => {
                        frm.set_value("quantity_rate_type", "");
                        frm.set_value("from_quantity", "");
                        frm.set_value("to_quantity", "");
                        frm.set_value("usage_factor_quantity", "");
                        frm.set_value("indore_or_quantity_rate_type", "");
                
                        
                        if (frm.fields_dict[fieldname]) {
                            frm.toggle_display(fieldname, false);
                            frm.set_df_property(fieldname, 'reqd', 0);
                        }
                    });

                }
                else{

                    if (r.message && Array.isArray(r.message[1])) {

                        // show only the fields returned from backend
                        r.message[1].forEach(fieldname => {
                            if (frm.fields_dict[fieldname]) {
                                frm.toggle_display(fieldname, true);
                                // make shown fields mandatory
                                if(frm.doc.property_type=="BUL-0152") {
                                     if (['rate_type', 'rate_zone'].includes(field_name)) {
                                        frm.set_df_property(field_name, 'reqd', 0);
                                        frm.refresh_field(field_name);
                                        
                                    } 
                                }else{
                                     frm.set_df_property(fieldname, 'reqd', 1);
                                }
                               
                                frm.set_df_property(fieldname, 'hidden', 0);
                            }
                        });
    
                        // hide the fields returned in the hidden list and remove mandatory flag
                        r.message[2].forEach(fieldname => {
                            
                            if (frm.fields_dict[fieldname]) {
                                frm.toggle_display(fieldname, false);
                                frm.set_df_property(fieldname, 'reqd', 0);
                                frm.set_df_property(fieldname, 'hidden', 1);
                            }
                        });
                    }
                }
            }
        })

        frm.set_df_property('usage_factor', 'read_only', 0);
        frm.set_df_property('rate_zone', 'read_only', 0);
 
        frappe.db.get_value('D2D Property Type', frm.doc.property_type, 'connection_type')
        .then(response => {
            const connectionTypeText = response.message?.connection_type;

            if (connectionTypeText) {
                frm.set_value('property_type_name', connectionTypeText);
                frm.refresh_field('property_type_name');
            } 
        })

        frm.set_query('usage_factor', function() {
            return {
                query: "door_to_door.controllers.queries.get_usage_factor_filter",
                filters: {
                    ulb: frm.doc.ulb,
                    connection_type: frm.doc.property_type
                }
            };
        });

        frm.set_query('rate_type', function() {
            return {
                query: "door_to_door.controllers.queries.get_rate_type_filter",
                filters: {
                    ulb: frm.doc.ulb,
                    connection_type: frm.doc.property_type
                }
            };
        });

        frm.set_query('rate_zone', function() {
            return {
                query: "door_to_door.controllers.queries.get_rate_zone_filter",
                filters: {
                    ulb: frm.doc.ulb,
                    connection_type: frm.doc.property_type
                }
            };
        });

    },
	async ulb_name(frm) {
		if (frm.doc.ulb_name) {
			frm.set_value("city", frm.doc.ulb_name.split(" ")[0]);
		}
    },

    ulb(frm) {
        if (!frm.doc.ulb || !frm.doc.__islocal) {
            return
        }
    },
    mobile_number: function (frm) {
        let mobile_number = frm.doc.mobile_number || "";
        // Regular expression to match only numeric values
        const aadhaarPattern = /^[0-9]+$/;

        let correctedNumber = mobile_number.replace(/[^0-9]/g, ''); // Remove non-numeric characters

        // Show the message only if corrections are made
        if (mobile_number !== correctedNumber) {
            frappe.model.set_value(frm.doctype, frm.docname, "mobile_number", correctedNumber);
            frappe.msgprint(__('Only numeric values are allowed for mobile number.'));
            return; // Exit to prevent further checks
        }
    },


    aadhaar_number: function (frm) {
        let aadhaar_number = frm.doc.aadhaar_number || "";

        // Regular expression to match only numeric values
        const aadhaarPattern = /^[0-9]+$/;

        let correctedNumber = aadhaar_number.replace(/[^0-9]/g, ''); // Remove non-numeric characters

        // Show the message only if corrections are made
        if (aadhaar_number !== correctedNumber) {
            frappe.model.set_value(frm.doctype, frm.docname, "aadhaar_number", correctedNumber);
            frappe.msgprint(__('Only numeric values are allowed for Aadhaar number.'));
            return; // Exit to prevent further checks
        }
    },
    
    samagra_id: function (frm) {
        let samagra_id = frm.doc.samagra_id || "";

        // Regular expression to match only numeric values
        const samagraPattern = /^[0-9]+$/;

        let correctedNumber = samagra_id.replace(/[^0-9]/g, ''); // Remove non-numeric characters

        // Show the message only if corrections are made
        if (samagra_id !== correctedNumber) {
            frappe.model.set_value(frm.doctype, frm.docname, "samagra_id", correctedNumber);
            frappe.msgprint(__('Only numeric values are allowed for Samagra Id.'));
            return; // Exit to prevent further checks
        }
    },

    
    
    applicant_name_in_english: function (frm) {
        let nameField = frm.doc.applicant_name_in_english;
        const namePattern = /^[a-zA-Z\s]+$/;
        if (nameField && !namePattern.test(nameField)) {
            let correctedName = nameField.replace(/[^a-zA-Z\s]/g, "");
            frappe.model.set_value(frm.doctype, frm.docname, "applicant_name_in_english", correctedName);
            if (!frm._invalid_name_shown) {
                frappe.msgprint(__('Invalid name. Only letters (A-Z, a-z) are allowed.'));
                frm._invalid_name_shown = true;
                setTimeout(() => {
                    frm._invalid_name_shown = false;
                }, 2000);
            }
        }
    },
    
    fathershusband_name_in_english: function (frm) {
        let nameField = frm.doc.fathershusband_name_in_english; 
        const namePattern = /^[a-zA-Z\s]+$/;
        if (nameField && !namePattern.test(nameField[nameField.length - 1])) {
            let correctedName = nameField.slice(0, -1);
            frappe.model.set_value(frm.doctype, frm.docname, "fathershusband_name_in_english", correctedName);
            if (!frm._invalid_father_name_shown) {
                frappe.msgprint(__('Invalid name. Only letters (A-Z, a-z) are allowed.'));
                frm._invalid_father_name_shown = true;
                    setTimeout(() => {
                    frm._invalid_father_name_shown = false;
                }, 2000);
            }
        }
    },
    old_door_to_door_id: function(frm) {
        frappe.db.get_value('D2D Connection', { 'old_door_to_door_id': frm.doc.old_door_to_door_id }, 'name', function(r) {
            if (r && r.name) {
                frappe.msgprint(__('This Old Door to Door ID is already mentioned in another record.'));
                frm.set_value('old_door_to_door_id', null);
            }
        });
    },
    
    is_correspondence_address_same_as_connection_address: function(frm) {

    frm.call({
        method: "set_details_d2d_details_same_as_general_details",
        doc: frm.doc,
        callback: function (r) {

        }
    })
    },
   
  after_save: function (frm) {
        
        if (frm.doc.__islocal) {
            frm.disable_form();
            frm.disable_save();
        }
         //demand generation for next fiscal year while update configuration   
         /*if(frm.doc.d2d_id) {
          
            let fiscal_year;
            const result = getNextFiscalYearAndBillDate(frappe.datetime.get_today());
            fiscal_year = result.nextFiscalYear;
          
            // Calculate additional dates
            let bill_date = result.bill_date;
            let due_date = frappe.datetime.add_days(bill_date, 30);
            let billing_type = "Regular";

            const filters = {};

            filters.ulb = frm.doc.ulb;
            filters.d2d_id = frm.doc.d2d_id;
            filters.fiscal_year = fiscal_year;
            filters.starting_month = 4;
            filters.start_date = frm.doc.start_date;
            filters.property_type = frm.doc.property_type;
            filters.reference_document_type = frm.doc.doctype;
            filters.ref_no = frm.doc.name;
            
            filters.month = 4;
            filters.assessment_year = fiscal_year;
            filters.bill_date = bill_date;
            filters.due_date = due_date;
            filters.usage_factor = frm.doc.usage_factor || "";
            filters.colony = frm.doc.colony || "";
            filters.ward = frm.doc.ward || "";
            filters.zone = frm.doc.zone || "";
            filters.connection_date = frm.doc.start_date;
            filters.billing_type = billing_type;
            filters.property_id = frm.doc.property_id || "";
            filters.mobile_number = frm.doc.mobile_number || "";
            filters.applicant_name_in_english = frm.doc.applicant_name_in_english || "";
            filters.aadhar_number = frm.doc.aadhaar_number || "";     

            if (frm.doc.d2d_id){
                frappe.call({
                    method: "door_to_door.door_to_door.doctype.d2d_demand_master.d2d_demand_master.generate_demand_for_connection_update",
                    args: { filters: JSON.stringify(filters) },
                    callback: function(r) {
                       
                        frappe.call({
                            method: "door_to_door.door_to_door.doctype.d2d_demand_master.d2d_demand_master.d2d_bill_create_connection_update",
                            args: { filters: JSON.stringify(filters) },
                        })
                        }
                })
            }  

        
        }*/


        show_success_message(
            __('Success'),
            __(`
                <div style="text-align: center;">
                    <p style="margin: 0;">${__('Door To Door Application Update Successfully')}</p>
                </div>
            `),
            'Ok',
            function () {
                frappe.set_route('/app/door-to-door');
            }
        );    
    }
});

function property_type_read_only(frm) {
    if(frm.doc.is_quantity_ulb == 1) {
        frm.set_df_property('property_type', 'read_only', 1);
    }else{
        frm.set_df_property('property_type', 'read_only', 0);
    }

    frm.refresh_field('property_type');
}


function getNextFiscalYearAndBillDate(input = new Date()) {
  let date;

  if (input instanceof Date) {
    date = input;
  } else if (typeof input === "string") {
    // Frappe returns "YYYY-MM-DD", so split manually
    const [year, month, day] = input.split("-").map(Number);
    date = new Date(year, month - 1, day); // JS months are 0-indexed
  } else {
    throw new Error("Invalid date input");
  }

  const year = date.getFullYear();
  const month = date.getMonth() + 1;

  // Current FY start year
  const fyStartYear = month >= 4 ? year : year - 1;

  // Next FY years
  const nextFYStart = fyStartYear + 1;
  const nextFYEnd = fyStartYear + 2;

  // Bill date = 01-04 of next FY
  const billDate = new Date(nextFYStart, 3, 1); // April = 3

  // Format dd-mm-yyyy
  const dd = String(billDate.getDate()).padStart(2, "0");
  const mm = String(billDate.getMonth() + 1).padStart(2, "0");
  const yyyy = billDate.getFullYear();

  return {
    nextFiscalYear: `${nextFYStart}-${String(nextFYEnd).slice(-2)}`,
    bill_date: `${dd}-${mm}-${yyyy}`
  };
}




function agetNextFiscalYearAndBillDate(date = new Date()) {

  const year = date.getFullYear();
  const month = date.getMonth() + 1; // 1–12

  // Current FY start year
  const fyStartYear = month >= 4 ? year : year - 1;

  // Next FY years
  const nextFYStart = fyStartYear + 1;
  const nextFYEnd = fyStartYear + 2;

  // Bill date = 01-04 of next FY
  const billDate = new Date(nextFYStart, 3, 1); // April = 3

  // Format dd-mm-yyyy
  const dd = String(billDate.getDate()).padStart(2, "0");
  const mm = String(billDate.getMonth() + 1).padStart(2, "0");
  const yyyy = billDate.getFullYear();

  return {
    nextFiscalYear: `${nextFYStart}-${String(nextFYEnd).slice(-2)}`,
    bill_date: `${dd}-${mm}-${yyyy}`
  };
}




function show_success_message(title, message, action_label, callback) {

    let dialog = new frappe.ui.Dialog({
        title: __(title),
        static: true,
        fields: [{
            fieldtype: 'HTML',
            options: __(message)
        }],
        primary_action_label: __(action_label),
        primary_action: function () {
            callback();
            dialog.hide();
        }
    });
    dialog.show();
}


function filter_usage_factor(frm) {   
    filters = [
        ["D2D Usage Factor","ulb","=",frm.doc.ulb]
    ]
    if (frm.doc.bulk_property_type){
        filters.push(["D2D Usage Factor","is_bulk_property_type","=",1])
    } 
    frm.set_query("usage_factor", function() {
        return {
            filters: filters
        }; 
    });
}
function filter_property_type(frm) {    
    frm.set_query("property_type", function() {
        return {
            filters: [
                ["D2D Property Type","ulb","=",frm.doc.ulb]
            ]
        }; 
    });
}

function update_filter(frm){
    frappe.call({
            method: "door_to_door.door_to_door.doctype.update_door_to_door_connection.update_door_to_door_connection.ulb_wise_reqired_field",
            args: {
                ulb: frm.doc.ulb
            },
            callback: function (r) {
                if (r.message && Array.isArray(r.message[1])) {

                    // show only the fields returned from backend
                    r.message[1].forEach(fieldname => {
                        if (frm.fields_dict[fieldname]) {
                            frm.toggle_display(fieldname, true);
                            // make shown fields mandatory
                             if(frm.doc.property_type=="BUL-0152") {
                                if (['rate_type', 'rate_zone'].includes(field_name)) {
                                    frm.set_df_property(field_name, 'reqd', 0);
                                    frm.refresh_field(field_name);
                                }
                            }else{
                                frm.set_df_property(fieldname, 'reqd', 1);
                            }
                        }
                    });

                    // hide the fields returned in the hidden list and remove mandatory flag
                    r.message[2].forEach(fieldname => {
                        
                        if (frm.fields_dict[fieldname]) {
                            frm.toggle_display(fieldname, false);
                            frm.set_df_property(fieldname, 'reqd', 0);
                        }
                    });
                }
            }
        })

    frm.set_query('property_type', function() {
        return {
            query: "door_to_door.controllers.queries.get_connection_type_filter",
            filters: {
                ulb: frm.doc.ulb,
            }
        };
    });
}
