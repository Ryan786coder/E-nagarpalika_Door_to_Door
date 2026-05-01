frappe.pages['day_closure'].on_page_show = function(wrapper) {
    $(wrapper).empty();
    var page = frappe.ui.make_app_page({
        parent: wrapper,
        title: 'Day Closure',
        single_column: true
    });

	page.current_page = 1;
	page.page_size = 100;
	page.total_results = 0;

	page.clear_actions();
	page.clear_menu();
	page.clear_custom_actions();
	$(page.body).addClass("page-layout-main-section");
    let isDayClosed = 0;
	$(`<h4 class="form-section-heading-fm-d2d-dm">${__("Search Criteria")}</h4>`).appendTo(page.body);

    const filters = [
        { fieldname: 'ulb', label:  __("ULB"), fieldtype: 'Link', options: 'ULB', reqd: true},
        { fieldname: 'date', label:  __("Date"), fieldtype: 'Date',  reqd: true,},
		{ fieldname: 'user_id', label:  __("User ID"), fieldtype: "Link",options: "User",reqd: true},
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

		$(page.body).find(`.pagination-controls-d2d-dm, .datatable-container-d2d-dm, .form-section-heading-d2d-dm, .transaction-header-d2d-dm, .transaction-table-d2d-dm
			.form-section-heading-fm-d2d-dm, #clear_btn_d2d_dm `).remove(); 
	});
	const buttonGroup = $(`
        <div class="form-group row mt-4">
            <div class="col-sm-12 text-right">
                <button class="btn btn-outline-danger border border-danger clear-btn btn-md px-5 mr-2" id="clear_btn_d2d_dm">${__('Clear')}</button>
                <button class="btn btn-primary search-btn btn-md px-5" id="search_btn_d2d_dm">${__('Search')}</button>
            </div>
        </div>
    `).appendTo(page.body);

	$("#search_btn_d2d_dm").on("click", () => {
        isDayClosed = 0;
		const ulb = page.ulb.get_value();
		const date = page.date.get_value();
		const user_id = page.user_id.get_value();
		if (!ulb) {
			frappe.msgprint({
				title: __('Warning'),
				indicator: 'orange',
				message: __('Please select ULB first.')
			});
			return;
		}
        else if (!date){
			frappe.msgprint({
				title: __('Warning'),
				indicator: 'orange',
				message: __('Please select Date first.')
			});
			return;
        }
        else if (!user_id){
			frappe.msgprint({
				title: __('Warning'),
				indicator: 'orange',
				message: __('Please select User ID first.')
			});
			return;
        }
		const filters = getFilterValues(filterFields);

		$(page.body).find(`.pagination-controls-d2d-dm, .datatable-container-d2d-dm, .form-section-heading-d2d-dm, .transaction-header-d2d-dm, .transaction-table-d2d-dm
			.form-section-heading-fm-d2d-dm`).remove(); 

		searchD2D(filters, page.current_page);
        
	});

	$("#clear_btn_d2d_dm").on("click", () => {
		clearFilters(filterFields);
	});

	// function getFilterValues(filters) {
	// 	return Object.fromEntries(
	// 		Object.entries(filters).map(([key, field]) => [key, field.get_value()]).filter(([, value]) => value)
	// 	);
	// }
    
    function getFilterValues(filters) {
        const filter_values = Object.fromEntries(
            Object.entries(filters).map(([key, field]) => [key, field.get_value()]).filter(([, value]) => value)
        );
        
        filter_values["is_day_closed"] = isDayClosed;
        return filter_values;
    }

	function clearFilters(filters) {
		Object.values(filters).forEach((field) => field.set_value(""));
		clearResults();
	}

	function clearResults() {
        $(page.body).find(`.pagination-controls-d2d-dm, .datatable-container-d2d-dm, .form-section-heading-d2d-dm, .transaction-header-d2d-dm, .transaction-table-d2d-dm
			.form-section-heading-fm-d2d-dm`).remove(); 
	}

	function displayResults(results, currentPage) {

		$(page.body).find(`.pagination-controls-d2d-dm, .datatable-container-d2d-dm, .form-section-heading-d2d-dm, .transaction-header-d2d-dm, .transaction-table-d2d-dm
			.form-section-heading-fm-d2d-dm`).remove(); 

		const table_container = $(`<div class="transaction-table-d2d-dm" style="margin-bottom: 50px;"></div>`).appendTo(page.body);
		const headerWrapper = $('<div class="transaction-header-d2d-dm" style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px;"></div>').appendTo(table_container);
		$(`<h4 style="color:#164897; margin-bottom: 20px;" class="form-section-heading-d2d-dm"><u>${__('Door To Door Day Closure')}</u></h4>`).appendTo(headerWrapper);

		const resultContainer = $('<div class="datatable-container-d2d-dm"></div>').appendTo(table_container);

		const columns = [
            { id: 'name', name: __('Transaction ID'), width: 250, editable: false},
            { id: 'd2did', name: __('Door to Door ID'), width: 250, editable: false},
			{ id: 'applicant_name_in_english', name: __('Name'), width: 200, editable: false },
			{ id: 'mobile_number', name: __('Mobile No.'), width: 100, editable: false },
			{ id: 'amount', name: __('Total Amount'), width: 150, editable: false },
			{ id: 'posting_date', name: __('Transaction Date'), width: 180, editable: false },
			{ id: 'is_day_closed', name: __('Day Closure Status'), width: 180, editable: false },
			{ id: 'day_closure_date', name: __('Day Closure date'), width: 200, editable: false },
			{ id: 'day_closure_by', name: __('Day Closure by'), width: 150, editable: false }
		];

		const dataTable = new frappe.DataTable(resultContainer[0], {
			columns: columns,
			serialNoColumn: true,
			data: results,
			layout: "fixed",
			noDataMessage: __("No data found"),
		});

		const filters = gather_filters(page);
        if (results && results.length > 0) {
            const downloadButtonsWrapperDetail = $('<div></div>').appendTo(headerWrapper);
            const downloadExcelButtonDetail = $(`<button class="btn btn-sm btn-primary" style="margin-right: 10px;"><i class="fa fa-file-excel-o" aria-hidden="true"></i> ${__('Excel')}</button>`).appendTo(downloadButtonsWrapperDetail);
            const downloadPdfButtonDetail = $(`<button class="btn btn-sm btn-primary"style="margin-right: 10px;><i class="fa fa-file-pdf-o" aria-hidden="true"></i> ${__('PDF')}</button>`).appendTo(downloadButtonsWrapperDetail);
            const confirmDayClosure = $(`<button class="btn btn-sm btn-primary"><i class="day-closure-btn" aria-hidden="true"></i> ${__('Confirm Day Closure')}</button>`).appendTo(downloadButtonsWrapperDetail);

            downloadExcelButtonDetail.on('click', function () {
                downloadFile('excel', { ...filters, detail: true });
            });

            downloadPdfButtonDetail.on('click', function () {
                downloadFile('pdf', { ...filters, detail: true });
            });
            
            confirmDayClosure.on('click', function() {
                frappe.call({
                    method: "door_to_door.door_to_door.page.day_closure.day_closure.confirm_day_closure",
                    args: {
                        ...filters,
                        collections:results
                    },
                    freeze: true,
                    freeze_message: __("Loading Data..."),
                    callback: (r) => {
                        isDayClosed = 1; 
                        searchD2D(getFilterValues(filterFields), page.current_page);
                        confirmDayClosure.hide();
                    }
                })

            });
        }
		// $("#prev_page").on("click", function () {
        //     if (page.current_page > 1) {
        //         page.current_page--; // Decrease the current page
		// 		searchD2D(getFilterValues(filterFields), page.current_page); // Call search with updated page
		// 	}
		// });

		// $("#next_page").on("click", function () {
        //     page.current_page++; // Increase the current page
		// 	searchD2D(getFilterValues(filterFields), page.current_page); // Call search with updated page
		// });
	}

	function gather_filters(page) {
		const filters_field = {};
		filters.forEach(filter => {
			const value = page[filter.fieldname].get_value();
			filters_field[filter.fieldname] = value ? value : "";
		});
		return filters_field;
	}

    function downloadFile(format, filters) {
		const api_url = '/api/method/door_to_door.door_to_door.page.day_closure.day_closure.get_d2d_day_close_connections';

		const data = { ...filters };

		if (format === 'excel') {
			data.for_excel = true;
		} else if (format === 'pdf') {
			data.for_pdf = true;
		}

		open_url_post(api_url, data);
	}


	function searchD2D(filters, currentPage) {
		page.body.find('.scnpr-pagination-container').remove();
		clearResults();
		const start = (currentPage - 1) * page.limit;
		frappe.call({
			method: "door_to_door.door_to_door.page.day_closure.day_closure.get_d2d_day_close_connections",
			args: {
				...filters,
				page: page.current_page,
				page_size: page.page_size
			},
			freeze: true,
			freeze_message: __("Loading Data..."),
			callback: (r) => {
				if (r.message) {
					page.total_results = r.message.total_results;

					displayResults(r.message.results, currentPage);
					// create_pagination_controls(filters, page);
				}
			},
			error: () => {
				frappe.msgprint(__("An error occurred while searching. Please try again."));
			},
		});
	}

	// function create_pagination_controls(filters, page) {
	// 	const total_pages = Math.ceil(page.total_results / page.page_size);
	// 	if (total_pages === 0) return;

	// 	const pagination_container = $('<div class="scnpr-pagination-container text-center" style="margin-top: 20px;"></div>').appendTo(page.body);

	// 	$(`<button id="prev_btn" class="btn btn-secondary">${__('Previous')}</button>`)
	// 		.appendTo(pagination_container)
	// 		.prop('disabled', page.current_page === 1)
	// 		.on('click', function () {
	// 			if (page.current_page > 1) {
	// 				page.current_page--;
	// 				searchD2D(filters, page);
	// 			}
	// 		});

	// 	$('<span class="mx-2">')
	// 		.text(__('Page {0} of {1}', [page.current_page, total_pages]))
	// 		.appendTo(pagination_container);

	// 	$(`<button id="next_btn" class="btn btn-secondary">${__('Next')}</button>`)
	// 		.appendTo(pagination_container)
	// 		.prop('disabled', page.current_page === total_pages)
	// 		.on('click', function () {
	// 			if (page.current_page < total_pages) {
	// 				page.current_page++;
	// 				searchD2D(filters, page);
	// 			}
	// 		});
	// }

};
