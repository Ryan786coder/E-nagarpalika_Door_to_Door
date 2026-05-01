frappe.pages['d2d-track-search'].on_page_show = function(wrapper) {
    $(wrapper).empty();

    const page = frappe.ui.make_app_page({
        parent: wrapper,
        title: __('Track Application Search'),
        single_column: true,
    });

    $(page.body).addClass("page-layout-main-section");

    page.clear_actions();
    page.clear_menu();
    page.clear_custom_actions();

    const filters = [
        { 
            fieldname: 'ulb', 
            label: __('ULB'), 
            fieldtype: 'Link', 
            options: 'ULB', 
            reqd: true 
        },
        { 
            fieldname: 'status', 
            label: __('Status'), 
            fieldtype: 'Select', 
            options: '\nIn Progress\nPending\nApproved\nRejected\nCompleted' 
        },
        { 
            fieldname: 'application_number', 
            label: __('Application Number'), 
            fieldtype: 'Data' 
        },
        { 
            fieldname: 'mobile_number', 
            label: __('Mobile Number'), 
            fieldtype: 'Data' 
        },
        {
            fieldname: 'ward', 
            label: __('Ward'), 
            fieldtype: 'Link', 
            options: 'Ward', 
          
        },
        {
            fieldname: 'zone', 
            label: __('Zone'), 
            fieldtype: 'Link', 
            options: 'Zone',
            // get_query: () => ({
            //     query: "door_to_door.controllers.queries.get_zone_list",
            //     filters: {
            //         ulb: page.ulb?.get_value(),
            //         ward: page.ward?.get_value()
            //     }
            // })
        },
        {
            fieldname: 'colony', 
            label: __('Colony'), 
            fieldtype: 'Link', 
            options: 'Colony',
            // get_query: () => ({
            //     query: "door_to_door.controllers.queries.get_colony_list",
            //     filters: {
            //         ulb: page.ulb?.get_value(),
            //         ward: page.ward?.get_value(),
            //         zone: page.zone?.get_value()
            //     }
            // })
        }
    ];

    const filterGroup = $('<div class="row"></div>').appendTo(page.body);
    const filterFields = {};

    filters.forEach(df => {
        const col = $('<div class="col-md-3 mb-2"></div>').appendTo(filterGroup);
        const field = frappe.ui.form.make_control({ 
            df, 
            parent: col, 
            render_input: true 
        });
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

    const resultContainer = $('<div class="result-container mt-4"></div>').appendTo(page.body);
    let datatable = null;

    $('#search_btn').on('click', () => handleSearch());
    $('#clear_btn').on('click', () => handleClear());

    page.ulb.$input.on('change', () => clearFields(['ward', 'zone', 'colony']));
    page.ward.$input.on('change', () => clearFields(['zone', 'colony']));
    page.zone.$input.on('change', () => clearFields(['colony']));

    function clearFields(fields) {
        fields.forEach(f => page[f]?.set_value(''));
    }

    function getFilterValues() {
        return Object.fromEntries(
            Object.entries(filterFields).map(([key, field]) => [key, field.get_value()])
        );
    }

    function isOtherFiltersEmpty() {
        return !page.application_number.get_value() &&
               !page.zone.get_value() &&
               !page.colony.get_value() &&
               !page.mobile_number.get_value() &&
               !page.status.get_value();
    }

    function validateFilters() {
        const ulb = page.ulb.get_value();
        const ward = page.ward.get_value();

        if (!ulb) {
            frappe.msgprint({ 
                title: __('Warning'), 
                indicator: 'orange', 
                message: __('Please select ULB first.') 
            });
            return false;
        }


        return true;
    }

    function handleSearch() {
        if (!validateFilters()) return;

        const filters = getFilterValues();
        
        frappe.call({
            method: "door_to_door.door_to_door.page.d2d_track_search.d2d_track_search.get_filtered_data",
            args: { filters: JSON.stringify(filters) },
            freeze: true,
            freeze_message: __("Loading..."),
            callback: (r) => {
                resultContainer.empty();
                
                if (r.message?.connections?.length) {
                    renderDataTable(r.message.connections);
                } else {
                    $('<div class="text-center font-weight-bold p-5" style="background:#eef2ff;">No records found.</div>')
                        .appendTo(resultContainer);
                }
            }
        });
    }

    function handleClear() {
        Object.values(filterFields).forEach(field => field.set_value(''));
        resultContainer.empty();
    }

    function renderDataTable(results) {
        resultContainer.empty();
        $('<h4 class="form-section-heading mb-3"><u>' + __('Search Results') + '</u></h4>')
            .appendTo(resultContainer);

        const tableWrapper = $('<div class="datatable-container"></div>').appendTo(resultContainer);

        const columns = [
            { name: __('Application Type'), id: 'application_type', width: 120, format: () => 'NOC', editable: false },
            { name: __('Status'), id: 'workflow_state', width: 140, editable: false },
            { name: __('Application No'), id: 'name', width: 160, editable: false },
            { name: __('Door to Door ID'), id: 'door_to_door_id', width: 160, editable: false },
            { name: __('Ward'), id: 'ward1', width: 120, editable: false },
            { name: __('Zone'), id: 'zone1', width: 120, editable: false },
            { name: __('Colony'), id: 'colony1', width: 150, editable: false },
            { name: __('Mobile No'), id: 'mobile_number_1', width: 130, editable: false },
            { 
                name: __('Created On'), 
                id: 'creation', 
                width: 130, 
                format: value => frappe.datetime.str_to_user(value) 
            },
            { name: __('Applied By'), id: 'owner', width: 130, editable: false }
            // ,
            // { 
            //     name: __('Approved On'), 
            //     id: 'approved_on', 
            //     width: 130,
            //     format: value => value ? frappe.datetime.str_to_user(value) : ''
            // }
        ];

        datatable = new frappe.DataTable(tableWrapper[0], {
            columns: columns,
            data: results,
            layout: "fixed",
            serialNoColumn: false,
            noDataMessage: __("No records found"),
            cellHeight: 40,
        });

        $(tableWrapper).on('click', '.dt-row', function() {
            const rowIndex = $(this).data('row-index');
            const rowData = results[rowIndex];
            if (rowData?.name) handleRowClick(rowData.name);
        });
    }

    function handleRowClick(applicationNumber) {
        frappe.model.with_doctype('D2D Track App', function() {
            const doc = frappe.model.get_new_doc('D2D Track App');
            doc.application_number = applicationNumber;
            frappe.set_route('Form', 'D2D Track App', doc.name);
        });
    }
};