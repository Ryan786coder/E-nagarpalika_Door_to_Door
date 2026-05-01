// Copyright (c) 2024, srit and contributors
// For license information, please see license.txt
 
let global_samgara_id = "";
let global_aadhar_number="";
frappe.ui.form.on("Cash Desk", {

    refresh: function (frm) {
        frm.page.set_title("Cash Desk")
        frm.disable_save();
        add_cashdesk_buttons(frm);
        validate_advance_amount(frm);
        if (!frm.doc.d2d_id) {
			frappe.throw(__("Registration ID not found."));
		}
   
        frm.page.set_indicator(__(""), "");
  
 
        if (frm.is_new()) {
            $(frm.fields_dict.bottom_buttons_section.wrapper).find('#download-receipt-eng').hide();
            $(frm.fields_dict.bottom_buttons_section.wrapper).find('#download-receipt-hindi').hide();
            if(frappe.session.user != "Administrator"){
                frm.set_value('katta_collection_user', frappe.session.user);
                frm.set_df_property('katta_collection_user', 'read_only', 1);
                frm.refresh_field('katta_collection_user');
            }
        }
        
        if (!frm.is_new()) {
            
            // $(frm.fields_dict.bottom_buttons_section.wrapper).find('#pay').hide();
            $(frm.fields_dict.bottom_buttons_section.wrapper).find('#download-receipt-eng').show();
            $(frm.fields_dict.bottom_buttons_section.wrapper).find('#download-receipt-hindi').show();
            frm.set_df_property('katta_collection_user', 'read_only', 1);
            frm.set_df_property('katta_no', 'read_only', 1);
            frm.set_df_property('katta_receipt_no', 'read_only', 1);
            frm.set_df_property('katta_receipt_date', 'read_only', 1);
            frm.set_df_property('fees_amount', 'read_only', 1);
            frm.set_df_property('arrear_fees', 'read_only', 1);
            frm.set_df_property('advance', 'read_only', 1);
            frm.set_df_property('cash', 'read_only', 1);
            frm.set_df_property('cheque', 'read_only', 1);
            frm.set_df_property('pos', 'read_only', 1);
            frm.set_df_property('upi', 'read_only', 1);
            frm.set_df_property('cdate', 'read_only', 1);
            frm.set_df_property('cnumber', 'read_only', 1);
            frm.set_df_property('account_holder_name', 'read_only', 1);
            frm.set_df_property('bank_name', 'read_only', 1);
            frm.set_df_property('pos_reference_number', 'read_only', 1);
            frm.set_df_property('bank_name_pos', 'read_only', 1);
            frm.set_df_property('transcation_date', 'read_only', 1);
            frm.set_df_property('last_4_digits_of_card', 'read_only', 1);
            frm.set_df_property('payment_id', 'read_only', 1);
            frm.set_df_property('payment_url', 'read_only', 1);
        }
 
        
        //   Apply the flexbox styles directly to the .control-input containerc
        $('.control-input')
        .filter(function() {
            // Ensure that this is the container for the update button
            return $(this).find('button[data-fieldname="update"]').length > 0;
        })
        .css({
            'display': 'flex',
            'justify-content': 'end',
            'margin-right': '40px'
        });
        $('.control-input').filter(function() {return $(this).find('button[data-fieldname="pay"]').length > 0;})
        .css({
            'display': 'flex',
            'justify-content': 'end',
            'margin-right': '40px'
        });
        if (frm.fields_dict.pay && frm.fields_dict.pay.$input) {
            frm.fields_dict.pay.$input
                .addClass('btn btn-primary btn-md')
                .removeClass('btn-xs btn-default')
                .css({
                    width: '150px',
                    height: '40px'
                });
        }
        if (frm.fields_dict.update && frm.fields_dict.update.$input) {
            frm.fields_dict.update.$input
                .addClass('btn btn-primary btn-md')
                .removeClass('btn-xs btn-default')
                .css({
                    width: '140px',
                    height: '30px'
                });
        }
        
        if (frm.fields_dict.update_email && frm.fields_dict.update_email.$input) {
            frm.fields_dict.update_email.$input
                .addClass('btn btn-primary btn-md')
                .removeClass('btn-xs btn-default')
                .css({
                    width: '140px',
                    height: '30px'
                });
        }

        frm.$wrapper.find('.help-box.small.text-muted')
            .removeClass('help-box small text-muted')
            .css({
                'color': '#0064DA',
                'font-size': '12px',
                'float':'right',
                'margin-right': '20px'
            });

        enp_integration.payment.upi_payment_confirmation(frm);
    },
    katta_posting: function(frm) {
        if (frm.doc.katta_posting && frappe.session.user != "Administrator") {
            frm.set_value('katta_collection_user', frappe.session.user);
            frm.refresh_field('katta_collection_user');
        }
    },
    katta_receipt_date: function(frm) {
        frm.call({
            method: "update_posting_date",
            doc: frm.doc,
            freeze: true,
            freeze_message: __("Updating posting date...")
        });
    },
    onload: function(frm) {
        frm.page.set_title("Cash Desk")
        var d2d_id = frm.doc.d2d_id || "";
        if (d2d_id  && frm.is_new()) {
            frm.call({
                method: "get_connection_details",
                doc: frm.doc,
                freeze: true,
                freeze_message: __("Loading Cashdesk"),
                callback: function(r) { 
                    if (r.message === true) {
                        frm.set_df_property('katta_posting_details_section', 'hidden', 0);
                    }
                }
            });
        }
    },
 
    cash: function(frm) {
        if (frm.doc.cash) {
            frm.set_value('cheque', 0);
            frm.set_value('pos', 0);
            frm.set_value('upi', 0);
            frm.set_value('other_payment_method', 0);
            // handlePaymentMethodChange(frm, 'cash');
        }
    },
 
    cheque: function(frm) {
        if (frm.doc.cheque) {
            frm.set_value('cash', 0);
            frm.set_value('pos', 0);
            frm.set_value('upi', 0);
            frm.set_value('other_payment_method', 0);
            // handlePaymentMethodChange(frm, 'cheque');
        }
    },
 
    pos: function(frm) {
        if (frm.doc.total_payable == 0 && frm.doc.pos !== 0) {
            frm.set_value('upi', 0);
            frappe.throw("Total payable amount should be greater than 0.");
        }
        if (frm.doc.pos) {
            frm.set_value('cash', 0);
            frm.set_value('cheque', 0);
            frm.set_value('upi', 0);
            frm.set_value('other_payment_method', 0);
            // handlePaymentMethodChange(frm, 'pos');
            // if (frm.doc.total_payable > 0) {
            //     enp_integration.system_pos.pos_popup(frm.doc.total_payable);
            // }
        }
    },
 
    upi: function(frm) {
        if (frm.doc.total_payable == 0 && frm.doc.upi !== 0) {
            frm.set_value('upi', 0);
            frappe.throw("Total payable amount should be greater than 0.");
        }
        if (frm.doc.upi) {
            frm.set_value('cash', 0);
            frm.set_value('cheque', 0);
            frm.set_value('pos', 0);
            frm.set_value('other_payment_method', 0);
            // handlePaymentMethodChange(frm, 'upi');

            if (frm.doc.total_payable > 0) {
                enp_integration.payment.upi_popup(frm.doc.mobile_number, frm.doc.total_payable)
            }
        }   
    },
     other_payment_method: function(frm) {
        if (frm.doc.other_payment_method) {
            frm.set_value('cash', 0);
            frm.set_value('cheque', 0);
            frm.set_value('upi', 0);
            frm.set_value('pos', 0);
            // handlePaymentMethodChange(frm, 'pos');
        }
    },

    cnumber: function(frm) {
        cheque_validation(frm);
    },

    account_holder_name: function(frm) {
        account_holder_name_validation(frm);
    },

    partial_payment: function(frm){

        frm.call({
            method: "door_to_door.door_to_door.doctype.cash_desk.cash_desk.set_partial_payment",
            args: { doc: frm.doc },
            freeze: true,
            freeze_message: __("Fetching modification data..."),
            callback: function(r){
                frm.set_value('advance',0);
                if(r.message == false){
                    frm.set_value('total_payable', 0);
                    frm.set_df_property('payment_received', 'read_only', 1);
                    frappe.msgprint(__('Partial Payment should not be greater than or equals to the Total Dues'));
                }
                else{
                    frm.set_value('advance',0);
                    frm.set_value('total_payable', frm.doc.total_current_dues);
                    frm.set_value('payment_received',0);
                }
                }
            })  
    },
    pay: function(frm){
        cash_desk_payment(frm)
    },

    advance: function(frm) {
        if (frm.doc.advance < 0) {
            frappe.msgprint(__('Advance amount cannot be negative.'));
            frm.set_value('advance', 0);
            return;
        }
        frm.call({
            method: "validate_round_off",
            args: { doc: frm.doc },
            doc: frm.doc,
        });
    },

    payment_received: function(frm){
        frm.call({
            method: "door_to_door.door_to_door.doctype.cash_desk.cash_desk.partial_payable_amount",
            args: { doc: frm.doc },
            freeze: true,
            freeze_message: __("Fetching modification data..."),
            callback: function(r){
                frm.set_value('total_payable', r.message)
                }
        })
    },

    update: function (frm) {
        frappe.prompt([
            {
                fieldname: "new_mobile",
                label: __("New Mobile Number"),
                fieldtype: "Data",
                reqd: 1,
                description: __("Enter a valid 10-digit mobile number")
            }
        ], function (values) {
            const mobileNumber = values.new_mobile.trim();
            const isValidMobile = /^[0-9]{10}$/.test(mobileNumber);
            
            if (!isValidMobile) {
                frappe.msgprint({
                    title: __("Invalid Mobile Number"),
                    message: __("Please enter a valid 10-digit mobile number."),
                    indicator: "red"
                });
                return;
            }
            
            const cleanMobile = mobileNumber.replace(/\D/g, '');
            
            if (cleanMobile.length !== 10 || cleanMobile.startsWith('0')) {
                frappe.msgprint({
                    title: __("Invalid Mobile Number"),
                    message: __("Please enter a valid 10-digit mobile number starting with 6-9."),
                    indicator: "red"
                });
                return;
            }
            
            const firstDigit = cleanMobile.charAt(0);
            if (!['6', '7', '8', '9'].includes(firstDigit)) {
                frappe.msgprint({
                    title: __("Invalid Mobile Number"),
                    message: __("Mobile number should start with 6, 7, 8, or 9."),
                    indicator: "red"
                });
                return;
            }

            frappe.call({
                method: "enp_integration.controllers.otp.generate_otp",
                args: {
                    purpose: "update_mobile_number",
                    mobile: cleanMobile,
                },
                freeze: true,
                freeze_message: __("Sending OTP..."),
                callback: function (r) {

                    if (!r.message) {
                        frappe.msgprint({
                            title: __("Error"),
                            message: __("Failed to send OTP"),
                            indicator: "red"
                        });
                        return;
                    }

                    frappe.prompt([
                        {
                            fieldname: "otp",
                            label: __("Enter OTP"),
                            fieldtype: "Data",
                            reqd: 1,
                            description: __("Enter the 6-digit OTP sent to your mobile")
                        }
                    ], function (otp_values) {
                        frappe.call({
                            method: "enp_integration.controllers.otp.validate_otp",
                            args: {
                                purpose: "update_mobile_number",
                                mobile: cleanMobile,
                                otp: otp_values.otp,
                                docname: frm.doc.name
                            },
                            freeze: true,
                            freeze_message: __("Verifying OTP..."),
                            callback: function (res) {
                                if (res.message === false) {
                                    frappe.msgprint({
                                        title: __("Error"),
                                        message: __("Invalid OTP"),
                                        indicator: "red"
                                    });
                                    return;
                                }

                                frappe.call({
                                    method: "door_to_door.door_to_door.doctype.cash_desk.cash_desk.update_the_mobile_no",
                                    args: {
                                        cash_desk_name: frm.doc.name,
                                        d2d_id: frm.doc.d2d_id,
                                        mobile: cleanMobile
                                    },
                                    freeze: true,
                                    callback: function (mes) {

                                        if (mes.message) {
                                            frm.set_value("mobile_number", cleanMobile);
                                            frm.refresh_field("mobile_number");

                                            frappe.msgprint({
                                                title: __("Success"),
                                                message: __("Mobile number updated successfully to {0}", [cleanMobile]),
                                                indicator: "green"
                                            });
                                        }
                                    }
                                });
                            }
                        });
                    });
                }
            });
        }, __("Update Mobile Number"));
    }
    ,
     get_payment_confirmation(frm){

        let successDialog = new frappe.ui.Dialog({
            fields: [
                {
                    fieldname: 'success_message',
                    fieldtype: 'HTML',
                    options: `
                        <div style="text-align: center; font-size: 21px; margin-bottom: 20px;  color: var(--primary);">
                            Payment Successful! Download payment receipt.
                        </div>
                        <div style="display: flex; justify-content: center; gap: 20px; margin-top: 20px;">
                            <button class="btn btn-primary" id="download-receipt-eng" style="width: 177px; height: 40px;">Receipt in English</button>
                            <button class="btn btn-primary" id="download-receipt-hindi" style="width: 177px; height: 40px;">Receipt in Hindi</button>
                        </div>
   
                    `
                }
            ]
        });
    
        successDialog.$wrapper.css({
            width: '409px',
            height: '288px',
            borderRadius: '16px',
            position: 'fixed',
            top: '19%',
            left: '50%',
            transform: 'translate(-50%, -50%)',
            overflow: 'hidden'
        });
    
        successDialog.$wrapper.find('.modal-header').hide();
        successDialog.show();
    
        successDialog.$wrapper.find('#download-receipt-eng').on('click', () => {
            generate_receipt(frm, 'en');
        });
    
        // Add functionality to download receipt in Hindi
        successDialog.$wrapper.find('#download-receipt-hindi').on('click', () => {
            generate_receipt(frm, 'hi');
        });
            // Close successDialog on outside click
        //     $(document).on('click', function closeSuccessDialog(e) {
        //     const $modalContent = successDialog.$wrapper.find('.modal-content');
        //     if (!$modalContent.is(e.target) && $modalContent.has(e.target).length === 0) {
        //         successDialog.hide();
        //         $(document).off('click', closeSuccessDialog);
        //     }
        // });
      
    }
    
});
function validate_advance_amount(frm){
    frm.fields_dict.advance.$input.on("input", function(e) {
        let value = $(this).val();
        
        // Allow only numbers and decimal
        value = value.replace(/[^0-9.]/g, '');

        // Prevent multiple decimals
        let parts = value.split('.');
        if (parts.length > 2) {
            value = parts[0] + '.' + parts[1];
        }

        $(this).val(value);
    });
}
function add_cashdesk_buttons(frm) {
    frm.$wrapper.find('.d2d-cashdesk-buttons').remove();
    const buttonConfig = [
        {
            class: 'month_wise_button-btn',
            text: 'Month Wise Ledger',
            onClick: () => hindi_english_dialog(frm, 'monthly')
        },
        {
            class: 'year_button-btn',
            text: 'Year Wise Ledger',
            onClick: () => hindi_english_dialog(frm, 'assessment_year')
        },
        {
            class: 'duplicate_button-btn',
            text: 'Duplicate Receipt',
            onClick: () => payment_receipt_dialog_dcd(frm)
        },
        {
            class: 'bill_button-btn_173',
            text: 'Bill 173',
            onClick: () => hindi_english_dialog(frm, '173')
        },
        {
            class: 'bill_button-btn_174',
            text: 'Bill 174',
            onClick: () => hindi_english_dialog(frm, '174')
        }
    ];

    const buttonsHtml = buttonConfig.map(({ class: btnClass, text }) => `
        <button type="button" class="btn ${btnClass}" 
                style="
                    display: flex;
                    align-items: center;
                    justify-content: center;
                    gap: 4px;
                    width: 160px;
                    padding: 6px;
                    height: 30px;
                    background-color: transparent;
                    color: darkblue;
                    border: 1px solid darkblue;
                    font-weight: 400;
                    font-size: 14px;
                    text-align: center;
                    white-space: nowrap;
                    transition: all 0.3s ease;
                "
                onmouseover="this.style.backgroundColor='#e6f0ff';" 
                onmouseout="this.style.backgroundColor='transparent';">
            <i class="fa fa-download" aria-hidden="true" style="font-size: 14px;"></i> ${text}
        </button>`).join('');

    frm.$wrapper.find('.form-tabs-list').append(`
        <div class="d2d-cashdesk-buttons" style="display: flex; justify-content: flex-end; gap: 10px; margin-left: auto;">
            ${buttonsHtml}
        </div>
    `);

    buttonConfig.forEach(({ class: btnClass, onClick }) => {
        frm.$wrapper.find(`.${btnClass}`).on('click', onClick);
    });
}

