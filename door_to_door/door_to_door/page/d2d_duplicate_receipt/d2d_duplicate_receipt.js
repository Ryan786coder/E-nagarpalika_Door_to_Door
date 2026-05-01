frappe.pages['d2d-duplicate-receipt'].on_page_load = function(wrapper) {
	var page = frappe.ui.make_app_page({
		parent: wrapper,
		title: 'D2D Duplicate Receipt',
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
		{ fieldname: 'door_to_door_id', label: __('Door to Door ID'), fieldtype: 'Data',reqd: true  },
		{ fieldname: 'receipt_number', label: __('Receipt Number'), fieldtype: 'Data' },
		{ fieldname: 'mobile_number', label: __('Mobile Number'), fieldtype: 'Data' }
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

		const permitted_ulb = frappe.defaults.get_user_permissions();
		if (filter.fieldname === 'ulb' && permitted_ulb.ULB && permitted_ulb.ULB.length > 0) {
			field.set_value(permitted_ulb.ULB[0].doc);
		}
	});

	const buttonGroup = $(`
		<div class="form-group row mt-4">
			<div class="col-sm-12 text-right">
				<button class="btn btn-outline-danger border border-danger clear-btn btn-md px-5 mr-2" id="clear_btn_d2d">${__('Clear')}</button>
				<button class="btn btn-primary search-btn btn-md px-5" id="search_btn_d2d">${__('Search')}</button>
			</div>
		</div>
	`).appendTo(page.body);

	$('#search_btn_d2d').on('click', () => {
		const ulb = page.ulb.get_value();
		if (!ulb) {
			frappe.msgprint({
				title: __('Warning'),
				indicator: 'orange',
				message: __('Please select ULB first.')
			});
			return;
		}
    if (!page.door_to_door_id.get_value()) {
      frappe.msgprint({
        title: __('Warning'),
        indicator: 'orange',
        message: __('Please enter Door to Door ID.')
      });
      return;
    }
		const filters = getFilterValues(filterFields);
		page.current_page = 1;

		searchReceipts(filters, page.current_page);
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
		page.body.find(".d2d-result-table, .pagination-controls-d2d").remove();
	}

	function displayResults(result_list, currentPage) {
		clearResults();
		page.receipt_list = result_list;

		const container = $('<div class="d2d-result-table" style="margin-bottom: 50px;"></div>').appendTo(page.body);
		const header = $('<div style="display:flex; justify-content: space-between; align-items: center;"></div>').appendTo(container);
		$(`<h4 class="form-section-heading"><u>${__('Receipt Result')}</u></h4>`).appendTo(header);

		const resultContainer = $('<div class="datatable-container"></div>').appendTo(container);

		const columns = [
			{ id: 'd2d_id', name: __('D2D ID'), width: 180 , editable: false },
			{ id: 'old_d2d_id', name: __('Old ID'), width: 180, editable: false },
			{ id: 'name', name: __('Receipt Number'), width: 180, editable: false },
			{ id: 'consumer_name', name: __('Name'), width: 180, editable: false },
			{ id: 'address', name: __('Address'), width: 450, editable: false },
			{ id: 'ward', name: __('Ward'), width: 100, editable: false },
			{ id: 'zone', name: __('Zone'), width: 100, editable: false },
			{ id: 'total_payable', name: __('Amount'), width: 150, editable: false }
		];

		new frappe.DataTable(resultContainer[0], {
			columns: columns,
			data: result_list,
			layout: "fixed",
			serialNoColumn: true,
			noDataMessage: __('No consumer found')
		});

		$(resultContainer).on('click', '.dt-row', function () {
			const rowIndex = $(this).data('row-index');
			const rowData = result_list[rowIndex];

			let dialog = new frappe.ui.Dialog({
				title: __('🧾 Receipt Details'),
				fields: [
					{
						fieldtype: 'HTML',
						fieldname: 'custom_html',
						options: `
							<div style="display: grid; grid-template-columns: 1fr 1fr; gap: 15px; font-size: 14px; padding: 10px;">
								<div><strong>D2D ID:</strong> ${rowData.d2d_id || ''}</div>
								<div><strong>Old ID:</strong> ${rowData.old_d2d_id || ''}</div>
								<div><strong>Receipt Number:</strong> ${rowData.name || ''}</div>
								<div><strong>Name:</strong> ${rowData.consumer_name || ''}</div>
								<div><strong>Address:</strong> ${rowData.address || ''}</div>
								<div><strong>Ward:</strong> ${rowData.ward || ''}</div>
								<div><strong>Zone:</strong> ${rowData.zone || ''}</div>
								<div><strong>Colony:</strong> ${rowData.colony || ''}</div>
								<div><strong>Amount:</strong> ${rowData.total_payable || ''}</div>
								<div><strong>Credit Type:</strong> ${rowData.credit_type || ''}</div>
                <div><strong>Mobile Number:</strong> ${rowData.mobile_number || ''}</div>
							</div>
						`
					}
				],
				primary_action_label: __('Download in English'),
				primary_action() {
					downloadReceipt(rowData, "en");
					dialog.hide();
				},
				secondary_action_label: __('Download in Hindi'),
				secondary_action() {
					downloadReceipt(rowData, "hi");
					dialog.hide();
				}
			});

			dialog.show();
		});

		if (result_list.length >= page.limit) {
			const pagination = $(`
				<div class="pagination-controls-d2d text-center mt-4">
					<button class="btn btn-secondary" id="prev_page_d2d">${__('Previous')}</button>
					<button class="btn btn-secondary" id="next_page_d2d">${__('Next')}</button>
				</div>
			`).appendTo(container);

			$('#prev_page_d2d').on('click', function () {
				if (page.current_page > 1) {
					page.current_page--;
					searchReceipts(getFilterValues(filterFields), page.current_page);
				}
			});

			$('#next_page_d2d').on('click', function () {
				page.current_page++;
				searchReceipts(getFilterValues(filterFields), page.current_page);
			});
		}
	}

	function downloadReceipt(rowData, lang) {
		if (!rowData.d2d_id) {
			frappe.msgprint(__("D2D ID is missing! Cannot download the receipt."));
			return;
		}

		const params = new URLSearchParams({
			doc: JSON.stringify({
				receipt_ids: rowData.name,
				d2d_id: rowData.d2d_id,
				duplicate: true
			}),
			lang: lang
		});

		const url =
			"/api/method/door_to_door.door_to_door.doctype.cash_desk.cash_desk.download_documents?" +
			params.toString();

		const link = document.createElement("a");
		link.href = url;
		link.download = `duplicate_receipt_${rowData.d2d_id}_${lang}.pdf`;
		
		link.style.display = "none";
		document.body.appendChild(link);
		link.click();
		document.body.removeChild(link);
	}

	function searchReceipts(filters, currentPage) {
		clearResults();
		frappe.call({
			method: 'door_to_door.door_to_door.page.d2d_duplicate_receipt.d2d_duplicate_receipt.get_all_cash_desk_entries',
			args: {
				filters: JSON.stringify(filters),
				start: (currentPage - 1) * page.limit
			},
			freeze: true,
			freeze_message: __('Fetching consumer details...'),
			callback: function (r) {
				if (r.message && r.message.connections) {
					displayResults(r.message.connections, currentPage);
				} else {
					frappe.msgprint(__('No matching records found'));
				}
			},
			error: function () {
				frappe.msgprint(__('Error fetching data'));
			}
		});
	}
};
