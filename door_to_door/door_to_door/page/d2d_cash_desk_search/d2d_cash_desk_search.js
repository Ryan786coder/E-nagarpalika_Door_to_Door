frappe.pages['d2d-cash-desk-search'].on_page_show = function(wrapper) {
    $(wrapper).empty();
    var page = frappe.ui.make_app_page({
        parent: wrapper,
        title: 'Cashdesk Search',
        single_column: true
    });
    page.wrapper = $(wrapper);
    page.start = 0;
    page.clear_actions();
    page.clear_menu();
    page.clear_custom_actions();
    frappe.call({
        method: "door_to_door.utils.common.is_bulk_user",
        asynch:false,
        freeze: true,
        freeze_message: __("Loading Cashdesk"),
        callback: function(r) {
            page.is_bulk_user = r.message;
        }
    }); 
    const filters = [
        { fieldname: 'ulb', label: __("ULB"), fieldtype: 'Link', options: 'ULB', reqd: true },
        { fieldname: 'd2d_id', label: __("Door to Door ID"), fieldtype: 'Data' },
        { fieldname: 'old_door_to_door_id', label: __("Old Door to Door ID"), fieldtype: 'Data' },
        { fieldname: 'property_id', label: __("Property ID"), fieldtype: 'Data' },
        { fieldname: 'old_property_id', label: __("Old Property ID"), fieldtype: 'Data' },
        { fieldname: 'samagra_id', label: __("Samagra ID"), fieldtype: 'Data' },
        { fieldname: 'mobile_number', label: __("Mobile Number"), fieldtype: 'Data' },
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
        {
            fieldname: 'colony',
            label: __("Colony"),
            fieldtype: 'Link',
            options: 'Colony',
            get_query: function () {
                return {
                    query: "door_to_door.controllers.queries.get_colony_list",
                    filters: {
                        ulb: page.ulb.get_value(),
                        ward: page.ward.get_value(),
                        zone: page.zone.get_value()
                    }
                };
            }
        },
        {
            fieldname: "is_bulk_connection",
            label: __("Is Bulk Connection"),
            fieldtype: "Select",
            options: "\nYes\nNo",
            default: "No"
        },
        { fieldname: 'consumer_name', label: page.is_bulk_user ? __('Proprietor Name') : __('Consumer Name'), fieldtype: 'Data' },
        {
            fieldname: "trade_id",
            label: __("Trade License Number"),
            fieldtype: "Data"
        }
    ];

    frappe.require('assets/door_to_door/js/d2d_report.js', function () {

        d2d_report.filters_load(page, filters);


        let permitted_ulb = frappe.defaults.get_user_permissions();
        const ulb = permitted_ulb.ULB && permitted_ulb.ULB.length > 0
            ? permitted_ulb.ULB[0].doc
            : null;
        page.ulb.set_value(ulb);
        page.old_door_to_door_id.toggle(true);

        page.is_bulk_connection.$input.on("change", function () {
            if (page.is_bulk_connection.get_value() === "Yes") {
                page.old_door_to_door_id.set_value("");
                page.old_door_to_door_id.toggle(false);
            } else {
                page.old_door_to_door_id.toggle(true);
            }
        });

        const method = "door_to_door.door_to_door.page.d2d_cash_desk_search.d2d_cash_desk_search.get_d2d_cashdesk_records";
        const table_title = __("Door To Door Connection Details");
        const page_template = "";
        const base_columns = [
            {
                id: 'name', name: __('Consumer ID'), width: 150,
                format: (value, row) => {
                    const colorStyle = row.correction_required ? 'color:red;' : '';
                    return `<a href="#" class="d2dcd-id" data-id="${value}" data-row='${JSON.stringify(row)}' style="${colorStyle}">${value}</a>`;
                }
            },
            { id: 'old_door_to_door_id', name: __('Old D2D ID'), width: 200, editable: false },
            { id: 'applicant_name_in_english', name: page.is_bulk_user ? __('Proprietor Name') : __('Consumer Name'), width: 300 ,editable: false},
            { id: 'address', name: __('Address'), width: 350, editable: false },
            { id: 'ward', name: __('Ward'), width: 120, editable: false },
            { id: 'zone', name: __('Zone'), width: 120, editable: false },
            { id: 'colony', name: __('Colony'), width: 120, editable: false },
            { id: 'mobile_number', name: __('Mobile No.'), width: 120, editable: false },
            { id: 'remark', name: __('Remarks'), width: 120, editable: false },
            { id: 'property_type', name: __('Property Type'), width: 120, editable: false },
            { id: 'connection_type', name: __('Connection Usage Sub Type'), width: 200, editable: false },
            { id: 'rate_zone', name: __('Connection Rate Zone'), width: 200, editable: false },
            { id: 'correction_required', name: __('Correction Required'), hidden: true, editable: false }
        ];
        
        d2d_report.set_call_data(filters, method, table_title, base_columns, page_template);

        page.allData = [];

        $(document).off('click', '.d2dcd-id').on('click', '.d2dcd-id', function (e) {
            e.preventDefault();
            e.stopPropagation();

            const d2d_id = $(this).data('id');
            const rowDataStr = $(this).data('row');

            let rowData = null;
            try {
                if (rowDataStr) {
                    rowData = typeof rowDataStr === 'string' ? JSON.parse(rowDataStr) : rowDataStr;
                }
            } catch (err) {
                console.warn('Could not parse row data:', err);
            }

            if (!rowData && page.allData.length > 0) {
                rowData = page.allData.find(row => String(row.name) === String(d2d_id));
            }

            if (rowData && rowData.correction_required) {
                const correctionRequiredCount = page.allData.filter(row => row.correction_required).length;
                if (typeof door_to_door !== 'undefined' && door_to_door.getRedFlagFieldsAndOpenDialog) {
                    door_to_door.getRedFlagFieldsAndOpenDialog("D2D Connection", d2d_id, correctionRequiredCount, page);
                }
            } else if (d2d_id) {
                frappe.new_doc("Cash Desk", { d2d_id: d2d_id });
            }
        });

        $('.search-btn').on('click', function () {
            $('.result-container').remove();

            if (!page.ulb.get_value()) {
                frappe.msgprint(__('Please select ULB first'));
                return;
            }
            
            const filters_data = d2d_report.get_filter_values(page, filters);
            if (!filters_data) return;

            d2d_report.fetch_data(page, filters_data, method).then((data) => {

                if (!data || !data.length) {
                    display_no_results_message(page);
                    return;
                }

                page.allData = data;
                let final_columns = [...base_columns];

                if (page.is_bulk_connection.get_value() === "Yes") {
                    final_columns = final_columns.filter(c => c.id !== 'old_door_to_door_id');
                    final_columns.push(
                        { id: 'property_owner_name', name: __('Owner Name'), width: 200, editable: false },
                        { id: 'firm_name', name: __('Organization Name'), width: 150, editable: false },
                        { id: 'alternate_mobile', name: __('Alternate Mobile No.'), width: 120, editable: false }
                    );
                }

                if (page.trade_id.get_value()) {
                    final_columns.push(
                        { id: 'trade_id', name: __('Trade License Number'), width: 150, editable: false }
                    );
                }

                // ✅ render_table returns the container — use scoped .find() to get .total-section
                // This avoids global DOM search race condition on hard refresh
                const table_container = d2d_report.render_table(page, table_title);
                $('.button-container').hide();

                const table = table_container.find('.total-section');

                data = data.map(row => {
                if (row.firm_name && String(row.bulk_property_type) === "0") {
                        row.applicant_name_in_english = row.applicant_name_in_english
                            ? `${row.firm_name} C/O ${row.applicant_name_in_english}`
                            : row.firm_name;
                    }
                    return row;
                });

                d2d_report.set_datatable(table, final_columns, data);
                d2d_report.update_pagination(page, table);
            });
        });

        $("#clear_btn").on("click", function () {
            $(page.body).find('.transaction-table, .result-container').remove();
            page.allData = [];
        });
    });
};

function display_no_results_message(page) {
    $(page.body).find('.transaction-table').remove();
    $(page.body).find('.total-collection').remove();

    $('<div class="result-container" style="padding:200px;text-align:center;font-weight:bold;background:#eef2ff;">No Door to Door data found based on the selected filter.</div>')
        .appendTo(page.body);
}