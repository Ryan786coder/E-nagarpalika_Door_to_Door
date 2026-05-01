frappe.pages['demand-search-modifi'].on_page_show = function (wrapper) {
    $(wrapper).empty();
    var page = frappe.ui.make_app_page({
        parent: wrapper,
        title: 'Demand Modification',
        single_column: true,
    });
    page.start = 0;
    page.clear_actions();
    page.clear_menu();
    page.clear_custom_actions();

    frappe.call({
        method: "door_to_door.utils.common.is_bulk_user",
        freeze: true,
        freeze_message: __("Loading Demand Modification"),
        callback: function (r) {
            page.is_bulk_user = r.message || false;

            const filters = [
                { fieldname: 'ulb', label: __("ULB"), fieldtype: 'Link', options: 'ULB', reqd: true },
                { fieldname: 'door_to_door_id', label: __("Door to Door ID"), fieldtype: 'Data' },
                { fieldname: 'old_door_to_door_id', label: __("Old Door to Door ID"), fieldtype: 'Data' },
                { fieldname: 'property_id', label: __("Property ID"), fieldtype: 'Data' },
                {
                    fieldname: 'ward',
                    label: __('Ward'),
                    fieldtype: 'Link',
                    options: 'Ward',
                    get_query: function () {
                        return {
                            query: "property_tax.controllers.queries.get_ward_filter",
                            filters: { ulb_city_code: page.ulb.get_value() }
                        };
                    }
                },
                {
                    fieldname: 'zone',
                    label: __('Zone'),
                    fieldtype: 'Link',
                    options: 'Zone',
                    get_query: function () {
                        return {
                            query: "property_tax.controllers.queries.get_zone_filter",
                            filters: { ulb_city_code: page.ulb.get_value() }
                        };
                    }
                },
                { fieldname: 'mobile_number', label: __("Mobile Number"), fieldtype: 'Data' },
                // ✅ page.is_bulk_user is set before this line executes
                {
                    fieldname: 'consumer_name',
                    label: page.is_bulk_user ? __('Proprietor Name') : __('Consumer Name'),
                    fieldtype: 'Data'
                },
            ];

            frappe.require('assets/door_to_door/js/d2d_report.js', function () {

                d2d_report.filters_load(page, filters);

                let permitted_ulb = frappe.defaults.get_user_permissions();
                const ulb = permitted_ulb.ULB && permitted_ulb.ULB.length > 0
                    ? permitted_ulb.ULB[0].doc
                    : null;
                page.ulb.set_value(ulb);

                const method = "door_to_door.door_to_door.page.demand_search_modifi.demand_search_modifi.check_door_to_door_match";
                const table_title = __("Door To Door Demand Modification");
                const page_template = "";

                // ✅ page.is_bulk_user is set — column label is correct on first render
                const columns = [
                    {
                        id: 'name', name: __('Door to Door ID'), width: 150,
                        format: (value, row) => {
                            return `<a href="#" class="d2d-id" data-id="${value}">${value}</a>`;
                        },
                        editable: false
                    },
                    { id: 'applicant_name_in_english', name: page.is_bulk_user ? __('Proprietor Name') : __('Consumer Name'), width: 250, editable: false },
                    { id: 'ward', name: __('Ward'), width: 120, editable: false },
                    { id: 'zone', name: __('Zone'), width: 120, editable: false },
                    { id: 'colony', name: __('Colony'), width: 250, editable: false },
                    { id: 'connection_type', name: __('Connection Type'), width: 200, editable: false },
                    { id: 'mobile_number', name: __('Mobile No.'), width: 200, editable: false }
                ];

                d2d_report.set_call_data(filters, method, table_title, columns, page_template);

                $('.search-btn').on('click', function () {
                    $('.result-container').remove();

                    if (!page.ulb.get_value()) {
                        frappe.msgprint({
                            title: __('Warning'),
                            indicator: 'orange',
                            message: __('Please select ULB first.')
                        });
                        return;
                    }

                    page.current_page = 1;
                    page.page_size = 25;

                    const filters_data = d2d_report.get_filter_values(page, filters);
                    if (!filters_data) return;

                    d2d_report.fetch_data(page, filters_data, method).then((data) => {
                        d2d_report.store_data(data);

                        if (!data || !data.length) {
                            display_no_results_message(page);
                            return;
                        }

                        // ✅ Use scoped .find() on returned container — no global DOM race condition
                        const table_container = d2d_report.render_table(page, table_title);
                        $('.button-container').hide();

                        const table = table_container.find('.total-section');

                        d2d_report.set_datatable(table, columns, data);
                        d2d_report.update_pagination(page, table);

                        table.on('click', '.d2d-id', function (e) {
                            e.preventDefault();
                            const d2d_id = $(this).attr('data-id');
                            if (d2d_id) {
                                frappe.new_doc("D2D Demand Modification", { d2d_id: d2d_id });
                            }
                        });
                    });
                });

                $("#clear_btn").on("click", function () {
                    $(page.body).find('.transaction-table, .result-container').remove();
                });
            });
        }
    });
};

function display_no_results_message(page) {
    $(page.body).find('.transaction-table').remove();
    $(page.body).find('.total-collection').remove();

    const result_container = $('<div class="result-container"></div>').appendTo(page.body);
    $('<div>No Door to Door Demand Modification data found based on the selected filter.</div>').css({
        'text-align': 'center',
        'font-weight': 'bold',
        'padding': '200px',
        'color': '#000000',
        'background-color': '#eef2ff',
        'border': '2px solid #000000',
        'border-radius': '5px'
    }).appendTo(result_container);
}