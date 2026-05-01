frappe.pages['mis-d2d-receipt-reve'].on_page_show = function(wrapper) {
	$(wrapper).empty();
	var page = frappe.ui.make_app_page({
		parent: wrapper,
		title: 'MIS D2D Receipt Reverse ',
		single_column: true
	});
	page.current_page = 1;
    page.page_size = 50;
    page.total_results = 0;

	page.clear_actions();
    page.clear_menu();
    page.clear_custom_actions();
    $(page.body).addClass("page-layout-main-section");
    frappe.call({
        method: "door_to_door.utils.common.is_bulk_user",
        callback: function(r) {
             
            page.is_bulk_user = r.message;
        }
    });;

	$(`<h4 class="head form-section-heading"></h4>`).appendTo(page.body);

	const search_filters = [
        {
            fieldname: "ulb",
            label: "ULB",
            fieldtype: "Link",
            options: "ULB",
            placeholder: "ULB(auto fill per user authorization)",
            reqd:true
          },
        { fieldname: "ward", 
            label: "Ward", 
            fieldtype: "Link", 
            options: "Ward", 
            placeholder: "Select" , 
            get_query: function() {
                return {
                    query: "property_tax.controllers.queries.get_ward_filter",
                    filters: {
                        ulb_city_code: page.ulb.get_value()
                    }
                };
              }
          },

		{ fieldname: 'from_date', label: __('From Date'), fieldtype: 'Date', reqd:true},
		{ fieldname: 'to_date', label: __('To Date'), fieldtype: 'Date', reqd:true}
        
    ];
	const filter_group = $('<div class="row"></div>').appendTo(page.body);
    search_filters.forEach(filter => {
        const field_wrapper = $('<div class="col-md-3"></div>').appendTo(filter_group);
        const field = frappe.ui.form.make_control({
            df: filter,
            parent: field_wrapper,
            render_input: true
        });
        field.refresh();
        page[filter.fieldname] = field;
        if(frappe.session.user!="Administrator") {
            frappe.call({
              method: 'frappe.client.get_value',
              args: {
              'doctype': 'User Permission',
              'filters': {'user': frappe.session.user, 'allow': "ULB"},
              'fieldname': [
                'for_value'
              ]
              },
              callback: function(r) {
              if (!r.exc) {
                page["ulb"].set_value(r.message.for_value);
              }
              }
              });
          }
    });

	const button_group = $(`
        <div class="form-group row">
            <div class="col-sm-12 text-right">

			    <button class="clear btn btn-outline-danger border border-danger clear-btn btn-md px-5 mr-2" id="clear_btn">${__('Clear')}</button>
                <button class="search btn btn-primary search-btn btn-md px-5" id="search_btn">${__('Search')}</button>
            </div>
        </div>
    `).appendTo(page.body);

    $('#search_btn').on('click', function () {
		
        if (!validate_filters(page)) return;
        page.current_page = 1;
		search_consumser(gather_filters(page), page);
    });
	$("#clear_btn").on("click", function () {
		page.body.find(".result-container").remove();
		search_filters.forEach((search_filters) => {
		  page[search_filters.fieldname].set_value("");
		});
        page.body.find('.form-section-heading').remove();
        page.body.find('#downloadPDFBtn').remove();
        page.body.find('#downloadExcelBtn').remove();
        page.body.find('.pagination-container').remove();
        

	  });

      function validate_filters(page) {
        const ulb = page.ulb.get_value();
        const from_date = page.from_date.get_value();
        const to_date = page.to_date.get_value();

        if (!ulb) {
            frappe.msgprint({
                title: __('Missing Data'),
                indicator: 'red',
                message: __('Please select the ULB before searching.')
            });
            return false;
        }


        if (!from_date || !to_date || !ulb) {
            frappe.msgprint(__('Please fill all the required fields'));
            return;
        }
        if (from_date > to_date) {
            frappe.msgprint(__('From Date cannot be greater than To Date'));
            return false;
        }

        return true;
    }

	function gather_filters(page) {
        const filters = {};
        search_filters.forEach(filter => {
            filters[filter.fieldname] = page[filter.fieldname].get_value();
        });
        return filters;
    }

	function search_consumser(filters, page) {
        page.body.find('.result-container').remove();
        page.body.find('.pagination-container').remove();
		page.body.find('#downloadPdfBtnGroup').remove();

        frappe.call({
            method: 'door_to_door.door_to_door.page.mis_d2d_receipt_reve.mis_d2d_receipt_reve.get_reversereceipt_data',
            args: { ...filters, page: page.current_page, page_size: page.page_size },
            freeze: true,
            freeze_message: __("Searching..."),
            callback: function (r) {
                if (r.message && r.message.results) {
                    page.total_results = r.message.total_results;
                    if (page.total_results > 0) {
                        $(page.body).find('.form-section-heading').hide();
                        $(`<h4 class="form-section-heading">${__('Door To Door Receipt Reverse MIS')}</h4>`).appendTo(page.body);
                        const excelPdfButtonGroup = $(`
							<div class="form-group row" id="downloadPdfBtnGroup" style="margin-bottom: 10px;">
								<div class="col-sm-12 text-right">
									<button class="btn btn-sm btn-primary" style="margin-right: 10px;" id="downloadPDFBtn">
										<i class="fa fa-file-pdf-o" aria-hidden="true"></i>
										${__('PDF')}
									</button>
									<button class="btn btn-sm btn-success" style="margin-right: 10px;" id="downloadExcelBtn">
										<i class="fa fa-file-excel-o" aria-hidden="true"></i>
										${__('Excel')}
									</button>
								</div>
							</div>
						`).appendTo(page.body);
    
						$('#downloadPDFBtn').on('click', function () {
							downloadFile(filters,'pdf');
						});

						$('#downloadExcelBtn').on('click', function () {
							downloadFile(filters,'excel');

						});
                    }
                    display_results(r.message.results, page);
                    create_pagination_controls(filters, page);
                } else {
                    display_no_results_message(page);
                }
            }
        });
	}

    function display_results(results, page) {
        if (results.length === 0) {
            display_no_results_message(page);
            return;
        }
		
        const result_container = $('<div class="transaction-table result-container" style="margin-top: 20px;"></div>').appendTo(page.body);
        const columns = [
            { id: 'ulb', name: __('<b>ULB Code</b>'), width: 150, editable: false },
            { id: 'ulb_name', name: __('<b>ULB Name</b>'), width: 200, editable: false },
            { id: 'receipt_no', name: __('<b>Receipt No.</b>'), width: 200, editable: false },
            { id: 'd2d_id', name: __('<b>Connection ID</b>'), width: 200, editable: false },
            { id: 'consumer_name', name: `<b>${page.is_bulk_user ? __('Proprietor Name') : __('Consumer Name')}</b>`, width: 200, editable: false },
            {
                id: 'amount',
                name: `<b>${__('Reversed Amount')}</b>`,
                format: val => frappe.format(val, { fieldtype: 'Currency' }) || '',
                editable: false,
                width: 200
            },
            { id: 'modified_by', name: __('<b>Reversed By (ID)</b>'), width: 200, editable: false },
            { id: 'user_name', name: __('<b>Reversed By (Name)</b>'), width: 200, editable: false },
            { id: 'modified', name: __('<b>Reversed Date</b>'), width: 200, editable: false },
            { id: 'modified_time', name: __('<b>Reversed Time</b>'), width: 200, editable: false },

            { id: 'reverse_remarks', name: __('<b>Remark</b>'), width: 200, editable: false },
        ];
        
        const datatable = new frappe.DataTable(result_container[0], {
            columns: columns,
            data: results,
            serialNoColumn: true,
            layout: 'fixed',
            checkboxColumn: false,
            noDataMessage: __('No Data Found')
        });
    
        $(result_container).find('.dt-cell__content').css({ 'text-align': 'center' });
    }

    function create_pagination_controls(filters, page) {
        const total_pages = Math.ceil(page.total_results / page.page_size);
        if (total_pages === 0) return;

        const pagination_container = $('<div class="pagination-container text-center" style="margin-top: 20px;"></div>').appendTo(page.body);

        $('<button id="prev_btn" class="btn btn-secondary">Previous</button>')
            .appendTo(pagination_container)
            .prop('disabled', page.current_page === 1)
            .on('click', function () {
                if (page.current_page > 1) {
                    page.current_page--;
                    search_consumser(filters, page);
                }
            });

        $('<span class="mx-2">')
            .text(__('Page {0} of {1}', [page.current_page, total_pages]))
            .appendTo(pagination_container);

        $('<button id="next_btn" class="btn btn-secondary">Next</button>')
            .appendTo(pagination_container)
            .prop('disabled', page.current_page === total_pages)
            .on('click', function () {
                if (page.current_page < total_pages) {
                    page.current_page++;
                    search_consumser(filters, page);
                }
            });
    }

    function display_no_results_message(page) {
        const result_container = $('<div class="result-container"></div>').appendTo(page.body);
        result_container.append(`<p class="text-center">${__('No results found for the given filters.')}</p>`);
    }

    function downloadFile(filters, for_download) {
		const api_url = '/api/method/door_to_door.door_to_door.page.mis_d2d_receipt_reve.mis_d2d_receipt_reve.get_reversereceipt_data';
		const data = { ...filters };

        if (for_download === 'excel') {
            data.for_excel = true;
        } else if (for_download === 'pdf') {
            data.for_pdf = true;
        }
        const queryString = new URLSearchParams(data).toString();
        window.open(api_url + "?" + queryString, "_blank");	}

}