const maskSensitiveData = (value) => {
    if (!value) return ''; // Handle empty values
    const maskedLength = value.length - 4;
    return '*'.repeat(maskedLength) + value.slice(-4);
};
 
// function handlePaymentMethodChange(frm, method) {
//     const paymentMethods = ['cash', 'cheque', 'pos', 'upi'];
//     paymentMethods.forEach(pm => {
//         if (pm.toLowerCase() !== method.toLowerCase()) {
//             frm.set_value(pm, 0);
//         }
//     });
 
//     if (frm.doc[method.toLowerCase()]) {
//         frappe.call({
//             method: "door_to_door.door_to_door.doctype.cash_desk.cash_desk.get_tax_code",
//             args: {
//                 uld: frm.doc.uld,
//                 payment_method: method  
//             },
//             freeze: true,
//             callback: function(response) {
//                 if (response.message && response.message.length > 0) {
//                     const taxCode = response.message[0];
//                     frm.set_value('tax_code', taxCode.tax_code);
//                     frm.set_value('tax_name', taxCode.tax_code_description);
//                 }
//             }
//         });
//     }
// }





function hindi_english_dialog(frm, report_based_on) {
    let receipt_dialog = new frappe.ui.Dialog({
        title: __('Print Options'),
        static: true,
        fields: [
            {
                fieldtype: 'HTML',
                options: `
                     <div class="buttons_cm">
                        <button class="receipt_btn_cm" id="in-english-lang">${__('Print In English')}</button>
                        <button class="receipt_btn_cm" id="in-hindi-lang">${__('Print In Hindi')}</button>
                        <button class="receipt_btn_cm" id="cancel_btn">${__('Cancel')}</button>
                    </div>
                `
            }
        ]
    });

    let style = document.createElement('style');
    style.innerHTML = `
        .buttons_cm {
            position: sticky;
            bottom: 0;
            background: white;
            padding: 10px;
            display: flex;
            justify-content: center;
            gap: 10px;
        }
        
        .receipt_btn_cm {
            padding: 10px 20px;
            border: none;
            border-radius: 4px;
            background-color: #007bff;
            color: white;
            cursor: pointer;
        }
        
        .receipt_btn_cm:hover {
            background-color: #0056b3;
        }
    `;
    document.head.appendChild(style);
    receipt_dialog.$wrapper.find('#in-english-lang').on('click', function () {
        if (report_based_on ==='173' || report_based_on ==='174') {
            download_d2d_bill(frm, 'en', report_based_on)
            receipt_dialog.hide();
        } else if (report_based_on ==='monthly'){
            get_monthly_ledger(frm, 'en', report_based_on)
            receipt_dialog.hide();
        }else {
            get_ledger(frm, report_based_on  )
            receipt_dialog.hide();
        }
    });

    receipt_dialog.$wrapper.find('#in-hindi-lang').on('click', function () {
        if (report_based_on ==='173' || report_based_on ==='174') {
            download_d2d_bill(frm, 'hi', report_based_on);
            receipt_dialog.hide();
        } else if (report_based_on ==='monthly'){
            get_monthly_ledger(frm, 'hi', report_based_on)
            receipt_dialog.hide();
        }else {
            get_ledger(frm, report_based_on,'hi')
            receipt_dialog.hide();
        }
    });

    receipt_dialog.$wrapper.find('#cancel_btn').on('click', function () {
        receipt_dialog.hide()
    });

    receipt_dialog.show();
}



