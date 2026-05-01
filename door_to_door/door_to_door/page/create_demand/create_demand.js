frappe.pages['create-demand'].on_page_load = function(wrapper) {
	var page = frappe.ui.make_app_page({
		parent: wrapper,
		title: 'Create Demand',
		single_column: true
	});

	page.start = 0;
    page.clear_actions();
    page.clear_menu();
    page.clear_custom_actions();

    const nocPage = $('<div class="noc-page" style="background-color: white; padding: 20px;"></div>').appendTo(page.body);

    $('<h4 class="form-section-heading">Search Criteria</h4>').appendTo(nocPage);
    
    // ULB Filter
    const ulb_filter = [
        {fieldname: 'ulb', label:  __("ULB"), fieldtype: 'Link', options: 'ULB', reqd: true},
		{fieldname: 'd2d_id', label:  __("Door to Door ID"), fieldtype: 'Data'},
    ];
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






	const button_group = $(`
        <div class="form-group row">
            <div class="col-sm-12 text-right">
                <button class="btn btn-danger" id="clear_btn">Clear</button>
                <button class="btn btn-primary" id="search_btn">Search</button>
            </div>
        </div><hr>
    `).appendTo(nocPage);

    $('#search_btn').on('click', function() {
        const filters = {};

        const ulb = page.ulb.get_value();
    
            // Check if ULB is selected
        if (!ulb) {
            frappe.msgprint({
                    title: __('Warning'),
                    indicator: 'orange',
                    message: __('Please select ULB first.')
                });
            return; 
         }    
		})

}