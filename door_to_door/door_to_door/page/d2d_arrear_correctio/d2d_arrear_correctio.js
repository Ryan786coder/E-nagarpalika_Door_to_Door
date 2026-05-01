frappe.pages['d2d-arrear-correctio'].on_page_show = function(wrapper) {
    $(wrapper).empty();
	var page = frappe.ui.make_app_page({
		parent: wrapper,
		title: 'Arrear Correction Report',
		single_column: true
	});


    $(`<h4 class="acmis-form-section-heading"><b>${__('Search Criteria')}</b></h4>`).appendTo(page.body);

    $(page.body).addClass("page-layout-main-section");


    const filters = [

        {
			fieldname: "demand_modification",
			label: "Demand Modification",
			fieldtype: "Check",
			placeholder: "Check",
			id: "demand" 
		  },
		  {
			  fieldname: "credit_modification",
			  label: "Credit Modification",
			  fieldtype: "Check",
			  placeholder: "Check",
			  id: "credit" 
		  },
		  {
			fieldname: "modification",
			label: "Demand Modification",
			fieldtype: "Check",
			placeholder: "Check",
			hidden:1,
			id: "modicication" 
		  },
		  {
			fieldname: "credit",
			label: "Demand Modification",
			fieldtype: "Check",
			placeholder: "Check",
			hidden:1,
			id: "modifications" 
		  },
		 
        {
            fieldname: "ulb",
            label: __("ULB"),
            fieldtype: "Link",
            options: "ULB",
            placeholder: "ULB(auto fill per user authorization)",
            reqd: true,
          },
        {
            fieldname: "from_date",
            label: __("From Date"),
            fieldtype: "Date",
            reqd: true,
        },
        {
            fieldname: "to_date",
            label: __("To Date"),
            fieldtype: "Date",
            reqd: true,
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
          { fieldname: "zone", 
            label: "Zone", 
            fieldtype: "Link", 
            options: "Zone", 
            placeholder: "Select" , 
            get_query: function() {
                return {
                    query: "property_tax.controllers.queries.get_zone_filter",
                    filters: {
                        ulb_city_code: page.ulb.get_value()
                    }
                };
              }
          },
    ];

    const filter_group = $('<div class="form-row" style="margin-bottom: 20px;"></div>').appendTo(page.body);
    filters.forEach((filter) => {
        const field_wrapper = $('<div class="form-group col-md-3"></div>').appendTo(filter_group);
        const field = frappe.ui.form.make_control({
            df: filter,
            parent: field_wrapper,
            render_input: true,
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
    
	// Event listeners for checkboxes
	page["demand_modification"].df.onchange = function() {
		if (page["demand_modification"].get_value()) {
			page["credit_modification"].set_value(0);
		}
	};
	
	page["credit_modification"].df.onchange = function() {
		if (page["credit_modification"].get_value()) {
			page["demand_modification"].set_value(0);
		}
	};
    const button_wrapper = $('<div style="text-align: right; width: 100%;"></div>').appendTo(filter_group);
    $('<button class="btn btn-outline-danger border border-danger clear-btn btn-md px-5 mr-2" id="acmis_clear_btn">' + __('Clear') + '</button>')
    .appendTo(button_wrapper)
	.on('click', function (){
		filters.forEach(filter => {
            page[filter.fieldname].set_value('');
        });
		$(page.body).find('.transaction-table').remove();
		$(page.body).find('#downloadButtonsWrapper').remove();
		$(page.body).find('.result-container').remove();
	});
    $('<button class="btn btn-primary search-btn btn-md px-5" id="acmis_search_btn">' + __('Search') + '</button>')
        .appendTo(button_wrapper)
        .on('click', function () {
            const from_date = page.from_date.get_value();
            const to_date = page.to_date.get_value();
            const ulb = page.ulb.get_value();
			const ward = page.ward.get_value();
			const zone = page.zone.get_value();
            if (!from_date || !to_date) {
                frappe.msgprint(__('Please fill all the required fields'));
                return;
            }

            if (from_date > to_date) {
                frappe.msgprint(__('From Date cannot be greater than To Date'));
                return;
            }

            frappe.call({
                method: 'door_to_door.door_to_door.page.d2d_arrear_correctio.d2d_arrear_correctio.get_collection_transactions',
                args: {
                    from_date: from_date,
                    to_date: to_date,
                    ulb:ulb,
					ward:ward,
					zone:zone,
					demand:page.demand_modification.get_value(),
					credit:page.credit_modification.get_value()
                },
                freeze: true,
                freeze_message: __("Searching..."),
                callback: function (r) {
                    if (r.message && r.message.records && r.message.records.length > 0) {
                        page.is_bulk_user = r.message.is_bulk || 0;
                        //filter_group.hide();
                        //$(page.body).find('.form-section-heading').hide();
						$(page.body).find('.result-container').remove();
                        populate_transaction_tables(r.message.records);
                    } else {
						$(page.body).find('.transaction-table').remove();
						$(page.body).find('.result-container').remove();
						display_no_results_message(page);
                    }
                }
            });
        });

    function populate_transaction_tables(data) {
        $(page.body).find('.transaction-table').remove();
        function createTable(type, transactions) {
            const table_container = $(`<div class="transaction-table" style="margin-bottom: 50px;"></div>`).appendTo(page.body);
            const headerWrapper = $('<div class="transaction-header" style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px;"></div>').appendTo(table_container);
    
            $(`<h4 style="color:#164897; margin-bottom: 20px;" class="acmis-form-section-heading">
                <u>${__(type)}</u>
            </h4>`).appendTo(headerWrapper);
    
            const downloadButtonsWrapper = $('<div></div>').appendTo(headerWrapper);
            const downloadExcelButton = $(`<button class="btn btn-sm btn-primary" style="margin-right: 10px;">
                <i class="fa fa-file-excel-o" aria-hidden="true"></i> ${__('Excel')}
            </button>`).appendTo(downloadButtonsWrapper);
    
            const downloadPdfButton = $(`<button class="btn btn-sm btn-primary">
                <i class="fa fa-file-pdf-o" aria-hidden="true"></i> ${__('PDF')}
            </button>`).appendTo(downloadButtonsWrapper);
        
            const tableDiv = $('<div class="datatable-container"></div>').appendTo(table_container);
        
            const columns = [
                    // { id: 'ulb_code', name: `<b>${__('ULB Code')}</b>`, editable: false, width: 80 },
                    // { id: 'ulb_name', name: `<b>${__('ULB Name')}</b>`, editable: false, width: 100 },
                    { id: 'd2d_id', name: `<b>${__('Door To Door ID')}</b>`, editable: false, width: 150 },
                    { id: 'name', name: `<b>${__('Reference ID')}</b>`, editable: false, width: 150 },
                    { id: 'consumer_name', name: `<b>${page.is_bulk_user ? __('Proprietor Name') : __('Consumer Name')}</b>`, editable: false, width: 150 },
                    { id: 'year', name: `<b>${__('Year')}</b>`, editable: false, width: 120 },
                    { id: 'month', name: `<b>${__('Month')}</b>`, editable: false, width: 90 },
                    { 
                        id: 'type', 
                        name: `<b>${__('Type')}</b>`,
                        align: 'right',
                        editable: false, 
                        width: 120
                    },
                    { 
                        id: 'amount', 
                        name: `<b>${__('Amount')}</b>`, 
                        align: 'right',
                        editable: false, 
                        width: 120
                    },
                    { id: 'ward', name: `<b>${__('Ward')}</b>`, editable: false, width: 100 },
                    { id: 'zone', name: `<b>${__('Zone')}</b>`, editable: false, width: 100 },
                    { id: 'colony', name: `<b>${__('Colony')}</b>`, editable: false, width: 150 },
                    { id: 'address', name: `<b>${__('Address')}</b>`, editable: false, width: 150 },
                    { id: 'remark', name: `<b>${__('Remark')}</b>`, editable: false, width: 180 },
                    { id: 'modified_by', name: `<b>${__('Modified By')}</b>`, editable: false, width: 120 },
                    { id: 'modified', name: `<b>${__('Modified On')}</b>`, editable: false, width: 120 }
                ]
                
            const dataTable = new frappe.DataTable(tableDiv[0], {
                columns: columns,
                data: transactions,
                layout: 'fixed',
                height: 400
            });  
         

            downloadExcelButton.on('click', function () {
                generateExcel(transactions, type);
            });
        
            downloadPdfButton.on('click', function () {
				const ulb = page.ulb.get_value();
                const from_date = page.from_date.get_value();
                const to_date = page.to_date.get_value();
				const ward = page.ward.get_value();
				const zone = page.zone.get_value();
                const user_id = frappe.session.user;            
                const nonZeroTransactions = transactions
    
                if (nonZeroTransactions.length === 0) {
                    alert("No transactions to display in the PDF report.");
                    return;
                }
                generateReport(ulb, user_id, from_date, to_date, ward, zone,nonZeroTransactions, type);
            });
        }
          
        const add_demand_transactions = data.filter(transaction => transaction.add_demand === 1);
        const delete_demand_transactions = data.filter(transaction => transaction.delete_demand === 1);
        const add_credit_transactions = data.filter(transaction => transaction.add_credit === 1);
        const delete_credit_transactions = data.filter(transaction => transaction.delete_credit === 1);
    
        if (add_demand_transactions.length > 0) createTable('Add Demand', add_demand_transactions);
        if (delete_demand_transactions.length > 0) createTable('Delete Demand', delete_demand_transactions);
        if (add_credit_transactions.length > 0) createTable('Add Credit', add_credit_transactions);
        if (delete_credit_transactions.length > 0) createTable('Delete Credit', delete_credit_transactions);
    }
    

    function generateExcel(results, type) {
			const url = frappe.urllib.get_full_url(
				"/api/method/door_to_door.door_to_door.page.d2d_arrear_correctio.d2d_arrear_correctio.generate_excel"
			);
		
			fetch(url, {
				method: 'POST',
				headers: {
					'Content-Type': 'application/json',
					'X-Frappe-CSRF-Token': frappe.csrf_token
				},
				body: JSON.stringify({ results: results, type: type })
			})
			.then(response => {
				if (!response.ok) {
					throw new Error("Network response was not ok");
				}
				return response.blob(); 
			})
			.then(blob => {
				const url = window.URL.createObjectURL(blob);
				const a = document.createElement('a');
				a.href = url;
				a.download = "Door_To_Door_Arrear_Correction_Report.xlsx"; 
				document.body.appendChild(a);
				a.click();
				a.remove();
				window.URL.revokeObjectURL(url); 
			})
			.catch(error => {
				console.error("Error generating Excel:", error);
			});
		}
    
	function display_no_results_message(page) {
        const result_container = $('<div class="result-container"></div>').appendTo(page.body);
        result_container.append(`<p class="text-center">${__('No results found for the given filters.')}</p>`);
    }

    function generateReport(ulb,user_id,from_date,to_date,ward,zone,nonZeroTransactions,type) {
        const url = frappe.urllib.get_full_url("/api/method/door_to_door.door_to_door.page.d2d_arrear_correctio.d2d_arrear_correctio.download_pdf_files");
        fetch(url, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-Frappe-CSRF-Token': frappe.csrf_token
            },
            body: JSON.stringify({
				ulb:ulb,
                user_id: user_id,
                from_date: from_date,
                to_date: to_date,
				ward:ward,
				zone:zone,
                transactions: nonZeroTransactions,
                type:type,

            })
        })
        .then(response => response.blob())
        .then(blob => {
            const file_name = `Arrear_Correction_Report.pdf`;
            const link = document.createElement('a');
            link.href = window.URL.createObjectURL(blob);
            link.download = file_name;
            link.click();
        })
        .catch(error => {
            console.error("Error generating PDF:", error);
        });
    }
}