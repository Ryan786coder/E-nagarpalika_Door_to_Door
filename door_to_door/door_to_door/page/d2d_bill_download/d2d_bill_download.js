frappe.pages['d2d-bill-download'].on_page_show = function(wrapper) {
  $(wrapper).empty();
  var page = frappe.ui.make_app_page({
    parent: wrapper,
    title: 'D2D Bill Download',
    single_column: true
  });

  $(page.body).addClass("page-layout-main-section");

  page.start = 0;
  page.clear_actions();
  page.clear_menu();
  page.clear_custom_actions();
  page.current_page = 1;
  page.limit = 20;
  page.receipt_list = [];

  $(`<h4 class="form-section-heading">${__('Search Criteria')}</h4>`).appendTo(page.body);

  const filters = [
    { fieldname: 'ulb', label: __('ULB'), fieldtype: 'Link', options: 'ULB', reqd: true },
    { fieldname: 'door_to_door_id', label: __('Door to Door ID'), fieldtype: 'Data' },
    { fieldname: 'mobile_number', label: __('Mobile Number'), fieldtype: 'Data' },
    { fieldname: 'ward', label: __('Ward'), fieldtype: 'Link', options: 'Ward' },
    { fieldname: 'zone', label: __('Zone'), fieldtype: 'Link', options: 'Zone' },
    { 
      fieldname: 'fiscal_year', 
      label: __("Year"), 
      fieldtype: 'Link', 
      options: 'Fiscal Year', 
      reqd: true,
      placeholder: 'Select'
    }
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

  const desc_msg = __('Click "View Bill Print Logs" to check status or download old Generated bills.');
  const buttonGroup = $(`
    <div class="form-group row mt-5">
      <div class="col-sm-6"><strong>${desc_msg}</strong></div>
      <div class="col-sm-12 text-right">
        <button class="btn btn-outline-danger border border-danger clear-btn btn-md px-5 mr-2" id="clear_btn">${__('Clear')}</button>
        <button class="btn btn-primary search-btn btn-md px-5" id="search_btn">${__('Search')}</button>
        <button class="btn btn-primary logs-btn btn-md px-5" id="sc_get_bill_print_log">${__('View Bill Print Logs')}</button>
      </div>
    </div>
  `).appendTo(page.body);

  $('#search_btn').on('click', () => {
    const ulb = page.ulb.get_value();
    const fiscal_year = page.fiscal_year.get_value();
    if (!ulb) {
      frappe.msgprint({
        title: __('Warning'),
        indicator: 'orange',
        message: __('Please select ULB first.')
      });
      return;
    }
    if (!fiscal_year) {
      frappe.msgprint({
        title: __('Warning'),
        indicator: 'orange',
        message: __('Please select Year first.')
      });
      return;
    }
    const filters = getFilterValues(filterFields);
    page.current_page = 1;
    searchBills(filters, page.current_page);
  });

  $("#sc_get_bill_print_log").on("click", function () {	
		if (!page.ulb.get_value()) {
            frappe.msgprint({
                title: __('ULB Code Missing'),
                indicator: 'red',
                message: __('Please select the "ULB Code" before searching.')
            });
            return false;
        }
		$('.bill-result-table').hide();
		const filters = getFilterValues(filterFields);
		sc_get_bill_print_log(filters.ulb).then(logs => sc_show_bill_logs(logs, page));
	});

  $('#clear_btn').on('click', () => {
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
    page.body.find(".bill-result-table, .pagination-controls, .sc-logs-container, #floating_button, #download_buttons, .sc-bill-download-button-container1").remove();
    
  }

  function displayResults(result_list, currentPage, totalCount = 0) {
    clearResults();
    if (!$('#section_173_checkl').length) {
      add_section_checkboxes(page);
    }
    $("#floating_button").show();
    page.receipt_list = result_list;

    const container = $('<div class="bill-result-table" style="margin-bottom: 50px;"></div>').appendTo(page.body);
    const header = $('<div style="display:flex; justify-content: space-between; align-items: center;"></div>').appendTo(container);
   

    const resultContainer = $('<div class="datatable-container"></div>').appendTo(container);

    const columns = [
      { id: 'name', name: __('Bill No'), width: 120 , editable: false },
      { id: 'd2did', name: __('D2D ID'), width: 150, editable: false },
      { id: 'consumer_name', name: __('Name'), width: 150, editable: false },
      { id: 'address', name: __('Address'), width: 300, editable: false },
      { id: 'ward', name: __('Ward'), width: 100, editable: false },
      { id: 'zone', name: __('Zone'), width: 100, editable: false },
      { id: 'colony', name: __('Colony'), width: 150, editable: false },
      { 
        id: 'creation', 
        name: __('Date'), 
        width: 120
        , editable: false 
        
      },
      { 
        id: 'amount', 
        name: __('Amount'), 
        width: 100,
        editable: false,
        format: value => format_currency(value)
      }
    ];

    new frappe.DataTable(resultContainer[0], {
      columns: columns,
      data: result_list,
      layout: "fixed",
      serialNoColumn: true,
      noDataMessage: __('No bills found'),
      cellHeight: 40
    });
    $(resultContainer).on('click', '.dt-row', function() {
      const rowIndex = $(this).data('row-index');
      const rowData = result_list[rowIndex];

      let dialog = new frappe.ui.Dialog({
		title: __('Bill Details'),
		fields: [
			{
			fieldtype: 'HTML',
			fieldname: 'custom_html',
			options: `
				<div style="display: grid; grid-template-columns: 1fr 1fr; gap: 15px; font-size: 14px; padding: 10px;">
				<div><strong>Bill No:</strong> ${rowData.name || ''}</div>
				<div><strong>D2D ID:</strong> ${rowData.d2did || ''}</div>
				<div><strong>Name:</strong> ${rowData.consumer_name || ''}</div>
				<div><strong>Address:</strong> ${rowData.address || ''}</div>
				<div><strong>Ward:</strong> ${rowData.ward || ''}</div>
				<div><strong>Zone:</strong> ${rowData.zone || ''}</div>
				<div><strong>Colony:</strong> ${rowData.colony || ''}</div>
				<div><strong>Date:</strong> ${rowData.creation || ''}</div>
				<div><strong>Amount:</strong> ${format_currency(rowData.amount) || ''}</div>
				</div>`
			},
			{
			label: __('Section'),
			fieldname: 'section',
			fieldtype: 'Select',
			options: [
				{ label: __('Section 173'), value: '173' },
				{ label: __('Section 174'), value: '174' }
			],
			default: '173'
			},
			{
			label: __('Language'),
			fieldname: 'language',
			fieldtype: 'Select',
			options: [
				{ label: __('English'), value: 'en' },
				{ label: __('Hindi'), value: 'hi' }
			],
			default: 'en'
			}
		],
		primary_action_label: __('Download Bill'),
		primary_action() {
			const section = dialog.get_value('section');
			const language = dialog.get_value('language');
				
          const data = {
            doc: rowData,
            section: section,
            lang: language
          };
          
          open_url_post(
            "/api/method/door_to_door.door_to_door.page.d2d_bill_download.d2d_bill_download.download_custom_pdf",
            data
          );
          
          dialog.hide();
        },
        secondary_action_label: __('Close'),
        secondary_action() {
          dialog.hide();
        }
      });

      dialog.show();
    });

    // Calculate total pages
    const totalPages = Math.ceil(totalCount / page.limit);
    
    if (totalCount > page.limit) {
      const pagination = $(`
        <div class="pagination-controls text-center mt-4">
          <button class="btn btn-secondary" id="prev_page" ${currentPage === 1 ? 'disabled' : ''}>${__('Previous')}</button>
          <span class="mx-3">${__('Page')} ${currentPage} ${__('of')} ${totalPages}</span>
          <button class="btn btn-secondary" id="next_page" ${currentPage >= totalPages ? 'disabled' : ''}>${__('Next')}</button>
        </div>
      `).appendTo(container);

      $('#prev_page').on('click', function() {
        if (page.current_page > 1) {
          page.current_page--;
          searchBills(getFilterValues(filterFields), page.current_page);
        }
      });

      $('#next_page').on('click', function() {
        page.current_page++;
        searchBills(getFilterValues(filterFields), page.current_page);
      });
    }
   
    bindDownloadButtons(page);
  }

  function bindDownloadButtons(page) {
    const downloadAllButton = $(`
      <style>
        /* Floating Button Styles */
        .floating-button {
          position: fixed;
          bottom: 20px;
          right: 20px;
          background-color: #164897;
          color: white;
          border: none;
          border-radius: 50%;
          padding: 15px;
          font-size: 20px;
          cursor: pointer;
          z-index: 1000;
        }

        .floating-button i {
          font-size: 24px;
        }

        /* Download Button Container */
        .sc-bill-download-button-container {
          position: fixed;
          bottom: 80px; /* Positioned above the floating button */
          right: 30px;
          z-index: 999;
          display: none;
          background: white;
          border: 1px solid #ccc;
          border-radius: 8px;
          padding: 10px;
          box-shadow: 0 2px 8px rgba(0, 0, 0, 0.2);
        }

        /* Vertical Stack for Buttons */
        .sc-bill-download-button-inner {
          display: flex;
          flex-direction: column;
          gap: 10px;
        }

        .sc-bill-download-button-inner button {
          width: 100%;
        }
      </style>

      <!-- Floating Button -->
      <button class="floating-button" id="floating_button">
        <i class="fa fa-download"></i> 
      </button>

      <!-- Download Button Container (Vertical Layout) -->
      <div class="sc-bill-download-button-container" id="download_buttons">
        <div class="sc-bill-download-button-inner">
         
          <button class="btn btn-primary btn-md" id="download_all_print_btn_eng">${__('Download English (All Connection)')}</button>
          <button class="btn btn-primary btn-md" id="download_all_print_btn_hi">${__('Download Hindi (All Connection)')}</button>
        </div>
      </div>
    `).appendTo(page.body);

    // Toggle visibility on floating button click
    $("#floating_button").on("click", function () {
      $("#download_buttons").toggle(); // jQuery toggles visibility
    });


    $("#download_all_print_btn_eng").on("click", () => {
      get_print_for_all_connection(page, "en")
    })

    $("#download_all_print_btn_hi").on("click", () => {
      get_print_for_all_connection(page, "hi")
    })
}

function add_section_checkboxes(page) {
	$(
		`<div class="sc-bill-download-button-container1">
			<span>
				<input type="checkbox" id="section_173_check">
				<label for="section_173_check" id="section_173_checkl">${__('Section 173')}</label>
			</span>
			&nbsp;&nbsp;&nbsp;
			<span>
				<input type="checkbox" id="section_174_check">
				<label for="section_174_check" id="section_174_checkl">${__('Section 174')}</label>
			</span>
        </div>`
	).appendTo(page.body);

	$("#section_173_check").on("click", function () {
		$("#section_174_check").prop("checked", false);
	});
	$("#section_174_check").on("click", function () {
		$("#section_173_check").prop("checked", false);
	});
}


  function searchBills(filters, currentPage) {
    clearResults();
    frappe.call({
      method: 'door_to_door.door_to_door.page.d2d_bill_download.d2d_bill_download.get_all_cash_desk_entries',
      args: {
        filters: JSON.stringify(filters),
        start: (currentPage - 1) * page.limit,
        page_length: page.limit
      },
      freeze: true,
      freeze_message: __('Fetching bill details...'),
      callback: function(r) {
        if (r.message && r.message.connections) {
          displayResults(r.message.connections, currentPage, r.message.total_count || 0);
        } else {
          frappe.msgprint(__('No matching records found'));
        }
      },
      error: function() {
        frappe.msgprint(__('Error fetching data'));
      }
    });
  }

  let get_print_for_all_connection = (page, lang) => {
    const filters = getFilterValues(filterFields);
    const print_format = sc_get_print_format_type();
    const param = { filters, print_format, lang };

    if (!filters.ulb || !filters.fiscal_year) {
      frappe.msgprint(__('Please select ULB and Year before downloading.'));
      return;
    }

    frappe.call({
      method: "door_to_door.utils.print_utils.get_all_print_zip_as_pdf",
      args: param,
      freeze: true,
      freeze_message: __("Initiating Bill Prints..."),
      callback: function (r) {
        frappe.msgprint(__("Bill Generation is in Queue. Please, Come back shortly"))
      },
    });

};

  let sc_get_print_format_type = () => {
    let print_format = "173";

    if ($("#section_174_check").prop('checked')) {
      print_format = "174";
    }
    return print_format
  }


  let sc_get_bill_print_log = (ulb) => {
    return new Promise((resolve, reject) => {
      frappe.call({
        method: "door_to_door.utils.print_utils.sc_get_bill_print_logs",
        args: {
          ulb: ulb
        },
        freeze: true,
        freeze_message: __("Getting Bill Print Logs..."),
        callback: (r) => {
          if (r.message) {
            resolve(r.message)
          }
        },
      });
    });
  };

  let sc_show_bill_logs = (logs, page) => {
    if (logs.length > 0) {
      clearResults()
      const log_container = $('<div class="sc-logs-container" id="logs"></div>').appendTo(page.body);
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
              <th>${__('Bill Type')}</th>
              <th>${__('Selected Year')}</th>
              <th>${__('Status')}</th>
              <th>${__('File (Click To Download)')}</th>
            </tr>
          </thead>
          <tbody></tbody>
        </table>
      `).appendTo(log_container);

      logs.forEach((log) => {
        const row = $(`
          <tr>
          <td>${log.ulb || "-"}</td>
          <td>${log.creation || "-"}</td>
          <td>${log.bill_type || "-"}</td>
          <td>${log.selected_year || "-"}</td>
          <td>${log.status}</td>
          <td>
            ${log.bill_prints
            ? `<a href="${log.bill_prints}" download>${__('Download File')}</a>`
            : __("No File Available")}
          </td>
          </tr>
        `).appendTo(log_table.find("tbody"));

      })
    } else {
      display_no_results_message(page);
    }
  }

};


