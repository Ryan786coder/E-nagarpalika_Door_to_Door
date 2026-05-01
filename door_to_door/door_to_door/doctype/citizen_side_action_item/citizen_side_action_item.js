frappe.ui.form.on("Citizen Side Action Item", {
    onload(frm) {
        frm.disable_save();

        // Set query for usage_factor dynamically
        frm.set_query('usage_factor', function() {
            return {
                query: "door_to_door.controllers.queries.get_usage_factor_filter",
                filters: {
                    ulb: frm.doc.ulb,
                    connection_type: frm.doc.property_type
                }
            };
        });
    },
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
        const filters = {};

        filters.ulb = frm.doc.ulb;
        filters.d2d_id = d2d_id;
        filters.fiscal_year = fiscal_year;
        filters.starting_month= month;
        filters.start_date=frm.doc.start_date;
        filters.property_type=frm.doc.property_type;
        filters.quantity_rate_type=frm.doc.quantity_rate_type;
        filters.rate=frm.doc.rate
        filters.reference_document_type=frm.doc.doctype
        filters.ref_no=frm.doc.name
        // if (frm.doc.is_quantity_ulb == 1){
        //     filters.calculation_based_on=frm.doc.calculation_based_on
        // }
        
        if (d2d_id){
            frappe.call({
                method: "door_to_door.door_to_door.doctype.d2d_demand_master.d2d_demand_master.generate_d2d_demand_entries",
                args: { filters: JSON.stringify(filters) },
                callback: function(r) {
                    // console.log("Create Demand by D2D Missing Connection:");
                }
            })
        }  
    },

    ulb(frm) {
        if (!frm.doc.ulb) return ;

        frappe.call({
            method: "door_to_door.door_to_door.doctype.citizen_side_action_item.citizen_side_action_item.ulb_quantity_rate_master",
            args: { ulb: frm.doc.ulb,
                property_type: frm.doc.property_type
             },
            callback: function(r) {
                if (r.message && Array.isArray(r.message[1])) {
                    r.message[1].forEach(fieldname => {
                        if (frm.fields_dict[fieldname]) {
                            frm.toggle_display(fieldname, true);
                        }
                    });
                }
            }
        });

        // Set property_type query
        frm.set_query('property_type', function() {
            return {
                query: "door_to_door.controllers.queries.get_connection_type_filter",
                filters: { ulb: frm.doc.ulb }
            };
        });
    },

    property_type(frm) {
        // Set queries for dependent fields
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
        toggle_usage_factor(frm);
    },

    refresh(frm) {
        if (!frm.doc.application_number) return;
        frm.disable_save();
        toggle_usage_factor(frm);
        frm.set_df_property("ulb", "read_only", 1);
        if (frm.doc.status === "Approved") {
            frm.set_df_property("property_type", "hidden", 0);
            frm.set_df_property("usage_factor", "hidden", 0);
            frm.set_df_property("property_type", "read_only", 1);
            frm.set_df_property("usage_factor", "read_only", 1);
        } else {
            frm.set_df_property("property_type", "read_only", 0);
            frm.set_df_property("usage_factor", "read_only", 0);
        }

        if (frm.fields_dict.preview_document) {
            const $btn = frm.fields_dict.preview_document.$wrapper.find('button, a, .btn');
            if ($btn.length) {
                $btn.css({
                    backgroundColor: "#007BFF", // Bright blue color
                    color: "white",
                    border: "2px solid #0056b3",
                    borderRadius: "8px",
                    fontWeight: "bold",
                    padding: "8px 16px",
                    fontSize: "14px",
                    boxShadow: "0 2px 6px rgba(0,0,0,0.2)",
                    transition: "0.3s"
                }).hover(
                    function() { $(this).css("opacity", "0.85"); },
                    function() { $(this).css("opacity", "1"); }
                );
            }

            frm.fields_dict.preview_document.$wrapper.off('click').on('click', function() {
                preview_d2d_attachment(frm);
            });
        }

        // Add Preview button for status not Approved/Rejected
        if (frm.doc.status !== "Approved" && frm.doc.status !== "Rejected") {
            let btn = frm.add_custom_button("Preview", () => {
                preview_d2d_application(frm);
            });

            $(btn).css({
                background: "linear-gradient(90deg, #007bff, #00a2ff)",
                color: "white",
                padding: "8px 18px",
                borderRadius: "8px",
                border: "none",
                fontSize: "14px",
                fontWeight: "600",
                boxShadow: "0 3px 6px rgba(0,0,0,0.2)",
                transition: "0.3s",
            }).hover(
                function () { $(this).css("opacity", "0.85"); },
                function () { $(this).css("opacity", "1"); }
            );
        }

    }
});

