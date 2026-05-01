frappe.pages['cheque-payment-appro'].on_page_show = function(wrapper) {
    $(wrapper).empty();
    var page = frappe.ui.make_app_page({
        parent: wrapper,
        title: 'Cheque Payment Approval',
        single_column: true
    });
	page.start = 0;
	page.clear_actions();
	page.clear_menu();
	page.clear_custom_actions();

	$(page.body).addClass("page-layout-main-section");

	$('<h4 class="ca-form-section-heading">Search Criteria</h4>').appendTo(page.body);

	const search_filters = [
		{
			fieldname: "ulb",
			label: __("ULB Code"),
			fieldtype: "Link",
			options: "ULB",
			reqd: true,
			placeholder: "ULB(auto fill per user authorization)"
		},
		{
			fieldname: "posting_date",
			label: __("Cheque Collection Date"),
			fieldtype: "Date",
			placeholder: "Enter Current Date"
		},
		{
			fieldname: "user_id",
			label: __("User ID"),
			fieldtype: "Link",
			options: "User",
			placeholder: "Select",
			// get_query: function () {
			// 	return {
			// 		query: "door_to_door_connection.query.filter_query.get_user_ulbwise_filter",
			// 		filters: {
			// 			ulb: page.ulb.get_value()
			// 		}
			// 	};
			// }
		},
		{
			fieldname: "cheque_number",
			label: __("Cheque Number"),
			fieldtype: "Data",
			placeholder: "Enter Cheque Number"
		},
		{
			fieldname: "d2d_connection",
			label: __("Door To Door ID"),
			fieldtype: "Data",
			placeholder: "Enter Door To Door ID"
		},
	];
	
	const filter_group = $('<div class="row"></div>').appendTo(page.body);
	search_filters.forEach((filter) => {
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

	});


	let permitted_ulb = frappe.defaults.get_user_permissions();
	const ulb = permitted_ulb.ULB && permitted_ulb.ULB.length > 0 ? permitted_ulb.ULB[0].doc : null;
	page.ulb.set_value(ulb);

	const button_group = $(`
        <div class="ca-form-group row mt-5">
            <div class="col-sm-12 text-right">
                <button class="btn btn-outline-danger border border-danger clear-btn btn-md px-5 mr-2" id="clear_btn">${__('Clear')}</button>
                <button class="btn btn-primary search-btn btn-md px-5" id="search_btn">${__('Get Pending Cheques')}</button>
            </div>
        </div>
    `).appendTo(page.body);

	$(".search-btn").on("click", function () {
		const filters = {};
		search_filters.forEach((filter) => {
			filters[filter.fieldname] = page[filter.fieldname].get_value();
		});
		if (page["ulb"].get_value()) {
			search_applications(filters, page);
		} else {
			frappe.msgprint(__("Please select ULB"));
		}
	});

	$(".clear-btn").on("click", function () {
		page.body.find(".ca-result-container").remove();
		search_filters.forEach((filter) => {
			page[filter.fieldname].set_value("");
			$(".search-btn").prop('disabled', false).text('Get Pending Cheques');
			page.body.find("#export_btn").remove();
			page.body.find("#ca-confirm_cheque").remove();
			page.body.find("#ca-reject_cheque").remove();
			page.body.find("#table_header").remove();
		});
	});


}

function search_applications(filters, page) {
	page.body.find(".ca-result-container").remove();
	frappe.call({
		method: "door_to_door.door_to_door.page.cheque_payment_appro.cheque_payment_appro.search_applications",
		args: filters,
		freeze: true, 
    	freeze_message: "Fetching data...", 
		callback: function (r) {
            
			if (r.message) {
				check_pendings(r.message, page);
			} else {
				display_no_results_message(page);
			}
		},
	});

}

function check_pendings(results, page) {
	cnt = 0;
	itr = 0;
	results.forEach((result) => {
		if (result.cheque_status == "Pending") {
			itr = itr + 1;
		} else {
			cnt = cnt + 1;
		}
	})
    
	if (itr > 0) {
		display_results(results, page);
	}
	if (cnt == results.length) {
		display_no_results_message(page);
	}
}

