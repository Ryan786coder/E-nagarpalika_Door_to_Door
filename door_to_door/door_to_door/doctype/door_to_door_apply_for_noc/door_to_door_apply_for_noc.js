frappe.ui.form.on("Door to Door Apply for NOC", {
    refresh(frm) {
        frm.disable_save();
        updateCashDeskButtonVisibility(frm);
        updateTermsAndConditionsVisibility(frm);
    },
    
    onload(frm) {
        frappe.call({
            method: 'door_to_door.door_to_door.doctype.door_to_door_apply_for_noc.door_to_door_apply_for_noc.get_user_roles',
            args: {},
            callback: function(response) {
                const roles = response.message;
            }
        });
        
        var door_to_door_id = "";
        
        if (frm.doc.door_to_door_id){
            door_to_door_id = frm.doc.door_to_door_id;
        }
        
        frappe.call({
            method: "door_to_door.door_to_door.doctype.door_to_door_apply_for_noc.door_to_door_apply_for_noc.get_demand_master_data",
            args: {
                d2d_id: door_to_door_id,
            },
            callback: function(r) {
                if (r.message) {
                    updateCashDeskButtonVisibility(frm);
                    updateTermsAndConditionsVisibility(frm);
                }
            }
        });
        
        frappe.call({
            method: "door_to_door.door_to_door.doctype.door_to_door_apply_for_noc.door_to_door_apply_for_noc.applicant_details",
            args: {
                door_to_door_id: door_to_door_id,
            },
            callback: function(r) {
                if (!r.message || !r.message[0]) {
                    frappe.msgprint({
                        title: __('No Data Found'),
                        message: __('No applicant details found for the given Door To Door ID.'),
                        indicator: 'red'
                    });
                    return;
                }
        
                function set_field_value(fieldname, value) {
                    frm.set_value(fieldname, value || __(' '));
                }
                
                set_field_value('ulb1', r.message[0].address_details.ulb_code);
                set_field_value('door_to_door_id', r.message[0].d2d_id);
                set_field_value('old_door_to_door_id_1', r.message[0].old_door_to_door_id);
                set_field_value('property_id_1', r.message[0].property_id);
                set_field_value('old_property_id_1', r.message[0].old_property_id);
                set_field_value('consumer_name', r.message[0].details_of_applicant.owner_name);
                set_field_value('ward1', r.message[0].address_details.connection_address.ward);
                set_field_value('zone1', r.message[0].address_details.connection_address.zone);
                set_field_value('colony1', r.message[0].address_details.connection_address.colony);
                set_field_value('address1', r.message[0].address_details.connection_address.house_number);
                set_field_value('property_type', r.message[0].property_type);
                set_field_value('connection_type', r.message[0].connection_type);
                set_field_value('email_id', r.message[0].details_of_applicant.email);
                set_field_value('samagra_id_1', maskSensitiveData(r.message[0]['samagra_id']));
                set_field_value('mobile_number_1', r.message[0].details_of_applicant.mobile);
                set_field_value('aadhar_number', maskSensitiveData(r.message[0].details_of_applicant.aadhar_no));
                set_field_value('usage_factor', r.message[0].usage_factor);
                set_field_value('total_dues', r.message[1]?.total_amount || 0);  // Set to 0 if null/undefined
                
                updateCashDeskButtonVisibility(frm);
                updateTermsAndConditionsVisibility(frm);
                frm.docfield.tab.set_active('details_of_applicant_tab');
            }
        });
    },
    
    cash: function(frm) {
        if (frm.doc.cash) {
            frm.set_value('cheque', 0);
            frm.set_value('pos', 0);
            frm.set_value('upi', 0);
            handlePaymentMethodChange(frm, 'cash');
        }
    },
    
    pos: function(frm) {
        if (frm.doc.pos) {
            frm.set_value('cash', 0);
            frm.set_value('cheque', 0);
            frm.set_value('upi', 0);
            handlePaymentMethodChange(frm, 'pos');
        }
    },
    
    upi: function(frm) {
        if (frm.doc.upi) {
            frm.set_value('cash', 0);
            frm.set_value('cheque', 0);
            frm.set_value('pos', 0);
            handlePaymentMethodChange(frm, 'upi');
        }   
    },
    
    total_dues: function(frm) {
            // Ensure total_dues is always a number, defaulting to 0 if null/undefined
            if (frm.doc.total_dues === null || frm.doc.total_dues === undefined || isNaN(frm.doc.total_dues)) {
                frm.set_value('total_dues', 0);
            }
            updateCashDeskButtonVisibility(frm);
            updateTermsAndConditionsVisibility(frm);
        },
    
    t_and_c: function(frm) {
        if (frm.doc.t_and_c) {
            showTermsAndConditionsDialog(frm);
        } else {
            const previewButton = document.getElementById('preview-button');
            if (previewButton) {
                previewButton.style.display = 'none';
            }
        }
    }
});

