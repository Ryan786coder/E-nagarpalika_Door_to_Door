frappe.pages['d2d-freeze-connection'].on_page_show = function (wrapper) {
    $(wrapper).empty();
    var page = frappe.ui.make_app_page({
        parent: wrapper,
        title: 'Freeze/Unfreeze Connection',
        single_column: true
    });

    page.start = 0;
    page.clear_actions();
    page.clear_menu();
    page.clear_custom_actions();

    const filters = [
        { fieldname: 'ulb', label: __("ULB"), fieldtype: 'Link', options: 'ULB', reqd: true },
        {
            fieldname: "action_type", label: __("Type"), fieldtype: "Select", reqd: true, options: [
                { value: "Freeze", label: "Freeze" },
                { value: "Unfreeze", label: "Unfreeze" }
            ]
        },
        { fieldname: 'd2d_id', label: __("Door to Door ID"), fieldtype: 'Data' },
        {
            fieldname: 'ward', label: __('Ward'), fieldtype: 'Link', options: 'Ward', get_query: function () {
                return {
                    query: "property_tax.controllers.queries.get_ward_filter",
                    filters: { "ulb_city_code": page.ulb.get_value() }
                };
            }
        },
        {
            fieldname: 'zone', label: __('Zone'), fieldtype: 'Link', options: 'Zone', get_query: function () {
                return {
                    query: "property_tax.controllers.queries.get_zone_filter",
                    filters: { "ulb_city_code": page.ulb.get_value() }
                };
            }
        },
        {
            fieldname: 'colony', label: __("Colony"), fieldtype: 'Link', placeholder: 'Select', options: 'Colony', get_query: function () {
                return {
                    query: "door_to_door.controllers.queries.get_colony_list",
                    filters: {
                        "ulb": page.ulb.get_value(),
                        "ward": page.ward.get_value(),
                        "zone": page.zone.get_value()
                    }
                };
            }
        },
        { fieldname: 'property_id', label: __("Property ID"), fieldtype: 'Data' },
        { fieldname: 'mobile_number', label: __("Mobile Number"), fieldtype: 'Data' },
    ];

    frappe.require('assets/enp_theme/js/enp_report.js', function () {
        enp_reportPage.filters_load(page, filters);

        let permitted_ulb = frappe.defaults.get_user_permissions();
        const ulb = permitted_ulb.ULB && permitted_ulb.ULB.length > 0 ? permitted_ulb.ULB[0].doc : null;
        page.ulb.set_value(ulb);

        let method = "door_to_door.door_to_door.page.d2d_freeze_connection.d2d_freeze_connection.get_d2d_freeze_connections";
        const table_title = __("Door To Door Connection Details");
        let page_template = "";

        const columns = [
            {
                id: 'name', name: __('Door To Door ID'), width: 150,
                format: (value) => value ? `<a href="#" class="d2d-id" data-id="${value}">${value}</a>` : '',
                editable: false
            },
            { id: 'old_door_to_door_id', name: __('Old Door To Door ID'), width: 200, editable: false },
            { id: 'applicant_name_in_english', name: __('Name'), width: 200, editable: false },
            { id: 'address', name: __('Address'), width: 350, editable: false },
            { id: 'ward', name: __('Ward'), width: 120, editable: false },
            { id: 'zone', name: __('Zone'), width: 120, editable: false },
            { id: 'colony', name: __('Colony'), width: 120, editable: false },
            { id: 'property_type', name: __('Connection Type'), width: 120, editable: false },
            { id: 'usage_factor', name: __('Usage Factor'), width: 120, editable: false },
            { id: 'rate_zone', name: __('Rate Zone'), width: 200, editable: false },
            { id: 'usage_factor_quantity', name: __('Quantity (In Ton, KG, Area)'), width: 200, editable: false },
        ];

        enp_reportPage.set_call_data(filters, method, table_title, columns, page_template);

        $('.search-btn').on('click', function () {
            $('.result-container').remove();

            const ulb = page.ulb.get_value();
            const type = page.action_type.get_value();

            if (!ulb) {
                frappe.msgprint({ title: __('Warning'), indicator: 'orange', message: __('Please select ULB first.') });
                return;
            }
            if (!type) {
                frappe.msgprint({ title: __('Warning'), indicator: 'orange', message: __('Please select Connection Type.') });
                return;
            }

            page.current_page = 1;
            page.page_size = 25;

            const filters_data = enp_reportPage.get_filter_values(page, filters);

            enp_reportPage.fetch_data(page, filters_data, method).then((data) => {
                enp_reportPage.store_data(data);

                if (!data || !data.length) {
                    display_no_results_message(page);
                    return;
                }

                $('.result-container').remove();
                const table_wrapper = enp_reportPage.render_table(page, table_title);
                $('.button-container').hide();

                const table = $('.total-section');
                enp_reportPage.set_datatable(table, columns, data);
                enp_reportPage.update_pagination(page, table);

                $(table).on('click', '.d2d-id', function (e) {
                    e.preventDefault();
                    const d2d_id = $(this).attr('data-id');
                    if (d2d_id) {
                        frappe.new_doc("D2D Freeze", { door_to_door_id: d2d_id });
                    }
                });
            });
        });

        $("#clear_btn").on("click", function () {
            $(".total-section").remove();
            $(".total-collection").remove();
            $('.result-container').remove();
        });
    });
};

function display_no_results_message(page) {
    $('.total-section').remove();
    $('.total-collection').remove();

    const result_container = $('<div class="result-container"></div>').appendTo(page.body);
    $('<div>No Door to Door Freeze/UnFreeze Connection found based on the selected filter.</div>').css({
        'text-align': 'center',
        'font-weight': 'bold',
        'padding': '200px',
        'color': '#000000',
        'background-color': '#eef2ff',
        'border': '2px solid #000000',
        'border-radius': '5px'
    }).appendTo(result_container);
}