function payment_receipt_dialog_dcd(frm) {
    const d2d_id = frm.doc.d2d_id;
  
    // Validate the D2D ID
    if (!d2d_id) {
        frappe.msgprint(__('Please select a valid Door To Door ID'));
        return;
    }
  
    // Fetch data from Cash Desk, D2D Credit Master, and cashdesk_id mappings
    Promise.all([
        frappe.call({
            method: "frappe.client.get_list",
            args: {
                doctype: "Cash Desk",
                filters: { d2d_id: d2d_id, payment_status: 'Completed' },
                fields: ["name", "d2d_id", "posting_date", "total_payable"],
                order_by: "creation desc",
                limit_page_length: 20
            }
        }),
        frappe.call({
            method: "frappe.client.get_list",
            args: {
                doctype: "D2D Credit Master",
                filters: { d2did: d2d_id , delete_credit: 0, is_reverse : 0 },
                fields: ["name", "d2did", "posting_date", "amount", "cashdesk_id", "receipt_no","remark"],
                order_by: "creation desc",
                limit_page_length: 20
            }
        }),
        frappe.call({
            method: "frappe.client.get_list",
            args: {
                doctype: "D2D Credit Master",
                filters: { d2did: d2d_id, delete_credit: 0, is_reverse : 0},
                fields: ["cashdesk_id", "receipt_no","remark"],
                limit_page_length: 0 // Get all cashdesk_id references
            }
        })
    ]).then(([cashDeskResponse, collectionResponse, cashdeskMappingResponse]) => {
        const cashDeskData = cashDeskResponse.message || [];
        const collectionData = collectionResponse.message || [];
        const cashdeskMappings = cashdeskMappingResponse.message || [];
        
        // Create a Set of Cash Desk IDs that are referenced in D2D Credit Master
        const cashDeskIdsInCreditMaster = new Set(
            cashdeskMappings
                .filter(item => item.cashdesk_id)
                .map(item => item.cashdesk_id)
        );
        
        // Filter Cash Desk data to exclude records that exist in D2D Credit Master
        const uniqueCashDeskData = cashDeskData.filter(item => 
            !cashDeskIdsInCreditMaster.has(item.name)
        );
        
        // Combine unique Cash Desk data with D2D Credit Master data
        const combinedData = [...uniqueCashDeskData, ...collectionData];
  
        if (combinedData.length === 0) {
            frappe.msgprint(__('No transactions found for the selected Door To Door ID.'));
            return;
        }
  
        // Create the receipt dialog
        const receipt_dialog = new frappe.ui.Dialog({
            title: __('Door To Door Payment Receipt'),
            size: 'extra-large',
            fields: [
                { fieldtype: 'HTML', options: generate_receipt_html(combinedData) }
            ],
        });
  
        function get_selected_row() {
            return receipt_dialog.$wrapper.find('.select-row:checked');
        }
  
        // receipt_dialog.$wrapper.find('.receipt_via_whatsapp').on('click', function () {
        //   enp_integration.whatsapp.receipt_via_whatsapp("ULB ERP",cur_frm.doc.doctype, cur_frm.doc.name, cur_frm.doc.doctype)
        // });
        receipt_dialog.$wrapper.find('.download_english').on('click', function () {
            const selectedRow = get_selected_row();
            if (selectedRow.length === 0) {
                frappe.msgprint(__('Please select a transaction to download the receipt.'));
                return;
            }
            const receiptId = selectedRow.data('receipt-id');
            const isFromCashDesk = selectedRow.data('is-cashdesk');
            
            if (isFromCashDesk === true || isFromCashDesk === 'true') {
                // Use Cash Desk download method for records with cashdesk_id
                payment_receipt_dialog_cashdesk(receiptId, frm, 'en');
            } else {
                // Use the duplicate receipt method for other records
                payment_receipt_dialog_duplicate(receiptId, frm, 'en');
            }
            receipt_dialog.hide();
        });

        receipt_dialog.$wrapper.find('.download_hindi').on('click', function () {
            const selectedRow = get_selected_row();
            if (selectedRow.length === 0) {
                frappe.msgprint(__('Please select a transaction to download the receipt.'));
                return;
            }
            const receiptId = selectedRow.data('receipt-id');
            const isFromCashDesk = selectedRow.data('is-cashdesk');
            
            if (isFromCashDesk === true || isFromCashDesk === 'true') {
                // Use Cash Desk download method for records with cashdesk_id
                payment_receipt_dialog_cashdesk(receiptId, frm, 'hi');
            } else {
                // Use the duplicate receipt method for other records
                payment_receipt_dialog_duplicate(receiptId, frm, 'hi');
            }
            receipt_dialog.hide();
        });

  
        // receipt_dialog.$wrapper.find('.download_hindi').on('click', function () {
        //     handle_download(get_selected_row(), frm, 'Hindi Receipt', 'Portrait');
        // });
  
        receipt_dialog.$wrapper.find('.cancel').on('click', function () {
            receipt_dialog.hide();
        });
  
        receipt_dialog.show();
    }).catch(error => {
        frappe.msgprint(__('Failed to retrieve door to door transactions.')); 
    });
  }


  function generate_receipt_html(data) {
    const rows = data.map(item => {
        // Determine the receipt ID to display and the actual receipt ID for download
        let displayReceiptId = item.name;
        let downloadReceiptId = item.name;
        let isFromCashDesk = false;
        
        // If this is a D2D Credit Master record with cashdesk_id, show cashdesk_id and use it for download
        if (item.receipt_no && item.d2did) {
            displayReceiptId = item.receipt_no;
            downloadReceiptId = item.receipt_no;
            isFromCashDesk = true;
        }
        
        return `
            <tr>
                <td>
                    <input type="radio" class="select-row" name="transaction" 
                           data-receipt-id="${downloadReceiptId}" 
                           data-is-cashdesk="${isFromCashDesk}">
                </td>
                <td>${displayReceiptId}</td>
                <td>${item.d2did || item.d2d_id}</td>
                <td>${frappe.datetime.str_to_user(item.posting_date || item.date)}</td>
                <td>${item.total_payable || item.amount}</td>
                <td>${item.remark || ""}</td>
            </tr>
        `;
    }).join('');
  
    return `
        <div class="billing_container">
            <div class="table_container">
                <table>
                    <thead>
                        <tr>
                            <th>Select</th>
                            <th>Receipt ID</th>
                            <th>Door To Door ID</th>
                            <th>Date</th>
                            <th>Amount</th>
                            <th>Remark</th>
                        </tr>
                    </thead>
                    <tbody>${rows}</tbody>
                </table>
            </div>
            <div class="buttons">
            <button class="receipt_btn download_hindi">Download in Hindi</button>
                <button class="receipt_btn download_english">Download in English</button>
                <button class="receipt_btn cancel">Cancel</button>
            </div>
        </div>
        <style>
            .billing_container { width: 100%; max-width: 981px; background: white; padding: 20px; border-radius: 8px; box-shadow: 0 0 10px rgba(0, 0, 0, 0.1); }
            .table_container { max-height: 400px; overflow-y: auto; margin-bottom: 20px; }
            table { width: 100%; border-collapse: collapse; }
            table thead { position: sticky; top: 0; background-color: #e3f2fd; z-index: 1; }
            table th, table td { padding: 10px; text-align: left; border-bottom: 1px solid #ddd; }
            table th { background-color: #f5f5f5; }
            .buttons { display: flex; justify-content: flex-end; gap: 10px; margin-top: 10px; }
            .receipt_btn { padding: 10px 20px; border: none; border-radius: 4px; background-color: #007bff; color: white; cursor: pointer; }
            .receipt_btn:hover { background-color: #0056b3; }
            .modal-dialog {
                                max-width: 800px;
                                margin: 1.75rem auto;
                            }
        </style>
    `;
  }

