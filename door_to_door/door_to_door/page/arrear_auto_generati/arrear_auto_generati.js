frappe.pages['arrear-auto-generati'].on_page_load = function(wrapper) {
	var page = frappe.ui.make_app_page({
		parent: wrapper,
		title: 'arrear-auto-generati',
		single_column: true
	});

	page.start = 0;
	page.clear_actions();
	page.clear_menu();
	page.clear_custom_actions();

    const demandPage = $('<div class="noc-page" style="background-color: white; padding: 20px;"></div>').appendTo(page.body);

    $('<hr><h4 class="form-section-heading">Search Criteria</h4>').appendTo(demandPage);
    const ulb_filter = [
        {fieldname: 'ulb', label:  __("ULB"), fieldtype: 'Link', options: 'ULB', reqd: true},
        {fieldname: 'ward', label: __("Ward"), fieldtype: 'Link', options: 'Ward',reqd: true, get_query: function() {
			return {
                    query: "door_to_door.controllers.queries.get_ward_list",
                    filters: {
						"ulb": page.ulb.get_value()
                    }
                };
            }
        },
    ];

    ulb_group = $('<div class="row"></div>').appendTo(demandPage);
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

    $('<hr><h4 class="form-section-heading"></h4>').appendTo(demandPage);
	const filters = [        
        {fieldname: 'door_to_door_id', label:  __("Door to Door ID"), fieldtype: 'Data', reqd: false},
	];
  

	const filter_group = $('<div class="row"></div>').appendTo(demandPage);
    filters.forEach(filter => {
        const field_wrapper = $('<div class="col-md-3"></div>').appendTo(filter_group);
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
                <button class="btn btn-danger" id="clear_btn">Clear</button>
                <button class="btn btn-primary" id="search_btn">Generate Demand</button>
            </div>
        </div><hr>
    `).appendTo(demandPage);

    // Add a loading spinner
    const loader = $('<div class="spinner-border text-primary" role="status" style="display: none;"><span class="sr-only">Loading...</span></div>');

    $(demandPage).append(loader);
    
    $('#search_btn').on('click', function() {
        const filters = {};
        let missing_fields = [];
        function validate_field(field, field_name) {
            if (!field.get_value()) {
                missing_fields.push(field_name);
            }
        }
    
        validate_field(page.ulb, 'ULB');
        validate_field(page.ward, 'Ward');
    
        if (missing_fields.length > 0) {
            const message = __('Please select {0}.', [missing_fields.join(' and ')]);
            frappe.msgprint({
                title: __('Missing Fields'),
                indicator: 'orange',
                message: message
            });
            return;
        }
        
        filters.ulb = page.ulb.get_value();
        filters.ward = page.ward.get_value();
        filters.d2did = page.door_to_door_id.get_value();
      

        loader.show(); 
        console.log("filters :", filters);
        
        frappe.call({
            method: "door_to_door.utils.jobs.enqueue_update_arrear_fees",
            args: { filters: JSON.stringify(filters) },
            callback: function(r) {
                loader.hide();
                if (r.message) {
                    if (r.message.status === "success") {
                        // Display success messages
                        r.message.messages.forEach(msg => {
                            frappe.msgprint({
                                title: __('Success'),
                                indicator: 'Green',
                                message: msg
                            });
                        });
                    } else if (r.message.status === "exists") {
                        frappe.msgprint({
                            title: __('Notice'),
                            indicator: 'Orange',
                            message: __('Arrear updated')
                        });
                    } else {
                        // Handle any other unexpected statuses
                        frappe.msgprint({
                            title: __('Error'),
                            indicator: 'Red',
                            message: __('Something went wrong. Please try again later.')
                        });
                    }
                }
                return; 
            }
        })      
	});

    $('#clear_btn').on('click', function() {
        page.body.find('.result-container').remove();
        filters.forEach(filter => {
            page[filter.fieldname].set_value('');
        });
    })
}