

frappe.pages['accountant-collectio'].on_page_show = function(wrapper) {
    $(wrapper).empty();
    var page = frappe.ui.make_app_page({
        parent: wrapper,
        title: 'Accountant Collection Report',
        single_column: true
    });

    page.start = 0;
    page.clear_actions();
    page.clear_menu();
    page.clear_custom_actions();

    const nocPage = $('<div class="noc-page" style="background-color: white; padding: 20px;"></div>').appendTo(page.body);

    $('<h4 class="form-section-heading">Search Criteria</h4>').appendTo(nocPage);

    // ULB Filter
    const ulb_filter = [
        {fieldname: 'ulb', label: __("ULB"), fieldtype: 'Link', options: 'ULB', reqd: true},
        {
            fieldname: "user_id",
            label: __("User ID"),
            fieldtype: "Link",
            options: "User",
        },
        {fieldname: 'date_from', label: __("Date From"), fieldtype: 'Date'},
        {fieldname: 'date_to', label: __("Date To"), fieldtype: 'Date'},
    ];

    const ulb_group = $('<div class="row"></div>').appendTo(nocPage);
    ulb_filter.forEach(filter => {
        const field_wrapper = $('<div class="col-md-3"></div>').appendTo(ulb_group);
        const field = frappe.ui.form.make_control({
            df: filter,
            parent: field_wrapper,
            render_input: true
        });
        field.refresh();
        page[filter.fieldname] = field;
    });

    // Create buttons
    const button_group = $(
        '<div class="form-group row">' +
            '<div class="col-sm-12 text-right">' +
                '<button class="btn btn-primary" id="search_btn">Search</button>' +
            '</div>' +
        '</div><hr>'
    ).appendTo(nocPage);

    // New section with 4 fields below search button
    const new_section = $('<div class="new-section" style="background-color: white; padding: 20px;"></div>').appendTo(page.body);
    $('<h4 class="form-section-heading" style="color: var(--primary); text-decoration: underline;">Total Collection</h4>').appendTo(new_section);

    const new_filter_group = $('<div class="row"></div>').appendTo(new_section);
    const new_fields = [
        {label:  __("Cash Total"), fieldname: 'cash_total', fieldtype: 'Data',   read_only: 1},
        {label:  __("Cheque Total"), fieldname: 'cheque_total', fieldtype: 'Data',read_only: 1},
        {label:  __("POS Collection"), fieldname: 'pos_collection', fieldtype: 'Data',read_only: 1},
        {label:  __("UPI"), fieldname: 'upi', fieldtype: 'Data',read_only: 1}
    ];

    new_fields.forEach(filter => {
        const field_wrapper = $('<div class="col-md-3"></div>').appendTo(new_filter_group);
        const field = frappe.ui.form.make_control({
            df: filter,
            parent: field_wrapper,
            render_input: true
        });
        field.refresh();
        page[filter.fieldname] = field;
    });

    $('#search_btn').on('click', function() {
        const filters = {};
        const ulb = page.ulb.get_value();
        if (!ulb) {
            frappe.msgprint({
                title: __('Warning'),
                indicator: 'orange',
                message: __('Please select Door to Door ID first.')
            });
            return;
        }

        filters['ulb'] = ulb;

        // Fetch the receipt numbers when Door to Door ID is selected
        search_Door_to_Door(filters, page);
    });
}

function search_Door_to_Door(filters, page) {
    // Remove any existing result containers
    page.body.find('.result-container').remove();

    // Make a call to the backend method with the collected filters
    frappe.call({
        method: 'door_to_door.door_to_door.page.accountant-collectio.accountant-collectio.get_d2d_connections',
        args: { filters: JSON.stringify(filters) }, // Pass the filters object as a JSON string
        callback: function(r) {
            if (r.message) {
                const results = r.message.data; // Access the data property from the response
                const totals = r.message.totals; // Access totals from the response
                console.log('Results:', results); // Debugging line to ensure results are being fetched correctly

                // Update totals in the fields
                page.cash_total.set_value(totals['Cash'] || 0);
                page.cheque_total.set_value(totals['Cheque'] || 0);
                page.pos_collection.set_value(totals['POS'] || 0);
                page.upi.set_value(totals['UPI'] || 0);

                display_results(results, page); // Display the results
            } else {
                display_no_results_message(page); // Display a no results message
            }
        }
    });
}

