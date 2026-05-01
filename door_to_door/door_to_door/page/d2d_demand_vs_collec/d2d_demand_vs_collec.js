frappe.pages['d2d_demand_vs_collec'].on_page_load = function(wrapper) {
	$(wrapper).empty();
	var page = frappe.ui.make_app_page({
		parent: wrapper,
		title: __('Demand Vs Collection Report'),
		single_column: true
	});

	$(page.body).addClass("page-layout-main-section");

	page.clear_actions();
	page.clear_menu();
	page.clear_custom_actions();

	$(`<h4 class="form-section-heading-fm-trd-itm">${__("Search Criteria")}</h4>`).appendTo(page.body);

	const search_filters = [
		{ 
			fieldname: 'ulb', 
			label: __('ULB'), 
			fieldtype: 'Link', 
			options: "ULB", 
			reqd: true
		},
		{ 
			fieldname: "ass_year", 
			label: __("Assessment Year"), 
			fieldtype: "Link", 
			options: "Fiscal Year",
			reqd: true,
			default: frappe.sys_defaults.fiscal_year 
		},
		{ 	fieldname: "property_type",
			label: __("Connection Type"),
			fieldtype: "Link", 
			options: "D2D Property Type",
			reqd: false ,
			placeholder: 'Select',
			get_query: function () {
				return {
					filters: {
						"ulb": page.ulb.get_value()
					}
				};
			}
		},
		{ 
			fieldname: "ward", 
			label: __("Ward"), 
			fieldtype: "Link",  
			options: "Ward",
			get_query: function () {
				return {
					query: "property_tax.controllers.queries.get_ward_filter",
					filters: {
						"ulb_city_code": page.ulb.get_value()
					}
				};
			}
		}
	];
	
	const filter_group = $('<div class="row"></div>').appendTo(page.body);
	search_filters.forEach((filter) => {
		const field_wrapper = $('<div class="col-md-4"></div>').appendTo(filter_group);
		const field = frappe.ui.form.make_control({
			df: filter,
			parent: field_wrapper,
			render_input: true,
		});
		field.refresh();
		page[filter.fieldname] = field;

		field.df.onchange = function () {
			page.body.find(".transaction-table").remove();
			page.body.find(".result-container").remove();
			page.body.find(".summary-cards").remove();
		};
	});

	let permitted_ulb = frappe.defaults.get_user_permissions();
	const ulb = permitted_ulb.ULB && permitted_ulb.ULB.length > 0
		? permitted_ulb.ULB[0].doc
		: null;
	page.ulb.set_value(ulb);
	page.ass_year.set_value(erpnext.utils.get_fiscal_year(frappe.datetime.get_today()));

	const _button_group = $(
		`<div class="form-group row">
			<div class="col-sm-12 text-right">
				<button class="btn btn-outline-danger border border-danger clear-btn btn-md px-5 mr-2" id="reset_btn">${__("Reset")}</button>	
				<button class="btn btn-outline-danger border border-danger clear-btn btn-md px-5 mr-2" id="clear_btn">${__("Clear")}</button>
				<button class="btn btn-primary search-btn btn-md px-5" id="search_btn">${__("Search")}</button>
			</div>
		</div>`,
	).appendTo(page.body);

	$("#search_btn").on("click", function () {
		if (!validate_filters(page)) return;
		const filters = gather_filters(page);
		ward_wise_collections(filters, page);
	});

	$("#clear_btn").on("click", function () {
		page.body.find(".transaction-table").remove();
		page.body.find(".result-container").remove();
		page.body.find(".summary-cards").remove();
		search_filters.forEach((filter) => {
			page[filter.fieldname].set_value("");
		});
	});

	$("#reset_btn").on("click", function () {
		window.location.reload();
	});

	// $("#regenerate_btn").on("click", function () {
	// 	if (!page.ulb.get_value() || !page.ass_year.get_value()) {
	// 		frappe.msgprint({
	// 			title: __("Missing Data"),
	// 			indicator: "red",
	// 			message: __("Please select ULB and Assessment Year before regenerating."),
	// 		});
	// 		return;
	// 	}

	// 	frappe.confirm(
	// 		__('This will regenerate the summary with latest data. Continue?'),
	// 		function() {
	// 			frappe.call({
	// 				method: "door_to_door.door_to_door.page.d2d_demand_vs_collec.d2d_demand_vs_collec.regenerate_summary_for_report",
	// 				args: {
	// 					ulb: page.ulb.get_value(),
	// 					assessment_year: page.ass_year.get_value()
	// 				},
	// 				freeze: true,
	// 				freeze_message: __("Regenerating Summary..."),
	// 				callback: function(r) {
	// 					if (r.message && r.message.success) {
	// 						frappe.show_alert({
	// 							message: __('Summary regenerated successfully'),
	// 							indicator: 'green'
	// 						}, 5);
							
	// 						// Auto-refresh the report
	// 						const filters = gather_filters(page);
	// 						ward_wise_collections(filters, page);
	// 					} else {
	// 						frappe.msgprint({
	// 							title: __("Error"),
	// 							indicator: "red",
	// 							message: r.message?.message || __("Failed to regenerate summary")
	// 						});
	// 					}
	// 				}
	// 			});
	// 		}
	// 	);
	// });

	function validate_filters(page) {
		const ulb = page.ulb.get_value();
		const ass_year = page.ass_year.get_value();

		if (!ulb) {
			frappe.msgprint({
				title: __("Missing Data"),
				indicator: "red",
				message: __("Please select the ULB before searching."),
			});
			return false;
		}

		if (!ass_year) {
			frappe.msgprint({
				title: __("Missing Data"),
				indicator: "red",
				message: __("Please select the Assessment Year before searching."),
			});
			return false;
		}

		return true;
	}

	function gather_filters(page) {
		const filters = {};
		search_filters.forEach((filter) => {
			filters[filter.fieldname] = page[filter.fieldname].get_value();
		});
		return filters;
	}

	function ward_wise_collections(filters, page) {
		page.body.find(".transaction-table").remove();
		page.body.find(".result-container").remove();
		page.body.find(".summary-cards").remove();

		frappe.call({
			method: "door_to_door.door_to_door.page.d2d_demand_vs_collec.d2d_demand_vs_collec.get_record",
			args: filters,
			freeze: true,
			freeze_message: __("Loading data from summary..."),
			callback: function (r) {
				if (r.message) {
					if (r.message.length > 0) {
						display_summary_cards(r.message, page);
						demand_display_result(r.message, page);
					} else {
						display_no_results_message(page);
					}
				} else {
					display_no_results_message(page);
				}
			},
		});
	}

	function display_summary_cards(data, page) {
		$(page.body).find(".summary-cards").remove();

		// Calculate totals
		let total_connections = 0;
		let total_demand = 0;
		let total_collection = 0;
		let total_outstanding = 0;

		data.forEach(row => {
			total_connections += row.total_connection || 0;
			total_demand += row.demand || 0;
			total_collection += row.collection || 0;
		});

		total_outstanding = total_demand - total_collection;
		let overall_percentage = total_demand > 0 ? (total_collection / total_demand * 100) : 0;

		const summaryCards = $(`
			<div class="summary-cards row mb-4">
				<div class="col-md-3">
					<div class="card bg-light">
						<div class="card-body text-center">
							<h5 class="text-primary">${total_connections.toLocaleString()}</h5>
							<small class="text-muted">Total Connections</small>
						</div>
					</div>
				</div>
				<div class="col-md-3">
					<div class="card bg-light">
						<div class="card-body text-center">
							<h5 class="text-info">${format_currency(total_demand)}</h5>
							<small class="text-muted">Total Demand</small>
						</div>
					</div>
				</div>
				<div class="col-md-3">
					<div class="card bg-light">
						<div class="card-body text-center">
							<h5 class="text-success">${format_currency(total_collection)}</h5>
							<small class="text-muted">Total Collection</small>
						</div>
					</div>
				</div>
				<div class="col-md-3">
					<div class="card bg-light">
						<div class="card-body text-center">
							<h5 class="text-${overall_percentage >= 80 ? 'success' : overall_percentage >= 60 ? 'warning' : 'danger'}">
								${overall_percentage.toFixed(2)}%
							</h5>
							<small class="text-muted">Collection Efficiency</small>
						</div>
					</div>
				</div>
			</div>
		`).appendTo(page.body);
	}

	function demand_display_result(data, page) {
		$(page.body).find(".transaction-table").remove();

		const table_container = $(
			`<div class="transaction-table" style="margin-bottom: 50px;"></div>`,
		).appendTo(page.body);

		const headerWrapper = $(
			'<div class="transaction-header" style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px;"></div>',
		).appendTo(table_container);

		$(
			`<h4 style="color:#164897; margin-bottom: 20px;" class="form-section-heading"><u>${__("Ward-wise Demand Vs Collection")}</u></h4>`,
		).appendTo(headerWrapper);

		const tableDiv = $('<div class="datatable-container"></div>').appendTo(table_container);

		const columns = [
			{
				id: "ward",
				name: __("<strong>Ward No.</strong>"),
				width: 100,
				editable: false,
			},
			{
				id: "ward_name",
				name: __("<strong>Ward Name</strong>"),
				width: 150,
				editable: false,
			},
			{
				id: "total_connection",
				name: __("<strong>Total Connections</strong>"),
				width: 180,
				editable: false,
			},
			{
				id: "current_year_demand",
				name: __("<strong>Current Year Demand</strong>"),
				width: 180,
				editable: false,
				format: (val) => frappe.format(val, { fieldtype: "Currency" }) || "0",
			},
			{
				id: "arrear_demand",
				name: __("<strong>Arrear Demand</strong>"),
				width: 160,
				editable: false,
				format: (val) => frappe.format(val, { fieldtype: "Currency" }) || "0",
			},
			{
				id: "demand",
				name: __("<strong>Total Demand</strong>"),
				width: 180,
				editable: false,
				format: (val) => frappe.format(val, { fieldtype: "Currency" }) || "0",
			},
			{
				id: "current_year_collection",
				name: __("<strong>Current Year Collection</strong>"),
				width: 200,
				editable: false,
				format: (val) => frappe.format(val, { fieldtype: "Currency" }) || "0",
			},
			{
				id: "arrear_collection",
				name: __("<strong>Arrear Collection</strong>"),
				width: 180,
				editable: false,
				format: (val) => frappe.format(val, { fieldtype: "Currency" }) || "0",
			},
			{
				id: "collection",
				name: __("<strong>Total Collection</strong>"),
				width: 180,
				editable: false,
				format: (val) => frappe.format(val, { fieldtype: "Currency" }) || "0",
			},
			{
				id: "collection_percentage",
				name: __("<strong>Collection %</strong>"),
				width: 120,
				editable: false,
				format: (val) => {
					const percent = parseFloat(val) || 0;
					return percent.toFixed(2) + '%';
				}
			},
		];

		page.data_for_table_summary = data;

		const dataTable = new frappe.DataTable(tableDiv[0], {
			columns: columns,
			data: data,
			layout: "fixed",
			height: 400,
		});

		const filters = gather_filters(page);

		const excelPdfButtonGroup = $(`
			<div class="form-group row" id="dc_mis_downloadPdfBtnGroup" style="margin-bottom: 10px;">
				<div class="col-sm-12 text-right">
					<button class="btn btn-sm btn-primary" style="margin-right: 10px;" id="dc_mis_downloadPDFBtn">
						<i class="fa fa-file-pdf-o" aria-hidden="true"></i>
						${__('Download PDF')}
					</button>
					<button class="btn btn-sm btn-success" style="margin-right: 10px;" id="dc_mis_downloadExcelBtn">
						<i class="fa fa-file-excel-o" aria-hidden="true"></i>
						${__('Download Excel')}
					</button>
				</div>
			</div>
		`).appendTo(headerWrapper);

		$('#dc_mis_downloadPDFBtn').on('click', function () {
			downloadFiles("pdf", filters);
		});

		$('#dc_mis_downloadExcelBtn').on('click', function () {
			downloadFiles("excel", filters);
		});
	}

	function downloadFiles(format, filters) {
		const api_url = "/api/method/door_to_door.door_to_door.page.d2d_demand_vs_collec.d2d_demand_vs_collec.get_record";

		const data = { ...filters };

		if (format === "excel") {
			data.for_excel = true;
		} else if (format === "pdf") {
			data.for_pdf = true;
		}

		const queryString = new URLSearchParams(data).toString();
		window.open(api_url + "?" + queryString, "_blank");
	}

	function display_no_results_message(page) {
		const result_container = $('<div class="result-container text-center mt-4"></div>').appendTo(page.body);
		result_container.html(`
			<div class="alert alert-info" role="alert">
				<h4><i class="fa fa-info-circle"></i> No Data Available</h4>
				<p class="mb-2">No summary data found for the selected criteria.</p>
				<p class="mb-0">
					<small>
						The summary might not have been generated yet. 
						Click the <strong>"Regenerate Summary"</strong> button to create it.
					</small>
				</p>
			</div>
		`);
	}
}