function payment_receipt_dialog_duplicate(receiptId, frm, lang) {
    if (!receiptId) {
        frappe.msgprint(__("Receipt ID is missing! Cannot download the receipt."));
        return;
    }
    const payload = {
        receipt_id: receiptId,
        d2d_id: frm.doc.d2d_id,
        lang: lang || "en"
    };
    
    fetch(
        "/api/method/door_to_door.door_to_door.doctype.cash_desk.cash_desk.download_duplicate_receipt",
        {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                "X-Frappe-CSRF-Token": frappe.csrf_token,
            },
            body: JSON.stringify(payload),
        }
    )
    .then(response => {
        if (!response.ok) {
            throw new Error("PDF generation failed");
        }
        return response.blob();
    })
    .then(blob => {
        const link = document.createElement("a");
        link.href = URL.createObjectURL(blob);
        link.download = "duplicate_receipt.pdf";
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
    })
    .catch(() => {
        frappe.msgprint(__("Failed to generate the duplicate receipt PDF."));
    });
    
}

function payment_receipt_dialog_cashdesk(cashdeskId, frm, lang) {
    if (!cashdeskId) {
        frappe.msgprint(__("Cash Desk ID is missing! Cannot download the receipt."));
        return;
    }
    
    // Multiple or single
    const isMultiple = Array.isArray(cashdeskId);
    const receiptIds = isMultiple ? cashdeskId : [cashdeskId];
    
    // Freeze UI
    frappe.dom.freeze(
        isMultiple
            ? __('Preparing selected receipts...')
            : __('Preparing receipt PDF...')
    );
    
    const payload = {
        doc: {
            receipt_ids: receiptIds,
            d2d_id: frm.doc.d2d_id,
            is_multiple: isMultiple,
            duplicate: true
        },
        lang: lang
    };
    
    fetch(
        "/api/method/door_to_door.door_to_door.doctype.cash_desk.cash_desk.download_documents",
        {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                "X-Frappe-CSRF-Token": frappe.csrf_token
            },
            body: JSON.stringify(payload)
        }
    )
    .then(response => {
        if (!response.ok) {
            throw new Error("Failed to generate receipt(s)");
        }
    
        // Try to get filename from headers
        const disposition = response.headers.get("Content-Disposition");
        let filename = isMultiple ? "cashdesk_receipts.zip" : "cashdesk_receipt.pdf";
    
        if (disposition && disposition.includes("filename=")) {
            filename = disposition.split("filename=")[1].replace(/"/g, "");
        }
    
        return response.blob().then(blob => ({ blob, filename }));
    })
    .then(({ blob, filename }) => {
        const link = document.createElement("a");
        link.href = window.URL.createObjectURL(blob);
        link.download = filename;
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
    })
    .catch(err => {
        console.error(err);
        frappe.msgprint(__("Error while generating the receipt(s). Please try again."));
    })
    .finally(() => {
        frappe.dom.unfreeze();
    });
    
}