// Helper function to toggle usage_factor read-only
function toggle_usage_factor(frm) {
    if (frm.doc.property_type) {
        frm.set_df_property('usage_factor', 'read_only', 0); // editable
    } else {
        frm.set_df_property('usage_factor', 'read_only', 1); // read-only
    }
}


// Function to preview D2D attachments only
function preview_d2d_attachment(frm) {
    frappe.call({
        method: "frappe.client.get",
        args: {
            doctype: "D2D Create New Connection",
            name: frm.doc.application_number
        },
        callback: function(r) {
            if (!r.message) {
                frappe.msgprint(__('D2D Application not found'));
                return;
            }

            let d2d = r.message;
            let preview_html = `
                <div style="padding: 10px; font-size:14px;">
                    <h3>D2D Attachments Preview</h3>
                    <p><b>Attachment:</b> 
                        ${d2d.attachment ? `<a href="${d2d.attachment}" target="_blank">View File</a>` : "No file uploaded"}
                    </p>
                    <p><b>Other Document:</b> 
                        ${d2d.other_attachment ? `<a href="${d2d.other_attachment}" target="_blank">View File</a>` : "No file uploaded"}
                    </p>
                </div>
            `;

            let dialog = new frappe.ui.Dialog({
                title: 'Preview Document',
                fields: [{ fieldtype: 'HTML', fieldname: 'preview_html', options: preview_html }]
            });

            dialog.onhide = function() {
                if(frm.doc.ulb) {
                    frappe.ui.form.trigger("Citizen Side Action Item", "ulb", frm);
                }
                frm.refresh();
            }

            dialog.show();
        }
    });
}

// Function to preview full D2D application
function preview_d2d_application(frm) {
    frappe.call({
        method: "frappe.client.get",
        args: {
            doctype: "D2D Create New Connection",
            name: frm.doc.application_number
        },
        callback: function(r) {
            if (!r.message) {
                frappe.msgprint(__('D2D Application not found'));
                return;
            }

            let d2d = r.message;
            let preview_html = `
                <div style="padding: 10px; font-size:14px;">
                    <h3 style="margin-bottom:10px;">D2D Application Preview</h3>
                    <p><b>Application Number:</b> ${d2d.name}</p>
                    <p><b>ULB:</b> ${d2d.ulb || ""}</p>
                    <p><b>Applicant Name:</b> ${d2d.applicant_name_in_english || ""}</p>
                    <p><b>Father/Husband Name:</b> ${d2d.fathershusband_name_in_english || ""}</p>
                    <p><b>Relationship:</b> ${d2d.applicant_relationship || ""}</p>
                    <p><b>Samagra ID:</b> ${d2d.samagra_id || ""}</p>
                    <p><b>Aadhaar No:</b> ${d2d.aadhaar_number || ""}</p>
                    <p><b>Mobile:</b> ${d2d.mobile_number || ""}</p>
                    <p><b>Email:</b> ${d2d.email_id || ""}</p>
                    <hr/>
                    <p><b>Property ID:</b> ${d2d.property_id || ""}</p>
                    <p><b>Old Property ID:</b> ${d2d.old_property_id || ""}</p>
                    <p><b>House Number:</b> ${d2d.house_number_in_english || ""}</p>
                    <p><b>Locality:</b> ${d2d.localityin_english || ""}</p>
                    <p><b>Colony:</b> ${d2d.colony || ""}</p>
                    <p><b>Ward:</b> ${d2d.ward || ""}</p>
                    <p><b>Zone:</b> ${d2d.zone || ""}</p>
                    <p><b>City:</b> ${d2d.city || ""}</p>
                    <p><b>Postal Code:</b> ${d2d.postal_code || ""}</p>               
                    <p><b>No. of Households:</b> ${d2d.no_of_household || ""}</p>
                    <hr/>
                    ${frm.doc.property_type ? `<p><b>Property Type:</b> ${frm.doc.property_type || ""}</p>` : ""}
                    ${frm.doc.usage_factor_text ? `<p><b>Usage Factor:</b> ${frm.doc.usage_factor_text}</p>` : ""}
                    ${frm.doc.rate_type ? `<p><b>Rate Type:</b> ${frm.doc.rate_type}</p>` : ""}
                    ${frm.doc.rate_zone ? `<p><b>Rate Zone:</b> ${frm.doc.rate_zone}</p>` : ""}
                    ${frm.doc.rate ? `<p><b>Rate:</b> ${frm.doc.rate}</p>` : ""}
                    ${frm.doc.quantity_rate_type ? `<p><b>Quantity Rate Type:</b> ${frm.doc.quantity_rate_type}</p>` : ""}
                    ${frm.doc.calculation_based_on ? `<p><b>Calculation Based On:</b> ${frm.doc.calculation_based_on}</p>` : ""}

                    <hr/>
                    <p><b>Remark:</b> ${d2d.remark || ""}</p>
                    <p><b>Attachment:</b> 
                        ${d2d.attachment ? `<a href="${d2d.attachment}" target="_blank">View File</a>` : "No file uploaded"}
                    </p>
                </div>
            `;

            let dialog = new frappe.ui.Dialog({
                title: 'Preview - D2D Application',
                fields: [{ fieldtype: 'HTML', fieldname: 'preview_html', options: preview_html }],
                primary_action_label: 'Approve',
                primary_action: function() {
                    if (!frm.doc.usage_factor) {
                        frappe.msgprint(__('Please fill Usage Factor before proceeding'));
                        return;
                    }

                    handleCitizenAction(frm, "Approved", frm.doc.usage_factor);
                    dialog.hide();
                },
                secondary_action_label: 'Reject',
                secondary_action: function() {
                    handleCitizenAction(frm, "Rejected", frm.doc.usage_factor);
                    dialog.hide();
                }
            });

            dialog.footer.find('.btn-default[data-label="Reject"]')
                .removeClass('btn-default')
                .addClass('btn-danger');

            dialog.show();
            setTimeout(() => {
                dialog.$wrapper.find('.modal-footer .btn-primary').css({
                    backgroundColor: "#1e90ff",  // blue
                    color: "white",
                    borderRadius: "8px",
                    padding: "8px 20px",
                    fontSize: "14px",
                    fontWeight: "600",
                    border: "none"
                });

                dialog.$wrapper.find('.modal-footer .btn-secondary, .modal-footer .btn-default').css({
                    backgroundColor: "#ff4d4d", // red
                    color: "white",
                    borderRadius: "8px",
                    padding: "8px 20px",
                    fontSize: "14px",
                    fontWeight: "600",
                    border: "none"
                });
            }, 30);
        }
    });
}

