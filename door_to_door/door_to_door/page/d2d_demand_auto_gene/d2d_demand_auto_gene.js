frappe.pages['d2d-demand-auto-gene'].on_page_load = function(wrapper) {
    var page = frappe.ui.make_app_page({
        parent: wrapper,
        title: 'D2D Demand Auto Generation By D2D ID',
        single_column: true
    });

    page.start = 0;
    page.clear_actions();
    page.clear_menu();
    page.clear_custom_actions();

    const demandPage = $('<div class="noc-page" style="background-color: white; padding: 20px;"></div>').appendTo(page.body);

    $('<hr><h4 class="form-section-heading">Search Criteria</h4>').appendTo(demandPage);

    // Add selection for Demand type
    const settlementType = $(
        `<div class="form-group row">
            <label class="col-sm-2 col-form-label">Demand Type</label>
            <div class="col-sm-10">
                <select class="form-control" id="demand_type">
                    <option value="d2d_id">D2D ID Wise</option>
                    <option value="ulb_ward">ULB & Ward Wise</option>
                </select>
            </div>
        </div>`
    ).appendTo(demandPage);

    // Create containers for input fields
    const ulbWardContainer = $('<div class="ulb-ward-container"></div>').appendTo(demandPage);
    const d2dIdContainer = $('<div class="d2d-id-container"></div>').appendTo(demandPage);
    const fiscalYearContainer = $('<div class="fiscal-year-container"></div>').appendTo(demandPage);

    // ULB and Ward fields
    const ulb_filter = [
        { fieldname: 'ulb', label: __("ULB"), fieldtype: 'Link', options: 'ULB', reqd: true },
        { fieldname: 'ward', label: __("Ward"), fieldtype: 'Link', options: 'Ward', reqd: true, get_query: function() {
            return {
                query: "door_to_door.controllers.queries.get_ward_list",
                filters: {
                    "ulb": page.ulb.get_value()
                }
            };
        }}
    ];

    const ulbWardRow = $('<div class="form-group row"></div>').appendTo(ulbWardContainer);

    ulb_filter.forEach(filter => {
        const field_wrapper = $('<div class="col-md-4"></div>').appendTo(ulbWardRow);
        const field = frappe.ui.form.make_control({
            df: filter,
            parent: field_wrapper,
            render_input: true
        });
        field.refresh();
        page[filter.fieldname] = field;
    });

    // D2D ID field
    const d2dIdField = { fieldname: 'door_to_door_id', label: __("Door to Door ID"), fieldtype: 'Data', reqd: false };
    const d2dIdWrapper = $('<div class="col-md-4"></div>').appendTo(d2dIdContainer);
    const d2dIdControl = frappe.ui.form.make_control({
        df: d2dIdField,
        parent: d2dIdWrapper,
        render_input: true
    });
    d2dIdControl.refresh();
    page[d2dIdField.fieldname] = d2dIdControl;

    // Fiscal Year field
    const fiscalYearField = { fieldname: 'fiscal_year', label: __("Fiscal Year"), fieldtype: 'Link', options: 'Fiscal Year', reqd: true };
    const fiscalYearWrapper = $('<div class="col-md-4"></div>').appendTo(fiscalYearContainer);
    const fiscalYearControl = frappe.ui.form.make_control({
        df: fiscalYearField,
        parent: fiscalYearWrapper,
        render_input: true
    });
    fiscalYearControl.refresh();
    page[fiscalYearField.fieldname] = fiscalYearControl;

    // Demand Type Selection
    $('#demand_type').on('change', function() {
        const demandTypeValue = $(this).val();
        if (demandTypeValue === 'd2d_id') {
            ulbWardContainer.hide();
            d2dIdContainer.show();
        } else if (demandTypeValue === 'ulb_ward') {
            ulbWardContainer.show();
            d2dIdContainer.hide();
        }
        fiscalYearContainer.show(); // Always show fiscal year
    }).trigger('change'); // Trigger change event on page load to set initial visibility

    const button_group = $(`
        <div class="form-group row">
            <div class="col-sm-12 text-right">
                <button class="btn btn-danger" id="clear_btn">Clear</button>
                <button class="btn btn-primary" id="generate_btn">Generate Demand</button>
            </div>
        </div><hr>
    `).appendTo(demandPage);

    const loader = $('<div class="spinner-border text-primary" role="status" style="display: none;"><span class="sr-only">Loading...</span></div>');

    $(demandPage).append(loader);

    $('#generate_btn').on('click', function() {
        const filters = {};

        function check_required_field(field, field_name) {
            if (!field.get_value()) {
                frappe.msgprint({
                    title: __('Warning'),
                    indicator: 'orange',
                    message: __('Please select {0} first.', [field_name])
                });
                return false;
            }
            return true;
        }

        if (!check_required_field(page.fiscal_year, 'Fiscal Year')) return;
        
        filters.fiscal_year = page.fiscal_year.get_value();
        filters.d2d_id = page.door_to_door_id.get_value();
        filters.ulb="0223"
        loader.show();
        
        const demandTypeValue = $('#demand_type').val();
        loader.show();
        console.log("demandTypeValue :", demandTypeValue)
        if (demandTypeValue === 'd2d_id') {
            if (!check_required_field(page.door_to_door_id, 'D2D Id')) return;
            frappe.call({
                method: "door_to_door.door_to_door.doctype.d2d_demand_master.d2d_demand_master.generate_d2d_demand_entries",
                args: { filters: JSON.stringify(filters) },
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
        } else if (demandTypeValue === 'ulb_ward') {
            frappe.call({
                method: "door_to_door.utils.datautility.get_demand_data_by_ulb_and_ward",
                args: { 
                    ulb: page.ulb.get_value(),
                    ward: page.ward.get_value(),
                    fiscal_year: page.fiscal_year.get_value()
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
        fiscalYearControl.set_value('');
        d2dIdControl.set_value('');
        ulb_filter.forEach(filter => {
            page[filter.fieldname].set_value('');
        });
    });
};
