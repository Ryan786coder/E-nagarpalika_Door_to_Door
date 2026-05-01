frappe.pages['citizen-action-item'].on_page_show = function (wrapper) {
    $(wrapper).empty();

    const page = frappe.ui.make_app_page({
        parent: wrapper,
        title: __('Citizen Action Item'),
        single_column: true,
    });

    $(page.body).addClass("page-layout-main-section");

    page.clear_actions();
    page.clear_menu();
    page.clear_custom_actions();


    const filters = [
        { fieldname: 'ulb', label: __('ULB'), fieldtype: 'Link', options: 'ULB', reqd: true },
        { fieldname: 'application_number', label: __('Application Number'), fieldtype: 'Data' },
        { fieldname: 'mobile_number', label: __('Mobile Number'), fieldtype: 'Data' },
        { fieldname: 'ward', label: __('Ward'), fieldtype: 'Link', options: 'Ward' },
        { fieldname: 'zone', label: __('Zone'), fieldtype: 'Link', options: 'Zone' },
        { fieldname: 'colony', label: __('Colony'), fieldtype: 'Link', options: 'Colony' },
        {
            fieldname: 'status', label: __('Status'), fieldtype: 'Select',
            options: '\nDocument Verified\nDocument Verification\nApproved\nRejected'
        },
        { fieldname: 'from_date', label: __('From Date'), fieldtype: 'Date' },
        { fieldname: 'to_date', label: __('To Date'), fieldtype: 'Date' },
    ];

    const filterGroup = $('<div class="row"></div>').appendTo(page.body);
    const filterFields = {};

    filters.forEach(df => {
        const col = $('<div class="col-md-3 mb-2"></div>').appendTo(filterGroup);
        const field = frappe.ui.form.make_control({ df, parent: col, render_input: true });
        field.refresh();
        filterFields[df.fieldname] = field;
        page[df.fieldname] = field;
    });

    const buttonGroup = $(`
        <div class="form-group row mt-4">
            <div class="col-sm-12 text-right">
                <button class="btn btn-outline-danger mr-2" id="clear_btn">${__('Clear')}</button>
                <button class="btn btn-primary" id="search_btn">${__('Search')}</button>
            </div>
        </div>
    `).appendTo(page.body);

    $('#search_btn').on('click', () => {
        if (!page.ulb.get_value()) {
            frappe.msgprint(__('Please select ULB first.'));
            return;
        }

        const filter_values = getFilterValues(filterFields);
        fetchAndDisplayResults(filter_values);
    });

    $('#clear_btn').on('click', () => {
        Object.values(filterFields).forEach(field => field.set_value(''));
        page.body.find('.result-container').remove();
    });

    // Pre-fill status if routed
    if (frappe.route_options?.workflow_state) {
        page.status.set_value(frappe.route_options.workflow_state);
        setTimeout(() => $('#search_btn').click(), 3000);
    }

    // Clear dependent fields
    page.ulb.$input.on('change', () => clearFields(['ward', 'zone', 'colony']));
    page.ward.$input.on('change', () => clearFields(['zone', 'colony']));
    page.zone.$input.on('change', () => clearFields(['colony']));

    function clearFields(fields) {
        fields.forEach(f => page[f]?.set_value(''));
    }

    function getFilterValues(fields) {
        return Object.fromEntries(
            Object.entries(fields)
                .map(([key, field]) => [key, field.get_value()])
                .filter(([, val]) => val)
        );
    }

    function fetchAndDisplayResults(filters) {
        frappe.call({
            method: "door_to_door.door_to_door.page.citizen_action_item.citizen_action_item.get_filtered_data",
            args: { filters: JSON.stringify(filters) },
            freeze: true,
            freeze_message: __("Loading..."),
            callback: (r) => {
                page.body.find('.result-container').remove();
                if (r.message?.connections?.length) {
                    renderDataTable(r.message.connections);
                } else {
                    $('<div class="result-container text-center font-weight-bold p-5" style="background:#eef2ff;">No records found.</div>').appendTo(page.body);
                }
            }
        });
    }

    function renderDataTable(results) {
        const container = $('<div class="result-container mt-4"></div>').appendTo(page.body);
        $('<h4 class="form-section-heading mb-3"><u>' + __('Action Items') + '</u></h4>').appendTo(container);

        const tableWrapper = $('<div class="datatable-container"></div>').appendTo(container);

        const columns = [
            { name: __('Application No'), id: 'application_number', width: 170, editable: false },
            { name: __('Status'), id: 'connection_status', width: 160, editable: false },
            { name: __('Ward'), id: 'ward', width: 120, editable: false },
            { name: __('Zone'), id: 'zone', width: 120, editable: false },
            { name: __('Colony'), id: 'colony', width: 140, editable: false },
            { name: __('Mobile No'), id: 'mobile_number', width: 140, editable: false },
            { name: __('Created On'), id: 'creation', width: 140, format: value => frappe.datetime.str_to_user(value), editable: false },
            { name: __('Applied By'), id: 'owner', width: 140, editable: false },
            { name: __('Modified On'), id: 'modified', width: 140, format: value => frappe.datetime.str_to_user(value), editable: false }
        ];

        const datatable = new frappe.DataTable(tableWrapper[0], {
            columns: columns,
            data: results,
            layout: "fixed",
            serialNoColumn: false,
            noDataMessage: __("No records found"),
        });

        $(tableWrapper).on('click', '.dt-row', function () {
			const rowIndex = $(this).data('row-index');
			const rowData = results[rowIndex];
			if (rowData?.application_number) handleRowClick(rowData);
		});
    }

    function handleRowClick(rowData) {
    frappe.call({
        method: "door_to_door.door_to_door.page.citizen_action_item.citizen_action_item.create_or_fetch_action_item",
        args: { d2d_application_id: rowData.application_number },
        callback: function(res) {
            if(res.message?.name){
                frappe.set_route('Form', 'Citizen Side Action Item', res.message.name);
            }
        }
    });
}
};
