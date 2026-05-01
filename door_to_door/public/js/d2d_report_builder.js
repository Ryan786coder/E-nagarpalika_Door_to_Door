frappe.provide('frappe.d2d_commonPage');

frappe.d2d_commonPage = 
{
    store_data(data) {
        frappe.d2d_commonPage.data = data; 
    },
    
    get_data() {
        return frappe.d2d_commonPage.data; 
    },

    filters_load(page,filters) 
    {
        page.start = 0;
        page.clear_actions();
        page.clear_menu();
        page.clear_custom_actions();
        $(`<h4 class="form-section-heading"><b>Search Criteria</b></h4>`).appendTo(page.body);
        $(page.body).css({
            "background-color": "white",
            "padding": "20px",
            "border-radius": "10px"
        });
        const filter_group = $('<div class="row" style="margin-bottom: 20px;"></div>').appendTo(page.body);
        
        filters.forEach((filter) => {
            const field_wrapper = $('<div class="col-md-2" style="padding-right: 15px;"></div>').appendTo(filter_group);
            
            const field = frappe.ui.form.make_control({
                df: filter,
                parent: field_wrapper,
                render_input: true,
            });
            field.refresh();
            page[filter.fieldname] = field;
        });
        const button_group = $(`
			<div class="form-group row">
				<div class="col-sm-12 text-right mt-3" style="height:30px">
					<button class="btn btn-outline-danger border border-danger clear-btn btn-md px-5 mr-2 py-2 font-size: 12px;" id="clear_btn">Clear</button>
					<button class="btn btn-primary search-btn btn-md px-5 py-2 font-size: 12px;" id="search_btn">Search</button>
				</div>
			</div>
		`).appendTo(page.body);
        
		$('#clear_btn').on('click', function () {
            page.body.find('.total-collection').remove();
			page.body.find('.total-section').remove();
			filters.forEach(filter => {
				page[filter.fieldname].set_value('');
			});
		});
        return button_group
    },

    get_filter_values(page,filters){
        
        const filter_values = {};
        let missing_fields = [];
                
        filters.forEach((filter) => {
            
            const value = page[filter.fieldname]?.get_value();
            
            if (value) {
                filter_values[filter.fieldname] = value; 
            } else if (filter.reqd) {
                missing_fields.push(filter.label || filter.fieldname);
            }
        })
        
        if (missing_fields.length > 0) {
            frappe.msgprint({
                title: __('Missing Required Fields'),
                indicator: 'red',
                message: __(`Please fill the following required fields: <ul>${missing_fields.map(f => `<li>${f}</li>`).join('')}</ul>`),
            });
            return null; // Return null or handle as needed
        }

        return filter_values

    },

    fetch_data(page, filters, method) {
        try {
            return new Promise((resolve, reject) => {
                frappe.call({
                    method: method,
                    args: {
                        filters: filters
                    },
                    freeze:true,
                    async: true,
                    callback: function (r) {
                        if (r.message) {
                            resolve(r.message);
                        } 
                    },
                    error: function (err) {
                        reject(err);
                    }
                });
            }) 
        } catch (error) {
            console.error("Error fetching data:", error);
        }
    },
    render_table(page,table_title){
        $(page.body).find('.transaction-table').remove();
        let html = `<div class="transaction-table" style="margin-bottom: 50px;">
        <div class="total-collection">
        <h2 class="collection-header"><u>${table_title}</u></h2>  
        <div class="button-container">
         <button class="btn btn-sm btn-primary downloadPDF" style="background-color: transparent; color: var(--primary); border: 1px solid var(--primary); width: 85px; height: 30px; font-size: 10px; font-family: 'Poppins', sans-serif; display: inline-flex; align-items: center; margin-right: 10px;">
                <img src="/assets/door_to_door/images/pdf_icon.svg" style="width: 16px; height: 15.37px; margin-right: 5px;" />
                Download
            </button>
           <button class="btn btn-sm btn-primary downloadExcel" style="background-color: transparent; color: var(--primary); border: 1px solid var(--primary); width: 85px; height: 30px; font-size: 10px; font-family: 'Poppins', sans-serif; display: inline-flex; align-items: center; margin-right: 10px;">
                <img src="/assets/door_to_door/images/execl_icon.svg" style="width: 16px; height: 15.37px; margin-right: 5px;" />
                Download
            </button>
        </div>
        <div class="total-section"> </div>
        </div>
        </div>` 
        const table_container = $(html).appendTo(page.body);
        const css = frappe.d2d_commonPage.get_table_css()
        
        $("<style>").prop("type", "text/css").html(css).appendTo(table_container);
        // $(table_container).css({})
        return table_container
    },

    downloadFunctionality(report_tile){
        console.log("downloadFunctionality called");
        
        $('.downloadExcel').on('click', function () {
            let data = frappe.d2d_commonPage.get_data();
            if (data.data.length>0) {							
                frappe.d2d_commonPage.generateExcel(data,report_tile);    
            }else{
                frappe.throw("No Record to download");
            } 
        });
        $('.downloadPDF').on('click', function () {
            let data = frappe.d2d_commonPage.get_data();
            if (data.data.length > 0) {
                const html_content = frappe.d2d_commonPage.generatePdfHtml(data,report_tile);
                frappe.d2d_commonPage.render_pdf(html_content, { report_name: report_tile });
                
            } else {
                frappe.throw("No Record to download")
            }
        });
    },

    get_table_css(){
        return `
            .total-collection {
                margin-bottom: 30px;
            }
    
            .collection-header {
                color: var(--primary);
                margin-bottom: 15px;
                font-size: 15px;
            }
    
            .collection-grid {
                display: grid;
                grid-template-columns: repeat(4, 1fr);
                gap: 15px;
                margin-bottom: 30px;
            }
    
            .collection-input {
                padding: 8px 12px;
                border: 1px solid #ddd;
                border-radius: 4px;
                width: 100%;
                font-size: 10px;
            }
    
            .total-section {
                margin-top: 20px;
            }
    
            .button-container {
                display: flex;
                justify-content: flex-end;
                gap: 10px;
                margin-bottom: 15px;
            }
    
            .download-btn {
                padding: 6px 12px;
                border-radius: 4px;
                border: 1px solid #ddd;
                background-color: #fff;
                cursor: pointer;
                display: flex;
                align-items: center;
                gap: 5px;
            }
    
            .download-btn img {
                width: 16px;
                height: 16px;
            }
    
            .view-btn {
                color: var(--primary);
                cursor: pointer;
            }
    
            .search-icon {
                color: var(--primary);
                text-align: center;
            }
            
            .styled-table {
                width: 100%;
                border-collapse: collapse;
                max-height: 400px;
                overflow-x: auto;
                overflow-y: auto;
                border: 1px solid #ccc;
                border-radius: 10px; /* Rounded corners for table */
            }
    
            .styled-table th, .styled-table td {
                padding: 10px;
                border-bottom: 1px solid #e2e2e2;
                color: #333;
                text-align: center;
                white-space: nowrap;
            }
    
            .styled-table thead tr {
                position: sticky;
                top: 0;
                z-index: 2;
            }
    
            .styled-table th {
                background-color: #EEF2FF;
                font-weight: bold;
            }
    
            .styled-table tbody tr:hover {
                background-color: #f9f9f9;
            }
    
            .styled-table tbody tr:last-child td {
                border-bottom: none;
            }
    
            .cash-total-section {
                max-height: 400px;
                border: 1px solid #ddd;
                border-radius: 10px; /* Rounded corners for section */
            }
        `;
    }
    ,

    generateExcel(data,report_tile) {
        console.log("generating Excel");
        
        let workbook = `<?xml version="1.0" encoding="UTF-8"?>
            <Workbook xmlns="urn:schemas-microsoft-com:office:spreadsheet" 
                    xmlns:o="urn:schemas-microsoft-com:office:office" 
                    xmlns:x="urn:schemas-microsoft-com:office:excel" 
                    xmlns:ss="urn:schemas-microsoft-com:office:spreadsheet">
            <Worksheet ss:Name="Transactions">
                <Table>
                <Row>
        `;
        
        data.columns.forEach(column =>{
            workbook += `<Cell><Data ss:Type="String">${column || ''}</Data></Cell>`
        });
        workbook += `</Row>`
        let n = data.data.length;
         
        for (let i = 0; i < n ; i++) {
            
            let transaction = data.data[i];
            workbook += `<Row>`;
            
            Object.keys(transaction).forEach(key => {
                
                if (key === '_index') return; 
        
                const value = transaction[key] || '';  // Get the value or an empty string if undefined
                const cellType = typeof value === 'number' ? 'Number' : 'String'; // Determine cell type based on value type
                workbook += `<Cell><Data ss:Type="${cellType}">${value}</Data></Cell>`;
            });
            
            workbook += `</Row>`;
        }
        workbook += `
            </Table>
        </Worksheet>
        </Workbook>`;
    
        const blob = new Blob([workbook], { type: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" });
    
        const link = document.createElement('a');
        link.href = URL.createObjectURL(blob);
        link.download = report_tile+'.xls';
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
    },
    generatePdfHtml(transactions, report_title) {
        console.log("generating PDF");
    
        const maxRowsPerPage = 8;  // Adjust this value depending on how many rows you want per page
        let pages = [];
    
        // Split transactions data into chunks (pages)
        for (let i = 0; i < transactions.data.length; i += maxRowsPerPage) {
            pages.push(transactions.data.slice(i, i + maxRowsPerPage));
        }
    
        let html = `
        <style>
            body {
                font-family: Arial, sans-serif;
                margin: 0;
                padding: 0;
                font-size: 10px;
                position: relative;
                padding-bottom: 50px;  /* Make space at the bottom for footer */
            }
            h1 {
                text-align: center;
                font-size: 10px;
                margin-bottom: 10px;
                color: #333;
            }
            #header {
                padding: 10px;
                text-align: center;
                background-color: rgb(255, 255, 255);
                font-size: 10px;
                font-weight: bold;
                margin-bottom: 20px;
                border-radius: 5px;
            }
            .table {
                width: 100%;
                margin-bottom: 20px;
                border-collapse:collapse;
                border-spacing: 0;
                page-break-inside: auto;
            }
            .table th, .table td {
                text-align: center;
                padding: 8px;
                font-size: 10px;
                border: 1px solid rgb(10, 10, 10);
                page-break-inside: avoid; /* Avoid breaking rows in the middle */
            }
            .table th {
                background-color: #EEF2FF;
                font-weight: bold;
            }
            .table tbody tr:nth-child(even) {
                background-color: #f9f9f9;
            }
            .footer {
                width: 100%;
                text-align: center;
                font-size: 10px;
                padding: 10px;
            }
    
            .page-break {
                page-break-before: always;
            }
        </style>`;
    
        // Iterate over each page and add page number
        pages.forEach((pageData, pageIndex) => {
            html += `<body>`;
    
            // Page Header
            html += `<div style="text-align: center; margin-bottom: 10px;">
                <img src="/assets/door_to_door/images/logo.png" alt="Logo" style="width: 80px; height: auto;">
            </div>
            <h5 style="text-align: center;">${report_title}</h5>

            <div id="header"><p><strong>Report Date:</strong> ${new Date().toLocaleDateString()}</p></div>`;
    
            // Start Table
            html += `<table class="table"><thead><tr>`;
    
            // Add table headers
            transactions.columns.forEach(column => {
                html += `<th>${column || ''}</th>`;
            });
    
            html += `</tr></thead><tbody>`;
    
            // Add table rows for the current page
            pageData.forEach(transaction => {
                html += `<tr>`;
                Object.keys(transaction).forEach(key => {
                    if (key !== '_index') {
                        html += `<td>${transaction[key] || ''}</td>`;
                    }
                });
                html += `</tr>`;
            });
    
            html += `</tbody></table>`;
    
            // Add Footer with page number for each page
            html += `
            <div class="footer">
                <p>Page ${pageIndex + 1} of ${pages.length}</p>
            </div>`;
    
            // Add page break for the next page if not the last page
            if (pageIndex < pages.length - 1) {
                html += `<div class="page-break"></div>`;
            }
    
            html += `</body>`;
        });
    
        return html;
    },    
    render_pdf(html, opts = {}) {
        var formData = new FormData();
        formData.append("html", html);
        if (opts.orientation) {
            formData.append("orientation", opts.orientation);
        }
    
        var xhr = new XMLHttpRequest();
        xhr.open("POST", "/api/method/frappe.utils.print_format.report_to_pdf");
        xhr.setRequestHeader("X-Frappe-CSRF-Token", frappe.csrf_token);
        xhr.responseType = "arraybuffer";
    
        xhr.onload = function (success) {
            if (this.status === 200) {
                var blob = new Blob([success.currentTarget.response], { type: "application/pdf" });
                var objectUrl = URL.createObjectURL(blob);
    
                let link = document.createElement("a");
                link.href = objectUrl;
                link.download = opts.report_name || "Transaction_Report.pdf";
                document.body.appendChild(link);
                link.click();
                document.body.removeChild(link);
            }
        };
    
        xhr.send(formData);
    }
    
}