function display_results(results, page) {
    const result_container = $('<div class="result-container" style="background-color: white; padding: 20px;"></div>').appendTo(page.body);
    if (results.length === 0) {
        display_no_results_message(page);
        return;
    }

    // Define common table header
    const tableHeader = 
        '<thead>' +
            '<tr>' +
                '<th>ULB / User ID</th>' +
                '<th>Receipt Number</th>' +
                '<th>Receipt Date</th>' +
                '<th>All Total</th>' +
                '<th>Connection ID</th>' +
                '<th>Consumer Name</th>' +
                '<th>View</th>' +
            '</tr>' +
        '</thead>' +
        '<tbody></tbody>';

        function createTable(title, result, tableId) {
            const table = $(
                '<h4 style="color: var(--primary); text-decoration: underline;">' + title + '</h4>' +
                '<table class="table table-bordered" id="' + tableId + '">' + // Add an id to the table for easy identification
                    tableHeader +
                '</table>' +
                '<div class="text-right">' +
                    '<button class="btn btn-secondary" ' +
                        'style="background-color: transparent; color: var(--primary); border: 1px solid var(--primary); padding: 8px 16px; display: inline-flex; align-items: center; margin-right: 10px;" ' +  // Added margin-right
                        'onclick="downloadFile(\'' + tableId + '\', \'excel\')">' + // Pass table ID and file type
                        '<img src="/assets/door_to_door/images/execl_icon.svg" style="width: 16px; height: 15.37px; margin-right: 5px;" />' +
                        'Download Excel' +
                    '</button>' +
        
                    '<button class="btn btn-secondary" ' +
                        'style="background-color: transparent; color: var(--primary); border: 1px solid var(--primary); padding: 8px 16px; display: inline-flex; align-items: center;" ' +  // No margin here
                        'onclick="downloadFile(\'' + tableId + '\', \'pdf\')">' + // Pass table ID and file type
                        '<img src="/assets/door_to_door/images/pdf_icon.svg" style="width: 16px; height: 15.37px; margin-right: 5px;" />' +
                        'Download PDF' +
                    '</button>' +
                '</div>'
            ).appendTo(result_container); // Assuming result_container is already defined
            return table;
        }
        

    // Create tables for each payment mode
    const cashCollectionTable = createTable("Cash Collection", result_container, "cash_collection_table");
    const chequeCollectionTable = createTable("Cheque Collection", result_container, "cheque_collection_table");
    const posCollectionTable = createTable("POS Collection", result_container, "pos_collection_table");
    const upiCollectionTable = createTable("UPI Collection", result_container, "upi_collection_table");

    // Populate tables based on payment mode
    results.forEach(result => {
        const row = $(
            '<tr>' +
                '<td>' + (result.ulb || "N/A") + '</td>' +
                '<td>' + (result.transaction_id || "N/A") + '</td>' +
                '<td>' + (result.posting_date || "N/A") + '</td>' +
                '<td>' + (result.amount || "N/A") + '</td>' +
                '<td>' + (result.d2d_id || "N/A") + '</td>' +
                '<td>' + (result.applicant_name_in_english || "N/A") + '</td>' +
                '<td>' +
                    '<img src="/assets/door_to_door/images/search-02.png" class="view-details-icon" data-id="' + result.name + '" style="cursor:pointer; width:20px; height:20px;" />' +
                '</td>' +
            '</tr>'
        );
      // Add click event for the image
      row.find('.view-details-icon').on('click', function() {
        openDetailDialog(result, result.payment_method); // Pass result and payment_method
    });
        // Determine which table to append based on the payment mode (note: added toLowerCase() for comparison)
        switch (result.payment_method ? result.payment_method.toLowerCase() : '') {
            case 'cash':
                cashCollectionTable.find('tbody').append(row);
                break;
            case 'cheque':
                chequeCollectionTable.find('tbody').append(row);
                break;
            case 'pos':
                posCollectionTable.find('tbody').append(row);
                break;
            case 'upi':
                upiCollectionTable.find('tbody').append(row);
                break;
        }
    });
}

