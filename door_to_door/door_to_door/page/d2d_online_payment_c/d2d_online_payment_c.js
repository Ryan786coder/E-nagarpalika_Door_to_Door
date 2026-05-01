frappe.pages['d2d-online-payment-c'].on_page_load = function(wrapper) {
    var page = frappe.ui.make_app_page({
        parent: wrapper,
        title: 'Online Payment Collection Report',
        single_column: true
    });

    $(page.body).addClass("page-layout-main-section");

    page.start = 0;
    page.current_page = 1;
    page.limit = 20;
    page.payment_list = [];

    $(`<h4 class="form-section-heading">${__('Search Criteria')}</h4>`).appendTo(page.body);

    const filters = [
        { fieldname: "ulb", label: __("ULB"), fieldtype: "Link", options: "ULB", reqd: true },
        { fieldname: "from_date", label: __("From Date"), fieldtype: "Date", reqd: true },
        { fieldname: "to_date", label: __("To Date"), fieldtype: "Date", reqd: true }
    ];
    frappe.call({
        method: "door_to_door.door_to_door.page.my_collection_report.my_collection_report.get_user_ulb",
        callback: function (r) {    
            if (r.message) {
                page.ulb.set_value(r.message);
            }
        }
    });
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

    const buttonGroup = $(`
        <div class="form-group row mt-4">
            <div class="col-sm-12 text-right">
                <button class="btn btn-outline-danger border border-danger clear-btn btn-md px-5 mr-2" id="clear_btn_payment">${__('Clear')}</button>
                <button class="btn btn-primary search-btn btn-md px-5" id="search_btn_payment">${__('Search')}</button>
            </div>
        </div>
    `).appendTo(page.body);

    $('#search_btn_payment').on('click', () => {
        const filters = getFilterValues(filterFields);
        if (!filters.ulb) {
            frappe.msgprint(__('Please select ULB first.'));
            return;
        }
        page.current_page = 1;
        searchPayments(filters, page.current_page);
    });

    $('#clear_btn_payment').on('click', () => {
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
        page.body.find(".payment-result-table, .pagination-controls").remove();
    }

    function displayResults(result_list, currentPage, totalCount, is_bulk_user) {
        clearResults();
        page.payment_list = result_list;
        page.is_bulk_user = is_bulk_user;
        const container = $('<div class="payment-result-table" style="margin-bottom: 50px;"></div>').appendTo(page.body);
        const header = $('<div style="display:flex; justify-content: space-between; align-items: center; margin-bottom: 15px;"></div>').appendTo(container);
        $(`<h4 class="form-section-heading"><u>${__('Payment Collection')}</u></h4>`).appendTo(header);
        
        const buttonContainer = $('<div class="export-buttons"></div>').appendTo(header);
        $('<button class="btn btn-default btn-sm mr-2" id="export_excel_payment"><i class="fa fa-file-excel-o"></i> Excel</button>').appendTo(buttonContainer);
        $('<button class="btn btn-default btn-sm" id="export_pdf_payment"><i class="fa fa-file-pdf-o"></i> PDF</button>').appendTo(buttonContainer);

        $('#export_excel_payment').on('click', function() {
            exportToExcel(getFilterValues(filterFields));
        });

        $('#export_pdf_payment').on('click', function() {
            exportToPDF(getFilterValues(filterFields));
        });

        const resultContainer = $('<div class="datatable-container"></div>').appendTo(container);
        const columns = [
            { 
                id: 'applicant_name_in_english', 
                name: page.is_bulk_user ? __('Proprietor Name') : __('Consumer Name'), 
                editable: false, 
                width: 220, 
                align: 'left' 
            },
            { id: 'd2did', name: __('Door to Door ID'), editable: false, width: 220, align: 'left' },
            { id: 'receipt_no', name: __('Receipt Number'), editable: false, width: 220, align: 'left' },
            { id: 'posting_date', name: __('Receipt Date'), format: value => format_date(value), editable: false, width: 220, align: 'left' },
            { id: 'amount', name: __('Total Amount'), editable: false, width: 220, align: 'left' },
            // { id: 'owner', name: __('User Name'), editable: false, width: 150, align: 'left' },
            // { id: 'ward_name', name: __('Ward'), editable: false, width: 120, align: 'left' },
            // { id: 'zone_name', name: __('Zone'), editable: false, width: 120, align: 'left' },
            // { id: 'colony', name: __('Colony'), editable: false, width: 180, align: 'left' },
            // { id: 'address', name: __('Address'), editable: false, width: 320, align: 'left' },
            // { id: 'mobile_number', name: __('Mobile Number'), editable: false, width: 180, align: 'left' }
        ];
        if (page.is_bulk_user === 1) {
            columns.push(
                { id: 'firm_name', name: __('Organization Name'), editable: false, width: 220, align: 'left' },
                { id: 'property_owner_name', name: __('Property Owner'), editable: false, width: 220, align: 'left' },
                { id: 'alternate_mobile', name: __('Alternate Mobile'), editable: false, width: 200, align: 'left' },
                { id: 'usage_factor', name: __('Usage Factor'), editable: false, width: 150, align: 'left' }
            );
        }

        new frappe.DataTable(resultContainer[0], {
            columns: columns,
            data: result_list,
            layout: "fixed",
            serialNoColumn: true,
            noDataMessage: __('No payments found'),
        });
        if (result_list.length >= page.limit) {
            const pagination = $(`
                <div class="pagination-controls text-center mt-4">
                    <button class="btn btn-secondary" id="prev_page_payment">${__('Previous')}</button>
                    <span class="mx-2">${__('Page')} ${currentPage}</span>
                    <button class="btn btn-secondary" id="next_page_payment">${__('Next')}</button>
                </div>
            `).appendTo(container);

            $('#prev_page_payment').prop('disabled', currentPage <= 1).on('click', function() {
                if (page.current_page > 1) {
                    page.current_page--;
                    searchPayments(getFilterValues(filterFields), page.current_page);
                }
            });

            $('#next_page_payment').on('click', function() {
                page.current_page++;
                searchPayments(getFilterValues(filterFields), page.current_page);
            });
        }
    }

    function searchPayments(filters, currentPage) {
        clearResults();
        frappe.call({
            method: 'door_to_door.door_to_door.page.d2d_online_payment_c.d2d_online_payment_c.get_d2d_payment_collection_details',
            args: {
                filters: JSON.stringify(filters),
                start: (currentPage - 1) * page.limit,
                limit: page.limit
            },
            freeze: true,
            freeze_message: __('Fetching payment records...'),
            callback: function(r) {
                if (r.message && r.message.data) {
                    displayResults(r.message.data, currentPage, r.message.total_count || r.message.data.length, r.message.is_bulk_user);
                } else {
                    frappe.msgprint(__('No matching records found'));
                }
            },
            error: function() {
                frappe.msgprint(__('Error fetching data'));
            }
        });
    }

    function exportToExcel(filters) {
        frappe.call({
            method: 'door_to_door.door_to_door.page.d2d_online_payment_c.d2d_online_payment_c.export_to_excel',
            args: { 
                filters: JSON.stringify(filters),
            },
            freeze: true,
            freeze_message: __('Preparing Excel export...'),
            callback: function(r) {
                if (r.message) window.open(r.message.file_url, '_blank');
                else frappe.msgprint(__('Error generating Excel file'));
            }
        });
    }

    function exportToPDF(filters) {
        frappe.dom.freeze(__('Preparing PDF export...'));
        const url = `/api/method/door_to_door.door_to_door.page.d2d_online_payment_c.d2d_online_payment_c.export_to_pdf?filters=${encodeURIComponent(JSON.stringify(filters))}`;
        window.open(url, "_self");
        frappe.dom.unfreeze();
    }

    function format_date(value) {
        if (!value) return '';
        return frappe.datetime.str_to_user(value);
    }
};