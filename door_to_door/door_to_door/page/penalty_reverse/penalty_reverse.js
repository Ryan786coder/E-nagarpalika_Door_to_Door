
frappe.pages['penalty_reverse'].on_page_load = function(wrapper) {
    var page = frappe.ui.make_app_page({
        parent: wrapper,
        title: 'Penalty Reverse',
        single_column: true
    });

    page.start = 0;
    page.clear_actions();
    page.clear_menu();
    page.clear_custom_actions();


    const nocPage = $('<div class="layout-main-section page-layout-main-section"></div>').appendTo(page.body);

    $('<h4 class="form-section-heading">Search Criteria</h4>').appendTo(nocPage);

    const ulb_filter = [
        { fieldname: 'ulb', label:__("ULB"), fieldtype: 'Link', options: 'ULB',placeholder: 'Autofill as per ULB'},
        { fieldname: 'billing_type', label: __("Billing Type"), fieldtype: 'Link', options: "D2D Billing Type" ,placeholder: 'Select'},
        {
            fieldname: 'door_to_door_id',
            label: __("Door to Door ID"),
            fieldtype: 'Data',
            placeholder: 'Enter'
           
        },
        {fieldname: 'fiscal_year', label: __("Year"), fieldtype: 'Link',placeholder: 'Select',options: 'Fiscal Year', reqd: true},
        {fieldname: 'starting_month', label: __("Month"), fieldtype: 'Select',placeholder: 'Select',options: '\nApril\nMay\nJune\nJuly\nAugust\nSeptember\nOctober\nNovember\nDecember\nJanuary\nFebruary\nMarch',reqd: true}
    ];
    frappe.require('/assets/door_to_door/js/common_filter.js', function() {
        frappe.d2d_commonFilters.set_default_ulb_based_on_user_permission(page);
    });
  // Populate Year Dropdown
  if (page.year && page.year.$input) {
    const yearOptions = [];
    let startYear = 2024; 
    let endYear = 1990;

    for (let year = startYear; year >= endYear; year--) {
        yearOptions.push(`${year}-${year + 1}`);
    }
    page.year.$input.empty().append(yearOptions.map(year => `<option value="${year}">${year}</option>`).join(''));
}

// Populate Month Dropdown
if (page.month && page.month.$input) {
    const monthOptions = [
        'January', 'February', 'March', 'April', 'May', 'June',
        'July', 'August', 'September', 'October', 'November', 'December'
    ];
    page.month.$input.empty().append(monthOptions.map(month => `<option value="${month}">${month}</option>`).join(''));
}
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

    // Create buttons
    const button_group = $(`
        <div class="form-group row">
          <div class="col-sm-12 text-right">
          		<button class="btn btn-outline-danger border border-danger clear-btn btn-md px-5 mr-2" id="clear_btn">Clear</button>
					<button class="btn btn-primary search-btn btn-md px-5" id="search_btn">Search</button>
            </div>
        </div>
    `).appendTo(nocPage);

    $('#search_btn').on('click', function () {
        const filters = {};
        const door_to_door_id = page.door_to_door_id.get_value();
        if (!door_to_door_id) {
            frappe.msgprint({
                title: __('Warning'),
                indicator: 'orange',
                message: __('Please select Door to Door ID first.')
            });
            return;
        }

        filters['door_to_door_id'] = door_to_door_id;

        // Remove previous result container if exists
        page.body.find('.result-container').remove();

        // Create a new table with reduced width and moved to the left side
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
	      <td style="border: none;">Penalty Posted</td>
	      <td style="text-align: right; border: none;">View Only</td>
		</tr>
        <tr>
            <td colspan="2" style="text-align: right;">
                <button class="btn btn-primary" id="bill_reverse_btn" style="width: 133.96px; height: 35px; opacity: 1;">Penalty Reverse</button>
            </td>
        </tr>
    </tbody>
</table>

        `).appendTo(resultContainer);

        // Add functionality for Bill Reverse button
        $('#bill_reverse_btn').on('click', function () {
            frappe.msgprint(__('Bill Reverse process initiated.'));
            // Add logic for bill reverse if needed
        });
    });

    $('#clear_btn').on('click', function () {
        page.body.find('.result-container').remove();
        ulb_filter.forEach(filter => {
            page[filter.fieldname].set_value('');
        });
    });
};
function getYearOptions() {
    const currentYear = new Date().getFullYear(); // Get current year
    const yearRange = 10; // Number of years to show before and after current year
    let yearOptions = [];

    for (let i = currentYear - yearRange; i <= currentYear + yearRange; i++) {
        yearOptions.push(i.toString());  // Add each year as a string
    }

    return yearOptions.join('\n');  // Return as newline-separated options
}