function display_no_results_message(page) {
    $('<div class="alert alert-warning" style="margin-top: 20px;">No results found</div>').appendTo(page.body);
}

// Download button logic
function downloadFile(tableId, fileType) {
    const table = $('#' + tableId);
    const rows = table.find('tbody tr'); // Find rows inside the specific table
    let tableData = [];

    // Extract data from each row in the table
    rows.each(function() {
        let rowData = {};
        $(this).find('td').each(function(index) {
            const columnText = $(this).text();
            switch(index) {
                case 0: rowData['ulb'] = columnText; break;
                case 1: rowData['receipt_number'] = columnText; break;
                case 2: rowData['receipt_date'] = columnText; break;
                case 3: rowData['amount'] = columnText; break;
                case 4: rowData['connection_id'] = columnText; break;
                case 5: rowData['consumer_name'] = columnText; break;
            }
        });
        tableData.push(rowData);
    });

    // If fileType is 'pdf', generate PDF
    if (fileType === 'pdf') {
        generatePDF(tableData, tableId); // Pass the data and the specific table ID
    }
    // For Excel, you can implement Excel export logic similarly
    else if (fileType === 'excel') {
        generateExcel(tableData, tableId); // Pass the data and the specific table ID
    }
}
function generateExcel(data, tableId) {
    const headers = ['ULB / User ID', 'Receipt Number', 'Receipt Date', 'Amount', 'Connection ID', 'Consumer Name'];
    let csvContent = headers.join(',') + '\n';

    // Ensure data is an array of arrays
    data.forEach(function(row) {
        if (Array.isArray(row)) {
            csvContent += row.join(',') + '\n'; // Join the row values with commas
        } else {
            // If row is not an array, make sure it is converted into one.
            console.error('Row is not an array:', row);
            csvContent += Object.values(row).join(',') + '\n'; // Use Object.values to extract values if row is an object
        }
    });

    // Create a Blob from the CSV data
    const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });

    // Create a link and simulate a click to download the file
    const link = document.createElement('a');
    if (link.download !== undefined) {
        const fileName = `${tableId}_Collection_Report.csv`;
        link.setAttribute('href', URL.createObjectURL(blob));
        link.setAttribute('download', fileName);
        link.style.visibility = 'hidden';
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
    }
}


function generatePDF(data, title) {
    const content = generatePDFContent(data, title);

    const printSettings = {
        orientation: 'Portrait',  // You can also set 'Landscape'
        report_name: `${title}.pdf`, // Title will be based on the tableId
    };

    frappe.render_pdf(content, printSettings);
}

