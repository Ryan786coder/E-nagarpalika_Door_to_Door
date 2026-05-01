frappe.pages['d2d_collection_mis'].on_page_load = function(wrapper) {
	var page = frappe.ui.make_app_page({
		parent: wrapper,
		title: 'Zone/Ward Wise Collection Report',
		single_column: true
	});
	
    $(page.body).addClass("page-layout-main-section");
    
    page.current_page = 1;
    page.transactions = [];
    page.filters = {};
    frappe.call({
        method: "door_to_door.utils.common.is_bulk_user",
        callback: function(r) {
             
            page.is_bulk_user = r.message;
        }
    });;

    $(`<h4 class="form-section-heading">${__('Search Criteria')}</h4>`).appendTo(page.body);
    
    const filters = [
          {
            fieldname: "full_name",
            label:  __("User ID"), 
            fieldtype: "Link",
            options: "User",reqd: false},
        { 
            fieldname: "ulb", 
            label: __("ULB"), 
            fieldtype: "Link", 
            options: "ULB", 
            reqd: true,
    
        },

        {
            fieldname: "from_date",
            label: __("From Date"),
            fieldtype: "Date",
            reqd: true,
            default: frappe.datetime.add_days(frappe.datetime.get_today(), -30)
        },
        {
            fieldname: "to_date",
            label: __("To Date"),
            fieldtype: "Date",
            reqd: true,
            default: frappe.datetime.get_today()
        },
        {
            fieldname: 'ward',
            label: __('Ward'),
            fieldtype: 'Link',
            options: 'Ward'
		},
   		
		{ 
			fieldname: 'zone',
			label: __('Zone'),
			fieldtype: 'Link',
			options: 'Zone'
		}
    ];
    // frappe.require('/assets/door_to_door/js/common_filter.js', function() {
    //     frappe.d2d_commonFilters.set_default_ulb_based_on_user_permission(page);
    // });
    const filterGroup = $('<div class="row"></div>').appendTo(page.body);
    
    filters.forEach((filter) => {
        const fieldWrapper = $('<div class="col-md-3"></div>').appendTo(filterGroup);
        const field = frappe.ui.form.make_control({
            df: filter,
            parent: fieldWrapper,
            render_input: true,
        });
        field.refresh();
        page[filter.fieldname] = field;
    });

    const buttonGroup = $(`
        <div class="form-group row mt-4">
            <div class="col-sm-12 text-right">
                <button class="btn btn-outline-danger border border-danger clear-btn btn-md px-5 mr-2" id="clear_btn">${__('Clear')}</button>
                <button class="btn btn-primary search-btn btn-md px-5" id="search_btn">${__('Search')}</button>
            </div>
        </div>
    `).appendTo(page.body);

    $('#search_btn').on('click', () => {
        validate_and_search();
    });

    $('#clear_btn').on('click', () => {
        clear_filters();
        clear_results();
    });

    // function get_default_ulb() {
    //     const permitted_ulb = frappe.defaults.get_user_permissions();
    //     if (permitted_ulb.ULB && permitted_ulb.ULB.length > 0) {
    //         return permitted_ulb.ULB[0].doc;
    //     }
    //     return '';
    // }

    function clear_filters() {
        filters.forEach(filter => {
            page[filter.fieldname].set_value('');
        });
    }

    function clear_results() {
        page.body.find(".results-container").remove();
        page.transactions = [];
        page.current_page = 1;
    }

    function get_filter_values() {
        const values = {};
        filters.forEach(filter => {
            values[filter.fieldname] = page[filter.fieldname].get_value();
        });
        return values;
    }

    function validate_and_search() {
        const from_date = page.from_date.get_value();
        const to_date = page.to_date.get_value();
        const ulb = page.ulb.get_value();

        if (!from_date || !to_date || !ulb) {
            frappe.msgprint(__('Please fill all the required fields'));
            return;
        }

        if (from_date > to_date) {
            frappe.msgprint('From Date cannot be greater than To Date');
            return;
        }

        page.filters = get_filter_values();
        page.current_page = 1;
        search_transactions();
    }

    function search_transactions() {
         const filters = {
        from_date: page.filters.from_date,
        to_date: page.filters.to_date,
        ulb: page.filters.ulb,
        ward: page.filters.ward,
        zone: page.filters.zone
    };
    
    const args = {
        filters: filters,
        page: page.current_page,
        user: page.filters.full_name  
    };
        
        if (page.filters.user) {
            args.user = page.filters.user;
        }
        
        if (page.filters.payment_mode) {
            args.payment_mode = page.filters.payment_mode;
        }
        
        frappe.call({
            method: 'door_to_door.door_to_door.page.d2d_collection_mis.d2d_collection_mis.get_d2d_collection_details',
            args: args,
            freeze: true,
            freeze_message: "Searching Result...",
            callback: function(r) {
                if (r.message && r.message.status === "success") {
                    display_results(r.message);
                } else {
                    frappe.msgprint(__('No transactions found for the selected criteria.'));
                    clear_results();
                }
            },
            error: function(r) {
                frappe.msgprint(__('Error fetching data. Please try again.'));
                console.error(r);
            }
        });
    }

    function display_results(data) {
        clear_results();
        page.transactions = data.transactions;

        const resultsContainer = $('<div class="results-container"></div>').appendTo(page.body);

        display_total_table(data, resultsContainer);

        const transaction_types = {
            'Cash': data.transactions.filter(t => t.credit_type === "Cash"),
            'Cheque': data.transactions.filter(t => t.credit_type === "Cheque"),
            'POS': data.transactions.filter(t => t.credit_type === "POS"),
            'UPI': data.transactions.filter(t => ["NetBanking", "UPI", "Other Online"].includes(t.credit_type))
        };

        Object.entries(transaction_types).forEach(([type, transactions]) => {
            if (transactions.length > 0) {
                create_transaction_table(type, transactions, resultsContainer);
            }
        });
    }

    function display_total_table(data, container) {
        const totals = data.totals || {};
        const totalContainer = $('<div class="total-collection"></div>').appendTo(container);
        
        totalContainer.html(`
            <div style="margin-bottom: 30px;">
                <h4 class="form-section-heading"><u>${__('Total Collection')}</u></h4>
                <div class="row">
                    <div class="col-md-2 form-group">
                        <label>${__('Cash Total')}</label>
                        <input type="text" class="form-control" readonly value="${totals.Cash?.amount?.toFixed(2) || '0.00'}">
                    </div>
                    <div class="col-md-2 form-group">
                        <label>${__('Cheque Total')}</label>
                        <input type="text" class="form-control" readonly value="${totals.Cheque?.amount?.toFixed(2) || '0.00'}">
                    </div>
                    <div class="col-md-2 form-group">
                        <label>${__('POS Total')}</label>
                        <input type="text" class="form-control" readonly value="${totals.POS?.amount?.toFixed(2) || '0.00'}">
                    </div>
                    <div class="col-md-2 form-group">
                        <label>${__('UPI Total')}</label>
                        <input type="text" class="form-control" readonly value="${totals.UPI?.amount?.toFixed(2) || '0.00'}">
                    </div>
                    <div class="col-md-2 form-group">
                        <label><b>${__('Grand Total')}</b></label>
                        <input type="text" class="form-control" style="font-weight: bold;" readonly value="${data.grand_total?.toFixed(2) || '0.00'}">
                    </div>
                </div>
            </div>
        `);
                    
    }

    function create_transaction_table(type, transactions, container) {
        const tableContainer = $('<div class="d2d-result-table" style="margin-bottom: 50px;"></div>').appendTo(container);
        
        const headerWrapper = $('<div style="display:flex; justify-content: space-between; align-items: center;"></div>').appendTo(tableContainer);
        $(`<h4 class="form-section-heading"><u>${type} ${__('Transactions')}</u></h4>`).appendTo(headerWrapper);
    
        const downloadButtonsWrapper = $('<div></div>').appendTo(headerWrapper);
        
        $(
            `<button class="btn btn-sm btn-primary" style="background-color: transparent; color: var(--primary); border: 1px solid var(--primary); width: 85px; height: 30px; font-size: 10px; font-family: 'Poppins', sans-serif; display: inline-flex; align-items: center; margin-right: 10px;" data-collection-type="${type}">
                <img src="/assets/door_to_door/images/pdf_icon.svg" style="width: 16px; height: 15.37px; margin-right: 5px;" />
                ${__('PDF')}
            </button>`
        ).appendTo(downloadButtonsWrapper)
        .on('click', function() {
            download_pdf_report(type);
        });

        $(
            `<button class="btn btn-sm btn-primary" style="background-color: transparent; color: var(--primary); border: 1px solid var(--primary); width: 85px; height: 30px; font-size: 10px; font-family: 'Poppins', sans-serif; display: inline-flex; align-items: center; margin-right: 10px;" data-collection-type="${type}">
                <img src="/assets/door_to_door/images/excel_icon.svg" style="width: 16px; height: 15.37px; margin-right: 5px;" />
                ${__('Excel')}
            </button>`
        ).appendTo(downloadButtonsWrapper)
        .on('click', function() {
            download_excel(type);
        });

        const tableDiv = $('<div class="datatable-container"></div>').appendTo(tableContainer);
        const columns = [
            { id: 'consumer_name', name: page.is_bulk_user ? __('Proprietor Name') : __('Consumer Name'), width: 250, align: "left" ,editable: false },
            { id: 'd2d_id', name: 'Door To Door Connection Id', width: 250, align: "left" ,editable: false },
            // { id: 'ulb', name: 'ULB', width: 120, align: "left" ,editable: false },
            { id: 'name', name: 'Receipt Number', width: 250, align: "left" ,editable: false },
            { id: 'posting_date', name: 'Receipt Date', width: 220, align: "left" ,editable: false },
            { id: 'zone', name: 'Zone', width: 150, align: "left" ,editable: false },
            { id: 'ward', name: 'Ward', width: 150, align: "left" ,editable: false },
            { id: 'credit_master_amount', name: 'All Total', format: val => val.toFixed(2), width: 150, align: "left" ,editable: false },
            { id: 'address', name: 'Address', width: 250, align: "left" ,editable: false },
            { id: 'remark', name: 'Remark', width: 250, align: "left" ,editable: false }
        ];

        if (type === 'Cheque') {
            columns.splice(9, 0,
                { id: 'bank_name_main', name: __('Bank Name'), width: 150, align: "left" , editable: false },
                { id: 'cheque_number1', name: __('Cheque Number'), width: 150, align: "left" , editable: false },
                { id: 'cheque_status', name: __('Cheque Status'), width: 150, align: "left", editable: false  },
                { id: 'cheque_issue_date', name: __('Cheque Issue Date'), width: 180, align: "left" , editable: false },
                { id: 'account_holder_name_main', name: __('Account Holder Name'), width: 200, align: "left" , editable: false },
                { id: 'cheque_approved_date', name: __('Cheque Approved Date'), width: 180, align: "left", editable: false  },
                { id: 'transaction_id', name: __('Transaction ID'), width: 200, align: "left" , editable: false },
            );
        }
        if (type === 'POS') {
            columns.splice(9, 0,
                { id: 'cm_pos_reference_number', name: __('POS Reference Number'), width: 200, align: "left" , editable: false },
                { id: 'cm_pos_bank_name', name: __('POS Bank Name'), width: 180, align: "left" , editable: false },
                { id: 'cm_transcation_date', name: __('Transaction ID'), width: 200, align: "left" , editable: false }
            );
        }
        if (type === 'UPI') {
            columns.splice(9, 0,
                { id: 'upi_bank', name: __('Bank Name'), width: 180, align: "left" , editable: false },
                { id: 'cm_upi_mobile_number', name: __('Mobile Number'), width: 200, align: "left" , editable: false },
                { id: 'organization_name', name: __('Organization Name'), width: 200, align: "left" , editable: false },
                { id: 'upi_transaction_no', name: __('UPI Transaction No'), width: 220, align: "left" , editable: false },
                { id: 'cm_upi_bank_date', name: __('UPI Bank Date'), width: 180, align: "left" , editable: false },
                { id: 'cm_upi_payment_gateway', name: __('UPI Payment Gateway'), width: 200, align: "left" , editable: false },
            );
        }

        const dataTable = new frappe.DataTable(tableDiv[0], {
            columns: columns,
            data: transactions,
            layout: "fixed",
            serialNoColumn: true,
            noDataMessage: __('No transactions found'),
            cellHeight: 40
        });

        tableDiv.on('click', '.dt-row', function() {
            const rowIndex = $(this).data('row-index');
            const rowData = transactions[rowIndex];
            show_transaction_details(rowData);
        });

        tableDiv.find('.dt-row').css({
            'cursor': 'pointer',
            'transition': 'background-color 0.2s'
        }).hover(
            function() {
                $(this).css('background-color', '#f5f5f5');
            },
            function() {
                $(this).css('background-color', '');
            }
        );
    
    }

    function show_transaction_details(rowData) {

    const fields = [
        { label: __("ULB Name"), fieldname: 'ulb', fieldtype: 'Data', read_only: 1, default: (rowData.ulb || '') },
        { label: __("Connection ID"), fieldname: 'd2d_id', fieldtype: 'Data', read_only: 1, default: (rowData.d2d_id || '') },
        { label: __("Colony"), fieldname: 'colony', fieldtype: 'Data', read_only: 1, default: (rowData.colony || '') },
        { label: __("Current Penalty"), fieldname: 'penalty', fieldtype: 'Currency', read_only: 1, default: (rowData.penalty || 0) },
        { label: __("Arrear Totals"), fieldname: 'total_current_amount_arrear', fieldtype: 'Currency', read_only: 1, default: (rowData.total_current_amount_arrear || 0) },

        { fieldname: "column_break_1", fieldtype: "Column Break" },

        { label: __("Receipt Number"), fieldname: 'name', fieldtype: 'Data', read_only: 1, default: (rowData.name || '') },
        { label: page.is_bulk_user ? __('Proprietor Name') : __('Consumer Name'), fieldname: 'consumer_name', fieldtype: 'Data', read_only: 1, default: (rowData.consumer_name || '') },
        { label: __("Year"), fieldname: 'year_ass', fieldtype: 'Data', read_only: 1, default: (rowData.year_ass || '') },
        { label: __("Current Total"), fieldname: 'total_current_amount', fieldtype: 'Currency', read_only: 1, default: (rowData.total_current_amount || 0) },
        { label: __("Advance Amount"), fieldname: 'advance', fieldtype: 'Currency', read_only: 1, default: (rowData.advance || 0) },

        { fieldname: "column_break_2", fieldtype: "Column Break" },

        { label: __("Receipt Date"), fieldname: 'posting_date', fieldtype: 'Date', read_only: 1, default: (rowData.posting_date || '') },
        { label: __("Ward"), fieldname: 'ward', fieldtype: 'Data', read_only: 1, default: (rowData.ward || '') },
        { label: __("Mobile Number"), fieldname: 'mobile_number', fieldtype: 'Data', read_only: 1, default: (rowData.mobile_number || '') },
        { label: __("Arrears Fees Amount"), fieldname: 'fees_amount_arrear', fieldtype: 'Currency', read_only: 1, default: (rowData.fees_amount_arrear || 0) },

        { fieldname: "column_break_3", fieldtype: "Column Break" },

        { label: __("All Total"), fieldname: 'credit_master_amount', fieldtype: 'Currency', read_only: 1, default: (rowData.credit_master_amount || 0) },
        { label: __("Zone"), fieldname: 'zone', fieldtype: 'Data', read_only: 1, default: (rowData.zone || '') },
        { label: __("Current Fees Amount"), fieldname: 'fees_amount', fieldtype: 'Currency', read_only: 1, default: (rowData.fees_amount || 0) },
        { label: __("Arrears Penalty"), fieldname: 'penalty_arrear', fieldtype: 'Currency', read_only: 1, default: (rowData.penalty_arrear || 0) },

        { fieldname: "column_break_4", fieldtype: "Column Break" },

        { label: __("Property Id"), fieldname: 'property_id', fieldtype: 'Data', read_only: 1, default: (rowData.property_id || '') },
        { label: __("Address"), fieldname: 'address', fieldtype: 'Data', read_only: 1, default: (rowData.address || '') },
    ];

    if (rowData.credit_type === 'Cheque') {
        fields.push(
            { fieldname: "section_break_cheque", fieldtype: "Section Break", label: __("Cheque Details") },
            { label: __("Bank Name"), fieldname: 'bank_name_main', fieldtype: 'Data', read_only: 1, default: (rowData.bank_name_main || '') },
            { label: __("Cheque Number"), fieldname: 'cheque_number1', fieldtype: 'Data', read_only: 1, default: (rowData.cheque_number1 || '') },
            { label: __("Cheque Status"), fieldname: 'cheque_status', fieldtype: 'Data', read_only: 1, default: (rowData.cheque_status || '') },
            { label: __("Cheque Issue Date"), fieldname: 'cheque_issue_date', fieldtype: 'Date', read_only: 1, default: (rowData.cheque_issue_date || '') },

            { fieldname: "column_break_cheque", fieldtype: "Column Break" },

            { label: __("Account Holder Name"), fieldname: 'account_holder_name_main', fieldtype: 'Data', read_only: 1, default: (rowData.account_holder_name_main || '') },
            { label: __("Cheque Approved Date"), fieldname: 'cheque_approved_date', fieldtype: 'Date', read_only: 1, default: (rowData.cheque_approved_date || '') },
            { label: __("Transaction ID"), fieldname: 'transaction_id', fieldtype: 'Data', read_only: 1, default: (rowData.transaction_id || '') }
        );
    }
    else if (rowData.credit_type === 'POS') {
        fields.push(
            { fieldname: "section_break_pos", fieldtype: "Section Break", label: __("POS Details") },
            { label: __("POS Reference Number"), fieldname: 'cm_pos_reference_number', fieldtype: 'Data', read_only: 1, default: (rowData.cm_pos_reference_number || '') },
            { label: __("POS Bank Name"), fieldname: 'cm_pos_bank_name', fieldtype: 'Data', read_only: 1, default: (rowData.cm_pos_bank_name || '') },

            { fieldname: "column_break_pos", fieldtype: "Column Break" },

            { label: __("Transaction Date"), fieldname: 'cm_transcation_date', fieldtype: 'Date', read_only: 1, default: (rowData.cm_transcation_date || '') }
        );
    }
    else if (rowData.credit_type === 'UPI') {
        fields.push(
            { fieldname: "section_break_upi", fieldtype: "Section Break", label: __("UPI Details") },
            { label: __("Bank Name"), fieldname: 'upi_bank', fieldtype: 'Data', read_only: 1, default: (rowData.upi_bank || '') },
            { label: __("Mobile Number"), fieldname: 'cm_upi_mobile_number', fieldtype: 'Data', read_only: 1, default: (rowData.cm_upi_mobile_number || '') },
            { label: __("Organization Name"), fieldname: 'organization_name', fieldtype: 'Data', read_only: 1, default: (rowData.organization_name || '') },

            { fieldname: "column_break_upi", fieldtype: "Column Break" },

            { label: __("UPI Transaction No"), fieldname: 'upi_transaction_no', fieldtype: 'Data', read_only: 1, default: (rowData.upi_transaction_no || '') },
            { label: __("UPI Bank Date"), fieldname: 'cm_upi_bank_date', fieldtype: 'Date', read_only: 1, default: (rowData.cm_upi_bank_date || '') },
            { label: __("UPI Payment Gateway"), fieldname: 'cm_upi_payment_gateway', fieldtype: 'Data', read_only: 1, default: (rowData.cm_upi_payment_gateway || '') }
        );
    }


        const dialog = new frappe.ui.Dialog({
            title: __('Transaction Details'),
            fields: fields
        });

        dialog.show();
    }


    function download_excel(type) {
        const filters = {
            from_date: page.filters.from_date,
            to_date: page.filters.to_date,
            ulb: page.filters.ulb,
            ward: page.filters.ward,
            user: page.filters.full_name
        };

        frappe.call({
            method: "door_to_door.door_to_door.page.d2d_collection_mis.d2d_collection_mis.download_d2d_excel_report",
            args: {
                filters: JSON.stringify(filters),
                payment_mode: type,
                include_all_fields: 1,
                excel_type: type
            },
            freeze: true,
            freeze_message: __('Preparing Excel Report...'),
            callback: function (r) {
                if (r.message && r.message.file_url) {
                    const link = document.createElement('a');
                    link.href = r.message.file_url;
                    link.download = r.message.file_name || 'collection_report.xlsx';
                    document.body.appendChild(link);
                    link.click();
                    document.body.removeChild(link);
                } else {
                    frappe.msgprint(__("Failed to generate the Excel report."));
                }
            },
            error: function () {
                frappe.msgprint(__("Error while generating the Excel report."));
            }
        });
    }

    
   function download_pdf_report(type) {
    const filters = {
        from_date: page.filters.from_date,
        to_date: page.filters.to_date,
        ulb: page.filters.ulb,
        ward: page.filters.ward,
        user: page.filters.full_name
    };

    frappe.call({
        method: "door_to_door.door_to_door.page.d2d_collection_mis.d2d_collection_mis.download_d2d_pdf_report",
        args: {
            filters: JSON.stringify(filters),
            payment_mode: type,
            simplified: 1,
            excel_type: type
        },
        freeze: true,
        freeze_message: __('Preparing PDF Report...'),
        callback: function (r) {
            if (r.message && r.message.file_url) {
                const link = document.createElement('a');
                link.href = r.message.file_url;
                link.download = r.message.file_name || 'collection_report.pdf';
                document.body.appendChild(link);
                link.click();
                document.body.removeChild(link);
            } else {
                frappe.msgprint(__("Failed to generate the PDF report."));
            }
        },
        error: function (err) {
            frappe.msgprint(__("Error while generating the PDF report."));
        }
    });
    }
};