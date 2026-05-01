frappe.pages['reverse-payment-rece'].on_page_show = function(wrapper) {
	$(wrapper).empty();
	var page = frappe.ui.make_app_page({
		parent: wrapper,
		title: 'Reverse Payment Receipt',
		single_column: true
	});

	page.start = 0;
	page.clear_actions();
	page.clear_menu();
	page.clear_custom_actions();
	$(page.body).addClass("page-layout-main-section");

	$(`<hr><h4 class="dbp-form-section-heading">${__('Search Criteria')}</h4>`).appendTo(
		page.body
	);
	const filters = [
		{
			fieldname: "ulb",
			label: __("ULB"),
			fieldtype: "Link",
			options: "ULB",
			placeholder: __("ULB(auto fill per user authorization)"),
			reqd: true,
		},
		{
			fieldname: "d2d_id", label: __("Door To Door Connection ID"), fieldtype: "Data", placeholder: __("Enter"), reqd: true,

		},
		// { fieldname: "receipt_no", label: __("Receipt No"), fieldtype: "Data", placeholder: __("Enter") },
		{ fieldname: "mobile_no", label: __("Mobile No"), fieldtype: "Data", placeholder: __("Enter") },

	];

	const filter_group = $('<div class="row"></div>').appendTo(page.body);
	filters.forEach((filter) => {
		const field_wrapper = $('<div class="col-md-3"></div>').appendTo(
			filter_group
		);
		const field = frappe.ui.form.make_control({
			df: filter,
			parent: field_wrapper,
			render_input: true,
		});
		field.refresh();
		page[filter.fieldname] = field;

		field.df.onchange = function () {
			page.body.find(".dbp-result-container").remove();
		};
	});
	let permitted_ulb = frappe.defaults.get_user_permissions();
	const ulb_city_code = permitted_ulb.ULB && permitted_ulb.ULB.length > 0 ? permitted_ulb.ULB[0].doc : null;
	page.ulb.set_value(ulb_city_code);

	// Create buttons
	const button_group = $(`
		  <div class="dbp-form-group row">
			  <div class="col-sm-12 text-right">
          <button class="btn btn-outline-danger border border-danger dbp-clear-btn btn-md px-5 mr-2" id="clear_btn">${__('Clear')}</button>
          <button class="btn btn-primary dbp-search-btn btn-md px-5" id="search_btn">${__('Search')}</button>
			  </div>
		  </div>
	  `).appendTo(page.body);
	$("#search_btn").on("click", function () {
		const filters = {};
		filters.name = page.d2d_id.get_value();
		filters.ulb = page.ulb.get_value();
		filters.mobile_number = page.mobile_no.get_value();
		// filters.receipt_no = page.receipt_no.get_value();

		search_data(filters, page);
	});
	$("#clear_btn").on("click", function () {
		page.body.find(".dbp-result-container").remove();
		filters.forEach((filter) => {
			page[filter.fieldname].set_value("");
		});
	});
};
function search_data(filters, page) {
	page.body.find(".dbp-result-container").remove();
	frappe.call({
		method:
			"door_to_door.door_to_door.page.reverse_payment_rece.reverse_payment_rece.search_applications",
		args: filters,
		freeze: true, 
    	freeze_message: "Fetching data...", 
		callback: function (r) {
			if (r.message) {
				display_results(r.message, page);
			} else {
				display_no_results_message(page);
			}
		},
	});
}
function display_results(results, page) {
	const result_container = $('<div class="dbp-result-container"></div>').appendTo(page.body);
	if (results.length === 0) {
		display_no_results_message(page);
		return;
	}
	const table = $(`
        <style>
            .table thead {
                background-color: #eef2ff;
            }
			.table tbody tr {
				cursor: pointer;
				transition: background-color 0.3s;
			}
			.table tbody tr:hover {
				background-color: #f0f0f0; 
			}

        </style>
        <table class="table table-bordered main-table">
            <caption style="caption-side: top; text-align: left; font-weight: bold; font-size: 18px; margin-bottom: 10px;">
            </caption>
            <thead>
                <tr>
                    <th>${__('Consumer ID')}</th>
                    <th>${__('Old ID')}</th>
                    <th>${__('Name')}</th>
                    <th>${__('Zone')}</th>
                    <th>${__('Colony')}</th>
                    <th>${__('Ward')}</th>
                    <th>${__('Address')}</th>
                    <th>${__('Mobile No.')}</th>
                    <th>${__('Connection Type')}</th>
                </tr>
            </thead>
            <tbody></tbody>
        </table>
    `).appendTo(result_container);

	results.forEach((result) => {
		const row = $(`
            <tr>
                <td>${result.consumer_id || ""}</td>
                <td>${result.old_d2d_id || ""}</td>
                <td>${result.applicant_name_english || ""}</td>
                <td>${result.zone || ""}</td>
                <td>${result.colony || ""}</td>
                <td>${result.ward || ""}</td>
                <td>${result.address || ""}</td>
                <td>${result.mobile_number || ""}</td>
                <td>${result.connection_type || ""}</td>
            </tr>
        `).appendTo(table.find("tbody"));

		row.on("click", function () {
			// Hide the main table
			$('.main-table').hide();
			$('.filter-group').hide();
			$('.button-group').hide();
			frappe.call({
				method: "door_to_door.door_to_door.page.reverse_payment_rece.reverse_payment_rece.search_consumer",
				args: {
					consumer_id: result.consumer_id
				},
				callback: function (response) {
					const data = response.message;

					$('.dbp-details-container').remove();
					if (data && data.length > 0) {
						const detailsTable = $(`
                            <div class="dbp-details-container">
                                <table class="table table-bordered details-table">
                                    <thead>
                                        <tr>
											<th>${__('Transaction ID')}</th>
                                            <th>${__('Consumer ID')}</th>
                                            <th>${__('Receipt No.')}</th>
                                            <th>${__('Receipt Date')}</th>
                                            <th>${__('Owner Name')}</th>
                                            <th>${__('Payment Mode')}</th>
                                            <th>${__('Paid Amount')}</th>
                                            <th>${__('Remark')}</th>                                        
											<th>${__('User ID')}</th>
                                        </tr>
                                    </thead>
                                    <tbody></tbody>
                                </table>
                            </div>
                        `).appendTo(result_container);

						const tbody = detailsTable.find("tbody");
						data.forEach((row) => {
						

						
							const tableRow = $(`
                                <tr>
									<td>${row.transaction_id || ""}</td>
                                    <td>${row.consumer_id || ""}</td>
                                    <td>${row.name || ""}</td>
                                    <td>${row.receipt_date || ""}</td>
                                    <td>${row.consumer_name || ""}</td>
                                    <td>${row.credit_type || ""}</td>
                                    <td>${(row.amount || 0).toFixed(2)}</td>
                                    <td>${row.remark || ""}</td>                               
					                 <td>${row.user_id || "--"}</td>
                                </tr>
                            `).appendTo(tbody);

							tableRow.on("click", function () {
								$('html, body').animate({
									scrollTop: $(document).height()
								}, 500);
								$('.filter-group').hide();
								$('.button-group').hide();
								let formContainer = $('.dbp-form-container');

								if (formContainer.length === 0) {
									formContainer = $(`
										<div class="dbp-form-container">
											<style>
												.form-row {
													display: flex;
													flex-wrap: wrap;
													margin-bottom: 15px;
												}
												.dbp-form-group {
													flex: 1 0 25%;
													padding: 0 10px;
													box-sizing: border-box;
												}
												.dbp-form-group label {
													display: block;
													margin-bottom: 5px;
												}
												.form-buttons {
													margin-top: 75px;
													display: flex;
													justify-content: flex-end;
												}
												.form-buttons button {
													margin-left: 10px;
												}
												 .mandatory {
													color: red;
													font-weight: bold;
													margin-left: 5px;
												}
													  .attachment-label {
													text-decoration: underline;
													color:  #383f9a;
												}

												/* Red color for the paragraph */
												.attachment-info {
													color: red;
													font-size: 0.9em;
													margin-top: 5px;
												}
											</style>
											
											<h4>Details of Transaction</h4>
											<div class="form-row">
												<div class="dbp-form-group">
													<label>${__('Receipt No')}:<span></span></label>
													<input type="text" class="form-control" id="receipt-no" value="" readonly />
												</div>
												<div class="dbp-form-group">
													<label>${__('Connection ID')}:<span></span></label>
													<input type="text" class="form-control" id="connection-id" value="" readonly />
												</div>
												<div class="dbp-form-group">
													<label>${__('Receipt Date')}:<span></span></label>
													<input type="text" class="form-control" id="receipt-date" value="" readonly />
												</div>
												<div class="dbp-form-group">
													<label>${__('Owner Name')}:<span></span></label>
													<input type="text" class="form-control" id="owner-name" value="" readonly />
												</div>
											</div>
											<div class="form-row">
												<div class="dbp-form-group">
													<label>${__('Zone')}:<span ></span></label>
													<input type="text" class="form-control" id="zone" value="" readonly />
												</div>
												<div class="dbp-form-group">
													<label>${__('Ward')}:<span></span></label>
													<input type="text" class="form-control" id="ward" value="" readonly />
												</div>
												<div class="dbp-form-group">
													<label>${__('Colony')}:<span></span></label>
													<input type="text" class="form-control" id="colony" value="" readonly />
												</div>
												<div class="dbp-form-group">
													<label>${__('Address')}:<span></span></label>
													<input type="text" class="form-control" id="address" value="" readonly />
												</div>
											</div>
											<div class="form-row">
												<div class="dbp-form-group">
													<label>${__('Transaction Time')}:<span></span></label>
													<input type="text" class="form-control" id="transaction-time" value="" readonly />
												</div>
												<div class="dbp-form-group">
													<label>${__('Payment Mode')}:<span></span></label>
													<input type="text" class="form-control" id="payment-mode" value="" readonly />
												</div>
												<div class="dbp-form-group">
													<label>${__('Mobile No')}:<span ></span></label>
													<input type="text" class="form-control" id="mobile-no" value="" readonly />
												</div>
												<div class="dbp-form-group">
													<label>${__('Email')}:<span></span></label>
													<input type="text" class="form-control" id="email" value="" readonly />
												</div>
											</div>
											<div class="form-row">
												<div class="dbp-form-group">
													<label>${__('Paid Amount')}:<span></span></label>
													<input type="text" class="form-control" id="paid-amount" value="" readonly />
												</div>
												<div class="dbp-form-group">
													<label>${__('Remark')}:<span></span></label>
													<input type="text" class="form-control" id="remark" value="" readonly />
												</div>
											</div>
											<div class="form-row">
												<div class="dbp-form-group">
													<label>${__('Remark')}:<span class="mandatory">*</span></label>
													<input type="text" class="form-control" id="remarks" class="form-control mandatory">
												</div>
											</div>
											<div class="form-row">
												<div class="dbp-form-group">
													<label for="attachment" class="attachment-label">${__('Attachment')}:<span class="mandatory">*</span></label>
													<p class="attachment-info">${__('Supported formats: .jpg, .png, .svg, .pdf | Max File size: 10MB')} </p>
													<input type="file" class="form-control" id="attachment" class="form-control mandatory">
												</div>
											</div>
											<div class="form-buttons">
												<button class="btn btn-primary dbp-delete-btn">${__('Reverse Payment')}</button>
												<button class="btn btn-secondary dbp-back-btn">${__('Back')}</button>
											</div>
										</div>
									`).appendTo(result_container);

									formContainer.find('.dbp-back-btn').on("click", function () {
										formContainer.remove();
									});

									formContainer.find('.dbp-delete-btn').on("click", async function (e) {
												e.preventDefault();

												const remark = formContainer.find('#remarks').val().trim();
												const fileInput = formContainer.find('#attachment')[0];
												const file = fileInput.files[0];

												if (!remark) {
													frappe.msgprint({
														title: __('Validation Error'),
														message: __('Please fill the "Remark" field before deleting.'),
														indicator: 'red'
													});
													return;
												}

												if (!file) {
													frappe.msgprint({
														title: __('Validation Error'),
														message: __('Please upload an attachment before deleting.'),
														indicator: 'red'
													});
													return;
												}

												frappe.confirm(
													__("Are you sure you want to reverse this transaction?"),
													async function () {

														let uploaded = await new Promise((resolve, reject) => {
															const fd = new FormData();
															fd.append("file", file);
															fd.append("is_private", 0);

															$.ajax({
																url: "/api/method/upload_file",
																type: "POST",
																data: fd,
																contentType: false,
																processData: false,
																headers: {
																	"X-Frappe-CSRF-Token": frappe.csrf_token
																},
																success: function (r) {
																	resolve(r.message.file_url);
																},
																error: function (err) {
																	reject(err);
																}
															});
														});

														frappe.call({
															method: "door_to_door.door_to_door.page.reverse_payment_rece.reverse_payment_rece.cancel_bill_and_update_credit",
															args: {
																transaction_id: row.transaction_id,
																transaction_name: row.consumer_id,
																receipt_name: row.name,
																reverse_message: remark,
																attachment: uploaded    
															},
															freeze: true,
															freeze_message: __("Reversing...")
														}).then(response => {
															if (response.message && response.message.status === "success") {
																frappe.msgprint({
																	title: __("Success"),
																	message: __("Transaction Receipt Successfully Reversed"),
																	indicator: "green"
																});
																setTimeout(() => {
																	window.location.href = "/app/door-to-door";
																}, 2000);
															}
														}).catch(error => {
															frappe.msgprint({
																title: __("Error"),
																message: __("An error occurred while reversing the transaction. Please try again."),
																indicator: "red"
															});
														});

													},
													function () {
														frappe.msgprint({
															title: __("Cancelled"),
															message: __("Transaction reversal has been cancelled."),
															indicator: "blue"
														});
													}
												);
											});
								} else {
									formContainer.find('input').val('');
								}
								formContainer.find('#receipt-no').val(row.name || "");
								formContainer.find('#connection-id').val(row.consumer_id || "");
								formContainer.find('#receipt-date').val(row.receipt_date || "");
								formContainer.find('#owner-name').val(row.consumer_name || "--");
								formContainer.find('#zone').val(row.zone || "");
								formContainer.find('#ward').val(row.ward || "");
								formContainer.find('#colony').val(row.colony || "");
								formContainer.find('#address').val(row.address || "N/A");
								formContainer.find('#transaction-time').val(row.receipt_time || "N/A");
								formContainer.find('#payment-mode').val(row.credit_type || "N/A");
								formContainer.find('#mobile-no').val(row.mobile_number || "");
								formContainer.find('#email').val(row.email_id || "N/A");
								formContainer.find('#paid-amount').val((row.amount || 0).toFixed(2));
								formContainer.find('#remark').val(row.remark || "N/A");
							});


						});
					} else {
						frappe.msgprint(__("No details found for this consumer ID."));
						$('.main-table').show();

					}
				}
			});
		});
	});
}

function display_no_results_message(page) {
	const result_container = $('<div class="dbp-result-container"></div>').appendTo(
		page.body
	);
	const message = $(
		`<div>${__('No data found based on the selected filter.')}</div>`
	)
		.css({
			"text-align": "center",
			"font-weight": "bold",
			padding: "200px",
			color: "#000000",
			"background-color": "#eef2ff",
			border: "2px solid #000000",
			"border-radius": "5px",
		})
		.appendTo(result_container);
}