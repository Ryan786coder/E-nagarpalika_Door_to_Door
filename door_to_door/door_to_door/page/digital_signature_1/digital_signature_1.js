frappe.pages['digital-signature-1'].on_page_load = function(wrapper) {
	var page = frappe.ui.make_app_page({
		parent: wrapper,
		title: 'Digital Signature',
		single_column: true
	});

    page.current_page = 1;
    page.page_size = 5;
    page.total_results = 0;

    page.clear_actions();
    page.clear_menu();
    page.clear_custom_actions();
	$(page.body).addClass("page-layout-main-section");

	$(`<h4 class="form-section-heading-fm-trd-itm">${__("Search Criteria")}</h4>`).appendTo(page.body);

    const filters = [
        { fieldname: 'ulb_city_code', label: __('ULB'), fieldtype: 'Link', options: 'ULB', reqd: true },
        { fieldname: 'registration_number', label: __('Door To Door Id'), fieldtype: 'Data',reqd: true  },
        { fieldname: 'applicant', label: __('Applicant Name'), fieldtype: 'Data' },
        { fieldname: 'mobile', label: __('Mobile Number'), fieldtype: 'Data' }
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

		$(page.body).find(`.pagination-controls-trd-itm, .datatable-container-trd-itm, .form-section-heading-trd-itm, .transaction-header-trd-itm, .transaction-table-trd-itm
			.form-section-heading-fm-trd-itm, #clear_btn_trd_itm `).remove(); 
	});

    const buttonGroup = $(`
        <div class="form-group row mt-4">
            <div class="col-sm-12 text-right">
                <button class="btn btn-outline-danger border border-danger clear-btn btn-md px-5 mr-2" id="clear_btn_trd_itm">${__('Clear')}</button>
                <button class="btn btn-primary search-btn btn-md px-5" id="search_btn_d2d_noc">${__('Search')}</button>
            </div>
        </div>
    `).appendTo(page.body);

	$("#search_btn_d2d_noc").on("click", () => {
		const ulb = page.ulb_city_code.get_value();
        const registration_number = page.registration_number.get_value();
		if (!ulb) {
			frappe.msgprint({
				title: __('Warning'),
				indicator: 'orange',
				message: __('Please select ULB first.')
			});
			return;
		}
        if (!registration_number) {
            frappe.msgprint({
                title: __('Warning'),
                indicator: 'orange',
                message: __('Please enter Door To Door Id.')
            });
            return;
        }

		$(page.body).find(`.pagination-controls-trd-itm, .datatable-container-trd-itm, .form-section-heading-trd-itm, .transaction-header-trd-itm, .transaction-table-trd-itm
			.form-section-heading-fm-trd-itm, #clear_btn_trd_itm `).remove(); 
        const filters = getFilterValues(filterFields);
		searchD2D(filters, page.current_page);
	});

    $("#clear_btn_trd_itm").on("click", () => {
		clearFilters(filterFields);
	});

    function getFilterValues(filters) {
		return Object.fromEntries(
			Object.entries(filters).map(([key, field]) => [key, field.get_value()]).filter(([, value]) => value)
		);
	}

	function clearFilters(filters) {
		Object.values(filters).forEach((field) => field.set_value(""));
		clearResults();
	}

	function clearResults() {
		page.body.find(".result-container-trd-itm").remove();
	}

    function displayResults(results, currentPage) {

		$(page.body).find(`.pagination-controls-trd-itm, .datatable-container-trd-itm, .form-section-heading-trd-itm, .transaction-header-trd-itm, .transaction-table-trd-itm
			.form-section-heading-fm-trd-itm`).remove(); 

		const table_container = $(`<div class="transaction-table-trd-itm" style="margin-bottom: 50px;"></div>`).appendTo(page.body);
		const headerWrapper = $('<div class="transaction-header-trd-itm" style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px;"></div>').appendTo(table_container);
		$(`<h4 style="color:#164897; margin-bottom: 20px;" class="form-section-heading-trd-itm"><u>${__('NOC Digital Signature')}</u></h4>`).appendTo(headerWrapper);

		const resultContainer = $('<div class="datatable-container-trd-itm"></div>').appendTo(table_container);

        const columns = [
            { id: 'name', name: __('Door To Door ID'), width: 150 ,editable: false},
            { id: 'applicant_name_in_english', name: __('Applicant Name'), width: 200 ,editable: false},
            { id: 'address', name: __('Address'), width: 400 ,editable: false},
            { id: 'mobile_number', name: __('Mobile No'), width: 120 ,editable: false},
            { id: 'certificate_without_ds', name: __('Certificate Without DS'), format: () => `<button class="certificate_without_ds-button btn btn-sm btn-info">${__('Certificate Without DS')}</button>`, width: 200 ,editable: false},
            { id: 'digital_signature', name: __('Digital Signature'), format: () => `<button class="signature-button btn btn-sm btn-info">${__('Digital Signature')}</button>`, width: 200 ,editable: false},
        ];

		const dataTable = new frappe.DataTable(resultContainer[0], {
			columns: columns,
			serialNoColumn: true,
			data: results,
			layout: "fixed",
			noDataMessage: __("No data found"),
		});
        
        // const table = $('.total-section');
        
        const table = $('.datatable-container-trd-itm');  // FIXED

        $(table).on('click', '.signature-button', function (event) {
            event.preventDefault();
            const rowIndex = $(this).closest('.dt-row').attr('data-row-index');
            const rowData = results[rowIndex];

            if (rowData) {
                signature_button(rowData);
                // $(button_wrapper).hide();
                $(".filter_group").hide();
            }
        });

        $(table).on('click', '.certificate_without_ds-button', function (event) {
            event.preventDefault();
            const rowIndex = $(this).closest('.dt-row').attr('data-row-index');
            const rowData = results[rowIndex]; // <-- This 'data' is undefined; see note below

            if (rowData && rowData.name) {
                frappe.call({
                    method: 'door_to_door.door_to_door.page.digital_signature_1.digital_signature_1.download_without_ds_certificate_pdf',
                    args: {
                        registration_no: rowData.name
                    },
                    callback: function (r) {
                        if (r.message?.file_url) {
                            const link = document.createElement("a");
                            link.href = r.message.file_url;
                            link.download = "";
                            document.body.appendChild(link);
                            link.click();
                            document.body.removeChild(link);
                        } else {
                            frappe.msgprint("Certificate PDF not Generated.");
                        }
                    }
                });
            } else {
                frappe.msgprint(__("Door To Door Id is missing."));
            }
        });

		$("#prev_page").on("click", function () {
			if (page.current_page > 1) {
				page.current_page--; // Decrease the current page
				searchD2D(getFilterValues(filterFields), page.current_page); // Call search with updated page
			}
		});

		$("#next_page").on("click", function () {
			page.current_page++; // Increase the current page
			searchD2D(getFilterValues(filterFields), page.current_page); // Call search with updated page
		});

	}

    function searchD2D(filters, currentPage) {
        
		page.body.find('.scnpr-pagination-container').remove();
		clearResults();
		const start = (currentPage - 1) * page.limit;

		frappe.call({
			method: "door_to_door.door_to_door.page.digital_signature_1.digital_signature_1.fetch_d2d_filtered_data",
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
					create_pagination_controls(filters, page);
				}
			},
			error: () => {
				frappe.msgprint(__("An error occurred while searching. Please try again."));
			},
		});
	}

        $('#clear_btn').on("click", () => {
            clearFilters(filterFields);
        });

    async function signature_button(rowData) {
        const result = await frappe.call({
            method: 'door_to_door.door_to_door.page.digital_signature_1.digital_signature_1.digi_sign_method_d2d',
            args: { name: rowData.name },
        });

        if (result.message) {
            const [status,esigner_url, digi_id, d2d_id, receipt_no] = result.message;
            if (status===false) {
            try {
                const res = await enp_integration.emudra.emudra_status_check(d2d_id, esigner_url); 
                if (res.status === 'Completed') {
                    await frappe.call({
                        method: 'door_to_door.door_to_door.doctype.action_item.action_item.update_digi_sign',
                        args: {
                            digi_id,
                            e_sig_url: res.file_url,
                            user_info: rowData,
                            ulb: page.ulb_city_code.get_value(),
                            receipt_no: receipt_no
                        },
                        callback: (r) => {frappe.msgprint(__(`Certificate is digitally signed for ${d2d_id}`))
                        frappe.set_route('/app/door-to-door')
                    }
                    });
                }
            } catch (err) {
                frappe.msgprint(__('Failed to fetch signature status.'));
                console.error(err);
            }
        }
        else if (status===true){
            if (esigner_url) {
                const link = document.createElement("a");
                link.href = esigner_url;
                link.download = "";
                document.body.appendChild(link);
                link.click();
                document.body.removeChild(link);
            } else {
                frappe.msgprint("Certificate PDF not Generated.");
            }
            window.open(esigner_url, "_blank");
        }
        }
        
    }

    function create_pagination_controls(filters, page) {
        const total_pages = Math.ceil(page.total_results / page.page_size);
        if (total_pages === 0) return;

        const pagination_container = $('<div class="scnpr-pagination-container text-center" style="margin-top: 20px;"></div>').appendTo(page.body);

        $('<button class="btn btn-secondary">Previous</button>')
            .prop('disabled', page.current_page === 1)
            .appendTo(pagination_container)
            .on('click', () => {
                if (page.current_page > 1) {
                    page.current_page--;
                    $('.search-btn').click();
                }
            });

        $('<span class="mx-2">')
            .text(__('Page {0} of {1}', [page.current_page, total_pages]))
            .appendTo(pagination_container);

        $('<button class="btn btn-secondary">Next</button>')
            .prop('disabled', page.current_page === total_pages)
            .appendTo(pagination_container)
            .on('click', () => {
                if (page.current_page < total_pages) {
                    page.current_page++;
                    $('.search-btn').click();
                }
            });
    }

};
