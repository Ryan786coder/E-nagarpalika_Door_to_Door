frappe.pages['d2d_billing_status_s'].on_page_show = function(wrapper) {
    $(wrapper).empty();
    var page = frappe.ui.make_app_page({
        parent: wrapper,
        title: 'Billing Status',
        single_column: true
    });

    page.start = 0;
    page.clear_actions();
    page.clear_menu();
    page.clear_custom_actions();

    const nocPage = $('<div class="layout-main-section page-layout-main-section"></div>').appendTo(page.body);

    $('<h4 class="form-section-heading">Search Criteria</h4>').appendTo(nocPage);

    // ULB Filter
    const ulb_filter = [

        { fieldname: 'ulb', label: __("ULB"), fieldtype: 'Link', options: 'ULB', reqd: true, placeholder: 'Select ULB' },
        {fieldname: 'billing_type', label: __("Billing Type"), fieldtype: 'Select', options: 'Flat',placeholder: 'Select'}, 
        { 
            fieldname: 'year', 
            label: __("Year"), 
            fieldtype: 'Link', 
            options: 'Fiscal Year', 
            reqd: true,
            placeholder: 'Select'  // Placeholder for Link field
        },
    ];
    // frappe.require('/assets/door_to_door/js/common_filter.js', function() {
    //     frappe.d2d_commonFilters.set_default_ulb_based_on_user_permission(page);
    // });
    const ulb_group = $('<div class="row"></div>').appendTo(nocPage);

    ulb_filter.forEach(filter => {
        const field_wrapper = $('<div class="col-md-3"></div>').appendTo(ulb_group);

        // Create the form control field
        const field = frappe.ui.form.make_control({
            df: filter,
            parent: field_wrapper,
            render_input: true
        });

        field.refresh();  
        page[filter.fieldname] = field;  
    });
    // Add the button group (Clear and Search buttons)
    const button_group = $(`
        <div class="form-group row">
                <div class="col-sm-12 text-right mt-4">
					<button class="btn btn-outline-danger border border-danger clear-btn btn-md px-5 mr-2" id="clear_btn">Clear</button>
					<button class="btn btn-primary search-btn btn-md px-5" id="search_btn">Search</button>
				</div>

        </div>
    `).appendTo(nocPage);

    const result_container = $(`
        <div class="result-container" style="margin-top: 20px; width: 100%; max-width: 617px; background-color: #f9f9f9; border-radius: 13px; display: none;">
        </div>
    `).appendTo(nocPage);

    function display_results(results) {
        // Create the result table
        const table = $(`
            <table class="table table-bordered" style="border-radius: 8px; overflow: hidden; border-collapse: separate; border-spacing: 0; background-color: #FFFFFF;">
                <thead style="background: #EEF2FF; border-radius: 8px;">
                    <tr style="border-bottom: 1px solid #ddd;">
                        <th style="border-radius: 8px; border: none;">Log Details</th>
                        <th style="border-radius: 8px; border: none;"></th>
                    </tr>
                </thead>
                <tbody>
                    <tr style="border-bottom: 1px solid #ddd;">
                        <td style="border-radius: 8px; border: none;">Total Consumer</td>
                        <td id="total_consumer" style="border-radius: 8px; border: none; text-align: center;">${results.d2d_connection_count || "0"}</td>
                    </tr>
                    <tr style="border-bottom: 1px solid #ddd;">
                        <td style="border-radius: 8px; border: none; ">Billing Done</td>
                        <td id="billing_done" style="border-radius: 8px; border: none; text-align: center;">${results.d2d_demand_master_bill_done_count || "0"}</td>
                    </tr>
                    <tr style="border-bottom: 1px solid #ddd;">
                        <td style="border-radius: 8px; border: none; ">Billing Not Done</td>
                        <td id="billing_not_done" style="border-radius: 8px; border: none; text-align: center;">${results.d2d_demand_master_bill_not_done_count  || "0"}</td>
                    </tr>
                </td>
                    </tr>
                </tbody>
            </table>
        `).appendTo(result_container);
$('.open-dialog-btn').on('click', function() {
    showResultsDialog(results);
});
        
        // Show the result container after appending the table and button
        result_container.show();
    }
        // Attach event listeners for buttons (Clear and Search)
    $('#clear_btn').on('click', function() {
        // Clear inputs or reset as needed
        page.ulb.set_value('');
        page.billing_type.set_value('');
        page.year.set_value('');
        result_container.hide(); // Hide result container when clearing
    });
    $('#search_btn').on('click', function() {

        const fiscal_year = page.year.get_value();
        const ulb = page.ulb.get_value();
        
        if (!fiscal_year || !ulb) {
            let missingField = !fiscal_year && !ulb ? "Year and ULB" :
                                !fiscal_year ? "Year" : "ULB";
            
            frappe.msgprint({
                title: __('Warning'),
                indicator: 'orange',
                message: __('Please select {0} first.', [missingField])
            });
            return;
        }
         // Define the filters for the reschedule request
         const filters = {
            billing_type: page.billing_type.get_value(),
            ulb: page.ulb.get_value(),
            year: page.year.get_value(),

        };
        frappe.call({
            method: 'door_to_door.door_to_door.page.d2d_billing_status_s.d2d_billing_status_s.get_all_Billing_related_data',
            args: { filters: JSON.stringify(filters) },
            freeze: true,
            freeze_message: "Searching Bill Status Result...",
            callback: function(r) {
                if (r.message) {
                    // Hide the result container if any
                    result_container.empty();
    
                    // Show the results dynamically
                    display_results(r.message); 
    
                } else {
                    display_no_results_message(page); // Handle no results case
                }
            },
            error: function(error) {
                console.error("Error fetching Billing related data:", error);
            }
        });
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
}