function updateTermsAndConditionsVisibility(frm) {
    const totalDues = Number(frm.doc.total_dues) || 0;
    if (totalDues > 0) {   
        frm.set_df_property('t_and_c', 'hidden', 1);
        frm.set_value('t_and_c', 0);
        
        // Hide preview button
        const previewButton = document.getElementById('preview-button');
        if (previewButton) {
            previewButton.style.display = 'none';
        }
    } else {
        // Show T&C checkbox if no dues
        frm.set_df_property('t_and_c', 'hidden', 0);
    }
}

function updateCashDeskButtonVisibility(frm) {
    // Find or create container next to total_dues field
    let duesFieldWrapper = document.querySelector('[data-fieldname="total_dues"] .control-input-wrapper');
    let cashDeskButton = document.getElementById('cash-desk-button');
    
    if (!duesFieldWrapper) return;
    
    const totalDues = Number(frm.doc.total_dues) || 0;
    if (totalDues > 0) {
        if (!cashDeskButton) {
            cashDeskButton = document.createElement('button');
            cashDeskButton.id = 'cash-desk-button';
            cashDeskButton.className = 'btn btn-secondary btn-sm';
            cashDeskButton.textContent = 'Pay Now';
            $(cashDeskButton).css({
                'width': '100px',
                'height': '30px',
                'margin-left': '10px',
                'position': 'absolute',
                'right': '15px'
            });
            cashDeskButton.onclick = function() {
                redirectToCashDesk(frm);
            };
            
            // Insert button next to the total_dues field
            duesFieldWrapper.appendChild(cashDeskButton);
        }
        cashDeskButton.style.display = 'inline-block';
    } else if (cashDeskButton) {
        cashDeskButton.style.display = 'none';
    }
    
    // Handle preview button separately
    let previewButton = document.getElementById('preview-button');
    if (!previewButton) {
        let buttonContainer = document.getElementById('custom-button-container');
        if (!buttonContainer) {
            buttonContainer = document.createElement('div');
            buttonContainer.id = 'custom-button-container';
            buttonContainer.style.display = 'flex';
            buttonContainer.style.gap = '10px';
            buttonContainer.style.position = 'absolute';
            buttonContainer.style.right = '0px';
            buttonContainer.style.top = '0px';
            
            const checkboxGroup = document.querySelector('.form-group[data-fieldname="t_and_c"]');
            if (checkboxGroup) {
                checkboxGroup.after(buttonContainer);
            } else {
                const formLayout = document.querySelector('.form-layout');
                if (formLayout) {
                    formLayout.appendChild(buttonContainer);
                }
            }
        }
        
        previewButton = document.createElement('button');
        previewButton.id = 'preview-button';
        previewButton.className = 'btn btn-primary btn-md';
        previewButton.textContent = 'Preview';
        $(previewButton).css({
            'width': '140px',
            'height': '40px'
        });
        previewButton.onclick = function() {
            preview_button(frm);
        };
        buttonContainer.appendChild(previewButton);
    }
    previewButton.style.display = (frm.doc.t_and_c && totalDues <= 0) ? 'block' : 'none';
}

