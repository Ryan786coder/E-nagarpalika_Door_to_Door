frappe.pages['collection-ward-zone'].on_page_show = function (wrapper) {
    $(wrapper).empty();

    let page = frappe.ui.make_app_page({
        parent: wrapper,
        title: __("Collection Ward Zone Report"),
        single_column: true,
    });

    $(page.body).addClass("page-layout-main-section");

    page.current_page = 1;
    page.limit = 20;
    page.max_pages = 1;
    page.download_history_interval = null;
    page.is_bulk_user = false;
    frappe.call({
        method: "door_to_door.utils.common.is_bulk_user",
        callback: function(r) {
             
            page.is_bulk_user = r.message;
        }
    });

    // ----------------------- FILTERS -----------------------
    const filters = [
        { fieldname: "ulb", label: __("ULB"), fieldtype: "Link", options: "ULB", reqd: 1 },

        { fieldname: "from_date", label: __("From Date"), fieldtype: "Date", reqd: 1 },
        { fieldname: "to_date", label: __("To Date"), fieldtype: "Date", reqd: 1 },

        { fieldname: "collected_by", label: __("Collected By"), fieldtype: "Link", options: "User" },

        { fieldname: "ward", label: __("Ward"), fieldtype: "Link", options: "Ward" },
        { fieldname: "zone", label: __("Zone"), fieldtype: "Link", options: "Zone" },
    ];

    $('<h4 class="form-section-heading">' + __("Search Criteria") + '</h4>').appendTo(page.body);

    const filterFields = {};

    let rowGroup;
    filters.forEach((df, index) => {
        if (index % 3 === 0) {
            rowGroup = $('<div class="row"></div>').appendTo(page.body);
        }

        let fieldWrapper = $('<div class="col-md-4 mb-2"></div>').appendTo(rowGroup);
        let field = frappe.ui.form.make_control({
            df,
            parent: fieldWrapper,
            render_input: true
        });

        field.refresh();
        filterFields[df.fieldname] = field;
    });

    // Auto-fill ULB from permissions
    frappe.call({
        method: "rental.utils.common.get_user_ulb_permissions",
        callback: function (r) {
            if (r.message?.ulb_list?.length > 0) {
                filterFields.ulb.set_value(r.message.ulb_list[0]);
            }
        }
    });

    // ----------------------- BUTTONS -----------------------
    const desc_msg = __('Click "View Downloaded PDF/Excel" to check status or download old Generated PDF/Excel.');
    const btnGroup = $(`
        <div class="form-group row mt-5">
             <div class="col-sm-6"><strong>${desc_msg}</strong></div>
            <div class="col-sm-12 text-right">
                <button class="btn btn-outline-danger border border-danger clear-btn btn-md px-5 mr-2" id="clear_btn_cwz">
                    <i class="fa fa-undo"></i> ${__("Clear")}
                </button>
                <button class="btn btn-primary search-btn btn-md px-5" id="search_btn_cwz">
                    <i class="fa fa-search"></i> ${__("Search")}
                </button>
                <button class="btn btn-primary search-btn btn-md px-5" id="cl_downloaded_log">${__('View Downloaded PDF/Excel')}
                </button>
            </div>
        </div>
    `).appendTo(page.body);

    // Attach Button Actions
	attach_button_actions(page);

    // ----------------------- EVENTS -----------------------
    $("#search_btn_cwz").on("click", function () {
        const values = getFilters();

        if (!values.ulb) return frappe.msgprint("Select ULB");
        if (!values.from_date || !values.to_date) return frappe.msgprint("Select Date range");

        page.current_page = 1;
        searchData(values, page.current_page);
    });

    $("#clear_btn_cwz").on("click", function () {
        Object.values(filterFields).forEach(f => f.set_value(""));
        page.body.find(".result-container-cwz").remove();
    });

    function getFilters() {
        return Object.fromEntries(
            Object.entries(filterFields).map(([k, v]) => [k, v.get_value()])
        );
    }

    // ----------------------- SEARCH CALL -----------------------
    function searchData(filters, currentPage) {
        page.body.find(".result-container-cwz").remove();
        page.body.find('.cl-logs-container').remove();

        frappe.call({
            method: "door_to_door.door_to_door.page.collection_ward_zone.collection_ward_zone.get_cashdesk_data",
            args: {
                filters,
                start: (currentPage - 1) * page.limit,
                limit: page.limit
            },
            freeze: true,
            freeze_message: "Loading...",
            callback: function (r) {
                if (r.message?.records?.length > 0) {
                    page.max_pages = r.message.total_pages;
                    renderTable(r.message.records);
                } else {
                    renderNoData();
                }
            }
        });
    }

    // ----------------------- TABLE -----------------------
    function renderTable(rows) {
        $(".result-container-cwz").remove();

        // Container for the whole table section
        const wrap = $('<div class="result-container-cwz mt-4"></div>').appendTo(page.body);

        const actionBar = $(`
            <div style="display: flex; justify-content: flex-end; gap: 10px; margin-bottom: 20px;">
                <div class="btn-group" role="group">
                    <button class="btn btn-success" id="cwz_excel_download_btn">
                        <i class="fa fa-file-excel-o"></i> Download Excel
                    </button>
                    <button class="btn btn-danger" id="cwz_pdf_download_btn">
                        <i class="fa fa-file-pdf-o"></i> Full PDF
                    </button>
                    <button class="btn btn-warning" id="cwz_pdf_ward_zone_btn">
                        <i class="fa fa-file-pdf-o"></i> Ward/Zone PDF
                    </button>
                </div>
               
            </div>
        `).appendTo(wrap);
        
        // Table container
        const tableContainer = $('<div></div>').appendTo(wrap);

        const columns = [
            { id: "ulb_code", name: __("ULB Code"), width: 120, editable: false },
            { id: "ulb_name", name: __("ULB Name"), width: 150, editable: false },
            { id: "receipt_no", name: __("Receipt No"), width: 150, editable: false },
            { id: "d2d_id", name: __("Connection ID"), width: 150, editable: false },
            { id: "old_d2d_id", name: __("Old Connection ID"), width: 150, editable: false },
            { id: "consumer_name", name: page.is_bulk_user ? __('Proprietor Name') : __('Consumer Name'), width: 180, editable: false },
            { id: "organisation_name", name: __("Organisation Name"), width: 150, editable: false },
            { id: "usage_factor", name: __("Usage Factor"), width: 150, editable: false },
            { id: "mobile_number", name: __("Mobile No"), width: 120, editable: false },
            { id: "total_payable", name: __("Collected Amount"), width: 120, editable: false },
            { id: "mode_of_payment", name: __("Mode Of Payment"), width: 130, editable: false },
            { id: "collection_type", name: __("Collection Type"), width: 140, editable: false },
            { id: "payment_status", name: __("Payment Status"), width: 130, editable: false },
            { id: "posting_date", name: __("Collection Date"), width: 140, editable: false },
            { id: "owner", name: __("Collected By"), width: 150, editable: false },
            { id: "ward", name: __("Ward"), width: 100, editable: false },
            { id: "ward_name", name: __("Ward Name"), width: 150, editable: false },
            { id: "zone", name: __("Zone"), width: 100, editable: false },
            { id: "zone_name", name: __("Zone Name"), width: 150, editable: false },
            { id: "address", name: __("Address"), width: 250, editable: false },
            { id: "remarks", name: __("Remarks"), width: 200, editable: false },
        ];


        const datatable = new frappe.DataTable(tableContainer[0], {
            columns,
            data: rows,
            serialNoColumn: true,
            layout: "fixed",
            noDataMessage: __("No records found"),
        });
        
        // --------- Excel button ---------
        $("#cwz_excel_download_btn").on("click", function () {
            const filters = getFilters();
            
            if (!filters.ulb) {
                frappe.msgprint("Please select ULB first");
                return;
            }
            
            if (!filters.from_date || !filters.to_date) {
                frappe.msgprint("Please select date range");
                return;
            }
            
            if(rows.length > 10) {
                frappe.msgprint(__('The download will start shortly. Please check again in a moment.'));
            }
           
            
            frappe.call({
                method: "door_to_door.door_to_door.page.collection_ward_zone.collection_ward_zone.download_receipts_excel",
                args: { filters },
                freeze: false,
                callback: function(r) {
                    if (r.message) {
                        if (r.message.success) {
                            if (r.message.background_job) {
                                frappe.show_alert({
                                    message: r.message.message || `Generating Excel for ${r.message.total_records.toLocaleString()} records (large file - this may take a moment)...`,
                                    indicator: 'green'
                                });
                                
                            } else {
                                // Immediate download for small files (< 10,000 records) - NO LOG
                                frappe.show_alert({
                                    message: `Excel file ready! Downloading ${r.message.total_records.toLocaleString()} records...`,
                                    indicator: 'green'
                                });
                                
                                // Handle direct download with base64 content
                                if (r.message.direct_download && r.message.file_content) {
                                    downloadBase64File(r.message.file_content, r.message.file_name, 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet');
                                } else if (r.message.file_url) {
                                    // Fallback to URL download
                                    forceDownload(r.message.file_url, r.message.file_name || 'collection_report.xlsx');
                                }
                                
                                // No history to show for direct downloads
                            }
                        } else {
                            frappe.msgprint({
                                title: "Export Failed",
                                message: r.message.message || "Failed to generate Excel."
                            });
                        }
                    }
                },
                error: function(err) {
                    console.error("Excel export error:", err);
                    frappe.msgprint("Error starting Excel export. Please check console for details.");
                }
            });
        });

        // --------- PDF button: Full Report ---------
        $("#cwz_pdf_download_btn").on("click", function () {
            const filters = getFilters();
            
            if (!filters.ulb) {
                frappe.msgprint("Please select ULB first");
                return;
            }
            
            if (!filters.from_date || !filters.to_date) {
                frappe.msgprint("Please select date range");
                return;
            }

            if(rows.length > 10) {
                frappe.msgprint(__('The download will start shortly. Please check again in a moment.'));
            }
            
            frappe.call({
                method: "door_to_door.door_to_door.page.collection_ward_zone.collection_ward_zone.download_pdf_report",
                args: { 
                    filters,
                    report_type: "full"
                },
                freeze: false,
                callback: function(r) {
                    if (r.message && r.message.success) {
                        if (r.message.background_job) {
                            // Background job for large files (≥ 2,000 records) - WITH LOG
                            frappe.show_alert({
                                message: r.message.message || `Generating PDF for ${r.message.total_records.toLocaleString()} records (large file - this may take a moment)...`,
                                indicator: 'green'
                            });
                            
                        } else {
                            // Immediate download for small files (< 2,000 records) - NO LOG
                            frappe.show_alert({
                                message: `PDF file ready! Downloading ${r.message.total_records.toLocaleString()} records...`,
                                indicator: 'green'
                            });
                            
                            // Handle direct download with base64 content
                            if (r.message.direct_download && r.message.file_content) {
                                downloadBase64File(r.message.file_content, r.message.file_name, 'application/pdf');
                            } else if (r.message.file_url) {
                                // Fallback to URL download
                                forceDownload(r.message.file_url, r.message.file_name || 'collection_report.pdf');
                            }
                            
                            // No history to show for direct downloads
                        }
                    } else if (r.message) {
                        frappe.msgprint({
                            title: "Export Failed",
                            message: r.message.message || "Failed to generate PDF."
                        });
                    }
                },
                error: function(err) {
                    console.error("PDF export error:", err);
                    frappe.msgprint("Error starting PDF export. Please check console for details.");
                }
            });
        });

        // --------- PDF button: Ward/Zone Wise ---------
        $("#cwz_pdf_ward_zone_btn").on("click", function () {
            const filters = getFilters();
            
            if (!filters.ulb) {
                frappe.msgprint("Please select ULB first");
                return;
            }
            
            if (!filters.from_date || !filters.to_date) {
                frappe.msgprint("Please select date range");
                return;
            }

            if(rows.length > 10) {
                frappe.msgprint(__('The download will start shortly. Please check again in a moment.'));
            }
            
            frappe.call({
                method: "door_to_door.door_to_door.page.collection_ward_zone.collection_ward_zone.download_pdf_report",
                args: { 
                    filters,
                    report_type: "ward_zone"
                },
                freeze: false,
                callback: function(r) {
                    if (r.message && r.message.success) {
                        if (r.message.background_job) {
                            // Background job for large files (≥ 2,000 records) - WITH LOG
                            frappe.show_alert({
                                message: r.message.message || `Generating Ward/Zone PDF for ${r.message.total_records.toLocaleString()} records (large file - this may take a moment)...`,
                                indicator: 'green'
                            });
                            
                        } else {
                            // Immediate download for small files (< 2,000 records) - NO LOG
                            frappe.show_alert({
                                message: `Ward/Zone PDF ready! Downloading ${r.message.total_records.toLocaleString()} records...`,
                                indicator: 'green'
                            });
                            
                            // Handle direct download with base64 content
                            if (r.message.direct_download && r.message.file_content) {
                                downloadBase64File(r.message.file_content, r.message.file_name, 'application/pdf');
                            } else if (r.message.file_url) {
                                // Fallback to URL download
                                forceDownload(r.message.file_url, r.message.file_name || 'ward_zone_report.pdf');
                            }
                            
                            // No history to show for direct downloads
                        }
                    } else if (r.message) {
                        frappe.msgprint({
                            title: "Export Failed",
                            message: r.message.message || "Failed to generate Ward/Zone PDF."
                        });
                    }
                },
                error: function(err) {
                    console.error("Ward/Zone PDF export error:", err);
                    frappe.msgprint("Error starting Ward/Zone PDF export. Please check console for details.");
                }
            });
        });
        
    

        const pagination = $(`
            <div class="text-center mt-3">
                <button class="btn btn-secondary" id="prev_cwz">Prev</button>
                <span class="mx-2">Page <b>${page.current_page}</b> of <b>${page.max_pages}</b></span>
                <button class="btn btn-secondary" id="next_cwz">Next</button>
            </div>
        `).appendTo(wrap);

        $("#prev_cwz").on("click", () => {
            if (page.current_page > 1) {
                page.current_page--;
                searchData(getFilters(), page.current_page);
            }
        });

        $("#next_cwz").on("click", () => {
            if (page.current_page < page.max_pages) {
                page.current_page++;
                searchData(getFilters(), page.current_page);
            }
        });
    }

    function renderNoData() {
        $(".result-container-cwz").remove();
        const noDataDiv = $('<div class="result-container-cwz text-center mt-4"></div>').appendTo(page.body);
        
        noDataDiv.html(`
            <div class="alert alert-info" role="alert">
                <h4><i class="fa fa-info-circle"></i> No records found</h4>
                <p class="mb-0">No collection data found for the selected criteria.</p>
                <p class="mb-0"><small>Please adjust your filters and try again.</small></p>
            </div>
        `);
    }
    
    // ----------------------- DOWNLOAD FUNCTIONS -----------------------
    function downloadBase64File(base64Data, fileName, mimeType) {
        // Convert base64 to blob
        const byteCharacters = atob(base64Data);
        const byteNumbers = new Array(byteCharacters.length);
        
        for (let i = 0; i < byteCharacters.length; i++) {
            byteNumbers[i] = byteCharacters.charCodeAt(i);
        }
        
        const byteArray = new Uint8Array(byteNumbers);
        const blob = new Blob([byteArray], { type: mimeType });
        
        // Create download link
        const url = window.URL.createObjectURL(blob);
        const link = document.createElement('a');
        link.href = url;
        link.download = fileName;
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
        window.URL.revokeObjectURL(url);
    }
    
    function forceDownload(url, filename) {
        // Create a temporary anchor element
        const link = document.createElement('a');
        link.href = url;
        link.download = filename;
        
        // Set download attribute to force download
        link.setAttribute('download', filename);
        link.setAttribute('target', '_blank');
        
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
    }
    


    function attach_button_actions(page) {
        $("#cl_downloaded_log").on("click", function () {	
            const filters = getFilters();
            
             page.body.find(".result-container-cwz").remove();
            cl_get_pdf_downloaded_log(filters.ulb).then(logs => cl_show_receipt_logs(logs, page));
        });
    }
};


let cl_get_pdf_downloaded_log = (ulb) => {
	return new Promise((resolve, reject) => {
		frappe.call({
			method: "door_to_door.door_to_door.page.collection_ward_zone.collection_ward_zone.cl_downloaded_pdfs",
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
    page.body.find('.cl-logs-container').remove();
	if (logs.length > 0) {
		const log_container = $('<div class="cl-logs-container" id="logs"></div>').appendTo(page.body);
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