function download_d2d_bill(frm, lang, bill_format) {
    if (!frm.doc.d2d_id) {
        frappe.msgprint(__("D2D ID is missing! Cannot download the bill."));
        return;
    }
    
    frappe.dom.freeze(__('Preparing PDF export...'));
    
    const payload = {
        d2d_id: frm.doc.d2d_id,
        section: bill_format,
        lang: lang || "en",
        frm: frm.doc
    };
    
    fetch(
        "/api/method/door_to_door.door_to_door.doctype.cash_desk.cash_desk.download_d2d_bill_cashdesk",
        {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                "X-Frappe-CSRF-Token": frappe.csrf_token
            },
            body: JSON.stringify(payload)
        }
    )
    .then(response => {
        if (!response.ok) {
            throw new Error("Failed to generate D2D bill");
        }
    
        // Try extracting filename from response headers
        const disposition = response.headers.get("Content-Disposition");
        let filename = "d2d_bill.pdf";
    
        if (disposition && disposition.includes("filename=")) {
            filename = disposition.split("filename=")[1].replace(/"/g, "");
        }
    
        return response.blob().then(blob => ({ blob, filename }));
    })
    .then(({ blob, filename }) => {
        const link = document.createElement("a");
        link.href = window.URL.createObjectURL(blob);
        link.download = filename;
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
    })
    .catch(err => {
        console.error(err);
        frappe.msgprint(__("Error while generating the D2D bill PDF."));
    })
    .finally(() => {
        frappe.dom.unfreeze();
    });
    
}

