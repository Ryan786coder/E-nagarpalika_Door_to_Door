frappe.pages['d2d-apply-for-noc'].on_page_show = function(wrapper) {
    $(wrapper).empty();
    var page = frappe.ui.make_app_page({
        parent: wrapper,
        title: __("Apply For NOC"),
        single_column: true
    });

    $(page.body).addClass("page-layout-main-section");

    page.start = 0;
    page.clear_actions();
    page.clear_menu();
    page.clear_custom_actions();
    page.current_page = 1;
    page.limit = 20;
    page.connections = [];
    page.dataTable = null;

    $(`<h4 class="form-section-heading-fm-trd-itm">${__("Search Criteria")}</h4>`).appendTo(page.body);

    const filters = [
        { fieldname: 'ulb', label: __("ULB"), fieldtype: 'Link', options: 'ULB', reqd: true, placeholder: 'Select ULB' },
        { fieldname: 'd2d_id', label: __("Door to Door ID"), fieldtype: 'Data', placeholder: 'Enter' },
        { fieldname: 'old_door_to_door_id', label: __("Old Door to Door ID"), fieldtype: 'Data', placeholder: 'Enter' },
        { fieldname: 'property_id', label: __("Property ID"), fieldtype: 'Data', placeholder: 'Enter' },
        { fieldname: 'old_property_id', label: __("Old Property ID"), fieldtype: 'Data', placeholder: 'Enter' },
        { fieldname: 'samagra_id', label: __("Samagra ID"), fieldtype: 'Data', placeholder: 'Enter' },
        { fieldname: 'mobile_number', label: __("Mobile Number"), fieldtype: 'Data', placeholder: 'Enter' },
        { fieldname: 'ward', label: __('Ward'), fieldtype: 'Link', placeholder: 'Select', options: 'Ward' },
        { fieldname: 'zone', label: __("Zone"), fieldtype: 'Link', placeholder: 'Select', options: 'Zone' },
        { fieldname: 'colony', label: __("Colony"), fieldtype: 'Link', placeholder: 'Select', options: 'Colony' }
    ];

    const filterGroup = $('<div class="row"></div>').appendTo(page.body);
    const filterFields = {};

    filters.forEach((filter) => {
        const fieldWrapper = $('<div class="col-md-3"></div>').appendTo(filterGroup);
        const field = frappe.ui.form.make_control({
            df: filter,
            parent: fieldWrapper,
            render_input: true,
        });
        field.refresh();

        filterFields[filter.fieldname] = field;
        page[filter.fieldname] = field;
    });

    // Setup field dependencies
    page.ulb.$input.on('change', function() {
        clear_dependent_fields(page, 'ward', 'zone', 'colony');
        if (page.ulb.get_value()) {
            page.ward.set_query(get_ward_query(page));
        }
    });

    page.ward.$input.on('change', function() {
        clear_dependent_fields(page, 'zone', 'colony');
        if (page.ward.get_value()) {
            page.zone.set_query(get_zone_query(page));
        }
    });

    page.zone.$input.on('change', function() {
        clear_dependent_fields(page, 'colony');
        if (page.zone.get_value()) {
            page.colony.set_query(get_colony_query(page));
        }
    });

    const buttonGroup = $(`
        <div class="form-group row mt-4">
            <div class="col-sm-12 text-right">
                <button class="btn btn-outline-danger border border-danger clear-btn btn-md px-5 mr-2" id="clear_btn_d2d_noc">${__('Clear')}</button>
                <button class="btn btn-primary search-btn btn-md px-5" id="search_btn_d2d_noc">${__('Search')}</button>
            </div>
        </div>
    `).appendTo(page.body);

    $("#search_btn_d2d_noc").on("click", () => {
        const ulb = page.ulb.get_value();
        if (!ulb) {
            frappe.msgprint({
                title: __('Warning'),
                indicator: 'orange',
                message: __('Please select ULB first.')
            });
            return;
        }
        
        const mobile_number = page.mobile_number.get_value();
        if (mobile_number && !/^\d{10}$/.test(mobile_number)) {
            frappe.msgprint({
                title: __('Invalid Input'),
                indicator: 'red',
                message: __('Please enter a valid 10-digit mobile number.')
            });
            return;
        }

        const filters = getFilterValues(filterFields);
        page.current_page = 1;
        searchConnections(filters, page.current_page);
    });

    $("#clear_btn_d2d_noc").on("click", () => {
        clearFilters(filterFields);
        clearResults();
    });

    function get_ward_query(page) {
        return {
            query: "door_to_door.controllers.queries.get_ward_list",
            filters: { "ulb": page.ulb.get_value() }
        };
    }

    function get_zone_query(page) {
        return {
            query: "door_to_door.controllers.queries.get_zone_list",
            filters: {
                "ulb": page.ulb.get_value(),
                "ward": page.ward.get_value()
            }
        };
    }

    function get_colony_query(page) {
        return {
            query: "door_to_door.controllers.queries.get_colony_list",
            filters: {
                "ulb": page.ulb.get_value(),
                "ward": page.ward.get_value(),
                "zone": page.zone.get_value()
            }
        };
    }

    function clear_dependent_fields(page, ...fields) {
        fields.forEach(field => {
            if (page[field]) {
                page[field].set_value('');
            }
        });
    }

    function getFilterValues(filters) {
        const filterValues = {};
        Object.entries(filters).forEach(([key, field]) => {
            const value = field.get_value();
            if (value !== undefined && value !== null && value !== '') {
                filterValues[key] = value;
            }
        });
        return filterValues;
    }

    function clearFilters(filters) {
        Object.values(filters).forEach((field) => field.set_value(""));
    }

    function clearResults() {
        page.body.find(".connection-table-d2d-noc, .pagination-controls-d2d-noc").remove();
    }

    function displayResults(connections, currentPage) {
        clearResults();
        page.connections = connections;

        const table_container = $(`<div class="connection-table-d2d-noc" style="margin-bottom: 50px;"></div>`).appendTo(page.body);
        const headerWrapper = $('<div class="connection-header-d2d-noc" style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px;"></div>').appendTo(table_container);
        $(`<h4 style="color:#164897; margin-bottom: 20px;" class="form-section-heading-trd-itm"><u>${__('Door to Door Connections')}</u></h4>`).appendTo(headerWrapper);

        const resultContainer = $('<div class="datatable-container-d2d-noc"></div>').appendTo(table_container);

        const columns = [
            { id: "name", name: __("Consumer ID"), width: 120, editable: false, align: "left" },
            { id: "old_property_id", name: __("Old ID"), width: 100, editable: false, align: "left" },
            { id: "applicant_name_in_english", name: __("Name"), width: 250, editable: false, align: "left" },
            { id: "house_number_in_english", name: __("House No."), width: 100, editable: false, align: "left" },
            { id: "ward_name", name: __("Ward"), width: 100, editable: false, align: "left" },
            { id: "zone_name", name: __("Zone"), width: 100, editable: false, align: "left" },
            { id: "colony_name", name: __("Colony"), width: 200, editable: false, align: "left" },
            { id: "mobile_number", name: __("Mobile No."), width: 150, editable: false, align: "left" },
            { id: "property_type", name: __("Connection Type"), width: 140, editable: false, align: "left" },
            {
                id: "actions",
                name: __("Actions"),
                width: 80,
                align: "center",
                format: (value, row) => {
                    return `<button class="btn btn-sm btn-primary apply-noc-btn" data-id="${row.name}">
                                ${__('Apply')}
                            </button>`;
                }
            }
        ];


        const dataTable = new frappe.DataTable(resultContainer[0], {
            columns: columns,
            data: connections,
            layout: "fixed",
            serialNoColumn: true,
            noDataMessage: __("No connections found"),
            cellHeight: 40
        });

        table_container.on('click', '.apply-noc-btn', function(e) {
            e.stopPropagation();
            const rowIndex = $(this).closest('.dt-row').data('row-index');
            const rowData = connections[rowIndex];
            if (rowData) {
                create_noc_document(rowData);
            }
        });

        if (page.total_count > page.limit) {
            const total_pages = Math.ceil(page.total_count / page.limit);
            
            const pagination_controls = $(`
                <div class="pagination-controls-d2d-noc text-center mt-4">
                    <button class="btn btn-secondary" id="prev_page" ${currentPage <= 1 ? 'disabled' : ''}>
                        ${__('Previous')}
                    </button>
                    <span class="mx-2">Page ${currentPage} of ${total_pages}</span>
                    <button class="btn btn-secondary" id="next_page" ${currentPage >= total_pages ? 'disabled' : ''}>
                        ${__('Next')}
                    </button>
                </div>
            `).appendTo(table_container);

            $("#prev_page").on("click", function() {
                if (currentPage > 1) {
                    page.current_page--;
                    const filters = getFilterValues(filterFields);
                    searchConnections(filters, page.current_page);
                }
            });

            $("#next_page").on("click", function() {
                if (currentPage < total_pages) {
                    page.current_page++;
                    const filters = getFilterValues(filterFields);
                    searchConnections(filters, page.current_page);
                }
            });
        }
    }

    function create_noc_document(rowData) {
        frappe.model.with_doctype('Door to Door Apply for NOC', function() {
            const doc = frappe.model.get_new_doc('Door to Door Apply for NOC');

            doc.door_to_door_id = rowData.name;
            doc.applicant_name = rowData.applicant_name_in_english;
            doc.house_number = rowData.house_number_in_english;
            doc.ward = rowData.ward;
            doc.zone = rowData.zone;
            doc.colony = rowData.colony;
            doc.mobile_number = rowData.mobile_number;
            doc.connection_type = rowData.connection_type;
            doc.applied_by = rowData.connection_created_by;
            if (rowData.old_property_id) doc.old_property_id = rowData.old_property_id;
            if (rowData.samagra_id) doc.samagra_id = rowData.samagra_id;

            frappe.set_route('Form', 'Door to Door Apply for NOC', doc.name);
        });
    }

    function searchConnections(filters, currentPage) {
        clearResults();
        
        frappe.call({
            method: "door_to_door.door_to_door.page.d2d_apply_for_noc.d2d_apply_for_noc.get_filtered_d2d_connections",
            args: {
                ...filters,
                page: currentPage,
                page_size: page.limit
            },
            freeze: true,
            freeze_message: __("Fetching data..."),
            callback: function(r) {
                if (r.message) {
                    page.connections = r.message.connections || [];
                    page.total_count = r.message.total_count || 0;
                    displayResults(page.connections, currentPage);
                } else {
                    displayNoResultsMessage();
                }
            },
            error: function() {
                frappe.msgprint(__("Error fetching data. Please try again."));
            }
        });
    }

    function displayNoResultsMessage() {
        const message = $(`
            <div class="no-results-message text-center">
                <i class="fa fa-exclamation-circle fa-3x text-muted"></i>
                <h4 class="text-muted">${__('No results found')}</h4>
                <p>${__('Try adjusting your search criteria')}</p>
            </div>
        `).css({
            'padding': '40px',
            'margin-top': '20px',
            'background-color': '#f9f9f9',
            'border-radius': '4px'
        }).appendTo(page.body);
    }
};