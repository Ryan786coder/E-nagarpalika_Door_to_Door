frappe.pages['fix-record'].on_page_load = function(wrapper) {
    var page = frappe.ui.make_app_page({
        parent: wrapper,
        title: 'Fix Record',
        single_column: true
    });

    page.start = 0;
    page.clear_actions();
    page.clear_menu();
    page.clear_custom_actions();

    const demandPage = $('<div class="noc-page" style="background-color: white; padding: 20px;"></div>').appendTo(page.body);

    $('<hr><h4 class="form-section-heading">Search Criteria</h4>').appendTo(demandPage);

    // Add selection for settlement type
    const settlementType = $('<div class="form-group row"><label class="col-sm-2 col-form-label">Settlement Type</label><div class="col-sm-10"><select class="form-control" id="settlement_type"><option value="d2d_id">D2D ID Wise</option><option value="ulb_ward">ULB & Ward Wise</option></select></div></div>').appendTo(demandPage);

    // Create containers for input fields
    const ulbWardContainer = $('<div class="ulb-ward-container"></div>').appendTo(demandPage);
    const d2dIdContainer = $('<div class="d2d-id-container"></div>').appendTo(demandPage);

    // ULB and Ward fields
    const ulb_filter = [
        {fieldname: 'ulb', label: __("ULB"), fieldtype: 'Link', options: 'ULB', reqd: true},
        {fieldname: 'ward', label: __('Ward'), fieldtype: 'Link', options: 'Ward', reqd: true, get_query: function() {
            return {
                query: "door_to_door.controllers.queries.get_ward_list",
                filters: {
                    "ulb": page.ulb.get_value()
                }
            };
        }}
    ];

    ulb_filter.forEach(filter => {
        const field_wrapper = $('<div class="col-md-3"></div>').appendTo(ulbWardContainer);
        const field = frappe.ui.form.make_control({
            df: filter,
            parent: field_wrapper,
            render_input: true
        });
        field.refresh();
        page[filter.fieldname] = field;
    });

    // D2D ID field
    const d2dIdField = {fieldname: 'door_to_door_id', label: __("Door to Door ID"), fieldtype: 'Data', reqd: false};
    const d2dIdWrapper = $('<div class="col-md-3"></div>').appendTo(d2dIdContainer);
    const d2dIdControl = frappe.ui.form.make_control({
        df: d2dIdField,
        parent: d2dIdWrapper,
        render_input: true
    });
    d2dIdControl.refresh();
    page[d2dIdField.fieldname] = d2dIdControl;

    // Show/Hide fields based on settlement type
    $('#settlement_type').on('change', function() {
        const settlementTypeValue = $(this).val();
        if (settlementTypeValue === 'd2d_id') {
            ulbWardContainer.hide();
            d2dIdContainer.show();
        } else if (settlementTypeValue === 'ulb_ward') {
            ulbWardContainer.show();
            d2dIdContainer.hide();
        }
    }).trigger('change'); // Trigger change event on page load to set initial visibility

    // Create buttons
    const button_group = $(`
        <div class="form-group row">
            <div class="col-sm-12 text-right">
                <button class="btn btn-danger" id="clear_btn">Clear</button>
                <button class="btn btn-primary" id="fix_demand_btn">Fix Demand Record</button>
                <button class="btn btn-primary" id="fix_credit_btn">Fix Credit Record</button>
                <button class="btn btn-primary" id="generate_arrear_btn">Generate Arrear</button>
                <button class="btn btn-primary" id="settle_balances_btn">Settle Balances</button>
            </div>
        </div><hr>
    `).appendTo(demandPage);

    // Add a loading spinner
    const loader = $('<div class="spinner-border text-primary" role="status" style="display: none;"><span class="sr-only">Loading...</span></div>');

    $(demandPage).append(loader);

    // Function to validate fields
    function validate_fields() {
        const missing_fields = [];
        function validate_field(field, field_name) {
            if (!field.get_value()) {
                missing_fields.push(field_name);
            }
        }

        const settlementTypeValue = $('#settlement_type').val();
        if (settlementTypeValue === 'd2d_id') {
            validate_field(page.door_to_door_id, 'Door to Door ID');
        } else if (settlementTypeValue === 'ulb_ward') {
            validate_field(page.ulb, 'ULB');
            validate_field(page.ward, 'Ward');
        }

        return missing_fields;
    }

    // Fix Demand Record Button
    $('#fix_demand_btn').on('click', function() {
        const missing_fields = validate_fields();
        if (missing_fields.length > 0) {
            const message = __('Please select {0}.', [missing_fields.join(' and ')]);
            frappe.msgprint({
                title: __('Missing Fields'),
                indicator: 'orange',
                message: message
            });
            return;
        }
    
        const settlementTypeValue = $('#settlement_type').val(); // Get settlement type
        loader.show();
    
        if (settlementTypeValue === 'd2d_id') {
            frappe.call({
                method: "door_to_door.utils.datautility.fix_demand_record",
                args: { d2did: page.door_to_door_id.get_value() }, // Only pass d2did
                callback: function(r) {
                    loader.hide();
                    if (r.message) {
                        frappe.msgprint({
                            title: __('Success'),
                            indicator: 'Green',
                            message: r.message.message
                        });
                    }
                }
            });
        } else if (settlementTypeValue === 'ulb_ward') {
            frappe.call({
                method: "door_to_door.utils.datautility.get_demand_data_by_ulb_and_ward",
                args: { 
                    ulb: page.ulb.get_value(),
                    ward: page.ward.get_value()
                },
                callback: function(r) {
                    loader.hide();
                    if (r.message) {
                        frappe.msgprint({
                            title: __('Success'),
                            indicator: 'Green',
                            message: r.message.message
                        });
                    }
                }
            });
        }
    });
    
    // Fix Credit Record Button
    $('#fix_credit_btn').on('click', function() {
        const missing_fields = validate_fields();
        if (missing_fields.length > 0) {
            const message = __('Please select {0}.', [missing_fields.join(' and ')]);
            frappe.msgprint({
                title: __('Missing Fields'),
                indicator: 'orange',
                message: message
            });
            return;
        }
    
        const settlementTypeValue = $('#settlement_type').val();
        loader.show();
    
        if (settlementTypeValue === 'd2d_id') {
            frappe.call({
                method: "door_to_door.utils.datautility.fix_credit_record",
                args: { d2did: page.door_to_door_id.get_value() },
                callback: function(r) {
                    loader.hide();
                    if (r.message) {
                        frappe.msgprint({
                            title: __('Success'),
                            indicator: 'Green',
                            message: r.message.message
                        });
                    }
                }
            });
        } else if (settlementTypeValue === 'ulb_ward') {
            frappe.call({
                method: "door_to_door.utils.datautility.fix_credit_records_by_ulb_and_ward",
                args: { 
                    ulb: page.ulb.get_value(), 
                    ward: page.ward.get_value() 
                },
                callback: function(r) {
                    loader.hide();
                    if (r.message) {
                        frappe.msgprint({
                            title: __('Success'),
                            indicator: 'Green',
                            message: r.message.message
                        });
                    }
                }
            });
        }
    });
    
    // Generate Arrear Button
    $('#generate_arrear_btn').on('click', function() {
        const missing_fields = validate_fields();
        if (missing_fields.length > 0) {
            const message = __('Please select {0}.', [missing_fields.join(' and ')]);
            frappe.msgprint({
                title: __('Missing Fields'),
                indicator: 'orange',
                message: message
            });
            return;
        }

        loader.show();

        const settlementTypeValue = $('#settlement_type').val();
        const filters = {};

        if (settlementTypeValue === 'd2d_id') {
            filters.d2did = page.door_to_door_id.get_value();
        } else if (settlementTypeValue === 'ulb_ward') {
            filters.ulb = page.ulb.get_value();
            filters.ward = page.ward.get_value();
        }

        frappe.call({
            method: "door_to_door.utils.arrear.update_arrear_fees",
            args: { filters: JSON.stringify(filters) },
            callback: function(r) {
                loader.hide();
                if (r.message) {
                    if (r.message['message']) {
                            frappe.msgprint({
                                title: __('Success'),
                                indicator: 'Green',
                                message: r.message['message']
                            });
                    } else {
                        frappe.msgprint({
                            title: __('Error'),
                            indicator: 'red',
                            message: __('No message returned from the server.')
                        });
                    }
                }
            }
        });
    });

  // Settle Balances Button
$('#settle_balances_btn').on('click', function() {
    const missing_fields = validate_fields();
    if (missing_fields.length > 0) {
        const message = __('Please select {0}.', [missing_fields.join(' and ')]);
        frappe.msgprint({
            title: __('Missing Fields'),
            indicator: 'orange',
            message: message
        });
        return;
    }

    const settlementTypeValue = $('#settlement_type').val();
    loader.show();

    if (settlementTypeValue === 'd2d_id') {
        frappe.call({
            method: "door_to_door.utils.jobs.fixscreen_run_settlement",
            args: { doc: page.door_to_door_id.get_value() },
            callback: function(r) {
                loader.hide();
                if (r.message) {
                    frappe.msgprint({
                        title: __('Success'),
                        indicator: 'Green',
                        message: r.message.message
                    });
                }
            }
        });
    } else if (settlementTypeValue === 'ulb_ward') {
        frappe.call({
            method: "door_to_door.utils.jobs.fixscreen_run_settlement_ulb_ward",
            args: { 
                ulb: page.ulb.get_value(), 
                ward: page.ward.get_value() 
            },
            callback: function(r) {
                loader.hide();
                if (r.message) {
                    frappe.msgprint({
                        title: __('Success'),
                        indicator: 'Green',
                        message: r.message.message
                    });
                }
            }
        });
    }
});
    $('#clear_btn').on('click', function() {
        page.body.find('.result-container').remove();
        // Clear all fields
        page.door_to_door_id.set_value('');
        page.ulb.set_value('');
        page.ward.set_value('');
    });
}