function showTermsAndConditionsDialog(frm) {
    let dialog = new frappe.ui.Dialog({
        title: __('Door to Door Solid Waste Collection - Terms and Conditions'),
        fields: [
            {
                fieldname: 'terms_content',
                fieldtype: 'HTML',
                options: `
                    <div style="height: 400px; overflow-y: auto; border: 1px solid #ddd; padding: 15px; margin-bottom: 20px; line-height: 1.6;">
                        <p style="font-weight: bold;">I hereby declare that the information I have provided for availing the door-to-door solid waste management service is true and correct to the best of my knowledge and belief. I agree to abide by the rules, regulations, and instructions issued by the Municipal Corporation/Authority from time-to-time regard to the use and operation of the service. I understand that providing false or misleading information may lead to cancellation of the service and may invoke legal or punitive action.</p>
                        
                        <h4>Terms and Conditions:</h4>
                        
                        <p style="font-weight: bold;">1. Eligibility:</p>
                        <p>I confirm that I am eligible to avail the door-to-door solid waste collection service as per the criteria established by the Municipal Corporation/Authority.</p>
                        
                        <p style="font-weight: bold;">2. Service Usage:</p>
                        <p>The door-to-door collection service is intended solely for the collection of household or commercial waste generated at my premises. I shall not use the service for disposing of hazardous, industrial, or unauthorized waste materials.</p>
                        
                        <p style="font-weight: bold;">3. Waste Segregation:</p>
                        <p>I agree to segregate the solid waste (biodegradable/recyclable/non-recyclable) and place it in designated containers or bags before the scheduled collection time as per the guidelines provided by the Municipal Corporation.</p>
                        
                        <p style="font-weight: bold;">4. Fee Payment:</p>
                        <p>I agree to pay the applicable service fees or charges for the door-to-door waste collection as prescribed by the Municipal Corporation/Authority. I understand that failure to pay may result in suspension or termination of the service.</p>
                        
                        <p style="font-weight: bold;">5. Service Suspension or Termination:</p>
                        <p>The Municipal Corporation reserves the right to suspend or terminate the service in cases of misuse, non-payment of fees, improper waste disposal, or violation of the terms and conditions.</p>
                        
                        <p style="font-weight: bold;">6. Inspection Rights:</p>
                        <p>Authorized officials from the Municipal Corporation/Authority may inspect the waste materials at any reasonable time to ensure compliance with the waste management rules.</p>
                        
                        <p style="font-weight: bold;">7. Changes to Terms:</p>
                        <p>The Municipal Corporation/Authority reserves the right to amend or update these Terms and Conditions as necessary. Notice of such changes will be provided via appropriate communication channels, and continued use of the service shall constitute acceptance of the revised terms.</p>
                        
                        <p style="font-weight: bold;">8. Acceptance:</p>
                        <p>I confirm that I accept these Terms and Conditions freely, without any coercion or undue influence, and agree to comply fully with all provisions set forth herein.</p>
                    </div>
                `
            }
        ],
        primary_action_label: __('Accept'),
        secondary_action_label: __('Decline'),
        primary_action: function() {
            frm.set_value('t_and_c', 1);
            
            const previewButton = document.getElementById('preview-button');
            if (previewButton) {
                previewButton.style.display = 'block';
            }
            
            dialog.hide();
        },
        secondary_action: function() {
            frm.set_value('t_and_c', 0);
            
            const previewButton = document.getElementById('preview-button');
            if (previewButton) {
                previewButton.style.display = 'none';
            }
            
            dialog.hide();
        }
    });
    
    dialog.$wrapper.css({
        'width': '700px',
        'max-width': '90vw',
        'top': '50%',
        'left': '50%',
        'transform': 'translate(-50%, -50%)',
        'position': 'fixed'
    });
    
    dialog.$wrapper.find('.modal-body').css({
        'padding': '20px'
    });
    
    dialog.on_page_show = function() {
        this.$wrapper.css({
            'top': '50%',
            'left': '50%',
            'transform': 'translate(-50%, -50%)'
        });
    };
    
    dialog.show();
}