function get_monthly_ledger(frm,lang,report_based_on) {
    if (!frm.doc.d2d_id) {
        frappe.msgprint(__("D2D ID is missing! Cannot download ledger."));
        return;
    }
    const data = {
        d2d_id: frm.doc.d2d_id,
        section: report_based_on,
        lang: lang
    };
    let url = "";
    url = "/api/method/door_to_door.utils.common.download_monthly_ledger";
    const param = { "d2d_id": frm.doc.d2d_id, "section": report_based_on, "lang": lang};
    fetchAndDownloadPDF(param, url, `monthly_ledger_${frm.doc.d2d_id}_${lang}`);
}

function fetchAndDownloadPDF(param, url, filename) {
    fetch(url, {
        method: "POST",
        headers: {
            "Content-Type": "application/json",
            "X-Frappe-CSRF-Token": frappe.csrf_token,
        },
        body: JSON.stringify(param),
    })
        .then(response => response.blob())
        .then(blob => {
            const link = document.createElement("a");
            link.href = window.URL.createObjectURL(blob);
            link.download = `${filename}.pdf`;
            link.click();
        })
        .catch(error => console.error(__("Error generating PDF:"), error));
}


 function get_ledger(frm, report_based_on, lang) {
        if (!frm.doc.d2d_id) {
            frappe.msgprint(__("D2D ID is missing! Cannot download ledger."));
            return;
        }
        if (!lang) { lang = "en" }
        const data = {
            d2d_id: frm.doc.d2d_id,
            section: report_based_on,
            lang: lang
        };

        fetch('/api/method/door_to_door.door_to_door.doctype.cash_desk.cash_desk.download_yearly_ledger', {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                "X-Frappe-CSRF-Token": frappe.csrf_token,
            },
            body: JSON.stringify(data),
        })
        .then(response => response.blob())
        .then(blob => {
            const link = document.createElement("a");
            link.href = URL.createObjectURL(blob);
            link.download = `${frm.doc.d2d_id}_Yearly_Ledger.pdf`;
            link.click();
        });
        
        
    }