function display_results(results, page) {
	// const excel_button = $(`
	// 	<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0-beta3/css/all.min.css">
	// 	<style>
	// 	.cs_btn {
	// 		background-color: white;
    // 		color: #164897;
	// 		margin-left: 300px;
	// 		border-radius: 10px;  
	// 		padding: 8px 10px; 
	// 	}
	// 	</style>
	// 	<div class="ca-form-group row mt-5">
	// 		<div class="col-sm-12 text-right">
	// 			<button class="cs_btn" id="export_btn">
	// 			<i class="fa-solid fa-download"></i> ${__('Export in Excel')}
	// 			</button>
	// 		</div>
	// 	</div>
	// `).appendTo(page.body);

	// $("#export_btn").on("click", function () {
	// 	generateExcel(results);
	// });

	$('<h4 class="ca-form-section-heading" id="table_header">Cheque Details Found</h4>').appendTo(page.body);
	const result_container = $('<div class="ca-result-container" id="ca-result-container"></div>').appendTo(page.body);

	if (results.length === 0) {
		display_no_results_message(page);
		return;
	}

	const table = $(`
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
				  	  <th>${__('Select')}</th>
					  <th>${__('Transaction ID')}</th>
					  <th>${__('Door To Door ID')}</th>
					  <th>${__('Owner Name')}</th>
					  <th>${__('Bank Name')}</th>
					  <th>${__('Cheque Date')}</th>
					  <th>${__('Cheque No.')}</th>
					  <th>${__('Cheque Status')}</th>
					  <th>${__('Cheque Clear Date')}</th>
					  <th>${__('Token No./Remark')}</th>
					  <th>${__('View All')}</th>
				  </tr>
			  </thead>
			  <tbody></tbody>
		  </table>
	  `).appendTo(result_container);

	results.forEach((result) => {
		if (result.cheque_status == "Pending") {
			$(".search-btn").prop('disabled', true).text('Get Pending Cheques');
			const today = new Date();
			const chequeIssueDate = new Date(result.cheque_issue_date);

			// 90-day max range from cheque issue date
			const maxDate = new Date(chequeIssueDate);
			maxDate.setDate(maxDate.getDate() + 90);

			const minDate = formatDateToYMD(chequeIssueDate);
			const maxDateStr = formatDateToYMD(maxDate);

			// Only show cheque_clear_date if it's after creation
			let clearDateValue = "";
			if (result.cheque_clear_date && result.creation) {
				const clearDate = new Date(result.cheque_clear_date);
				const creationDate = new Date(result.creation);
				if (clearDate > creationDate) {
					clearDateValue = formatDateToYMD(clearDate);
				}
			}

			const row = $(`
					<tr>
						<td><input type="checkbox" class="select-application" data-id="${result.name || ""}"></td>	
						<td>${result.receipt_no || ""}</td>
						<td>${result.d2did || result.name || ""}</td>
						<td>${result.account_holder_name || ""}</td>
						<td>${result.bank_name || ""}</td>
						<td>${result.cheque_issue_date ? new Date(result.cheque_issue_date).toLocaleDateString() : ""}</td>
						<td>${result.cheque_number || ""}</td>
						<td>${result.cheque_status || ""}</td>
						<td>
							<input type="date" class="ca-cheque-clear-date"
								value="${clearDateValue}"
								min="${minDate}" max="${maxDateStr}"
								style="border: none; border-bottom: 1px solid #ccc; padding: 3px; width: 90%;">
						</td>
						<td><input type="text" class="ca-token-no" value="${result.token_no || ""}" style="border: none; border-bottom: 1px solid #ccc; padding: 3px; width: 90%;"></td>
						<td><button type="button" class="open-dialog-btn">
							<i class="fa fa-search"></i> 
						</button></td>
					</tr>
				`).appendTo(table.find("tbody"));
			row.find(".ca-cheque-clear-date").on("change", function () {
				const newValue = $(this).val();
				result.cheque_clear_date = newValue; // Update the row data
			});
			row.find(".ca-token-no").on("input", function () {
				result.token_no = $(this).val(); // Update row data
			});
			// Add listener to the "View All" button
			row.find("button").on("click", function () {
				frappe.call({
					method: "door_to_door.door_to_door.page.cheque_payment_appro.cheque_payment_appro.day_closure_status",
					args: {
						name: result.name,
					},
					callback: function (r) {
						if (r.message) {
							open_dialog(result, r.message);
						}
					}
				});

			});
			selectedApplication = null;
			row.find(".select-application").on("change", function () {
				$(".select-application").not(this).prop("checked", false);
				if ($(this).is(":checked")) {
					selectedApplication = $(this).data("id");
					selectedApplicationChequeClearDate = $(this).data("id");
					res = result;
				} else {
					selectedApplication = null;
				}
			});
		}
	});

	const cheque_action_buttons = $(`
        <div class="ca-form-group row">
            <div class="col-sm-12 text-right">
                <button class="btn btn-primary ca-confirm_cheque btn-md px-5" id="ca-confirm_cheque">${__('Confirm Cheque')}</button>
				<button class="btn btn-outline-danger border border-danger ca-reject_cheque btn-md px-5 mr-2" id="ca-reject_cheque">${__('Reject Cheque')}</button>
            </div>
        </div>
    `).appendTo(page.body);

	$("#ca-confirm_cheque").on("click", function () {
		if (selectedApplication) {
			frappe.confirm(
				'Are you sure you want to proceed?',
				() => {
					approveCheque(selectedApplication, res);
				}
			);

		} else {
			frappe.msgprint({
				title: __('Reminder'),
				message: __('Please select a Transaction ID.'),
				indicator: 'orange'
			});
		}
	});

	$("#ca-reject_cheque").on("click", function () {
		if (selectedApplication) {
			frappe.confirm(
				'Are you sure you want to proceed?',
				() => {
					rejectCheque(selectedApplication, res);
				}

			);


		} else {
			frappe.msgprint({
				title: __('Reminder'),
				message: __('Please select a Transaction ID.'),
				indicator: 'orange'
			});
		}
	});

	function formatDateToYMD(date) {
		if (!(date instanceof Date) || isNaN(date)) return "";
		const year = date.getFullYear();
		const month = String(date.getMonth() + 1).padStart(2, "0");
		const day = String(date.getDate()).padStart(2, "0");
		return `${year}-${month}-${day}`;
	}


	function approveCheque(selectedApplication, res) {
        
		if (!res || !res.name || !res.account_holder_name || !res.amount || !res.cheque_number) {
			return frappe.msgprint(__('Missing necessary data fields.'));
		}

		if (!res.cheque_clear_date) {
			return frappe.msgprint(__('Cheque Clearance Date is required'));
		}

		if (!res.token_no) {
			return frappe.msgprint(__('Token No. is required'));
		}

		const creditData = {
			account_holder_name: res.account_holder_name,
			amount: res.amount,
			bank_name: res.bank_name,
			cheque_issue_date: res.cheque_issue_date,
			cheque_number: res.cheque_number,
			mobile_no: res.mobile_no,
			source_doctype: res.source_doctype,
			name: res.name,
			status: res.cheque_status,
			ulb: res.ulb,
			user_id: res.user_id,
			door_to_door_connection: res.door_to_door_connection,
			cheque_clear_date: res.cheque_clear_date,
			remark: res.token_no
		};

		const updateChequeApprovalStatus = () => {
			// const sourceDoctype = res.source_doctype;
			// const sourceId = res.name;
			const docid = res.name;

			return new Promise((resolve, reject) => {
				frappe.call({
					method: "door_to_door.door_to_door.page.cheque_payment_appro.cheque_payment_appro.update_cheque_approval_status",
					args: {
						// source_doctype: sourceDoctype,
						creditData: creditData,
						docid: docid
					},
					callback: resolve,
					error: reject
				});
			});
		};

		Promise.all([
			updateChequeApprovalStatus(),
		])
		.then(() => {
			frappe.msgprint(__('Cheque Approved Successfully'));
			setTimeout(() => {
				window.location.href = '/app/cheque-payment-appro';
			}, 2000);
		})
		.catch(error => {
			console.error("Approval error:", error);
			if (error?.message?.includes("TimestampMismatchError")) {
				frappe.msgprint(__('Record has been modified. Please refresh and try again.'));
			} else {
				frappe.msgprint(__('An unexpected error occurred during cheque approval.'));
			}
		});
	}



	function rejectCheque(selectedApplication, res) {
		// Validate necessary data fields early on
		if (!res || !res.name || !res.account_holder_name || !res.amount || !res.cheque_number) {
			frappe.msgprint(__('Missing necessary data fields.'));
			return;
		}

		
		// Prepare the request data once
		const demandData = {
			account_holder_name: res.account_holder_name,
			amount: res.amount,
			bank_name: res.bank_name,
			cheque_issue_date: res.cheque_issue_date,
			cheque_number: res.cheque_number,
			mobile_no: res.mobile_no,
			source_doctype: res.source_doctype,
			name: res.name,
			status: res.cheque_status,
			ulb: res.ulb,
			user_id: res.user_id,
			door_to_door_connection: res.d2did,
			cheque_clear_date: res.cheque_clear_date,
			remark: res.token_no,
			doc_name: res.name
		};
		
		// Create a function for error handling to avoid duplication
		const handleError = (error, context) => {
			console.error(`${context} error:`, error);
			frappe.msgprint(__('Error occurred: ') + error);
		};
		
		if (!res.token_no) {
			frappe.msgprint(__('Token No. required'));
			return;
		}
		// Function to call the server method for creating demand
		const createDemand = () => {
			return new Promise((resolve, reject) => {
				frappe.call({
					method: "door_to_door.door_to_door.page.cheque_payment_appro.cheque_payment_appro.create_cheque_reject_demand",
					args: { data: demandData },
					callback: (response) => {
						if (response.message) {
							resolve(response);
						} else {
							reject(__('Failed to Reject the cheque'));
						}
					},
					error: (error) => reject(error)
				});
			});
		};

		// Execute both promises concurrently
		Promise.all([createDemand()])
			.then(() => {
				frappe.msgprint(__('Cheque Transaction Rejected'));
				setTimeout(() => {
					window.location.href = '/app/cheque-payment-appro'; // Redirect after success
				}, 2000); // Timeout in milliseconds (2 seconds)
			})
			.catch((error) => {
				frappe.msgprint(error);
			});
	}
}

