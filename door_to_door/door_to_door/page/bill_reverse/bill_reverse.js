frappe.pages['bill_reverse'].on_page_load = function(wrapper) {
    var page = frappe.ui.make_app_page({
        parent: wrapper,
        title: 'Bill Reverse',
        single_column: true
    });

    page.start = 0;
    page.clear_actions();
    page.clear_menu();
    page.clear_custom_actions();

    const nocPage = $('<div class="layout-main-section page-layout-main-section"></div>').appendTo(page.body);

    $('<h4 class="form-section-heading">Search Criteria</h4>').appendTo(nocPage);

    const ulb_filter = [
        { 
            fieldname: 'ulb', 
            label: __("ULB"), 
            fieldtype: 'Link', 
            options: 'ULB',
            reqd: true,
            placeholder: 'Autofill as per ULB'  // Placeholder for Link field
        },
        { 
            fieldname: 'billing_type', 
            label: __("Billing Type"), 
            fieldtype: 'Link', 
            options: "D2D Billing Type", 
            placeholder: 'Select'  // Placeholder for Link field
        },
        {
            fieldname: 'door_to_door_id',
            label: __("Door to Door ID"),
            fieldtype: 'Data',
            placeholder: 'Enter'  // Placeholder for Data field
        },
        { 
            fieldname: 'mobile_number', 
            label: __("Mobile Number"), 
            fieldtype: 'Data',
            placeholder: 'Enter'  // Placeholder for Data field
        },
        { 
            fieldname: 'ward', 
            label: __('Ward'), 
            fieldtype: 'Link', 
            options: 'Ward',
            placeholder: 'Select'  // Placeholder for Link field
        },
        { 
            fieldname: 'zone', 
            label: __("Zone"), 
            fieldtype: 'Link', 
            options: 'Zone',
            placeholder: 'Select'  // Placeholder for Link field
        },
        { 
            fieldname: 'fiscal_year', 
            label: __("Year"), 
            fieldtype: 'Link', 
            options: 'Fiscal Year', 
            reqd: true,
            placeholder: 'Select'  // Placeholder for Link field
        },
        { 
            fieldname: 'starting_month', 
            label: __("Month"), 
            fieldtype: 'Select',    
            options: '\nJanuary\nFebruary\nMarch\nApril\nMay\nJune\nJuly\nAugust\nSeptember\nOctober\nNovember\nDecember', 
            reqd: true,
            placeholder: 'Select'  // Placeholder for Select field
        }
    ];
    frappe.require('/assets/door_to_door/js/common_filter.js', function() {
        frappe.d2d_commonFilters.set_default_ulb_based_on_user_permission(page);
    });
    const ulb_group = $('<div class="row"></div>').appendTo(nocPage);
    ulb_filter.forEach(filter => {
        const field_wrapper = $('<div class="col-md-3"></div>').appendTo(ulb_group);
        const field = frappe.ui.form.make_control({
            df: filter,
            parent: field_wrapper,
            render_input: true
        });
        field.refresh();
        page[filter.fieldname] = field;
    });

    // Fetch and set the latest fiscal year
    frappe.call({
        method: 'frappe.client.get_list',
        args: {
            doctype: 'Fiscal Year',
            fields: ['name'],
            order_by: 'year_start_date desc', // Fetch the latest fiscal year by start date
            limit_page_length: 1
        },
        callback: function(r) {
            if (r.message && r.message.length > 0) {
                const latest_fiscal_year = r.message[0].name;
                page.fiscal_year.set_value(latest_fiscal_year);
            } else {
                frappe.msgprint(__('Unable to fetch the latest Fiscal Year.'));
            }
        }
    });

    const button_group = $(`
        <div class="form-group row">
           <div class="col-sm-12 text-right mt-4">
					<button class="btn btn-outline-danger border border-danger clear-btn btn-md px-5 mr-2" id="clear_btn">Clear</button>
					<button class="btn btn-primary search-btn btn-md px-5" id="search_btn">Search</button>
				</div>
        </div>
    `).appendTo(nocPage);

    $('#search_btn').on('click', function () {
        const filters = {};
        const fiscal_year = page.fiscal_year.get_value();
        const starting_month = page.starting_month.get_value();
        
        if (!fiscal_year || !starting_month) {
            let missingField = !fiscal_year && !starting_month ? "Year and Month" :
                                !fiscal_year ? "Year" : "Month";
            
            frappe.msgprint({
                title: __('Warning'),
                indicator: 'orange',
                message: __('Please select {0} first.', [missingField])
            });
            return;
        }
        
        filters.ulb =page.ulb.get_value(); 
        filters.door_to_door_id =page.door_to_door_id.get_value(); 
        filters.billing_type = page.billing_type.get_value();  
        filters.ward = page.ward.get_value();  
        filters.zone = page.zone.get_value();   
        filters.year = page.fiscal_year.get_value(); 
        filters.month = page.starting_month.get_value();  
        filters.mobile_number = page.mobile_number.get_value();

        search_Door_to_Door(filters, page, nocPage); // Pass nocPage to search function

        page.body.find('.result-container').remove();
            
    });

    $('#clear_btn').on('click', function () {
        page.body.find('.result-container').remove();
        ulb_filter.forEach(filter => {
            page[filter.fieldname].set_value('');
        });
        $('#back_btn').hide();
    });
};
function search_Door_to_Door(filters, page, nocPage) {
    page.body.find('.result-container').remove();

    frappe.call({
        method: 'door_to_door.door_to_door.page.bill_reverse.bill_reverse.get_d2d_error',
        args: { filters: JSON.stringify(filters) },
        freeze: true,
        freeze_message: "Searching Result...",
        callback: function(r) {
            if (r.message) {
                const demandErrorCount = r.message.count;
                display_results( page, demandErrorCount, nocPage);
            } else {
                display_no_results_message(page);
            }
        }
    });
}
function showResultsDialog(results) {
    // Validate the input
    if (typeof results !== 'object') {
        console.error('Results is not an object:', results);
        frappe.msgprint(__('Data is not in the expected format.'));
        return;
    }

    if (!Array.isArray(results.error_details) || results.error_details.length === 0) {
        frappe.msgprint(__('No error details available.'));
        return;
    }

    // Create a new dialog
    const dialog = new frappe.ui.Dialog({
        title: 'Error Details',
        fields: [
            {
                label: __("Error Details"),
                fieldtype: 'HTML',
                fieldname: 'error_details_html'
            }
        ]
    });

    // Build the HTML content for the table
    let htmlContent = '<table class="table table-bordered">';
    htmlContent += '<thead><tr><th>Door to Door ID</th><th>Error Message</th></tr></thead><tbody>';

    results.error_details.forEach(error => {
        htmlContent += `
            <tr>
                <td>${error.d2d_id || 'N/A'}</td>
                <td>${error.error_docname || 'N/A'}</td>
            </tr>
        `;
    });

    htmlContent += '</tbody></table>';

    // Insert HTML content into the dialog
    dialog.fields_dict.error_details_html.$wrapper.html(htmlContent);

    // Show the dialog
    dialog.show();
}



