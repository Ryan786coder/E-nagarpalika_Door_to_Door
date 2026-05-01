// Copyright (c) 2024, SRIT India Pvt Ltd and contributors
// For license information, please see license.txt

frappe.ui.form.on("D2D Create New Connection", {
    // refresh(frm) {
	// },
	onload(frm) {
        update_filter(frm);
        if (!frm.is_new()) {
            frm.disable_form();
        }
        frm.call({
            method: "set_bulk_property_type_check",
            doc: frm.doc,
            freeze: true,
            freeze_message: __("Creating New D2D Connection...")
        }).then(() => {
            frm.refresh_field("bulk_property_type");
            if (!frm.doc.bulk_property_type) {
                frm.set_df_property('applicant_name_in_english', 'label', 'Consumer Name');
                frm.refresh_field("applicant_name_in_english");
            }
            frm.set_df_property('bulk_property_type', 'read_only', true);
            frm.refresh_field("bulk_property_type");
        });
        
        
    },
    colony: function(frm) {
        updateCityAndPostalCodeReadOnlyState(frm);
    },
    // usage_factor_quantity : function(frm) {
    //     // validate quantity input
    //     frm.call({
    //         method: "set_indore_or_quantity",
    //         doc: frm.doc,
    //         freeze: true,
    //         freeze_message: __("Creating New D2D Connection...")
    //     })
    // },
    create_demand: function(frm,d2d_id) {
        // This code will run after the form is submitted
        let start_date = frm.doc.start_date;
        
        // Parse the date to extract the month
        let date_obj = new Date(start_date);
        let month = date_obj.getMonth() + 1;  // JavaScript months are zero-indexed (0 = Jan, 11 = Dec)
        if (month == 1) {
            month = 13;
        } else if (month == 2) {
            month = 14;
        } else if (month == 3) {
            month = 15;
        }
        // Initialize fiscal year variable
        let fiscal_year;
        if (month <= 12) {
            // If month is greater than or equal to April (4), fiscal year is current year and next year
            let current_year = date_obj.getFullYear();
            let next_year = current_year + 1;
            fiscal_year = `${current_year}-${next_year.toString().slice(-2)}`;
        } else {
            // If month is less than April, fiscal year is previous year and current year
            let current_year = date_obj.getFullYear();
            let previous_year = current_year - 1;
            fiscal_year = `${previous_year}-${current_year.toString().slice(-2)}`;
        }
    
        // Calculate additional dates
        let bill_date = frappe.datetime.get_today();
        let due_date = frappe.datetime.add_days(bill_date, 30);
        let year = date_obj.getFullYear();
        let billing_type = "Regular";

        const filters = {};

        filters.ulb = frm.doc.ulb;
        filters.d2d_id = d2d_id;
        filters.fiscal_year = fiscal_year;
        filters.starting_month = month;
        filters.start_date = frm.doc.start_date;
        filters.property_type = frm.doc.property_type;
        filters.quantity_rate_type = frm.doc.quantity_rate_type;
        // filters.rate = frm.doc.rate;
        filters.reference_document_type = frm.doc.doctype;
        filters.ref_no = frm.doc.name;
        
        filters.month = month;
        filters.assessment_year = year;
        filters.bill_date = bill_date;
        filters.due_date = due_date;
        filters.rate_zone = frm.doc.rate_zone || "";
        filters.rate_type = frm.doc.rate_type || "";
        filters.usage_factor = frm.doc.usage_factor || "";
        filters.colony = frm.doc.colony_name || frm.doc.colony || "";
        filters.ward = frm.doc.ward || "";
        filters.zone = frm.doc.zone || "";
        filters.connection_date = frm.doc.start_date || frm.doc.connection_date;
        filters.billing_type = billing_type;
        filters.property_id = frm.doc.property_id || "";
        filters.mobile_number = frm.doc.mobile_number || "";
        filters.applicant_name_in_english = frm.doc.applicant_name_in_english || "";
        filters.aadhar_number = frm.doc.aadhaar_number || "";   
        filters.is_quantity_ulb = frm.doc.is_quantity_ulb || "";   
        filters.indore_or_quantity_rate_type = frm.doc.indore_or_quantity_rate_type || "";   
        // if (frm.doc.is_quantity_ulb == 1){
        //     filters.calculation_based_on=frm.doc.calculation_based_on
        // }
    
        if (d2d_id){
            frappe.call({
                method: "door_to_door.door_to_door.doctype.d2d_demand_master.d2d_demand_master.generate_d2d_demand_entries",
                args: { filters: JSON.stringify(filters) },
                callback: function(r) {
                    frappe.call({
                        method: "door_to_door.door_to_door.doctype.d2d_create_new_connection.d2d_create_new_connection.d2d_bill_create_cashdesk",
                        args: { filters: JSON.stringify(filters) },
                    })
                    }
            })
        }  
    },

    setup: function (frm) {
        frm.page.set_title("D2D Create New Connection")
        if (frm.doc.is_quantity_ulb != 0)
            filter_property_type(frm);
        filter_usage_factor(frm);
	},

	refresh: function (frm) {
        frm.page.set_title("D2D Create New Connection")
        frappe.run_serially([
        () => propertyIdDialog(frm),
        () => tradeIdDialog(frm),
        () => door_to_door.set_ward_filter(frm, "ward", "ulb"),
        () => door_to_door.set_zone_filter(frm, "zone", "ulb"),
        () => door_to_door.set_colony_filter(frm, "colony", "ulb"),
        () => door_to_door.set_ward_filter(frm, "corresondence_ward", "ulb"),
        () => door_to_door.set_zone_filter(frm, "corresondence_zone", "ulb"),
        () => door_to_door.set_colony_filter(frm, "corresondence_colony", "ulb"),
        () => door_to_door.validate_pincode(frm),
        ]);

        if(frm.doc.__islocal){
            frm.fields_dict.preview_button.$input.addClass('btn-primary btn-md px-5').removeClass("btn-xs btn-default");
        }
   
        updateCityAndPostalCodeReadOnlyState(frm); 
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
        // frm.fields_dict.water_id.$wrapper.find('input').on('keypress', function (e) {
        //     if (this.value.length >= 15) {
        //         e.preventDefault();
        //     }
        // });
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
        
        frm.disable_save(); 
        if (frm.doc.is_quantity_ulb != 0)
            filter_property_type(frm);
        filter_usage_factor(frm);
        if (!frm.doc.property_type ) {
            frm.set_df_property('usage_factor', 'read_only', 1);
            frm.set_df_property('rate_zone', 'read_only', 1);
        }   

        frm.fields_dict.preview_button.$input.addClass('btn-primary');
        frm.fields_dict.preview_button.$wrapper
            .css('width', '100%')
            .addClass('d-flex justify-content-end');

        frm.fields_dict.preview_button.$input.css({
            'width': '120px',
            'height': '35.38px',
        });

        frm.fields_dict.create_connection_from_property.$input.addClass('btn-primary');
        frm.fields_dict.create_connection_from_property.$wrapper
            .css('width', '100%')
            .addClass('d-flex justify-content-end');
            frm.fields_dict.create_connection_from_property.$input.css({
                'width': '250px',
            'height': '35.38px',
        });
        
        if (frappe.session.user != "Administrator") {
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

    async ward(frm) {
        let zone = (
          await frappe.db.get_value(
            "ULB Ward Zone Mapping",
            { ulb_city_code: frm.doc.ulb, ward: frm.doc.ward },
            "zone"
          )
        ).message.zone;
        if (zone) {
          frm.set_value("zone", zone);
        }
    
        let colony = (
          await frappe.db.get_value(
            "ULB Ward Zone Mapping",
            { ulb_city_code: frm.doc.ulb, ward: frm.doc.ward, zone: frm.doc.zone },
            "colony"
          )
        ).message.colony;
        if (!frm.doc.colony && colony) {
          frm.set_value("colony", colony);
        }
      },
      async colony(frm) {
        if(frm.doc.ward) {
        let [postal_code_result, city_result] = await Promise.all([
          frappe.db.get_value("ULB Ward Zone Mapping", {
            ulb_city_code: frm.doc.ulb,
            ward: frm.doc.ward,
            zone: frm.doc.zone,
            colony: frm.doc.colony,
          }, "pincode"),
    
          frappe.db.get_value("ULB Ward Zone Mapping", {
            ulb_city_code: frm.doc.ulb,
            ward: frm.doc.ward,
            zone: frm.doc.zone,
            colony: frm.doc.colony,
          }, "city")
        ]);
        
        let postal_code = postal_code_result.message.pincode;
        let city = city_result.message.city;
        
        if (postal_code) {
          frm.set_value("postal_code", postal_code);
        } else {
          frm.set_value("postal_code", "");
        }
        if (city) {
          frm.set_value("city", city);
        } else {
          frm.set_value("city", "");
        }
        }else{
          let ward = (
            await frappe.db.get_value(
              "ULB Ward Zone Mapping",
              { ulb_city_code: frm.doc.ulb, colony: frm.doc.colony },
              "ward"
            )
          ).message.ward;
          if (ward) {
            frm.set_value("ward", ward);
          }
      
          let zone = (
            await frappe.db.get_value(
              "ULB Ward Zone Mapping",
              { ulb_city_code: frm.doc.ulb, colony: frm.doc.colony, ward: frm.doc.ward },
              "zone"
            )
          ).message.zone;
          if (zone) {
            frm.set_value("zone", zone);
          }
        }
        updateCityAndPostalCodeReadOnlyState(frm);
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
            freeze_message: __("Creating New D2D Connection...")
        })
    },
    property_type(frm) {
        frm.call({
            method: "ulb_quantity_rate_master",
            doc: frm.doc,
            freeze: true,
            freeze_message: __("Creating New D2D Connection..."),
            callback: function (r) {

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
                                frm.set_df_property(fieldname, 'reqd', 1);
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
            frm.set_value("bulk_property_type", 0);
            return
        }
        frappe.call({
            method: "door_to_door.door_to_door.doctype.d2d_create_new_connection.d2d_create_new_connection.ulb_wise_reqired_field",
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
                            frm.set_df_property(fieldname, 'reqd', 1);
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

      alternate_mobile: function (frm) {
        let value = (frm.doc.alternate_mobile || "").trim();
        let corrected = value.replace(/\D/g, '');

        if (value !== corrected) {
            frm.set_value("alternate_mobile", corrected);
        }

        if (corrected && corrected.length !== 10) {
            frm.set_df_property(
                "alternate_mobile",
                "description",
                __("Alternate Mobile number must be exactly 10 digits")
            );
        } else {
            frm.set_df_property("alternate_mobile", "description", "");
        }
    },

    validate: function (frm) {
        let mobile = frm.doc.alternate_mobile;

        if (mobile && mobile.length !== 10) {
            frappe.throw(__('Alternate Mobile number must be exactly 10 digits.'));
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

    
    old_door_to_door_id: function(frm) {
        frappe.db.get_value('D2D Create New Connection', { 'old_door_to_door_id': frm.doc.old_door_to_door_id }, 'name', function(r) {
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
    usage_factor:function(frm) {
        if(frm.doc.usage_factor){
            frm.set_df_property('usage_factor_quantity_section', 'hidden', 0);  
        }
        else{
            frm.set_df_property('usage_factor_quantity_section', 'hidden', 1);
        }

        // // if (frm.doc.is_quantity_ulb !== 1){
        //     frappe.call({
        //         method: "door_to_door.door_to_door.doctype.d2d_create_new_connection.d2d_create_new_connection.set_rate",
        //         args: {
        //             doc: cur_frm.doc
        //         },
        //         callback: function(r) {
        //             frm.set_value('rate', r.message[0]['rate']);
        //         }
        //         });
        //     // }
        },

    preview_button(frm) {
    if (!frm.doc.attachment) {
        frappe.msgprint({
            title: __('Add Receipt'),
            message: __('Please attach the Agreement before Previewing.'),
            indicator: 'red'
        });  
        return;
    }
    let d = new frappe.ui.Dialog({
        title: 'Preview',
        fields: [
            {
                "fieldname": "details_of_applicant_section",
                "fieldtype": "Section Break",
                "label": "Details of Applicant"
            },
            ...(cur_frm.doc.bulk_property_type === 1 ? [  {
                "fieldname": "name1",
                "fieldtype": "Data",
                "label": "Proprietor Name",
                "read_only": 1,
                "default": cur_frm.doc.applicant_name_in_english
            }] : [  {
                "fieldname": "name1",
                "fieldtype": "Data",
                "label": "Name",
                "read_only": 1,
                "default": cur_frm.doc.applicant_name_in_english
            }]),               
            {
                "fieldname": "samagra_id_1",
                "fieldtype": "Data",
                "label": "Samagra ID",
                "read_only": 1,
                "default": cur_frm.doc.samagra_id
            },
            {
                "fieldname": "old_property_id_1",
                "fieldtype": "Data",
                "label": "Old Property ID",
                "read_only": 1,
                "default": cur_frm.doc.old_property_id
            },
            {
                "fieldname": "column_break_nlmc",
                "fieldtype": "Column Break"
            },
            {
                "fieldname": "fathershusband_name_in_english",
                "fieldtype": "Data",
                "label": "Father Name",
                "read_only": 1,
                "depends_on": "eval:doc.fathershusband_name_in_english",
                "default": cur_frm.doc.fathershusband_name_in_english
            },                
            {  "fieldname": "aadhar_number",
                "fieldtype": "Data",
                "label": "Aadhar Number",
                "read_only": 1,
                "default": cur_frm.doc.aadhaar_number
            },
            {
                "fieldname": "old_door_to_door_id_1",
                "fieldtype": "Data",
                "label": "Old Door to Door ID",
                "read_only": 1,
                "default": cur_frm.doc.old_door_to_door_id
            },           
            {
                "fieldname": "column_break_nlmc",
                "fieldtype": "Column Break"
            },     
            {
                "fieldname": "mobile_number",
                "fieldtype": "Data",
                "label": "Mobile Number",
                "read_only": 1,
                "default": cur_frm.doc.mobile_number
            },                
            {
                "fieldname": "property_id_1",
                "fieldtype": "Data",
                "label": "Property ID",
                "read_only": 1,
                "default": cur_frm.doc.property_id
            },   
            {
                "fieldname": "column_break_nlmc",
                "fieldtype": "Column Break"
            },
            {
                "fieldname": "email_id",
                "fieldtype": "Data",
                "label": "Email Id",
                "read_only": 1,
                "default": cur_frm.doc.email_id
            },        
            {
                "fieldname": "start_date",
                "fieldtype": "Date",
                "label": "Connection Start Date",
                "read_only": 1,
                "default": cur_frm.doc.start_date

            },   
            {
                "fieldname": "connection_address_section",
                "fieldtype": "Section Break",
                "label": "Connection Address",

            },
            {
                "fieldname": "house_number_in_english",
                "fieldtype": "Data",
                "label": "House Number",
                "read_only": 1,
                "default": cur_frm.doc.house_number_in_english
            },
            {
                "fieldname": "localityin_english",
                "fieldtype": "Data",
                "label": "Locality",
                "read_only": 1,
                "default": cur_frm.doc.localityin_english
            },
            {
                "fieldname": "column_break_nlmc",
                "fieldtype": "Column Break"
            },
            {
                "fieldname": "ward",
                "fieldtype": "Data",
                "label": "Ward",
                "read_only": 1,
                "default": cur_frm.doc.ward
            },
            {
                "fieldname": "city",
                "fieldtype": "Data",
                "label": "City",
                "read_only": 1,
                "default": cur_frm.doc.city
            },
            {
                "fieldname": "column_break_nlmc",
                "fieldtype": "Column Break"
            },
            {
                "fieldname": "zone",
                "fieldtype": "Data",
                "label": "Zone",
                "read_only": 1,
                "default":cur_frm.doc.zone

            },
            {
                "fieldname": "postal_code",
                "fieldtype": "Data",
                "label": "Postal Code",
                "read_only": 1,
                "default": cur_frm.doc.postal_code
            },
            {
                "fieldname": "column_break_nlmc",
                "fieldtype": "Column Break"
            },
            {
                "fieldname": "colony",
                "fieldtype": "Link",
                "label": "Colony",
                "read_only": 1,
                "options":"Colony",
                "default": cur_frm.doc.colony
            },
            {
                "fieldname": "correspondence_address_section",
                "fieldtype": "Section Break",
                "label": "Correspondence Address",
                "depends_on": "eval:doc.ulb != '0152'",
                },
            {
                "fieldname": "corresondence_house_no",
                "fieldtype": "Data",
                "label": "House Number",
                "read_only": 1,
                "default": cur_frm.doc.corresondence_house_no
            },
            {
                "fieldname": "corresondence_locality",
                "fieldtype": "Data",
                "label": "Locality",
                "read_only": 1,
                "default": cur_frm.doc.corresondence_locality
            },
            {
                "fieldname": "column_break_nlmc",
                "fieldtype": "Column Break"
            },
            {
                "fieldname": "corresondence_ward",
                "fieldtype": "Data",
                "label": "Ward",
                "read_only": 1,
                "default": cur_frm.doc.corresondence_ward
            },
            {
                "fieldname": "corresondence_city",
                "fieldtype": "Data",
                "label": "City",
                "read_only": 1,
                "default": cur_frm.doc.corresondence_city
            },
            {
                "fieldname": "column_break_nlmc",
                "fieldtype": "Column Break"
            },
            {
                "fieldname": "corresondence_zone",
                "fieldtype": "Data",
                "label": "Zone",
                "read_only": 1,
                "default": cur_frm.doc.corresondence_zone

            },
            {
                "fieldname": "corresondence_postal_code",
                "fieldtype": "Data",
                "label": "Postal Code",
                "read_only": 1,
                "default": cur_frm.doc.corresondence_postal_code
            },
            {
                "fieldname": "column_break_nlmc",
                "fieldtype": "Column Break"
            },
            {
                "fieldname": "corresondence_colony",
                "fieldtype": "Link",
                "label": "Colony",
                "options":"Colony",
                "read_only": 1,
                "default": cur_frm.doc.corresondence_colony
            },
            {
            "fieldname": "connection_details",
            "fieldtype": "Section Break",
            "label": "Connection Details"
            },
            {
                "fieldname": "property_type",
                "fieldtype": "Data",
                "label": "Property Type",
                "read_only": 1,
                "default": cur_frm.doc.property_type
                },
                {
                    "fieldname": "column_break_nlmc",
                    "fieldtype": "Column Break"
                },
                {
                "fieldname": "rate_type",
                "fieldtype": "Data",
                "label": "Rate Type",
                "read_only": 1,
                "default": cur_frm.doc.rate_type
                },

                {
                    "fieldname": "column_break_nlmc",
                    "fieldtype": "Column Break"
                },

                {
                    "fieldname": "rate_zone",
                    "fieldtype": "Data",
                    "label": "Rate Zone",
                    "read_only": 1,
                    "default": cur_frm.doc.rate_zone
                },

        
                {
                    "fieldname": "column_break_nlmc",
                    "fieldtype": "Column Break"
                },
                {
                    "fieldname": "usage_factor",
                    "fieldtype": "Data",
                    "label": "Usage Factor",
                    "read_only": 1,
                    "default": cur_frm.doc.usage_factor_text
                },
                ...(cur_frm.doc.is_quantity_ulb ? [{
                    "fieldname": "indore_or_quantity_rate_type",
                    "fieldtype": "Data",
                    "label": "Indore or Quantity Rate Type",
                    "read_only": 1,
                    "default": cur_frm.doc.indore_or_quantity_rate_type
                }] : []),
                
                // Start new row for bulk fields
                {
                    "fieldname": "column_break_nlmc",
                    "fieldtype": "Column Break"
                },
                {
                    "fieldname": "column_break_nlmc",
                    "fieldtype": "Column Break"
                },
                ...(cur_frm.doc.bulk_property_type === 1 && (cur_frm.doc.alternate_mobile || cur_frm.doc.firm_name || cur_frm.doc.property_owner_name) ? [{
                    "fieldname": "bulk_connection_section",
                    "fieldtype": "Section Break",
                    "label": "Bulk Connection Details"
                }] : []),
                
                // Bulk fields with proper spacing
                ...(cur_frm.doc.bulk_property_type === 1 && cur_frm.doc.alternate_mobile ? [{
                    "fieldname": "alternate_mobile",
                    "fieldtype": "Data",
                    "label": "Alternate Mobile",
                    "read_only": 1,
                    "default": cur_frm.doc.alternate_mobile
                }] : []),
                ...(cur_frm.doc.bulk_property_type === 1 && cur_frm.doc.alternate_mobile && (cur_frm.doc.firm_name || cur_frm.doc.property_owner_name) ? [{
                    "fieldname": "column_break_nlmc",
                    "fieldtype": "Column Break"
                }] : []),
                ...(cur_frm.doc.bulk_property_type === 1 && cur_frm.doc.firm_name ? [{
                    "fieldname": "firm_name",
                    "fieldtype": "Data",
                    "label": "Organization Name",
                    "read_only": 1,
                    "default": cur_frm.doc.firm_name
                }] : []),
                ...(cur_frm.doc.bulk_property_type === 1 && cur_frm.doc.firm_name && cur_frm.doc.property_owner_name ? [{
                    "fieldname": "column_break_nlmc",
                    "fieldtype": "Column Break"
                }] : []),
                ...(cur_frm.doc.bulk_property_type === 1 && cur_frm.doc.property_owner_name ? [{
                    "fieldname": "property_owner_name",
                    "fieldtype": "Data",
                    "label": "Property Owner Name",
                    "read_only": 1,
                    "default": cur_frm.doc.property_owner_name
                }] : []),

                {
                    "fieldname": "household_details_section",
                    "fieldtype": "Section Break",
                    "label": "Household Details",
                    "hidden": 1,
                },

                {
                    "fieldname": "no_of_household",
                    "fieldtype": "Data",
                    "label": "No. of Household",
                    "read_only": 1,
                    "default": cur_frm.doc.no_of_household
                },
                {
                    "fieldname": "new_table_section",
                    "fieldtype": "Section Break",
                },
                // {
                //     "fieldname": "html_table",
                //     "fieldtype": "HTML",
                //     "label": "Additional Documents Table",
                //     "reqd": 0,
                //     "options": `
                //         <div style="width: 100%; border: 1px solid #ccc; border-radius: 10px; overflow: hidden; background-color: #EEF2FF;">
                //             <table style="width: 100%; border-collapse: collapse; background-color: #EEF2FF;">
                //                 <thead>
                //                     <tr>
                //                         <th style="padding: 8px; text-align: center;">Property Type</th>
                //                         <th style="padding: 8px; text-align: center;">Rate Zone</th>
                //                         <th style="padding: 8px; text-align: center;">Usage Factor</th>
                //                     </tr>
                //                 </thead>
                //                 <tbody>
                //                     <tr style="background-color: white;">
                //                         <td style="padding: 8px; text-align: center;">{{ cur_frm.doc.property_type_name }}</td>
                //                         <td style="padding: 8px; text-align: center;">{{cur_frm.doc.rate_zone}}</td>
                //                         <td style="padding: 8px; text-align: center;">{{cur_frm.doc.usage_factor_text}}</td>
                //                     </tr>
                //                 </tbody>
                //             </table>
                //         </div>
                //     `
                // },
                {
                    "fieldname": "attachment_tab",
                    "fieldtype": "Section Break",
                    "label": "Attachment",
                    "description": "<div style=\"color: red; font-weight: bold; font-size: 12px;\">Supported Formats: .jpg, .png, .svg, .pdf | Max File Size: 10MB</div>"
                },
                {
                    "fieldname": "attachment",
                    "fieldtype": "Attach",
                    "label": "Agreement",
                    "reqd": 1,
                    "default":cur_frm.doc.attachment
                },
                {
                    "fieldname": "column_break_nlmc",
                    "fieldtype": "Column Break"
                },
                {
                    "fieldname": "other_attachment",
                    "fieldtype": "Attach",
                    "label": "Other Document",
                    "reqd": 0,
                    "default":cur_frm.doc.other_attachment
                },
                {
                    "fieldname": "t_and_c_tab",
                    "fieldtype": "Section Break"
                },
                {
                    "default": "0", 
                    "fieldname": "t_and_c",
                    "fieldtype": "Check",
                    "label": "I agree to all the <a href='#' onclick=\"show_terms_and_conditions(); return false;\" style='color: #164897; text-decoration: underline;'>terms and conditions</a> of e-Nagarpalika."
                }
            ],
        size: 'extra-large',
        primary_action_label: 'Submit',
        primary_action() {
            if (!d.get_value('t_and_c')) {
                frappe.msgprint({
                    title: __('Terms and Conditions'),
                    message: __('Please agree to the terms and conditions before submitting.'),
                    indicator: 'red'
                });
                return;
            }
        
            const validate_property = () => {
                if (!frm.doc.property_id) {
                    return Promise.resolve(); // no validation needed
                }
        
                return frm.call({
                    method: "validate_property_id",
                    doc: frm.doc,
                    freeze: true,
                    freeze_message: __("Validating Property ID...")
                });
            };
        
            validate_property()
                .then(() => {
                    return frm.save();
                })
                .then(() => {
                    return frm.call({
                        method: "save_connection_details",
                        doc: frm.doc,
                        freeze: true,
                        freeze_message: __("Creating New D2D Connection...")
                    });
                })
                .then(r => {
                    if (r.message) {
                        frm.events.create_demand(frm, r.message);
        
                        show_success_message(
                            __('Success'),
                            __(`
                                <div style="text-align: center;">
                                    <p>${__('Door To Door Application Created Successfully')}</p>
                                    <div style="font-size: 1.2rem; font-weight: bold;">
                                        ${__('Door To Door ID: ')}${r.message}
                                    </div>
                                    <p>${__('Please Save this ID for future reference!')}</p>
                                </div>
                            `),
                            'Ok',
                            function () {
                                frappe.set_route('/app/door-to-door');
                            }
                        );
                    }
                    d.hide();
                })
                .catch(() => {
                    // frappe.throw will automatically show error
                    // nothing will be saved
                });
            // d.hide();
            
        }
    });
    
    // Function to show terms and conditions in a dialog
    window.show_terms_and_conditions = function() {
        let terms_dialog = new frappe.ui.Dialog({
            title: __('Door to Door Solid Waste Collection - Terms and Conditions'),
            size: 'large',
            fields: [
                {
                    fieldtype: "HTML",
                    fieldname: "terms_content",
                    options: `
                        <div style="height: 400px; overflow-y: auto; padding: 15px; border: 1px solid #ddd; border-radius: 5px; line-height: 1.5;">
                            <h3 style="text-align: center; margin-bottom: 20px;">Door to Door Solid Waste Collection (Terms and Conditions)</h3>
                            <p>I hereby declare that the information I have provided for availing the door-to-door solid waste management
                            service is true and correct to the best of my knowledge and belief. I agree to abide by the rules, regulations, and
                            instructions issued by the Municipal Corporation/Authority from time-to-time regard to the use and operation
                            of the service. I understand that providing false or misleading information may lead to cancellation of the
                            service and may invoke legal or punitive action.</p>
                            
                            <h4 style="margin-top: 15px;">Terms and Conditions:</h4>
                            
                            <p><strong>1. Eligibility:</strong><br>
                            I confirm that I am eligible to avail the door-to-door solid waste collection service as per the criteria
                            established by the Municipal Corporation/Authority.</p>
                            
                            <p><strong>2. Service Usage:</strong><br>
                            The door-to-door collection service is intended solely for the collection of household or commercial
                            waste generated at my premises. I shall not use the service for disposing of hazardous, industrial, or
                            unauthorized waste materials.</p>
                            
                            <p><strong>3. Waste Segregation:</strong><br>
                            I agree to segregate the solid waste (biodegradable/recyclable/ non-recyclable) and place it in
                            designated containers or bags before the scheduled collection time as per the guidelines provided by
                            the Municipal Corporation.</p>
                            
                            <p><strong>4. Fee Payment:</strong><br>
                            I agree to pay the applicable service fees or charges for the door-to-door waste collection as
                            prescribed by the Municipal Corporation/Authority. I understand that failure to pay may result in
                            suspension or termination of the service.</p>
                            
                            <p><strong>5. Service Suspension or Termination:</strong><br>
                            The Municipal Corporation reserves the right to suspend or terminate the service in cases of misuse,
                            non-payment of fees, improper waste disposal, or violation of the terms and conditions.</p>
                            
                            <p><strong>6. Inspection Rights:</strong><br>
                            Authorized officials from the Municipal Corporation/Authority may inspect the waste materials at any
                            reasonable time to ensure compliance with the waste management rules.</p>
                            
                            <p><strong>7. Changes to Terms:</strong><br>
                            The Municipal Corporation/Authority reserves the right to amend or update these Terms and
                            Conditions as necessary. Notice of such changes will be provided via appropriate communication
                            channels, and continued use of the service shall constitute acceptance of the revised terms.</p>
                            
                            <p><strong>8. Acceptance:</strong><br>
                            I confirm that I accept these Terms and Conditions freely, without any coercion or undue influence,
                            and agree to comply fully with all provisions set forth herein.</p>
                        </div>
                    `
                }
            ],
            primary_action_label: __('Close'),
            primary_action: function() {
                terms_dialog.hide();
            }
        });
        terms_dialog.show();
    };

    d.show();
    d.fields_dict.attachment.df.read_only = 1; 
    d.fields_dict.attachment.refresh();
}
});

function updateCityAndPostalCodeReadOnlyState(frm) {
    if (!frm.doc.colony || frm.doc.colony == "Others") {
        frm.set_df_property('city', 'read_only', 0);
        frm.set_df_property('postal_code', 'read_only', 0);
    } else {
        frm.set_df_property('city', 'read_only', 1);
        frm.set_df_property('postal_code', 'read_only', 1); 
    }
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
function validate_mandatory_fields(frm) {
    
    if (frm.doc.is_quantity_ulb == 1)
        {
            frm.set_df_property('usage_factor', 'reqd', false);
        } 
        else 
            {
            frm.set_df_property('usage_factor', 'reqd', false);
            }
}

function update_filter(frm){
    frm.set_query('property_type', function() {
        return {
            query: "door_to_door.controllers.queries.get_connection_type_filter",
            filters: {
                ulb: frm.doc.ulb,
            }
        };
    });
}

// tradeIdDialog
function tradeIdDialog(frm) {
    $(document).on('click', '#trade-button', function () {
        fetchTradeDataDialog(frm);
    });
}

function fetchTradeDataDialog(frm) {
    if (!frm.doc.ulb) {
        frappe.throw(__('Please Select ULB first'))
    }
    const dialog = new frappe.ui.Dialog({
        title: __('Enter Trade ID'),
        static: true,
        fields: [
            {
                label: __('Trade ID'),
                fieldname: 'trade_intgration_id',
                fieldtype: 'Data',
                reqd: 1,
                onchange: function () {
                    dialog.fields_dict.msgbtn.$wrapper.empty();
                }
            },
            {
                fieldname: 'msgbtn',
                fieldtype: 'HTML'
            },
            {
                label: __('OTP'),
                fieldname: 'otp',
                fieldtype: 'Data',
                hidden: 1
            },
            {
                fieldname: 'error_message',
                fieldtype: 'HTML',
                options: '',
                hidden: 1
            }
        ],
        primary_action_label: __('Submit'),
        primary_action: async function (values) {
            const submitBtn = dialog.get_primary_btn();
            submitBtn.prop("disabled", true);
            dialog.set_message(__('Connecting With Trade License Data....'));
            if (!dialog.fields_dict.otp.df.hidden) {
                await verifyOtpForTrade(frm, values.otp, values.trade_intgration_id, frm.doc.mobile_number, dialog, add_flag = true, "Trade Data Sync successfully!");
            } else {
                frappe.call({
                    method: "validate_trade_id_with_ulb",
                    doc: frm.doc,
                    args: {
                        trade_id: values.trade_intgration_id
                    },
                    callback: function (r) {
                        if (r.message) {
                            requestOtpForTrade(frm, submitBtn, values.trade_intgration_id, dialog, "Trade Data Sync successfully!")
                        } else {
                            frappe.msgprint({
                                title: __('Faild'),
                                message: __('Invalid Tradumber for the entered ULB. Please correct and try again!'),
                                indicator: 'red'
                            });
                        }
                    }
                });
            }
            dialog.clear_message();
            
        },
        secondary_action_label: __("Discard"),
        secondary_action: function () {
            dialog.hide();
        }
    });
    dialog.show();
}

function propertyIdDialog(frm) {
    $(document).on('click', '#property-button', function () {
        updatepropertyTradeDetailsDialog(frm);
    });
}

function updatepropertyTradeDetailsDialog(frm) {
    if (!frm.doc.ulb) {
        frappe.throw(__('Please Select ULB first'))
    }
    const dialog = new frappe.ui.Dialog({
        title: __('Enter Property ID'),
        static: true,
        fields: [
            {
                label: __('Property ID'),
                fieldname: 'propert_intgration_id',
                fieldtype: 'Data',
                reqd: 1,
                onchange: function () {
                    dialog.fields_dict.msgbtn.$wrapper.empty();
                }
            },
            {
                fieldname: 'msgbtn',
                fieldtype: 'HTML'
            },
            {
                label: __('OTP'),
                fieldname: 'otp',
                fieldtype: 'Data',
                hidden: 1
            },
            {
                fieldname: 'error_message',
                fieldtype: 'HTML',
                options: '',
                hidden: 1
            }
        ],
        primary_action_label: __('Submit'),
        primary_action: async function (values) {
            const submitBtn = dialog.get_primary_btn();
            submitBtn.prop("disabled", true);
            dialog.set_message(__('Connecting With Property Data....'));
            if (!dialog.fields_dict.otp.df.hidden) {
                await verifyOtpForProperty(frm, values.otp, values.propert_intgration_id, frm.doc.mobile_number, dialog, add_flag = true, "D2D Property Data Sync successfully!");
            } else {
                frappe.call({
                    method: "validate_property_id_with_ulb",
                    doc: frm.doc,
                    args: {
                        property_id: values.propert_intgration_id
                    },
                    callback: function (response) {
                        if (response.message) {
                            requestOtpForproperty(frm, submitBtn, values.propert_intgration_id, dialog, "D2D Property Data Sync successfully!")
                        } else {
                            frappe.msgprint({
                                title: __('Faild'),
                                message: __('Invalid Property ID for the entered ULB. Please correct and try again!'),
                                indicator: 'red'
                            });
                        }
                    }
                });

            }
            dialog.clear_message();

        },
        secondary_action_label: __("Discard"),
        secondary_action: function () {
            dialog.hide();
        }
    });
    dialog.show();
}


async function verifyOtpForTrade(frm, otp, trade_id, mobile_no, dialog, add_flag = false, purpose) {
    frappe.call({
        method: 'enp_integration.controllers.otp.validate_otp',
        args: {
            purpose: purpose,
            otp: otp,
            mobile: mobile_no
        },
        callback: function (r) {
            if (r.message) {
                if (add_flag == true && trade_id) {
                    frm.call({
                        method: "set_door_to_door_connection_value_from_trade",
                        doc: frm.doc,
                        args: {
                            trade_id: trade_id
                        },
                        callback: function (r) {
                            if (r.message.status === 'Success') {
                                frappe.msgprint({
                                    title: __('Success'),
                                    message: __('Trade License Data Sync successfully!'),
                                    indicator: 'green'
                                });
                                dialog.hide();
                                frm.refresh_fields()
                            }
                            else {
                                frappe.msgprint({
                                    title: __('Faild'),
                                    message: __('Property Data Not Sync successfully!'),
                                    indicator: 'red'
                                });
                                dialog.hide();
                            }


                            const fieldsToCheck = [
                                'applicant_name_in_english', 'mobile_number', 'fathershusband_name_in_english', 'email_id',
                                'ward', 'zone', 'colony', 'house_number_in_english', 'localityin_english',
                                'postal_code', 'applicant_relationship',
                                'property_id'
                            ];

                            fieldsToCheck.forEach(field => {
                                const isEmpty = !frm.doc[field];
                                frm.set_df_property(field, 'read_only', !isEmpty);
                                frm.refresh_field(field);
                            });
                        }
                    })
                }
                dialog.hide();
            } else {
                dialog.fields_dict.error_message.$wrapper.html(`<div class="alert alert-danger" role="alert">Invalid OTP, please try again.</div>`);
                dialog.fields_dict.error_message.df.hidden = 0;
                dialog.fields_dict.error_message.refresh();
            }
        }
    });
}

async function verifyOtpForProperty(frm, otp, propert_id, mobile_no, dialog, add_flag = false, purpose) {
    frappe.call({
        method: 'enp_integration.controllers.otp.validate_otp',
        args: {
            purpose: purpose,
            otp: otp,
            mobile: mobile_no
        },
        callback: function (r) {
            if (r.message) {
                if (add_flag == true && propert_id) {
                    frappe.call({
                        method: "set_door_to_door_connection_value_from_property",
                        doc: frm.doc,
                        args: {
                            property_id: propert_id
                        },
                        callback: function (r) {
                            if (r.message.status === 'Success') {
                                frappe.msgprint({
                                    title: __('Success'),
                                    message: __('Property Data Sync successfully!'),
                                    indicator: 'green'
                                });
                                dialog.hide();
                                frm.refresh_fields()
                            }

                            else {
                                frappe.msgprint({
                                    title: __('Faild'),
                                    message: __('Property Data Not Sync successfully!'),
                                    indicator: 'red'
                                });
                                dialog.hide();
                            }

                            const fieldsToCheck = [
                                'applicant_name_in_english', 'mobile_number', 'fathershusband_name_in_english', 'email_id',
                                'ward', 'zone', 'colony', 'house_number_in_english', 'localityin_english',
                                'postal_code', 'applicant_relationship',
                                'property_id'
                            ];

                            fieldsToCheck.forEach(field => {
                                const isEmpty = !frm.doc[field];
                                frm.set_df_property(field, 'read_only', !isEmpty);
                                frm.refresh_field(field);
                            });
                        }
                    })
                }
                dialog.hide();
            } else {
                dialog.fields_dict.error_message.$wrapper.html(`<div class="alert alert-danger" role="alert">Invalid OTP, please try again.</div>`);
                dialog.fields_dict.error_message.df.hidden = 0;
                dialog.fields_dict.error_message.refresh();
            }
        }
    });
}
async function requestOtpForTrade(frm, submitBtn,trade_id, dialog, purpose) {
    frappe.call({
        method: 'door_to_door.utils.common.trade_owner_mobile_number',
        args: {
            trade_id: trade_id,
        },
        callback: function (r) {
            if (r.message) {
                let mobile_no = r.message
                frappe.call({
                    method: 'enp_integration.controllers.otp.generate_otp',
                    args: {
                        purpose: purpose,
                        mobile: mobile_no
                    },
                    callback: function (r) {
                        if (r.message) {
                            frm.set_value("mobile_number", mobile_no)
                            submitBtn.prop("disabled", false);
                            if (r.message) {
                                frappe.show_alert({ message: r.message, indicator: "green" }, 10);
                                dialog.fields_dict.msgbtn.$wrapper.empty();
                                dialog.fields_dict.otp.df.hidden = 0;
                                dialog.fields_dict.otp.df.reqd = 1;
                                dialog.fields_dict.trade_intgration_id.df.read_only = 1;
                                dialog.fields_dict.otp.refresh();
                                dialog.fields_dict.trade_intgration_id.refresh();
                                dialog.fields_dict.error_message.$wrapper.empty(); // Clear any error messages
                                dialog.fields_dict.error_message.df.hidden = 1;
                                dialog.fields_dict.error_message.refresh();
                            } else {
                                dialog.fields_dict.msgbtn.$wrapper.empty();
                                dialog.fields_dict.msgbtn.$wrapper.html(`<div class="alert alert-danger" role="alert">${r.message.msg}</div>`);
                                dialog.fields_dict.otp.df.hidden = 1;
                                dialog.fields_dict.otp.refresh();
                                dialog.fields_dict.trade_intgration_id.refresh();
                            }
                        }
                    }
                });
            }
        }
    });
}

async function requestOtpForproperty(frm, submitBtn,property_id, dialog, purpose) {
    frappe.call({
        method: 'property_owner_mobile_number',
        doc: frm.doc,
        args: {
            property_id: property_id,
        },
        callback: function (r) {
            if (r.message) {
                let mobile_no = r.message
                frappe.call({
                    method: 'enp_integration.controllers.otp.generate_otp',
                    args: {
                        purpose: purpose,
                        mobile: mobile_no
                    },
                    callback: function (r) {
                        frm.set_value("mobile_number", mobile_no)
                        submitBtn.prop("disabled", false);
                        if (r.message) {
                            frappe.show_alert({ message: r.message, indicator: "green" }, 10);
                            dialog.fields_dict.msgbtn.$wrapper.empty();
                            dialog.fields_dict.otp.df.hidden = 0;
                            dialog.fields_dict.otp.df.reqd = 1;
                            dialog.fields_dict.propert_intgration_id.df.read_only = 1;
                            dialog.fields_dict.otp.refresh();
                            dialog.fields_dict.propert_intgration_id.refresh();
                            dialog.fields_dict.error_message.$wrapper.empty(); // Clear any error messages
                            dialog.fields_dict.error_message.df.hidden = 1;
                            dialog.fields_dict.error_message.refresh();
                        } else {
                            dialog.fields_dict.msgbtn.$wrapper.empty();
                            dialog.fields_dict.msgbtn.$wrapper.html(`<div class="alert alert-danger" role="alert">${r.message.msg}</div>`);
                            dialog.fields_dict.otp.df.hidden = 1;
                            dialog.fields_dict.otp.refresh();
                            dialog.fields_dict.propert_intgration_id.refresh();
                        }
                    }
                });
            }
            else {
                frappe.throw(__("Owner Mobile Number Not Found"))
            }
        }
    });
}