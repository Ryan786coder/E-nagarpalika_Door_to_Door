frappe.pages['d2d_mis_consumer_arr'].on_page_load = function(wrapper) {
    var page = frappe.ui.make_app_page({
        parent: wrapper,
        title: 'Consumer List With Arrears',
        single_column: true
    });

    $(page.body).addClass("page-layout-main-section");

    page.start = 0;
    page.clear_actions();
    page.clear_menu();
    page.clear_custom_actions();
    page.current_page = 1;
    page.limit = 20;
    page.consumer_list = [];
    frappe.call({
        method: "door_to_door.utils.common.is_bulk_user",
        callback: function(r) {
             
            page.is_bulk_user = r.message;
        }
    });;

    $(`<h4 class="form-section-heading">${__('Search Criteria')}</h4>`).appendTo(page.body);

    const filters = [
        { fieldname: "ulb", label: __("ULB"), fieldtype: "Link", options: "ULB", reqd: true },
        { fieldname: "financial_year",  label: __("Financial Year"), fieldtype: "Link", options: "Fiscal Year", reqd: true },
        { fieldname: "zone", label: __("Zone"), fieldtype: "Link", options: "Zone", reqd: false },
        { fieldname: "ward", label: __("Ward"), fieldtype: "Link", options: "Ward", reqd: false }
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
                <button class="btn btn-outline-danger border border-danger clear-btn btn-md px-5 mr-2" id="clear_btn_consumer">${__('Clear')}</button>
                <button class="btn btn-primary search-btn btn-md px-5" id="search_btn_consumer">${__('Search')}</button>
            </div>
        </div>
    `).appendTo(page.body);

    $('#search_btn_consumer').on('click', () => {
        const filters = getFilterValues(filterFields);
        page.current_page = 1;
        searchConsumers(filters, page.current_page);
    });

    $('#clear_btn_consumer').on('click', () => {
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
        page.body.find(".consumer-result-table, .pagination-controls").remove();
    }

    function displayResults(result_list, currentPage) {
        clearResults();
        page.consumer_list = result_list;

        const container = $('<div class="consumer-result-table" style="margin-bottom: 50px;"></div>').appendTo(page.body);
        const header = $('<div style="display:flex; justify-content: space-between; align-items: center; margin-bottom: 15px;"></div>').appendTo(container);
        $(`<h4 class="form-section-heading"><u>${__('Consumer List With Arrears')}</u></h4>`).appendTo(header);
        
        // Add export buttons
        const buttonContainer = $('<div class="export-buttons"></div>').appendTo(header);
        $('<button class="btn btn-default btn-sm mr-2" id="export_excel"><i class="fa fa-file-excel-o"></i> Excel</button>').appendTo(buttonContainer);
        $('<button class="btn btn-default btn-sm" id="export_pdf"><i class="fa fa-file-pdf-o"></i> PDF</button>').appendTo(buttonContainer);

        $('#export_excel').on('click', function() {
            exportToExcel();
        });

        $('#export_pdf').on('click', function() {
            exportToPDF();
        });

        const resultContainer = $('<div class="datatable-container"></div>').appendTo(container);

        const columns = [
            { id: 'ulb', name: __('ULB Code'), width: 120 , editable: false },
            { id: 'name', name: __('Connection ID'), width: 150 , editable: false },
            { id: 'applicant_name_in_english', name: page.is_bulk_user ? __('Proprietor Name') : __('Consumer Name'), width: 180 , editable: false },
            { id: 'ward', name: __('Ward'), width: 100, editable: false  },
            { id: 'zone', name: __('Zone'), width: 100 , editable: false },
            { id: 'colony', name: __('Colony'), width: 150 , editable: false },
            { id: 'address', name: __('Address'), width: 250 , editable: false },
            { id: 'mobile_number', name: __('Mobile No.'), width: 120 , editable: false },
            { id: 'old_door_to_door_id', name: __('Old ID'), width: 120 , editable: false },
            { id: 'property_id', name: __('Property ID'), width: 120 , editable: false },
            { id: 'financial_year', name: __('Financial Year'), width: 130 , editable: false },
            { id: 'total_arrears_amount', name: __('Arrears Amount'), width: 130 , editable: false,
              format: (value) => {
                  if (value) {
                      return format_currency(value, '', 2);
                  }
                  return format_currency(0, '', 2);
              }
            }
        ];

        new frappe.DataTable(resultContainer[0], {
            columns: columns,
            data: result_list,
            layout: "fixed",
            serialNoColumn: true,
            noDataMessage: __('No consumers found')
        });

        $(resultContainer).on('click', '.dt-row', function() {
            const rowIndex = $(this).data('row-index');
            const rowData = page.consumer_list[rowIndex];
            
            let dialog = new frappe.ui.Dialog({
                title: __('Consumer Details'),
                fields: [
                    {
                        fieldtype: 'HTML',
                        fieldname: 'custom_html',
                        options: `
                            <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 15px; font-size: 14px; padding: 10px;">
                                <div><strong>ULB Code:</strong> ${rowData.ulb || ''}</div>
                                <div><strong>Connection ID:</strong> ${rowData.name || ''}</div>
                                <div><strong>Consumer Name:</strong> ${rowData.applicant_name_in_english || ''}</div>
                                <div><strong>Ward:</strong> ${rowData.ward || ''}</div>
                                <div><strong>Zone:</strong> ${rowData.zone || ''}</div>
                                <div><strong>Colony:</strong> ${rowData.colony || ''}</div>
                                <div><strong>Address:</strong> ${rowData.address || ''}</div>
                                <div><strong>Mobile No.:</strong> ${rowData.mobile_number || ''}</div>
                                <div><strong>Old Door To Door ID:</strong> ${rowData.old_door_to_door_id || ''}</div>
                                <div><strong>Property ID:</strong> ${rowData.property_id || ''}</div>
                                <div><strong>Financial Year:</strong> ${rowData.financial_year || ''}</div>
                                <div><strong>Arrears Amount:</strong> ${format_currency(rowData.arrears_amount || 0, '', 2)}</div>
                            </div>
                        `
                    }
                ],
                primary_action_label: __('Close'),
                primary_action() {
                    dialog.hide();
                }
            });

            dialog.show();
        });

        if (result_list.length >= page.limit) {
            const pagination = $(`
                <div class="pagination-controls text-center mt-4">
                    <button class="btn btn-secondary" id="prev_page_consumer">${__('Previous')}</button>
                    <button class="btn btn-secondary" id="next_page_consumer">${__('Next')}</button>
                </div>
            `).appendTo(container);

            $('#prev_page_consumer').on('click', function() {
                if (page.current_page > 1) {
                    page.current_page--;
                    searchConsumers(getFilterValues(filterFields), page.current_page);
                }
            });

            $('#next_page_consumer').on('click', function() {
                page.current_page++;
                searchConsumers(getFilterValues(filterFields), page.current_page);
            });
        }
    }

    function searchConsumers(filters, currentPage) {
        clearResults();
        if (!filters.financial_year || !filters.ulb ) {
            frappe.msgprint(__('Please fill all the required fields'));
            return;
        }

        frappe.call({
            method: 'door_to_door.door_to_door.page.d2d_mis_consumer_arr.d2d_mis_consumer_arr.get_consumer_record',
            args: {
                filters: JSON.stringify(filters),
                start: (currentPage - 1) * page.limit,
                limit: page.limit
            },
            freeze: true,
            freeze_message: __('Fetching consumer records...'),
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
            method: 'door_to_door.door_to_door.page.d2d_mis_consumer_arr.d2d_mis_consumer_arr.export_to_excel',
            args: {
                filters: JSON.stringify(filters)
            },
            freeze: true,
            freeze_message: __('Preparing Excel export...'),
            callback: function(r) {
                if (r.message) {
                    // Create a temporary link to download the file
                    const link = document.createElement('a');
                    link.href = r.message.file_url;
                    link.download = r.message.file_name || 'consumer_data.xlsx';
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
            method: 'door_to_door.door_to_door.page.d2d_mis_consumer_arr.d2d_mis_consumer_arr.export_to_pdf',
            args: {
                filters: JSON.stringify(filters)
            },
            freeze: true,
            freeze_message: __('Preparing PDF export...'),
            callback: function(r) {
                if (r.message) {
                    const link = document.createElement('a');
                    link.href = r.message.file_url;
                    link.download = r.message.file_name || 'consumer_data.pdf';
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