function display_results( page, demandErrorCount, nocPage) {
    page.body.find('.result-container').remove();

    const resultContainer = $('<div class="result-container" style="display: flex; justify-content: left;"></div>').appendTo(nocPage);
    const table = $(`
        <table class="table table-bordered" style="border-collapse: separate; border-spacing: 0; overflow: hidden; width: 30%; margin: 0; border-radius: 13px;">
            <thead>
                <tr style="background-color: #F5F7FF;">
                    <th colspan="2" style="border-top-left-radius: 5px; border-top-right-radius: 5px;">Log Detail</th>
                </tr>
            </thead>
            <tbody>
                <tr>
                    <td style="border: none;">Total Billing Done</td>
                    <td style="text-align: right; border: none;">${demandErrorCount} Records</td>
                </tr>
                <tr>
                    <td colspan="2" style="text-align: right;">
                        <button class="btn btn-primary" id="bill_reverse_btn" style="width: 133.96px; height: 35px; opacity: 1;">Bill Reverse</button>
                    </td>
                </tr>
            </tbody>
        </table>
    `).appendTo(resultContainer);

    page.table = table;  // Store reference to table for adding rows later

    const buttonContainer = $('<div style="display: flex; justify-content: flex-end; margin-top: 229px; margin-left:1010px"></div>').appendTo(resultContainer);

        $('#bill_reverse_btn').on('click', function () {
            // Disable the button and change its color after it's clicked
            $(this).prop('disabled', true); // Disable the button
            $(this).css({
                'background-color': 'var(--Color-text-2, #D9D9D9)', // Set the background to the custom gray color
                'color': 'white'             // Set the text color to white
            });
            
            const filters = {};
            filters.door_to_door_id = page.door_to_door_id.get_value(); 
            filters.ulb =page.ulb.get_value(); 
            filters.billing_type = page.billing_type.get_value();  
            filters.ward = page.ward.get_value();  
            filters.zone = page.zone.get_value();   
            filters.year = page.fiscal_year.get_value(); 
            filters.month = page.starting_month.get_value();  
            filters.mobile_number = page.mobile_number.get_value();  
            
            // Call the server-side method
            
            frappe.call({
                // method: 'door_to_door.utils.jobs.bill_reverse',
                 method: 'door_to_door.door_to_door.page.bill_reverse.bill_reverse.bill_reverse_count',
                args: { filters: JSON.stringify(filters) },
                callback: function(response) {
                    // console.log(response);  // Debugging line to inspect the structure of the response
                    const result = response.message;  // Assuming 'message' contains the data we need
                    if (result) {
                        const reversedCount = result.successful_reversals;  // Update to use 'Bill_reversed'
                        const errorCount = result.error_count;
                        
                        // Add rows to the table
                        const tbody = page.table.find('tbody');  // Assuming this is your table body element
                        
                        // Check if the rows already exist to avoid adding them again
                        if (tbody.find('.reversed-row').length === 0) {
                            const reversedRow = $(`
                                <tr class="reversed-row">
                                    <td style="border: none;">Bill Reversed</td>
                                    <td style="text-align: right; border: none;">${reversedCount} Records</td>
                                </tr>
                            `);
                            tbody.append(reversedRow);
                        }
            
                        if (tbody.find('.error-row').length === 0) {
                            const errorRow = $(`
                                <tr class="error-row">
                                    <td style="border: none;">Error</td>
                                    <td style="text-align: right; border: none;">${errorCount} Records</td>
                                </tr>
                            `);
                            tbody.append(errorRow);
                        }
            
                        if (tbody.find('#view_btn').length === 0) {
                            const viewRow = $(`
                                <tr>
                                    <td style="border: none;"></td>
                                    <td style="text-align: right; border: none;">
                                        <button class="btn btn-info" id="view_btn" style="width: 120px; height: 35px; background-color: transparent; color: var(--primary); border: 1px solid var(--primary);">View List</button>
                                    </td>
                                </tr>
                            `);
                            tbody.append(viewRow);
                            
                            // Add the click event listener to the "View List" button
                            viewRow.find('#view_btn').on('click', function() {
                                // Call the showResultsDialog function when the button is clicked
                                showResultsDialog(result);  // Pass result instead of 'results' for clarity
                            });
                        }
                    } else {
                        frappe.msgprint(__('No data returned from server.'));
                    }
                    
                    // Enable the button again and reset styles (optional)
                    $(this).prop('disabled', false);
                    $(this).css({
                        'background-color': 'transparent',  // Reset background color
                        'color': 'var(--primary)'  // Reset text color
                    });
                    
                    // result['error_count']=1
                    // console.log("result.error_count "+result);
                    
                    if (result.error_count > 0){
                        const backButton = $('<button id="back_btn" class="btn" style="width: 177px; height: 40px; background-color: var(--primary); color: var(--activeTextColor, #FFFFFF); border: 1px solid var(--primary); display: none;">Reschedule Billing</button>')
                        .appendTo(buttonContainer)
                        .on('click', function () {
                            // Create a custom dialog box with a simplified layout
                            const dialog = new frappe.ui.Dialog({
                                title: __(''),
                                fields: [
                                    {
                                        fieldtype: 'HTML',
                                        fieldname: 'message',
                                        options: `
                                            <div style="display: flex; align-items: center; justify-content: space-between; gap: 20px;">
                                                <span>${__('Reschedule Billing')}</span>
                                                <button class="btn btn-primary" id="dialog-ok-button" style="margin: 0;">OK</button>
                                            </div>
                                        `
                                    }
                                ]
                            });
                            dialog.$wrapper.find('.modal-header').hide();
                            dialog.$wrapper.find('.modal-footer').hide();
                           
                            $(dialog.$wrapper).on('click', '#dialog-ok-button', function () {
                                dialog.hide();
                        
                                // Define the filters for the reschedule request
                                const filters = {
                                    ulb: page.ulb.get_value(),
                                    door_to_door_id: page.door_to_door_id.get_value(),
                                    billing_type: page.billing_type.get_value(),
                                    ward: page.ward.get_value(),
                                    zone: page.zone.get_value(),
                                    year: page.fiscal_year.get_value(),
                                    month: page.starting_month.get_value(),
                                    mobile_number: page.mobile_number.get_value()
                                };
                        
                                // Call the reschedule demand generation API method
                                frappe.call({
                                    method: "door_to_door.utils.jobs.reschedule_demand_generation",
                                    args: { filters: JSON.stringify(filters) },
                                    callback: function (r) {
                                        if (r.message) {
                                            if (r.message.status === "success") {
                                                setTimeout(function () {
                                                    window.location.href = '/app/door-to-door';
                                                }, 2000);
                                            } else if (r.message.status === "exists") {
                                                frappe.msgprint({
                                                    title: __('Notice'),
                                                    indicator: 'Orange',
                                                    message: __('All demands already exist for the selected D2D ID and fiscal year.')
                                                });
                                            } else {
                                                frappe.msgprint({
                                                    title: __('Error'),
                                                    indicator: 'Red',
                                                    message: __('Something went wrong. Please try again later.')
                                                });
                                            }
                                        } else {
                                            frappe.msgprint({
                                                title: __('Error'),
                                                indicator: 'Red',
                                                message: __('Unexpected error occurred. Please try again.')
                                            });
                                        }
                                    }
                                });
                            });
                            $(dialog.$wrapper).css({
                                width: '331px',
                                position: 'fixed',
                                top: '50%',
                                left: '50%',
                                transform: 'translate(-50%, -50%)',  // This centers the dialog
                            });
                        
                            // Show the dialog box
                            dialog.show();
                        });
                        backButton.show();
                    }
                }
            });
        });
        
        
}