function account_holder_name_validation(frm) {
    const original_account_holder_name = frm.doc.account_holder_name || '';
    
    // Remove non-alphabetic characters
    const cleaned_account_holder_name = original_account_holder_name.replace(/[^a-zA-Z]/g, '');

    if (cleaned_account_holder_name !== original_account_holder_name) {
        frappe.msgprint({
            title: __('Invalid Account Holder Name'),
            message: __('Account holder name must contain only alphabetic characters.'),
            indicator: 'red'
        });
    }

    frm.set_value('account_holder_name', cleaned_account_holder_name);
}

function cheque_validation(frm) {
    let cnumber = frm.doc.cnumber || '';

    // Remove special characters and keep only digits
    cnumber = cnumber.replace(/[^0-9]/g, '');

    frm.set_value('cnumber', cnumber);

    // Validate the length of the cheque number
    if (cnumber.length < 6) {
        frappe.msgprint({
            title: __('Invalid Cheque Number'),
            message: __('Cheque number must be 6 digits long.'),
            indicator: 'red'
        });
        return;
        
    }

    if (cnumber.length >= 8) {
        frappe.msgprint({
            title: __('Invalid Cheque Number'),
            message: __('Cheque number cannot be greater than 8 digits.'),
            indicator: 'red'
        });
       
        return; 
    }

    if (cnumber % 1 !== 0) {
        frappe.msgprint({
            title: __('Invalid Cheque Number'),
            message: __('Cheque number cannot be a decimal value.'),
            indicator: 'red'
        });
        frm.set_value('cnumber', '');
        return; 
    }
}


