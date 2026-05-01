frappe.pages['delete-bill-payment-receipt-details'].on_page_load = function(wrapper) {
    var page = frappe.ui.make_app_page({
        parent: wrapper,
        title: 'Delete Bill Payment Receipt',
        single_column: true
    });

    page.start = 0;
    page.clear_actions();
    page.clear_menu();
    page.clear_custom_actions();

    const nocPage = $('<div class="layout-main-section page-layout-main-section"></div>').appendTo(page.body);

    // Fetch Door to Door ID from the URL
    const urlParams = new URLSearchParams(window.location.search);
    const door_to_door_id = urlParams.get('d2d_id');
    const receipt_id = sessionStorage.getItem("receipt_id");
    // console.log("Detailed view loaded with Door to Door ID:", door_to_door_id);
    // console.log("Detailed view loaded with Receipt ID from sessionStorage:", receipt_id);   

    // console.log("Detailed view loaded with Door to Door ID:", door_to_door_id);
    if (door_to_door_id && !receipt_id) {
        fetch_and_display_data(door_to_door_id, page, nocPage);
    } else if (receipt_id && door_to_door_id ) {
        fetch_and_display_data_receipt_id(door_to_door_id, receipt_id, page, nocPage);
    } else {
        console.error("Door to Door ID is undefined or not found in the route.");
    }
};

function fetch_and_display_data_receipt_id(door_to_door_id, receipt_id, page, nocPage) {
    nocPage.empty();

    frappe.call({
        method: 'door_to_door.door_to_door.page.delete_bill_payment_receipt_details.delete_bill_payment_receipt_details.fetch_and_display_data_receipt_id',
        args: { door_to_door_id: door_to_door_id, receipt_id: receipt_id },
        callback: function(r) {
            if (r.message && r.message.length > 0) {
                const data = r.message;
                construct_view(data, page, nocPage, door_to_door_id);
            } else {
                frappe.msgprint('No data found for the selected Door to Door ID or Receipt ID.');
            }
        },
        error: function(err) {
            console.error("Error fetching data:", err);
        }
    });
}
function fetch_and_display_data(door_to_door_id, page, nocPage) {
    nocPage.empty();

    frappe.call({
        method: 'door_to_door.door_to_door.page.delete_bill_payment_receipt_details.delete_bill_payment_receipt_details.get_d2d_connection_detail',
        args: { door_to_door_id: door_to_door_id },
        callback: function(r) {
            if (r.message) {
                const data = r.message;
                construct_view(data, page, nocPage, door_to_door_id);
            } else {
                frappe.msgprint('No data found for the selected Door to Door ID.');
            }
        },
        error: function(err) {
            console.error("Error fetching data:", err);
        }
    });
}