// function generateExcel(results) {
// 			const url = frappe.urllib.get_full_url(
// 				"/api/method/door_to_door.door_to_door.page.cheque_payment_appro.cheque_payment_appro.generate_excel"
// 			);
		
// 			fetch(url, {
// 				method: 'POST',
// 				headers: {
// 					'Content-Type': 'application/json',
// 					'X-Frappe-CSRF-Token': frappe.csrf_token
// 				},
// 				body: JSON.stringify({ results: results })
// 			})
// 			.then(response => {
// 				if (!response.ok) {
// 					throw new Error("Network response was not ok");
// 				}
// 				return response.blob(); 
// 			})
// 			.then(blob => {
// 				const url = window.URL.createObjectURL(blob);
// 				const a = document.createElement('a');
// 				a.href = url;
// 				a.download = "Door_To_Door_Cheque_Approval_List.xlsx"; 
// 				document.body.appendChild(a);
// 				a.click();
// 				a.remove();
// 				window.URL.revokeObjectURL(url); 
// 			})
// 			.catch(error => {
// 				console.error("Error generating Excel:", error);
// 			});
// 		}


function open_dialog(result, closure) {
	const defaultChequeClearDate = result.cheque_clear_date || "";
	const defaultTokenNo = result.token_no || "";
	const dialog = new frappe.ui.Dialog({
		title: "Cheque Details",
		fields: [
			{
				"fieldname": "door_to_door_connection",
				"fieldtype": "Data",
				"label": __("Door To Door ID"),
				"read_only": 1,
				default: result.d2did
			},
			{
				"fieldname": "cheque_number",
				"fieldtype": "Data",
				"label": __("Cheque Number"),
				"read_only": 1,
				default: result.cheque_number
			},
			{
				"fieldname": "day_closure_status",
				"fieldtype": "Data",
				"label": __("Day Closure Status"),
				"read_only": 1,
				default: closure.is_day_closed ? "Success" : "Pending"
			},
			{
				"fieldname": "transaction_date",
				"fieldtype": "Date",
				"label": __("Transaction Date"),
				"read_only": 1,
				default: result.creation
			},
			{
				"fieldname": "column_break_izbh",
				"fieldtype": "Column Break"
			},
			{
				"fieldname": "user_id",
				"fieldtype": "Data",
				"label": __("Owner Name"),
				"read_only": 1,
				default: result.account_holder_name
			},
			{
				"fieldname": "cheque_date",
				"fieldtype": "Date",
				"label": __("Cheque Date"),
				"read_only": 1,
				default: result.cheque_issue_date
			},
			{
				"fieldname": "day_closure_date",
				"fieldtype": "Data",
				"label": __("Day Closure Date"),
				"read_only": 1,
				default: closure.day_closure_date
			},
			{
				"fieldname": "transaction_time",
				"fieldtype": "Time",
				"label": __("Transaction Time"),
				"read_only": 1,
				default: result.creation
			},
			{
				"fieldname": "column_break_izbh",
				"fieldtype": "Column Break"
			},
			{
				"fieldname": "mobile_no",
				"fieldtype": "Data",
				"label": __("Mobile No"),
				"read_only": 1,
				default: result.mobile_no
			},
			{
				"fieldname": "bank_name",
				"fieldtype": "Data",
				"label": __("Bank Name"),
				"read_only": 1,
				default: result.bank_name
			},
			{
				"fieldname": "day_closure_by",
				"fieldtype": "Data",
				"label": __("Day Closure By"),
				"read_only": 1,
				default: result.day_closure_by
			},
			{
				"fieldname": "cheque_clear_date",
				"fieldtype": "Date",
				"label": __("Cheque Clear Date"),
				default: defaultChequeClearDate,
				"read_only": 1
			},
			{
				"fieldname": "column_break_izbh",
				"fieldtype": "Column Break"
			},
			{
				"fieldname": "amount",
				"fieldtype": "Currency",
				"label": __("Amount"),
				"read_only": 1,
				default: result.amount
			},
			{
				"fieldname": "cheque_status",
				"fieldtype": "Data",
				"label": __("Cheque Status"),
				"read_only": 1,
				default: result.cheque_status
			},
			{
				"fieldname": "transaction_id",
				"fieldtype": "Data",
				"label": __("Transaction ID"),
				"read_only": 1,
				default: result.receipt_no
			},
			{
				"fieldname": "token_no",
				"fieldtype": "Data",
				"label": __("Token No./Rejection Remark"),
				default: defaultTokenNo,
				"read_only": 1
			},
		],
		primary_action_label: 'OK',
		primary_action: function () {
			let values = dialog.get_values();

			dialog.hide();
		}
	});


	// Set custom height and width
	dialog.$wrapper.css({
		'width': '1700px',
		'height': '900px',
		'max-height': '80%',
		'overflow-y': 'auto'
	});
	dialog.$wrapper.find('.modal-title').css({
		'border-bottom': '3px solid #707af9 ',
	});

	dialog.show();
}


function display_no_results_message(page) {
	const result_container = $('<div class="ca-result-container"></div>').appendTo(page.body);
	const message = $("<div>No  Data found based on the Search.</div>")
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