function generatePDFContent(data, title) {
    const content = `
        <h2>${title}</h2>
        <table border="1" cellpadding="5" cellspacing="0" style="width: 100%; border-collapse: collapse;">
            <thead>
                <tr>
                    <th>ULB / User ID</th>
                    <th>Receipt Number</th>
                    <th>Receipt Date</th>
                    <th>Amount</th>
                    <th>Connection ID</th>
                    <th>Consumer Name</th>
                </tr>
            </thead>
            <tbody>
                ${data.map(row => `
                    <tr>
                        <td>${row.ulb}</td>
                        <td>${row.receipt_number}</td>
                        <td>${row.receipt_date}</td>
                        <td>${row.amount}</td>
                        <td>${row.connection_id}</td>
                        <td>${row.consumer_name}</td>
                    </tr>
                `).join('')}
            </tbody>
        </table>
    `;

    return content;
}
function openDetailDialog(result, paymentMethod) {
    // Define a title based on payment method
    let dialogTitle = `${paymentMethod.charAt(0).toUpperCase() + paymentMethod.slice(1)} Details`;

    // Define the fields that are always included
    let fields = [
        {
            label:  __("ULB Name"),
            fieldname: 'ulb',
            fieldtype: 'Data',
            default: result.ulb || '-',
            read_only: true
        },
        {
            label:  __("Receipt Number"),
            fieldname: 'receipt_number',
            fieldtype: 'Data',
            default: result.name || '-',
            read_only: true
        },
        {
            label:  __("Receipt Date"),
            fieldname: 'receipt_date',
            fieldtype: 'Data',
            default: result.amount || '-',
            read_only: true
        },
        {
            label:  __("Connection ID"),
            fieldname: 'connection_id',
            fieldtype: 'Data',
            default: result.ulb || '-',
            read_only: true
        },
        {
            label:  __("Consumer Name"),
            fieldname: 'consumer_name',
            fieldtype: 'Data',
            default: result.name || '-',
            read_only: true
        },
        {
            label:  __("Word"),
            fieldname: 'word',
            fieldtype: 'Data',
            default: result.amount || '-',
            read_only: true
        },
        {
            label:  __("Zone"),
            fieldname: 'zone',
            fieldtype: 'Data',
            default: result.amount || '-',
            read_only: true
        },
        {
            label:  __("Colony"),
            fieldname: 'colony',
            fieldtype: 'Data',
            default: result.name || '-',
            read_only: true
        },
        {
            label:  __("Year"),
            fieldname: 'year',
            fieldtype: 'Data',
            default: result.year || '-',
            read_only: true
        },
        {
            label:  __("Mobile Number"),
            fieldname: 'mobile_number',
            fieldtype: 'Data',
            default: result.amount || '-',
            read_only: true
        },
        {
            label:  __("All Total"),
            fieldname: 'cheque_all_total',
            fieldtype: 'Data',
            default: result.cnumber || '-',
            read_only: true
        },
    ];

    // Conditionally add fields based on the paymentMethod
    if (paymentMethod.toLowerCase() === 'cheque') {
        fields.push({
           
        });
       
        fields.push({
            label:  __("Cheque Number"),
            fieldname: 'cheque_number',
            fieldtype: 'Data',
            default: result.cnumber || '-',
            read_only: true
        });
        

        fields.push({
            label:  __("Bank Name"),
            fieldname: 'bank_name',
            fieldtype: 'Data',
            default: result.bank_name || '-',
            read_only: true
        });

        fields.push({
            label:  __("Cheque Date"),
            fieldname: 'cheque_date',
            fieldtype: 'Date',
            default: result.cheque_date || '-',
            read_only: true
        });
    }

   

    if (paymentMethod.toLowerCase() === 'cash') {
        fields.push({
            label:  __("All Total"),
            fieldname: 'cash_all_total',
            fieldtype: 'Data',
            default: result.cnumber || '-',
            read_only: true
        });
        fields.push({
            label:  __("Credit Card Number"),
            fieldname: 'credit_card_number',
            fieldtype: 'Data',
            default: result.card_number || '-',
            read_only: true
        });

        fields.push({
            label:  __("Card Expiry Date"),
            fieldname: 'expiry_date',
            fieldtype: 'Date',
            default: result.expiry_date || '-',
            read_only: true
        });
    }
    if (paymentMethod.toLowerCase() === 'upi') {
        fields.push({
            label:  __("All Total"),
            fieldname: 'cheque_number',
            fieldtype: 'Data',
            default: result.cnumber || '-',
            read_only: true
        });
        fields.push({
            label:  __("Credit Card Number"),
            fieldname: 'credit_card_number',
            fieldtype: 'Data',
            default: result.card_number || '-',
            read_only: true
        });

        fields.push({
            label:  __("Card Expiry Date"),
            fieldname: 'expiry_date',
            fieldtype: 'Date',
            default: result.expiry_date || '-',
            read_only: true
        });
    }if (paymentMethod.toLowerCase() === 'pos') {
        fields.push({
            label:  __("All Total"),
            fieldname: 'cheque_number',
            fieldtype: 'Data',
            default: result.cnumber || '-',
            read_only: true
        });
        fields.push({
            label:  __("Credit Card Number"),
            fieldname: 'credit_card_number',
            fieldtype: 'Data',
            default: result.card_number || '-',
            read_only: true
        });

        fields.push({
            label:  __("Card Expiry Date"),
            fieldname: 'expiry_date',
            fieldtype: 'Date',
            default: result.expiry_date || '-',
            read_only: true
        });
    }
    // Create the dialog with the dynamically populated fields
    const dialog = new frappe.ui.Dialog({
        title: dialogTitle,
        fields: fields
    });

    // Show the dialog
    dialog.show();

    // Hide the action buttons and close button for customization
    $('.modal-footer').hide();
    $('.modal-header .close').hide();
}
