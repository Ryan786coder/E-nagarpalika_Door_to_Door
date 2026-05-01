frappe.pages['door-to-door-default-report'].on_page_show = function(wrapper) {
	$(wrapper).empty();
	var page = frappe.ui.make_app_page({
		parent: wrapper,
		title: 'Door To Door Defaulter Report',
		single_column: true
	});
	$(page.body).addClass("page-layout-main-section");

	page.current_page_summary = 1;
	page.page_size_summary = 10;
	page.total_results_summary = 0;
	page.current_page_detail = 1;
	page.page_size_detail = 50;
	page.total_results_detail = 0;
	page.current_page = 1;
	page.limit = 40;
	page.max_pages = 40;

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
			label: __("Year"), 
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
		{ fieldname: 'd2d_id', label: __("Door to Door ID"), fieldtype: 'Data' },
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
		},
		{
            fieldname: 'zone', label: __('Zone'), fieldtype: 'Link', options: 'Zone', get_query: function () {
                return {
                    query: "property_tax.controllers.queries.get_zone_filter",
                    filters: { "ulb_city_code": page.ulb.get_value() }
                };
            }
        },
		
	];
	
	
	
	const filter_group = $('<div class="row"></div>').appendTo(page.body);
	search_filters.forEach((filter) => {
	  const field_wrapper = $('<div class="col-md-3"></div>').appendTo(
		filter_group,
	  );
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
		page.body.find(".pagination-container").remove();
	  };
	});
  
	let permitted_ulb = frappe.defaults.get_user_permissions();
	const ulb =
	  permitted_ulb.ULB && permitted_ulb.ULB.length > 0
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
		page.current_page_summary = 1;
		const filters = gather_filters(page);
		page.current_page = 1;
		defaulter_report_collections(filters, page, page.current_page);
	  });
	  $("#clear_btn").on("click", function () {
		page.body.find(".transaction-table").remove();
		page.body.find(".result-container").remove();
		page.body.find(".pagination-container").remove();
		search_filters.forEach((filter) => {
		  page[filter.fieldname].set_value("");
		});
	  });
	  $("#reset_btn").on("click", function () {
		window.location.reload();
	   });
	   function validate_filters(page) {
		const ulb = page.ulb.get_value();

		if (!ulb) {
		  frappe.msgprint({
			title: __("Missing Data"),
			indicator: "red",
			message: __("Please select the ULB before searching."),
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
	  function defaulter_report_collections(filters, page, currentPage) {
		page.body.find(".transaction-table").remove();
		page.body.find(".result-container").remove();
		page.body.find(".pagination-container").remove();
	
		frappe.call({
		  method:
			"door_to_door.door_to_door.page.door_to_door_default_report.door_to_door_default_report.get_record",
		  args: { ...filters, page_number: currentPage },
		  freeze: true,
		  freeze_message: __("Searching..."),
		  callback: function (r) {
			if (r.message && r.message.data) {
			  if (r.message.data.length > 0) {
				demand_display_result(r.message, page, currentPage, filters);
			  } else {
				display_no_results_message(page);
			  }
			} else {
			  display_no_results_message(page);
			}
		  },
		});
	  }
	  function demand_display_result(response, page, currentPage, filters) {
		const data = response.data;
		const totalPages = response.total_pages;
		const totalCount = response.total_count;
		$(page.body).find(".transaction-table").remove();
	
		const table_container = $(
		  `<div class="transaction-table" style="margin-bottom: 50px;"></div>`,
		).appendTo(page.body);
		const headerWrapper = $(
		  '<div class="transaction-header" style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px;"></div>',
		).appendTo(table_container);
		$(
		  `<h4 style="color:#164897; margin-bottom: 20px;" class="form-section-heading"><u>${__("Defaulter Report")}</u></h4>`,
		).appendTo(headerWrapper);
	
		const tableDiv = $('<div class="datatable-container"></div>').appendTo(
		  table_container,
		);
	
		const columns = [

		{ id: 'ulb', name: `<b>${__('ULB Code')}</b>`, editable: false, width: 80 },
		{ id: 'd2d_id', name: `<b>${__('Door To Door ID')}</b>`, editable: false, width: 150 },
		{ id: 'consumer_name', name: `<b>${page.is_bulk_user ? __('Proprietor Name') : __('Consumer Name')}</b>`, editable: false, width: 150 },
		{
			id: "current_amount",
			name: __("<strong>Current Amount</strong>"),
			width: 250,
			editable: false,
			format: (val) => frappe.format(val, { fieldtype: "Currency" }) || "",
		},
		{
			id: "penalty_amount",
			name: __("<strong>Penalty Amount</strong>"),
			width: 180,
			editable: false,
			format: (val) => frappe.format(val, { fieldtype: "Currency" }) || "",

		},
		{
			id: "arrear_amount",
			name: __("<strong>Arrear Amount</strong>"),
			width: 180,
			editable: false,
			format: (val) => frappe.format(val, { fieldtype: "Currency" }) || "",

		},
		{
			id: "total_due_amount",
			name: __("<strong>Total Due Amount</strong>"),
			width: 180,
			editable: false,
			format: (val) => frappe.format(val, { fieldtype: "Currency" }) || "",

		},
		{
			id: "ward",
			name: __("<strong>Ward No.</strong>"),
			width: 100,
			editable: false,
		},
		{
			id: "zone",
			name: __("<strong>Zone No.</strong>"),
			width: 100,
			editable: false,
		},
		{
			id: "colony",
			name: __("<strong>Colony</strong>"),
			width: 100,
			editable: false,
		},

		{
			id: "mobile_number",
			name: __("<strong>Mobile Number</strong>"),
			width: 200,
			editable: false,

		},
		{
			id: "address",
			name: __("<strong>Address</strong>"),
			width: 250,
			editable: false,
		},
		];
	  
  
		  page.data_for_table_summary = data;
  
		  const dataTable = new frappe.DataTable(tableDiv[0], {
		  columns: columns,
		  data: data,
		  layout: "fixed",
		  height: 400,
		  });
  
	  $(tableDiv).on('mouseenter', '.dt-row', function () {
		  $(this).css('cursor', 'pointer');
	  });
  
	  // Create pagination controls with proper data
	  const pagination_controls = $(`
		<div class="pagination-controls text-center mt-4">
			<button class="btn btn-secondary" id="prev_page" ${currentPage <= 1 ? 'disabled' : ''}>Previous</button>
			<span class="mx-3">Page ${currentPage} of ${totalPages} (Total: ${totalCount} records)</span>
			<button class="btn btn-secondary" id="next_page" ${currentPage >= totalPages ? 'disabled' : ''}>Next</button>
		</div>
	  `).appendTo(tableDiv);
  
	  $("#prev_page").on("click", function () {
		if (currentPage > 1) {
		  page.current_page--;
		  defaulter_report_collections(filters, page, page.current_page);
		}
	  });
  
	  $("#next_page").on("click", function () {
		if (currentPage < totalPages) {
		  page.current_page++;
		  defaulter_report_collections(filters, page, page.current_page);
		}
	  });
	
	  const excelPdfButtonGroup = $(`
	  <div class="form-group row" id="dc_mis_downloadPdfBtnGroup" style="margin-bottom: 10px;">
		  <div class="col-sm-12 text-right">
			  <button class="btn btn-sm btn-primary" style="margin-right: 10px;" id="dc_mis_downloadPDFBtn">
				  <i class="fa fa-file-pdf-o" aria-hidden="true"></i>
				  ${__('PDF')}
			  </button>
			  <button class="btn btn-sm btn-success" style="margin-right: 10px;" id="dc_mis_downloadExcelBtn">
				  <i class="fa fa-file-excel-o" aria-hidden="true"></i>
				  ${__('Excel')}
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
		const api_url = "/api/method/door_to_door.door_to_door.page.door_to_door_default_report.door_to_door_default_report.get_record";
	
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
        const result_container = $('<div class="result-container"></div>').appendTo(page.body);
        result_container.append(`<p class="text-center">${__('No results (Due Amount) found for the given filters.')}</p>`);
    }
}