frappe.pages['d2d-delete-bill-paym'].on_page_show = function(wrapper) {
    $(wrapper).empty();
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
    $('<h4 class="form-section-heading">Search Criteria</h4>').appendTo(nocPage);
    const ulb_filter = [
        { fieldname: 'door_to_door_id', label: __("Connection ID"), fieldtype: 'Data', placeholder: 'Enter' },
        { fieldname: 'receipt_number', label: __("Receipt Number"), fieldtype: 'Data', placeholder: 'Enter' },
        { fieldname: 'mobile_number', label: __("Mobile Number"), fieldtype: 'Data', placeholder: 'Enter' }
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
                <button class="btn btn-outline-danger border border-danger clear-btn btn-md px-5 mr-2" id="clear_btn">Clear</button>
                <button class="btn btn-primary search-btn btn-md px-5" id="search_btn">Search</button>
            </div>
        </div>
    `).appendTo(nocPage);

    $('#search_btn').on('click', function() {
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
        filters.mobile_number = page.mobile_number.get_value();
        filters.receipt_number = page.receipt_number.get_value();
        filters['door_to_door_id'] = door_to_door_id;

        search_Door_to_Door(filters, page);
    });
    $('#clear_btn').on('click', function() {
        page.body.find('.result-container').remove();
        ulb_filter.forEach(filter => {
            page[filter.fieldname].set_value('');
        });
    });
}

function search_Door_to_Door(filters, page) {
    page.body.find('.result-container').remove();
    frappe.call({
        method: 'door_to_door.door_to_door.page.d2d_delete_bill_paym.d2d_delete_bill_paym.get_d2d_connections',
        args: { filters: JSON.stringify(filters) },
        callback: function(r) {
            if (r.message) {
                const results = r.message.data;
                display_results(results, page);
            } else {
                display_no_results_message(page);
            }
        }
    });
}
function display_results(results, page) {
    const nocPage = page.body.find('.layout-main-section.page-layout-main-section');

    const result_container = $('<div class="result-container" style="background-color: white; padding: 20px;"></div>').appendTo(nocPage);
    if (results.length === 0) {
        display_no_results_message(page);
        return;
    }

    const table = $(`
        <style>
            .table thead {
                background-color: #eef2ff;
            }
            .table thead th {
                font-weight: inherit; /* Set font-weight to normal */
            }
            .table tbody tr:hover {
                background-color: #f5f5f5;
            }
        </style>
        <table class="table table-bordered" style="border-collapse: separate; border-spacing: 0; border-radius: 9px; overflow: hidden; border: 1px solid #D9D9D9;">
            <thead>
                <tr>
                    <th style="border: none; text-align: center;">Consumer ID</th>
                    <th style="border: none; text-align: center;">Old ID</th>
                    <th style="border: none; text-align: center;">Name</th>
                    <th style="border: none; text-align: center;">Address</th>
                    <th style="border: none; text-align: center;">Ward</th>
                    <th style="border: none; text-align: center;">Zone</th>
                    <th style="border: none; text-align: center;">Colony</th>
                    <th style="border: none; text-align: center;">Mobile No.</th>
                    <th style="border: none; text-align: center;">Property Type</th>
                    <th style="border: none; text-align: center;">Connection Type</th>
                    <th style="border: none; text-align: center;">Usage Factor</th>
                </tr>
            </thead>
            <tbody></tbody>
        </table>
    `).appendTo(result_container);
    

    results.forEach(result => {
        const row = $(`
            <tr>
                <td style="border: none; text-align: center;" class="consumer-id" data-id="${result.name}">${result.name || "N/A"}</td>
                <td style="border: none; text-align: center;">${result.old_property_id || "N/A"}</td>
                <td style="border: none; text-align: center;">${result.applicant_name_in_english || "N/A"}</td>
                <td style="border: none; text-align: center;">${result.address || "N/A"}</td>
                <td style="border: none; text-align: center;">${result.ward_name || "N/A"}</td>
                <td style="border: none; text-align: center;">${result.zone_name || "N/A"}</td>
                <td style="border: none; text-align: center;">${result.colony || "N/A"}</td>
                <td style="border: none; text-align: center;">${result.mobile_number || "N/A"}</td>
                <td style="border: none; text-align: center;">${result.property_type || "N/A"}</td>
                <td style="border: none; text-align: center;">${result.connection_type || "N/A"}</td>
                <td style="border: none; text-align: center;">${result.usage_factor || "N/A"}</td>
            </tr>
        `).appendTo(table.find('tbody'));
        row.find('.consumer-id').on('click', function() {
            const id = $(this).data('id');
            const params = new URLSearchParams({ d2d_id: id });
            const receipt_number = page.receipt_number.get_value();

            if (receipt_number) {
                sessionStorage.setItem("receipt_id", receipt_number);
            }

            const newUrl = `/app/delete-bill-payment-receipt-details?${params.toString()}`;
            window.location.href = newUrl;
        });
    });
}

function display_no_results_message(page) {
    const nocPage = page.body.find('.layout-main-section.page-layout-main-section');
    const result_container = $('<div class="result-container"></div>').appendTo(nocPage);
    $('<div>No Door to Door data found based on the selected filter.</div>').css({
        'text-align': 'center',
        'font-weight': 'bold',
        'padding': '50px',
        'color': '#333',
        'background-color': '#f8f9fa',
        'border': '1px solid #ddd',
        'border-radius': '4px',
        'margin-top': '20px'
    }).appendTo(result_container);
}
