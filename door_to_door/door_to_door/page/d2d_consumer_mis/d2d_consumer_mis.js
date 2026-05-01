frappe.pages['d2d_consumer_mis'].on_page_show = function(wrapper) {
    $(wrapper).empty();
    var page = frappe.ui.make_app_page({
        parent: wrapper,
        title: 'Consumer List',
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
    $(`<h4 class="form-section-heading">${__('Search Criteria')}</h4>`).appendTo(page.body);

    const filters = [
        { fieldname: "ulb", label: __("ULB"), fieldtype: "Link", options: "ULB", reqd: true },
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

    const desc_msg = __('Click "View Downloaded PDF/Excel" to check status or download old Generated PDF/Excel.');
    const buttonGroup = $(`
        <div class="form-group row mt-5">
             <div class="col-sm-6"><strong>${desc_msg}</strong></div>
                <div class="col-sm-12 text-right">
                    <button class="btn btn-outline-danger border border-danger clear-btn btn-md px-5 mr-2" id="clear_btn_consumer">${__('Clear')}</button>
                    <button class="btn btn-primary search-btn btn-md px-5" id="search_btn_consumer">${__('Search')}</button>
                    <button class="btn btn-primary search-btn btn-md px-5" id="clc_downloaded_log">${__('View Downloaded PDF/Excel')}
                </button>
                </div>
        </div>
    `).appendTo(page.body);

    // Attach Button Actions
	attach_button_actions(page);

    $('#search_btn_consumer').on('click', () => {
        const filters = getFilterValues(filterFields);
        if (!filters.ulb) {
            frappe.msgprint(__('Please select ULB first'));
            return;
        }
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
        page.body.find(".consumer-result-table, .pagination-controls, .clc-logs-container").remove();
    }

    function displayResults(result_list, currentPage, is_bulk_user) {
        clearResults();
        page.consumer_list = result_list;
        page.is_bulk_user = is_bulk_user;

        const container = $('<div class="consumer-result-table" style="margin-bottom: 50px;"></div>').appendTo(page.body);
        const header = $('<div style="display:flex; justify-content: space-between; align-items: center; margin-bottom: 15px;"></div>').appendTo(container);
        $(`<h4 class="form-section-heading"><u>${__('Consumer List')}</u></h4>`).appendTo(header);
        
        // Add export buttons and download history button
        const buttonContainer = $('<div class="export-buttons" style="display: flex; justify-content: flex-end; gap: 10px; margin-bottom: 20px;"></div>').appendTo(header);
        $('<button class="btn btn-success" id="export_excel"><i class="fa fa-file-excel-o"></i> Excel</button>').appendTo(buttonContainer);
        $('<button class="btn btn-danger" id="export_pdf"><i class="fa fa-file-pdf-o"></i> PDF</button>').appendTo(buttonContainer);
        

        $('#export_excel').on('click', function() {
            exportToExcel(result_list);
        });

        $('#export_pdf').on('click', function() {
            exportToPDF(result_list);
        });

        $('#download_history').on('click', function() {
            showDownloadHistory();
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
            { id: 'name', name: __('Connection ID'), width: 150, editable: false },
            { id: 'start_date', name: __('Connection Start Date'), width: 150, editable: false },
            { id: 'ward', name: __('Ward'), width: 100, editable: false },
            { id: 'zone', name: __('Zone'), width: 100, editable: false },
            { id: 'colony', name: __('Colony'), width: 150, editable: false },
            { id: 'address', name: __('Address'), width: 250, editable: false },
            { id: 'mobile_number', name: __('Mobile No.'), width: 120, editable: false },
            // { id: 'ulb', name: __('ULB Code'), width: 120, editable: false },
            // { id: 'old_door_to_door_id', name: __('Old Door To Door ID'), width: 120, editable: false },
            // { id: 'property_id', name: __('Property ID'), width: 120, editable: false }
        ];
        if (page.is_bulk_user) {
            columns.splice(5, 0, 
                { id: 'firm_name', name: __('Organization name'), width: 200, align: "left", editable: false },
                { id: 'usage_factor', name: __('Usage Factor'), width: 150, align: "left", editable: false },
                { id: 'quantity_rate_type', name: __('Quantity Rate Type'), width: 150, align: "left", editable: false },
                { id: 'bulk_property_type', name: __('Bulk Generaters'), width: 180, align: "left", editable: false }
            );
        }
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
                                <div><strong>Connection Start Date:</strong> ${rowData.start_date || ''}</div>
                                <div><strong>Ward:</strong> ${rowData.ward || ''}</div>
                                <div><strong>Zone:</strong> ${rowData.zone || ''}</div>
                                <div><strong>Colony:</strong> ${rowData.colony || ''}</div>
                                <div><strong>Address:</strong> ${rowData.address || ''}</div>
                                <div><strong>Mobile No.:</strong> ${rowData.mobile_number || ''}</div>
                                <div><strong>Old Door To Door ID:</strong> ${rowData.old_door_to_door_id || ''}</div>
                                <div><strong>Property ID:</strong> ${rowData.property_id || ''}</div>
                                <div><strong>Property Type:</strong> ${rowData.property_type || ''}</div>
                                <div><strong>Rate Zone:</strong> ${rowData.rate_zone || ''}</div>
                                <div><strong>Usage Factor:</strong> ${rowData.usage_factor || ''}</div>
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
                    <span class="mx-3">${__('Page')} ${currentPage}</span>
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
        frappe.call({
            method: 'door_to_door.door_to_door.page.d2d_consumer_mis.d2d_consumer_mis.get_consumer_record',
            args: {
                filters: JSON.stringify(filters),
                start: (currentPage - 1) * page.limit,
                limit: page.limit
            },
            freeze: true,
            freeze_message: __('Fetching consumer records...'),
            callback: function(r) {
                if (r.message && r.message.data) {
                    displayResults(r.message.data, currentPage, is_bulk_user=r.message.is_bulk_user);
                } else {
                    frappe.msgprint(__('No matching records found'));
                }
            },
            error: function() {
                frappe.msgprint(__('Error fetching data'));
            }
        });
    }

    function exportToExcel(result_list) {
        const filters = getFilterValues(filterFields);
        
        if (!filters.ulb) {
            frappe.msgprint(__('Please select ULB first'));
            return;
        }

        if(result_list.length > 500) {
            frappe.msgprint(__('The download will start shortly. Please check again in a moment.'));
        }
        
        frappe.call({
            method: 'door_to_door.door_to_door.page.d2d_consumer_mis.d2d_consumer_mis.export_to_excel',
            args: {
                filters: JSON.stringify(filters)
            },
            freeze: true,
            freeze_message: __('Preparing Excel export...'),
            callback: function(r) {
                if (r.message) {
                    // Check if it's a bulk download response
                    if (r.message.bulk_download) {
                        // Show bulk download message
                        frappe.show_alert({
                            message: r.message.message,
                            indicator: 'blue'
                        });
                        
                        // Show download ID and instructions
                        /*frappe.msgprint({
                            title: __('Download Started'),
                            message: __(r.message.message) + '<br><br>' + 
                                    __('Download ID: {0}', [r.message.download_id]) + '<br>' +
                                    __('Please check the Download History for status and download link.'),
                            indicator: 'blue'
                        });*/
                    } else {
                        // Direct download
                        const link = document.createElement('a');
                        link.href = r.message.file_url;
                        link.download = r.message.file_name || 'consumer_data.xlsx';
                        document.body.appendChild(link);
                        link.click();
                        document.body.removeChild(link);
                        
                        frappe.show_alert({
                            message: __('Excel file downloaded successfully'),
                            indicator: 'green'
                        });
                    }
                } else {
                    frappe.msgprint(__('Error generating Excel file'));
                }
            },
            error: function(r) {
                frappe.msgprint(__('Error generating Excel file: {0}', [r.exc_type || 'Unknown error']));
            }
        });
    }

    function exportToPDF(result_list) {
        const filters = getFilterValues(filterFields);
        
        if (!filters.ulb) {
            frappe.msgprint(__('Please select ULB first'));
            return;
        }

        if(result_list.length > 50) {
            frappe.msgprint(__('The download will start shortly. Please check again in a moment.'));
        }
        
        frappe.call({
            method: 'door_to_door.door_to_door.page.d2d_consumer_mis.d2d_consumer_mis.export_to_pdf',
            args: {
                filters: JSON.stringify(filters)
            },
            freeze: true,
            freeze_message: __('Preparing PDF export...'),
            callback: function(r) {
                if (r.message) {
                    // Check if it's a bulk download response
                    if (r.message.bulk_download) {
                        // Show bulk download message
                        frappe.show_alert({
                            message: r.message.message,
                            indicator: 'blue'
                        });
                        
                        /*frappe.msgprint({
                            title: __('Download Started'),
                            message: __(r.message.message) + '<br><br>' + 
                                    __('Download ID: {0}', [r.message.download_id]) + '<br>' +
                                    __('Please check the Download History for status and download link.'),
                            indicator: 'blue'
                        });*/
                    } else {
                        // Direct download
                        const link = document.createElement('a');
                        link.href = r.message.file_url;
                        link.download = r.message.file_name || 'consumer_data.pdf';
                        document.body.appendChild(link);
                        link.click();
                        document.body.removeChild(link);
                        
                        frappe.show_alert({
                            message: __('PDF file downloaded successfully'),
                            indicator: 'green'
                        });
                    }
                } else {
                    frappe.msgprint(__('Error generating PDF file'));
                }
            },
            error: function(r) {
                frappe.msgprint(__('Error generating PDF file: {0}', [r.exc_type || 'Unknown error']));
            }
        });
    }

    function attach_button_actions(page) {
        $("#clc_downloaded_log").on("click", function () {	
            const filters = getFilterValues(filterFields);
            
             page.body.find(".consumer-result-table").remove();
            cl_get_pdf_downloaded_log(filters.ulb).then(logs => cl_show_receipt_logs(logs, page));
        });
    }

    function showDownloadHistory() {
        let dialog = new frappe.ui.Dialog({
            title: __('Download History'),
            size: 'large',
            fields: [
                {
                    fieldtype: 'HTML',
                    fieldname: 'history_html',
                    options: '<div id="download-history-container" style="min-height: 400px;"></div>'
                }
            ],
            primary_action_label: __('Refresh'),
            primary_action: function() {
                loadDownloadHistory(dialog);
            }
        });

        // Load initial data
        loadDownloadHistory(dialog);
        dialog.show();
    }

    function loadDownloadHistory(dialog) {
        const filters = getFilterValues(filterFields);

        const container = dialog.fields_dict.history_html.$wrapper.find('#download-history-container');
        container.empty().html('<div class="text-center" style="padding: 20px;"><i class="fa fa-spinner fa-spin"></i> Loading...</div>');

        frappe.call({
            method: 'door_to_door.door_to_door.page.d2d_consumer_mis.d2d_consumer_mis.get_download_history',
            args: {
                page: 1,
                page_size: 20,
                filters: JSON.stringify(filters),
                report_name: "consumer_list_report"

            },
            callback: function(r) {
                container.empty();
                
                if (r.message && r.message.results && r.message.results.length > 0) {
                    const historyData = r.message.results;
                    
                    const table = $(`
                        <div class="table-responsive">
                            <table class="table table-bordered table-hover">
                                <thead>
                                    <tr>
                                        <th>${__('Created')}</th>
                                        <th>${__('ULB')}</th>
                                        <th>${__('File Type')}</th>
                                        <th>${__('Status')}</th>
                                        <th>${__('Records')}</th>
                                        <th>${__('Actions')}</th>
                                    </tr>
                                </thead>
                                <tbody></tbody>
                            </table>
                        </div>
                    `).appendTo(container);
                    
                    const tbody = table.find('tbody');
                    
                    historyData.forEach(item => {
                        const statusIndicator = getStatusIndicator(item.status);
                        const createdDate = frappe.datetime.str_to_user(item.creation);
                        
                        const row = $(`
                            <tr>
                                <td>${createdDate}</td>
                                <td>${item.ulb_code || ''}</td>
                                <td>${item.file_type || ''}</td>
                                <td>
                                    <span class="indicator ${statusIndicator.color}">
                                        ${item.status || ''}
                                    </span>
                                    ${item.error ? '<i class="fa fa-warning text-danger ml-1" title="' + (item.error || 'Error') + '"></i>' : ''}
                                </td>
                                <td>${item.total_records || 0}</td>
                                <td>
                                    ${item.attach_file && item.status === 'Completed' ? 
                                        `<a href="${item.attach_file}" target="_blank" class="btn btn-xs btn-success">
                                            <i class="fa fa-download"></i> Download
                                        </a>` : 
                                        '<span class="text-muted">No file available</span>'
                                    }
                                </td>
                            </tr>
                        `).appendTo(tbody);
                        
                        // Add error tooltip if failed
                        if (item.status === 'Failed' && item.error) {
                            row.find('.fa-warning').attr('title', item.error);
                        }
                    });

                    // Add summary
                    const completed = historyData.filter(item => item.status === 'Completed').length;
                    const pending = historyData.filter(item => item.status === 'Pending').length;
                    const failed = historyData.filter(item => item.status === 'Failed').length;
                    
                    $(`
                        <div class="mt-3 p-2 bg-light rounded">
                            <small class="text-muted">
                                ${__('Summary:')} 
                                <span class="text-success">${completed} ${__('Completed')}</span> | 
                                <span class="text-warning">${pending} ${__('Pending')}</span> | 
                                <span class="text-danger">${failed} ${__('Failed')}</span>
                            </small>
                        </div>
                    `).appendTo(container);

                } else {
                    container.html(`
                        <div class="text-center text-muted" style="padding: 60px;">
                            <i class="fa fa-history fa-3x mb-3"></i>
                            <p>${__('No download history found')}</p>
                            <small>${__('Your export downloads will appear here')}</small>
                        </div>
                    `);
                }
            },
            error: function() {
                container.empty().html(`
                    <div class="text-center text-danger" style="padding: 40px;">
                        <i class="fa fa-exclamation-triangle fa-2x mb-2"></i>
                        <p>${__('Error loading download history')}</p>
                    </div>
                `);
            }
        });
    }

    function getStatusIndicator(status) {
        switch(status) {
            case 'Completed':
                return { color: 'green', icon: 'fa-check' };
            case 'Pending':
            case 'Processing':
                return { color: 'orange', icon: 'fa-clock' };
            case 'Failed':
                return { color: 'red', icon: 'fa-times' };
            default:
                return { color: 'gray', icon: 'fa-question' };
        }
    }

    // Auto-refresh download history when dialog is open
    let refreshInterval;
    function startAutoRefresh(dialog) {
        refreshInterval = setInterval(() => {
            if (dialog && dialog.display) {
                loadDownloadHistory(dialog);
            }
        }, 5000); // Refresh every 5 seconds
    }

    function stopAutoRefresh() {
        if (refreshInterval) {
            clearInterval(refreshInterval);
        }
    }

    // Enhanced download history with auto-refresh
    function showDownloadHistoryWithRefresh() {
        let dialog = new frappe.ui.Dialog({
            title: __('Download History'),
            size: 'large',
            fields: [
                {
                    fieldtype: 'HTML',
                    fieldname: 'history_html',
                    options: `
                        <div class="mb-3">
                            <div class="alert alert-info">
                                <i class="fa fa-info-circle"></i>
                                ${__('Downloads are automatically refreshed every 5 seconds. Pending downloads will update when completed.')}
                            </div>
                        </div>
                        <div id="download-history-container" style="min-height: 400px;"></div>
                    `
                }
            ],
            primary_action_label: __('Refresh'),
            primary_action: function() {
                loadDownloadHistory(dialog);
            }
        });

        // Start auto-refresh when dialog opens
        dialog.on_page_show = function() {
            startAutoRefresh(dialog);
        };

        // Stop auto-refresh when dialog closes
        dialog.onhide = function() {
            stopAutoRefresh();
        };

        // Load initial data
        loadDownloadHistory(dialog);
        dialog.show();
    }

    // Replace the original download history function with enhanced version
    page.showDownloadHistory = showDownloadHistoryWithRefresh;
};


let cl_get_pdf_downloaded_log = (ulb) => {
	return new Promise((resolve, reject) => {
		frappe.call({
			method: "door_to_door.door_to_door.page.d2d_consumer_mis.d2d_consumer_mis.cl_downloaded_pdfs",
			args: {
				ulb: ulb
			},
			freeze: true,
			freeze_message: __("Getting Downloaded PDF..."),
			callback: (r) => {
				if (r.message) {
					resolve(r.message)
				}
			},
		});
	});
};

let cl_show_receipt_logs = (logs, page) => {
    page.body.find('.clc-logs-container').remove();
	if (logs.length > 0) {
		const log_container = $('<div class="clc-logs-container" id="logs"></div>').appendTo(page.body);
		const log_table = $(`
			<style>
				.table thead {
					background-color: #eef2ff;
				}
				.table tbody tr:hover {
					background-color: #f5f5f5;
				}
			</style>
			<table class="table table-bordered">
				<thead>
					<tr>
						<th>${__('ULB')}</th>
						<th>${__('Created on')}</th>
						<th>${__('Status')}</th>
                        <th>${__('File Type')}</th>
						<th>${__('File (Click To Download)')}</th>
					</tr>
				</thead>
				<tbody></tbody>
			</table>
		`).appendTo(log_container);

		logs.forEach((log) => {
			const row = $(`
				<tr>
				<td>${log.ulb_code || "-"}</td>
				<td>${log.creation || "-"}</td>
				<td>${log.status}</td>
                <td>${log.file_type}</td>
				<td>
					${log.attach_file
					? `<a href="${log.attach_file}" download>${__('Download File')}</a>`
					: __("No File Available")}
				</td>
				</tr>
			`).appendTo(log_table.find("tbody"));

		})
	} else {
		display_no_results_message(page);
	}
}