function preview_button(frm) {  

    let payment_methods_selected = frm.doc.cash || frm.doc.cheque || frm.doc.upi || frm.doc.pos;
    if (!payment_methods_selected && frm.doc.total_dues>0) {
        frappe.msgprint({
            title: __('Payment Type'),
            message: __('Please select at least one payment method (Cash, Cheque, UPI, or POS).'),
            indicator: 'red'
        });  
        return;
    }
    let d = new frappe.ui.Dialog({
        title: 'PREVIEW',
        fields: [
            {
                "fieldname": "ulb1",
                "fieldtype": "Data",
                "label": "ULB Code",
                "read_only": 1,
                "default": cur_frm.doc.ulb1
            },
            {
                "fieldname": "old_property_id_1",
                "fieldtype": "Data",
                "label": "Old Property ID",
                "read_only": 1,
                "default": cur_frm.doc.old_property_id_1
            },
            {
                "fieldname": "colony1",
                "fieldtype": "Data",
                "label": "Colony",
                "read_only": 1,
                "default": cur_frm.doc.colony1
            },
            {
                "fieldname": "usage_factor",
                "fieldtype": "Data",
                "label": "Usage Factor",
                "read_only": 1,
                "default": cur_frm.doc.usage_factor
            },
            {
                "fieldname": "aadhar_number" ,
                "fieldtype": "Data",
                "label": "Aadhar Number",
                "read_only": 1,
                "default": cur_frm.doc.aadhar_number
            },
            {
                "fieldname": "column_break_nlmc",
                "fieldtype": "Column Break"
            },
            {
                "fieldname": "door_to_door_id",
                "fieldtype": "Data",
                "label": "Door to Door ID",
                "read_only": 1,
                "default": cur_frm.doc.door_to_door_id
            },
            {
                "fieldname": "consumer_name",
                "fieldtype": "Data",
                "label": "Consumer Name",
                "read_only": 1,
                "default": cur_frm.doc.consumer_name
            },
            {
                "fieldname": "address1",
                "fieldtype": "Data",
                "label": "Address",
                "read_only": 1,
                "default": cur_frm.doc.address1
            },
            {
                "fieldname": "email_id",
                "fieldtype": "Data",
                "label": "Email ID",
                "read_only": 1,
                "default": cur_frm.doc.email_id
            },
            {
                "fieldname": "column_break_nlmc",
                "fieldtype": "Column Break"
            },
            {
                "fieldname": "old_door_to_door_id_1",
                "fieldtype": "Data",
                "label": "Old Door to Door ID",
                "read_only": 1,
                "default": cur_frm.doc.old_door_to_door_id_1
            },
            {
                "fieldname": "ward1",
                "fieldtype": "Data",
                "label": "Ward",
                "read_only": 1,
                "default": cur_frm.doc.ward1
            },
            {
                "fieldname": "property_type",
                "fieldtype": "Data",
                "label": "Property Type",
                "read_only": 1,
                "default": cur_frm.doc.property_type
            },
            {
                "fieldname": "samagra_id_1",
                "fieldtype": "Data",
                "label": "Samagra ID",
                "read_only": 1,
                "default": cur_frm.doc.samagra_id_1
            },
            {
                "fieldname": "column_break_nlmc",
                "fieldtype": "Column Break"
            },
            {
                "fieldname": "property_id_1",
                "fieldtype": "Data",
                "label": "Property ID",
                "read_only": 1,
                "default": cur_frm.doc.property_id_1
            },
            {
                "fieldname": "zone1",
                "fieldtype": "Data",
                "label": "Zone",
                "read_only": 1,
                "default": cur_frm.doc.zone1
            },
            {
                "fieldname": "connection_type",
                "fieldtype": "Data",
                "label": "Connection Type",
                "read_only": 1,
                "default": cur_frm.doc.connection_type
            },
            {
                "fieldname": "mobile_number_1",
                "fieldtype": "Data",
                "label": "Mobile Number",
                "read_only": 1,
                "default": cur_frm.doc.mobile_number_1
            },
            {
                "fieldname": "dues_details_section",
                "fieldtype": "Section Break",
                "label": "Dues Details"
            },
           {
                "fieldname": "total_dues",
                "fieldtype": "Data",
                "label": "Total Dues",
                "read_only": 1,
                "default": format_currency(cur_frm.doc.total_dues || 0, null, 2)  // Format as currency with 2 decimals
            },
            {
                "fieldname": "column_break_dxpj",
                "fieldtype": "Column Break"
            },
            {
                "fieldname": "attachments_section",
                "fieldtype": "Section Break",
                "label": "Attachment"
            },
            {
                "fieldname": "attach_recipts",
                "fieldtype": "Attach",
                "label": "Attachment",
                "default": cur_frm.doc.attach_recipts
            },
            {
                "fieldname": "column_break_5dfa",
                "fieldtype": "Column Break"
            },
            {
                "fieldname": "description",
                "fieldtype": "Data",
                "label": "Description",
                "default": cur_frm.doc.description
            },
            {
                "fieldname": "section_break_sqvq",
                "fieldtype": "Section Break"
            },
        ],
        size: 'extra-large', 
        primary_action_label: 'Submit',
        primary_action() {
            confirmPaymentAndCreateNOC(frm);
            d.hide();  
        }
    });
    d.show();
}