function construct_view(data, page, nocPage, door_to_door_id) {
    $('<h4 class="form-section-heading" style="color: var(--primary); font-size: 16px; text-decoration: underline;">Receipt Detail List</h4>').appendTo(nocPage);
    const applicant_details_table = $(`         
        <table class="table" style= "text-align: center; border: 1.5px solid #D9D9D9; position: relative; border-radius: 12px; overflow: hidden; border-collapse: separate; border-spacing: 0;">
            <thead style="background-color: #EEF2FF;">
                <tr>
                    <th style="border: none;font-weight: inherit; ">Consumer ID</th>
                    <th style="border: none;font-weight: inherit;">Receipt Number</th>
                    <th style="border: none;font-weight: inherit;">Receipt Date</th>
                    <th style="border: none;font-weight: inherit;">Owner Name</th>
                    <th style="border: none;font-weight: inherit;">Owner Name in Hindi</th>
                    <th style="border: none;font-weight: inherit;">Payment Mode</th>
                    <th style="border: none;font-weight: inherit;">Paid Amount</th>
                    <th style="border: none;font-weight: inherit;">Rebate</th>
                    <th style="border: none;font-weight: inherit;">Lok Adalat Discount</th>
                    <th style="border: none;font-weight: inherit;">Remark</th>
                    <th style="border: none;font-weight: inherit;">Cheque Status</th>
                    <th style="border: none;font-weight: inherit;">User ID</th>
                </tr>
            </thead>
            <tbody id="applicant-details-body"></tbody>
        </table>
    `).appendTo(nocPage);

    display_applicant_details(data, page);

    $('<h4 class="form-section-heading" style="color: var(--primary); font-size: 16px; text-decoration: underline;">Details of Transaction</h4>').appendTo(nocPage);
    const address_fields = [
        { fieldname: 'receipt_no', label:  __("Receipt No"), fieldtype: 'Data', read_only: true },
        { fieldname: 'connection_id', label:  __("Connection ID"), fieldtype: 'Data', read_only: true },
        { fieldname: 'ward', label:  __("Ward"), fieldtype: 'Data', read_only: true },
        { fieldname: 'receipt_date', label:  __("Receipt Date"), fieldtype: 'Data', read_only: true },
        { fieldname: 'owner_name', label:  __("Owner Name"), fieldtype: 'Data', read_only: true },
        { fieldname: 'zone', label:  __("Zone"), fieldtype: 'Data', read_only: true },
        { fieldname: 'transaction_time', label:  __("Transaction Time"), fieldtype: 'Data', read_only: true },
        { fieldname: 'address', label:  __("Address"), fieldtype: 'Data', read_only: true },
        { fieldname: 'colony', label:  __("Colony"), fieldtype: 'Data', read_only: true },
        { fieldname: 'payment_mode', label:  __("Payment Mode"), fieldtype: 'Data', read_only: true },
        { fieldname: 'mobile_no', label:  __("Mobile No"), fieldtype: 'Data', read_only: true },
        { fieldname: 'email', label:  __("Email"), fieldtype: 'Data', read_only: true },
        { fieldname: 'paid_amount', label:  __("Paid Amount"), fieldtype: 'Currency', read_only: true },
        { fieldname: 'rebate', label:  __("Rebate"), fieldtype: 'Data', read_only: true },
        { fieldname: 'lok_adalat_discount', label:  __("Lok Adalat Discount"), fieldtype: 'Data', read_only: true },
        { fieldname: 'remark', label:  __("Remark"), fieldtype: 'Data', read_only: true },
    ];

    const address_group = $('<div class="row"></div>').appendTo(nocPage);
    address_fields.forEach(field => {
        const field_wrapper = $('<div class="col-md-4"></div>').appendTo(address_group);
        const field_control = frappe.ui.form.make_control({
            df: field,
            parent: field_wrapper,
            render_input: true
        });
        field_control.refresh();
        page[field.fieldname] = field_control;
    });
    const firstReceiptNumber = data[0].receipt_number; // Get receipt number of the first row
    const selectedItem = data.find(item => item.receipt_number === firstReceiptNumber); // Find the item
    if (selectedItem) {
        populate_address_fields(selectedItem, page); // Populate the fields with the selected item
    }
    // Add Comment Section (Mandatory)
    $('<h4 class="form-section-heading" style="color: var(--primary); font-size: 16px; text-decoration: underline;">Comment</h4>').appendTo(nocPage);
    const comment_field = frappe.ui.form.make_control({
        df: { fieldname: 'comment_remark', label:  __("Remark"), fieldtype: 'Small Text', reqd: true }, // Made mandatory
        parent: $('<div class="col-md-4"></div>').appendTo(nocPage), // Reduced width to 6 columns
        render_input: true
    });
    comment_field.refresh();
    page.comment_remark = comment_field;

    // Add Attach Document Section (Mandatory)
    $('<h4 class="form-section-heading" style="color: var(--primary); font-size: 16px; text-decoration: underline;">Attachment</h4>').appendTo(nocPage);
    $('<div class="description-text" style="color: red; font-weight: bold; font-size: 9px;">Supported Formats: .jpg, .png, .svg, .pdf | Max File Size: 10MB</div>').appendTo(nocPage);

    const attach_document_field = frappe.ui.form.make_control({
        df: {
            fieldname: 'attach_document',
            label:  __("Attach Document"),
            fieldtype: 'Attach',
            reqd: true,
            placeholder: "Choose File", // Adding placeholder
        },
        parent: $('<div class="col-md-4"></div>').appendTo(nocPage), // Parent container
        render_input: true
    });
    
    attach_document_field.refresh();
    page.attach_document = attach_document_field;

    const button_container = $('<div class="col-md-12" style="text-align: right; margin-top: 20px;"></div>').appendTo(nocPage);
    $('<button class="btn btn-danger" style="width: 177px; height: 40px; background-color: var(--primary); color: white; border: 1px solid var(--primary); margin-right: 10px;">Delete</button>')
    .appendTo(button_container)
    .on('click', () => {
        const receiptNo = page.receipt_no.get_value();

        if (!receiptNo) {
            frappe.msgprint("Receipt No is not set. Please select a valid receipt.");
            return;
        }

        // Create the custom dialog
        const dialog = new frappe.ui.Dialog({
            title: 'Confirmation',
            fields: [
                {
                    fieldtype: 'HTML',
                    fieldname: 'confirmation_message',
                    options: `
                    <div style="display: flex; align-items: center; justify-content: space-between; color:var(--primary);gap: 20px;">
                        <span>${__('Deleted')}</span>
                        <button class="btn btn-primary" id="dialog-ok-button" style="margin: 0;width:78.13px">OK</button>
                    </div>
                    `
                }
            ]
        });

        // Center the dialog and set custom width
        $(dialog.$wrapper).css({
            width: '331px',
            position: 'fixed',
            top: '50%',
            left: '50%',
            transform: 'translate(-50%, -50%)',
        });
        dialog.$wrapper.find('.modal-header').hide();
        dialog.$wrapper.find('.modal-footer').hide();
        // Attach click event to the OK button
        dialog.$wrapper.find('#dialog-ok-button').on('click', () => {
            // Call frappe method after OK is clicked
            frappe.call({
                method: 'door_to_door.door_to_door.page.delete_bill_payment_receipt_details.delete_bill_payment_receipt_details.delete_bill_payment_receipt_from_cash_desk',
                args: { receiptNo: receiptNo },
                callback: function(r) {
                    if (r.message) {
                        const data = r.message;
                        window.location.href = '/app/door-to-door';
                    } else {
                        frappe.msgprint('No data found for the selected Door to Door ID.');
                    }
                },
                error: function(err) {
                    console.error("Error fetching data:", err);
                }
            });
            dialog.hide();
        });

        // Show the dialog
        dialog.show();
    });




    // Back Button with custom styles
    $('<button class="btn btn-outline-danger border border-danger clear-btn btn-md px-5 mr-2" style="width: 177px; height: 40px;">Back</button>')
        .appendTo(button_container)
        .click(() => {
            window.history.back();
        });
    }
    function display_applicant_details(data, page) {
        const tbody = $('#applicant-details-body');
        tbody.empty();
    
        // Dynamically add CSS for the highlight class
        const style = `
            <style>
                tr.highlight {
                    background-color: #bcbcbc; /* Light blue background */
                    font-weight: bold; /* Optional for better visibility */
                }
            </style>
        `;
        $('head').append(style); // Append the style to the head of the document
    
        data.forEach(item => {
            const row = $(`
                <tr style="text-align: center;" data-consumer-id="${item.consumer_id}">
                    <td style="text-align: center;">${item.consumer_id || '-'}</td>
                    <td style="text-align: center;">${item.receipt_number || '-'}</td>
                    <td style="text-align: center;">${item.receipt_date || '-'}</td>
                    <td style="text-align: center;">${item.owner_name || '-'}</td>
                    <td style="text-align: center;">${item.owner_name_in_hindi || '-'}</td>
                    <td style="text-align: center;">${item.payment_mode || '-'}</td>
                    <td style="text-align: center;">${item.paid_amount || 0.00}</td>
                    <td style="text-align: center;">${item.rebate || 0.00}</td>
                    <td style="text-align: center;">${item.lok_adalat_discount || 0.00}</td>
                    <td style="text-align: center;">${item.remark || '-'}</td>
                    <td style="text-align: center;">${item.cheque_status || '-'}</td>
                    <td style="text-align: center;">${item.user_id || '-'}</td>
                </tr>
            `);
            tbody.append(row);
        });
    
        // Add click event to table rows
        tbody.find('tr').on('click', function() {
            // Remove 'highlight' class from all rows
            tbody.find('tr').removeClass('highlight');
    
            // Add 'highlight' class to the clicked row
            $(this).addClass('highlight');
    
            const receiptNumber = $(this).find('td:nth-child(2)').text().trim();
            const selectedItem = data.find(item => item.receipt_number === receiptNumber);
    
            if (selectedItem) {
                populate_address_fields(selectedItem, page);
            } else {
                console.error("No matching item found for Receipt Number:", receiptNumber);
            }
        });
    }
    

function populate_address_fields(item, page) {
    page.receipt_no.set_value(item.receipt_number || '-');
    page.connection_id.set_value(item.consumer_id || '-');
    page.ward.set_value(item.ward || '-');
    page.receipt_date.set_value(item.receipt_date || '-');
    page.owner_name.set_value(item.owner_name || '-');
    page.zone.set_value(item.zone || '-');
    page.transaction_time.set_value(item.transaction_time || '-');
    page.address.set_value(item.address || '-');
    page.colony.set_value(item.colony || '-');
    page.payment_mode.set_value(item.payment_mode || '-');
    page.mobile_no.set_value(item.mobile_no || '-');
    page.email.set_value(item.email || '-');
    page.paid_amount.set_value(item.paid_amount || '-');
    page.rebate.set_value(item.rebate || '0.00');
    page.lok_adalat_discount.set_value(item.lok_adalat_discount || '0.00');
    page.remark.set_value(item.remark || '-');
}