function cash_desk_payment(frm) {
 
    let payment_methods_selected = frm.doc.cash || frm.doc.cheque || frm.doc.upi || frm.doc.pos || frm.doc.other_payment_method;
    let amount_entered = frm.doc.total_payable > 0;
 
    
    // if (!frm.doc.remarks) {
    //     frappe.msgprint({
    //         title: __('Validation Error'),
    //         message: __('Remarks is mandatory. Please fill it before proceeding.'),
    //         indicator: 'red'
    //     });
    //     dialog.hide();
    //     return;
    // }
    
    if (!payment_methods_selected && !amount_entered) {
        frappe.msgprint({
            title: __('Validation Error'),
            message: __('Please select at least one payment method and enter amount'),
            indicator: 'red'
        });

        return;
    } else if (!payment_methods_selected) {
        frappe.msgprint({
            title: __('Validation Error'),
            message: __('Please select at least one payment method (Cash, Cheque, UPI, or POS).'),
            indicator: 'red'
        });

        return;
    } else if (!amount_entered) {
        frappe.msgprint({
            title: __('Validation Error'),
            message: __('Payable amount must be greater than 0'),
            indicator: 'red'
        });
 
        return;
    }
    // Create a new dialog instance for confirmation
    let dialog = new frappe.ui.Dialog({
        fields: [
            {
                fieldname: 'confirmation_message',
                fieldtype: 'HTML',
                options: `
                    <div style="text-align: center; font-size: 21px;color: var(--primary); margin-bottom: 20px;">
                        Do you want to confirm payment?
                    </div>
                `,
            }
        ]
    });
 
    // Remove the header (title and close button)
    dialog.$wrapper.find('.modal-header').hide();
 
    // Remove the default action buttons in the footer
    dialog.$wrapper.find('.modal-footer').hide();
 
    // Add custom Yes and No buttons
    const customButtonsHTML = `
        <div style="display: flex; justify-content: center; gap: 20px; margin-top: 20px;">
            <button class="btn btn-secondary btn-no" style="width: 177px; height: 40px;">No</button>
            <button class="btn btn-primary btn-yes" style="width: 177px; height: 40px;">Yes</button>
        </div>
    `;
    dialog.$wrapper.find('.modal-body').append(customButtonsHTML);
 
    // Event handler for Yes button
    dialog.$wrapper.find('.btn-yes').on('click', () => {
        // Validate that remarks is not empty
       
        frm.doc.samgara_id=global_samgara_id
        frm.doc.aadhar_number=global_aadhar_number
        frm.save().then((r)=>{      
            frappe.call({
                method: "save_payment_entry",
                doc: frm.doc,
                freeze: true,
                freeze_message: __("Save Cash Desk data..."),
                callback: function(r){
                    if (r.message) {
                        frm.reload_doc()
                        frm.trigger("get_payment_confirmation");
                    }
                    else{
                        frm.set_value('payment_status', 'Failed');
                    }
                }
            });
        }).catch((error)=>{
            console.log(error)
        })
        dialog.hide();
        // frm.set_df_property('amount', 'read_only', 1);
    });
 
    // Handle No button click
    dialog.$wrapper.find('.btn-no').on('click', () => {
        dialog.hide();
        // isSubmitting = false; // Reset the flag if the user cancels
    });
 
    // Close dialog on outside click
    $(document).on('click', function closeDialog(e) {
        const $modalContent = dialog.$wrapper.find('.modal-content');
        if (!$modalContent.is(e.target) && $modalContent.has(e.target).length === 0) {
            dialog.hide();
            // isSubmitting = false; // Reset the flag
        }
    });
 
    dialog.show(); // Show the confirmation dialog
}



function generate_receipt(frm, lang = null, source = null) {
    if (!frm.doc.d2d_id) {
        frappe.msgprint(__("D2D ID is missing! Cannot download the receipt."));
        return;
    }
    
    frappe.dom.freeze(__('Generating Receipt…'));
    
    const payload = {
        doc: {
            d2d_id: frm.doc.d2d_id,
            name: frm.doc.name,
            duplicate: false,
            is_cashdesk: true
        },
        lang: lang || "en"
    };
    
    fetch(
        "/api/method/door_to_door.door_to_door.doctype.cash_desk.cash_desk.download_documents",
        {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                "X-Frappe-CSRF-Token": frappe.csrf_token,
            },
            body: JSON.stringify(payload),
        }
    )
    .then(response => {
        frappe.dom.unfreeze();
    
        if (!response.ok) {
            throw new Error("PDF generation failed");
        }
        return response.blob();
    })
    .then(blob => {
        const link = document.createElement("a");
        link.href = URL.createObjectURL(blob);
        link.download = "payment_receipt.pdf";
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
    
        // Navigation after successful download
        if (frm.doc.from_noc === 0) {
            frappe.set_route("/app/d2d-cash-desk-search");
        } else {
            frappe.new_doc("Door to Door Apply for NOC", {
                door_to_door_id: frm.doc.d2d_id
            });
        }
    })
    .catch(() => {
        frappe.dom.unfreeze();
        frappe.msgprint(__("Error while generating the receipt PDF."));
    });
}