function redirectToCashDesk(frm) {
    let dialog = new frappe.ui.Dialog({
        title: __('Payment Confirmation'),
        fields: [{
            fieldname: 'confirmation_message',
            fieldtype: 'HTML',
            options: `
                <div style="text-align: center; font-size: 16px; margin-bottom: 20px;">
                    Would you like to proceed to Cash Desk?
                </div>
            `
        }],
        primary_action_label: __('Proceed'),
        secondary_action_label: __('Cancel'),
        primary_action: function() {
            if (frm.doc.door_to_door_id) {
            frappe.model.with_doctype('Cash Desk', function() {
                const doc = frappe.model.get_new_doc('Cash Desk');
                doc.d2d_id = frm.doc.door_to_door_id;
                doc.from_noc = 1;
                frappe.set_route('Form', 'Cash Desk', doc.name);
            });
            } else {
                frappe.msgprint("No Door to Door ID found");
            }
            dialog.hide();
        },
        secondary_action: function() {
            dialog.hide();
        }
    });

    // Fix for close button (X)
    dialog.get_close_btn().on('click', function() {
        dialog.hide();
    });

    dialog.show();
}

function confirmPaymentAndCreateNOC(frm) {
    let dialog = new frappe.ui.Dialog({
        fields: [{
            fieldname: 'confirmation_message',
            fieldtype: 'HTML',
            options: `
                <div style="text-align: center; font-size: 21px;color: var(--primary); margin-bottom: 20px;">
                   Do you wish to Submit the Application for NOC?
                </div>
            `
        }]
    });

    const customButtonsHTML = `
        <div style="display: flex; justify-content: center; gap: 20px; margin-top: 20px;">
            <button class="btn btn-secondary btn-no" style="width: 177px; height: 40px;">No</button>
            <button class="btn btn-primary btn-yes" style="width: 177px; height: 40px;">Yes</button>
        </div>
    `;
    dialog.$wrapper.find('.modal-body').append(customButtonsHTML);

    dialog.$wrapper.find('.btn-no').on('click', () => {
        dialog.hide();
    });

    dialog.$wrapper.find('.btn-yes').on('click', () => {
        dialog.hide();
        let noc_number;
        const totalDues = Number(frm.doc.total_dues) || 0;
        frm.call("submit_form")
            .then((r) => {
                if (r.message) {
                    noc_number = r.message.name; 
                }
                if (totalDues > 0) {
                    return frappe.call({
                        method: "door_to_door.door_to_door.doctype.door_to_door_apply_for_noc.door_to_door_apply_for_noc.save_payment_entry",
                        args: { 
                            doc: {
                                ...frm.doc,
                                noc_number: noc_number
                            }
                        }
                    }).then((paymentResponse) => {
                        handlePaymentResponse(paymentResponse, noc_number, frm);
                    });
                } else {
                    handlePaymentResponse(null, noc_number, frm);
                    return Promise.resolve(); 
                }
            })
            .catch((error) => {
                console.error("Error during submission:", error);
                frappe.msgprint({
                    title: __('Error'),
                    message: __('An error occurred during submission. Please try again.'),
                    indicator: 'red'
                });
            });
    });

    dialog.show();
}

