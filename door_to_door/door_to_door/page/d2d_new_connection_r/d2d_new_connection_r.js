frappe.pages['d2d-new-connection-r'].on_page_load = function(wrapper) {
    var page = frappe.ui.make_app_page({
        parent: wrapper,
        title: 'D2D New Connection Report',
        single_column: true
    });

    $(page.body).addClass("page-layout-main-section");

    page.start = 0;
    page.clear_actions();
    page.clear_menu();
    page.clear_custom_actions();
    page.current_page = 1;
    page.limit = 20;
    page.connection_list = [];
    frappe.call({
        method: "door_to_door.utils.common.is_bulk_user",
        callback: function(r) {
             
            page.is_bulk_user = r.message;
        }
    });;
    $(`<h4 class="form-section-heading">${__('Search Criteria')}</h4>`).appendTo(page.body);

    // Define filters
    const filters = [
        { fieldname: 'ulb', label: __("ULB"), fieldtype: 'Link', options: 'ULB', reqd: true },
        { fieldname: 'property_id', label: __("Property ID"), fieldtype: 'Data' },
        { fieldname: 'mobile_number', label: __("Mobile Number"), fieldtype: 'Data' },
        { fieldname: 'ward', label: __('Ward'), fieldtype: 'Link', options: 'Ward' },
        { fieldname: 'zone', label: __('Zone'), fieldtype: 'Link', options: 'Zone' },
        { fieldname: 'colony', label: __("Colony"), fieldtype: 'Link', options: 'Colony' },
        { fieldname: 'consumer_name', label: page.is_bulk_user ? __('Proprietor Name') : __('Consumer Name'), fieldtype: 'Data' },
    ];

    const filterGroup = $('<div class="row"></div>').appendTo(page.body);
    const filterFields = {};
    filters.forEach((filter) => {
        const fieldWrapper = $('<div class="col-md-3"></div>').appendTo(filterGroup);
        const field = frappe.ui.form.make_control({
            df: filter,
            parent: fieldWrapper,
            render_input: true
        });
        field.refresh();
        filterFields[filter.fieldname] = field;
        page[filter.fieldname] = field;
    });

    // Buttons
    const buttonGroup = $(`
        <div class="form-group row mt-4">
            <div class="col-sm-12 text-right">
                <button class="btn btn-outline-danger border border-danger clear-btn btn-md px-5 mr-2" id="clear_btn_d2d">${__('Clear')}</button>
                <button class="btn btn-primary search-btn btn-md px-5" id="search_btn_d2d">${__('Search')}</button>
            </div>
        </div>
    `).appendTo(page.body);

    $('#search_btn_d2d').on('click', () => {
        const filters = getFilterValues(filterFields);

        if (!filters.ulb) {
            frappe.msgprint(__('Please select a ULB'));
            return;
        }

    page.current_page = 1;
    searchConnections(filters, page.current_page);
    });

    $('#clear_btn_d2d').on('click', () => {
        clearFilters(filterFields);
        clearResults();
    });

    function getFilterValues(fields) {
        return Object.fromEntries(
            Object.entries(fields)
                .map(([key, field]) => [key, field.get_value()])
                .filter(([, value]) => value !== undefined && value !== null && value !== '')
        );
    }

    function clearFilters(fields) {
        Object.values(fields).forEach((field) => field.set_value(""));
    }

    function clearResults() {
        page.body.find(".connection-result-table, .pagination-controls").remove();
    }

    function displayResults(result_list, currentPage) {
        clearResults();
        page.connection_list = result_list;

        const container = $('<div class="connection-result-table" style="margin-bottom: 50px;"></div>').appendTo(page.body);
        const header = $('<div style="display:flex; justify-content: space-between; align-items: center; margin-bottom: 15px;"></div>').appendTo(container);
        $(`<h4 class="form-section-heading"><u>${__('Connection List')}</u></h4>`).appendTo(header);
        
        // Export buttons
        const buttonContainer = $('<div class="export-buttons"></div>').appendTo(header);
        $('<button class="btn btn-default btn-sm mr-2" id="export_excel_d2d"><i class="fa fa-file-excel-o"></i> Excel</button>').appendTo(buttonContainer);
        $('<button class="btn btn-default btn-sm" id="export_pdf_d2d"><i class="fa fa-file-pdf-o"></i> PDF</button>').appendTo(buttonContainer);

        $('#export_excel_d2d').on('click', function() {
            exportToExcel();
        });
        $('#export_pdf_d2d').on('click', function() {
            exportToPDF();
        });

        // Table
        const resultContainer = $('<div class="datatable-container"></div>').appendTo(container);

        const columns = [
            { id: 'name', name: __('Consumer ID'), width: 150 , editable: false },
            { id: 'old_door_to_door_id', name: __('Old D2D ID'), width: 200 , editable: false },
            { id: 'applicant_name_in_english', name: __('Name'), width: 200 , editable: false },
            { id: 'address', name: __('Address'), width: 350 , editable: false },
            { id: 'ward_name', name: __('Ward'), width: 120 , editable: false },
            { id: 'zone_name', name: __('Zone'), width: 120 , editable: false },
            { id: 'colony', name: __('Colony'), width: 120 , editable: false },
            { id: 'mobile_number', name: __('Mobile No.'), width: 120 , editable: false },
            { id: 'property_type', name: __('Property Type'), width: 120 , editable: false },
            { id: 'usage_factor', name: __('Connection Usage Sub Type'), width: 200 , editable: false },
            { id: 'owner', name: __('Created By'), width: 200, editable: false },

            // { id: 'rate_zone', name: __('Connection Rate Zone'), width: 200 },
        ];

        new frappe.DataTable(resultContainer[0], {
            columns: columns,
            data: result_list,
            layout: "fixed",
            serialNoColumn: true,
            noDataMessage: __('No connections found')
        });

        if (result_list.length >= page.limit) {
            const pagination = $(`
                <div class="pagination-controls text-center mt-4">
                    <button class="btn btn-secondary" id="prev_page_d2d">${__('Previous')}</button>
                    <button class="btn btn-secondary" id="next_page_d2d">${__('Next')}</button>
                </div>
            `).appendTo(container);

            $('#prev_page_d2d').on('click', function() {
                if (page.current_page > 1) {
                    page.current_page--;
                    searchConnections(getFilterValues(filterFields), page.current_page);
                }
            });

            $('#next_page_d2d').on('click', function() {
                page.current_page++;
                searchConnections(getFilterValues(filterFields), page.current_page);
            });
        }
    }

    function searchConnections(filters, currentPage) {
        clearResults();
        frappe.call({
            method: 'door_to_door.door_to_door.page.d2d_new_connection_r.d2d_new_connection_r.get_d2d_cashdesk_records',
            args: {
                filters: JSON.stringify(filters),
                start: (currentPage - 1) * page.limit,
                limit: page.limit
            },
            freeze: true,
            freeze_message: __('Fetching connection records...'),
            callback: function(r) {
                if (r.message && r.message.data) {
                    displayResults(r.message.data, currentPage);
                } else {
                    frappe.msgprint(__('No matching records found'));
                }
            },
            error: function() {
                frappe.msgprint(__('Error fetching data'));
            }
        });
    }

    function exportToExcel() {
        const filters = getFilterValues(filterFields);
        frappe.call({
            method: 'door_to_door.door_to_door.page.d2d_new_connection_r.d2d_new_connection_r.export_d2d_to_excel',
            args: { filters: JSON.stringify(filters) },
            freeze: true,
            freeze_message: __('Preparing Excel export...'),
            callback: function(r) {
                if (r.message) {
                    const link = document.createElement('a');
                    link.href = r.message.file_url;
                    link.download = r.message.file_name || 'connection_data.xlsx';
                    document.body.appendChild(link);
                    link.click();
                    document.body.removeChild(link);
                } else {
                    frappe.msgprint(__('Error generating Excel file'));
                }
            }
        });
    }

    function exportToPDF() {
        const filters = getFilterValues(filterFields);
        frappe.call({
            method: 'door_to_door.door_to_door.page.d2d_new_connection_r.d2d_new_connection_r.export_d2d_to_pdf',
            args: { filters: JSON.stringify(filters) },
            freeze: true,
            freeze_message: __('Preparing PDF export...'),
            callback: function(r) {
                if (r.message) {
                    const link = document.createElement('a');
                    link.href = r.message.file_url;
                    link.download = r.message.file_name || 'connection_data.pdf';
                    document.body.appendChild(link);
                    link.click();
                    document.body.removeChild(link);
                } else {
                    frappe.msgprint(__('Error generating PDF file'));
                }
            }
        });
    }
};