async function handleCitizenAction(frm, newStatus, usage_factor = null) {
    try {
        frm.set_value("status", newStatus);
        frm.set_value("document_status", newStatus);
        frm.refresh_fields(["status", "document_status"]);

        await frm.save();
        
        const firstResponse = await new Promise((resolve, reject) => {
            frappe.call({
                method: "door_to_door.door_to_door.doctype.citizen_side_action_item.citizen_side_action_item.update_d2d_connection_fields",
                args: {
                    citizen_action_id: frm.doc.application_number,
                    usage_factor: usage_factor,
                    property_type: frm.doc.property_type,
                },
                freeze: true,
                freeze_message: __("Setting up values..."),
                callback: resolve,
                error: reject
            });
        });

        if (!firstResponse.message || !firstResponse.message.success) {
            throw new Error("Failed to set initial values");
        }
        const response = await new Promise((resolve, reject) => {
            frappe.call({
                method: "door_to_door.door_to_door.doctype.citizen_side_action_item.citizen_side_action_item.create_d2d",
                args: {
                    citizen_action_id: frm.doc.application_number,
                    new_status: newStatus,
                    usage_factor: usage_factor
                },
                freeze: true,
                freeze_message: __(newStatus === "Approved" ? "Processing Approval..." : "Processing Rejection..."),
                callback: resolve,
                error: reject
            });
        });

        if (response.message && response.message.success) {
            let new_connection = response.message.new_connection;
            let message = newStatus === "Approved" 
                ? "Application Approved Successfully!" 
                : "Application Rejected Successfully!";

            if (new_connection) {
                message += "\n\nD2D Connection ID: " + new_connection;
                frm.set_value("d2d_connection_id", new_connection);
                await frm.save();

                frm.events.create_demand(frm, new_connection);
            }

            frm.reload_doc();
            frappe.msgprint({title: newStatus,message: message,indicator: newStatus === "Approved" ? "green" : "red",
                primary_action: {
                    label: "OK",
                    action() {
                        frappe.set_route("/app/door-to-door");
                    }
                }
            });
        } else {
            let error_msg = response.message && response.message.message ? response.message.message : "Unknown error occurred";
            frappe.msgprint({ title: "Error", message: "Failed to " + newStatus.toLowerCase() + " application: " + error_msg, indicator: "red" });
        }
    } catch (error) {
        console.error("Error in handleCitizenAction:", error);
        frappe.msgprint({ title: "Error", message: "Failed to process application: " + error, indicator: "red" });
    }
}