function handlePaymentResponse(paymentResponse, noc_number, frm) {
    const totalDues = Number(frm.doc.total_dues) || 0;
    
    if (totalDues > 0) {
        // Code for when there are duesdues
        if (paymentResponse && paymentResponse.message) {
            let successDialog = new frappe.ui.Dialog({
                fields: [{
                    fieldname: 'success_message',
                    fieldtype: 'HTML',
                    options: `
                        <div style="text-align: center; font-size: 21px; margin-bottom: 20px; color: var(--primary);">
                            NOC Application Created Successfully!<br>
                            Your NOC Number is: ${noc_number}<br><br>
                            Payment Successful!<br>
                            Download payment receipt.
                        </div>
                        <div style="display: flex; justify-content: center; gap: 20px; margin-top: 20px;">
                            <button class="btn btn-primary" id="download-receipt-eng" style="width: 177px; height: 40px;">Receipt in English</button>
                            <button class="btn btn-primary" id="download-receipt-hindi" style="width: 177px; height: 40px;">Receipt in Hindi</button>
                        </div>
                        <div style="display: flex; justify-content: center; margin-top: 20px;">
                            <button class="btn btn-secondary" id="go-home" style="width: 177px; height: 40px;">Go to Home</button>
                        </div>
                    `
                }]
            });

            successDialog.get_close_btn().hide();

            successDialog.$wrapper.css({
                width: '600px',
                height: '450px',
                borderRadius: '16px',
                position: 'fixed',
                top: '50%',
                left: '50%',
                transform: 'translate(-50%, -50%)',
                overflow: 'hidden'
            });

            successDialog.$wrapper.find('.modal-body').css({
                padding: '30px',
                display: 'flex',
                flexDirection: 'column',
                justifyContent: 'center'
            });

            successDialog.show();

            setTimeout(() => {
                successDialog.$wrapper.find('#download-receipt-eng').on('click', function() {
                    generate_receipt(frm, 'en',noc_number);
                });

                successDialog.$wrapper.find('#download-receipt-hindi').on('click', function() {
                    generate_receipt(frm, 'hi',noc_number);
                });

                successDialog.$wrapper.find('#go-home').on('click', function() {
                    window.location.href = "/app/door-to-door";
                });
            }, 100);
        }
        } else {
            let goHomeDialog = new frappe.ui.Dialog({
                fields: [{
                    fieldname: 'go_home_message',
                    fieldtype: 'HTML',
                    options: `
                        <div style="text-align: center; font-size: 21px; margin-bottom: 20px; color: var(--primary);">
                            NOC Application Created Successfully!<br>
                            Your NOC Number is: ${noc_number}<br><br>
                        </div>
                        <div style="display: flex; justify-content: center; margin-top: 20px;">
                            <button class="btn btn-secondary" id="go-home" style="width: 177px; height: 40px;">Go to Home</button>
                        </div>
                    `
                }]
            });

            goHomeDialog.get_close_btn().hide();

            goHomeDialog.$wrapper.css({
                width: '600px',
                height: '300px',
                borderRadius: '16px',
                position: 'fixed',
                top: '50%',
                left: '50%',
                transform: 'translate(-50%, -50%)',
                overflow: 'hidden'
            });

            goHomeDialog.$wrapper.find('.modal-body').css({
                padding: '30px',
                display: 'flex',
                flexDirection: 'column',
                justifyContent: 'center'
            });

            goHomeDialog.show();

            goHomeDialog.$wrapper.find('#go-home').on('click', function() {
                window.location.href = "/app/door-to-door";
            });

    }
}

frappe.ui.form.on('Door to Door Apply for NOC', {
    attach_recipts: function(frm) {
        frm.disable_save(); 
    }
});

function generate_receipt(frm, lang, noc_number, door_to_door_id) {
    frappe.call({
        method: "door_to_door.door_to_door.doctype.door_to_door_apply_for_noc.door_to_door_apply_for_noc.download_documents",
        args: {
            doc: frm.doc,
            lang: lang || null,
            noc_number: noc_number,
            door_to_door_id: frm.doc.door_to_door_id
        },
        callback: function(response) {
            if (response && response.message) {
                const content = response.message; 

                const printSettings = {
                    orientation: 'Portrait', 
                    report_name: `${noc_number}_Payment-Receipt.pdf`,
                };
                frappe.render_pdf(content, printSettings);
            } else {
                frappe.msgprint(__('Failed to generate receipt.'));
            }
        },
        error: function(error) {
            console.error("Error calling server method:", error);
            frappe.msgprint(__('Error generating receipt.'));
        }
    });
}

function handlePaymentMethodChange(frm, method) {
    const paymentMethods = ['cash', 'cheque', 'pos', 'upi'];
    paymentMethods.forEach(pm => {
        if (pm.toLowerCase() !== method.toLowerCase()) {
            frm.set_value(pm, 0);
        }
    });
    
    if (frm.doc[method.toLowerCase()]) {
        frappe.call({
            method: "door_to_door.door_to_door.doctype.cash_desk.cash_desk.get_tax_code",
            args: {
                uld_name1: frm.doc.ulb1,
                payment_method: method  
            },
            freeze: true,
            callback: function(response) {
                
                if (response.message && response.message.length > 0) {
                    const taxCode = response.message[0];
                    frm.set_value('tax_code', taxCode.tax_code);
                    frm.set_value('tax_name', taxCode.tax_code_description);
                }
            }
        });
    }
}

function cash_desk_day_closed(frm){
    frappe.call({
        method: "door_to_door.utils.common.is_day_closed",
        args: {
            ulb: frm.doc.ulb1,
        },
        callback: function(r) {
            if (r.message === 1)
                {
                    frappe.msgprint({
                        title: __('Warning'),
                        indicator: 'orange',
                        message: __('Day-end operations are completed. Please return on the next working day...')
                    });
                        frm.set_df_property('t_and_c', 'hidden', 1);
                }
            }
        })
    }

const maskSensitiveData = (value) => {
    if (!value) return '';
    const maskedLength = value.length - 4;
    return '*'.repeat(maskedLength) + value.slice(-4);
};