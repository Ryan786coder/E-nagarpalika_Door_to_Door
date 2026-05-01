frappe.provide('d2d_report');

d2d_report = {

    store_data(data) {
        d2d_report.data = data;
    },

    set_call_data(filters, method, table_title, columns, page_template = null) {
        d2d_report.call_data = {
            'filters': filters,
            'method': method,
            'table_title': table_title,
            'columns': columns,
            'page_template': page_template
        };
    },

    get_call_data() {
        return d2d_report.call_data;
    },

    get_data() {
        return d2d_report.data;
    },

    filters_load(page, filters) {
        // Initialize pagination properties
        page.current_page = 1;
        page.page_size = 10;
        page.total_results = 0;

        page.clear_actions();
        page.clear_menu();
        page.clear_custom_actions();

        $(`<h4 class="form-section-heading"><b>${__('Search Criteria')}</b></h4>`).appendTo(page.body);
        $(page.body).css({
            "background-color": "white",
            "padding": "20px",
            "border-radius": "10px"
        });

        const filter_group = $('<div class="row filter_group" style="margin-bottom: 20px;"></div>').appendTo(page.body);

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
                <div class="col-sm-12 text-right" style="height:30px">
                    <button class="btn btn-outline-danger border border-danger clear-btn btn-md px-5 mr-2 py-2" id="clear_btn">Clear</button>
                    <button class="btn btn-primary search-btn btn-md px-5 py-2" id="search_btn">Search</button>
                </div>
            </div>
        `).appendTo(page.body);

        $('#clear_btn').on('click', function () {
            page.body.find('.result-container').remove();
            filters.forEach(filter => {
                page[filter.fieldname].set_value('');
            });
        });

        return button_group;
    },

    get_filter_values(page, filters) {
        const filter_values = {};
        let missing_fields = [];

        filters.forEach((filter) => {
            const value = page[filter.fieldname]?.get_value();
            if (value) {
                filter_values[filter.fieldname] = value;
            } else if (filter.reqd) {
                missing_fields.push(filter.label || filter.fieldname);
            }
        });

        filter_values['page'] = page.current_page;
        filter_values['page_size'] = page.page_size;

        if (missing_fields.length > 0) {
            frappe.msgprint({
                title: __('Missing Required Fields'),
                indicator: 'red',
                message: __(`Please fill the following required fields: <ul>${missing_fields.map(f => `<li>${f}</li>`).join('')}</ul>`),
            });
            return null;
        }

        return filter_values;
    },

    update_results_report(page) {
        const call_data = d2d_report.get_call_data();
        const filters_data = d2d_report.get_filter_values(page, call_data.filters);

        d2d_report.fetch_data(page, filters_data, call_data.method).then((data) => {
            d2d_report.store_data(data);

            // Remove old table and re-render fresh
            $(page.body).find('.transaction-table').remove();

            const table_container = d2d_report.render_table(page, call_data.table_title);
            $('.button-container').hide();

            // Use the table reference directly from the rendered container
            const table = table_container.find('.total-section');

            // transform data BEFORE rendering
            data = data.map(row => {
                if (row.firm_name && String(row.bulk_property_type) === "0") {
                    row.applicant_name_in_english = row.applicant_name_in_english
                        ? `${row.firm_name} C/O ${row.applicant_name_in_english}`
                        : row.firm_name;
                }
                return row;
            });

            d2d_report.set_datatable(table, call_data.columns, data);
            d2d_report.update_pagination(page, table);

            $(table).on('click', '.application-id', function (e) {
                e.preventDefault();
                const trade_application_id = $(this).attr('data-id');
                frappe.new_doc("Trade Cash Desk", {
                    consumer_number: "",
                    application_no: trade_application_id
                });
            });

            $(table).on('click', '.trade_license-id', function (e) {
                e.preventDefault();
                const registration_no = $(this).attr('data-id');
                frappe.new_doc("Trade Cash Desk", {
                    consumer_number: registration_no,
                    application_no: ""
                });
            });
        });
    },

    set_datatable(table, columns, data) {
        const datatable = new frappe.DataTable(table[0], {
            columns: columns,
            data: data,
            serialNoColumn: true,
            pagination: true,
            pageLength: 20,
            checkboxColumn: true,
            noDataMessage: __('No Data Found')
        });
        $(table).find('.dt-header .dt-cell__content').css({
            'font-weight': 'bold',
            'text-align': 'center'
        });
    },

    update_pagination(page, table) {
        // Remove any existing pagination to avoid duplicates
        $(table).find('.result-container-pcd').remove();
        

        const pagination_controls = $(`
            <div class="form-group row text-center result-container-pcd">
                <div class="col-sm-12">
                    <button id="prev_btn_report" class="btn btn-secondary" ${page.current_page === 1 ? 'disabled' : ''}>${__('Previous')}</button>
                    <span id="page_info_report" style="margin: 0 10px;">${__('Page')} ${page.current_page}</span>
                    <button id="next_btn_report" class="btn btn-secondary" ${page.current_page * page.page_size >= page.total_results ? 'disabled' : ''}>${__('Next')}</button>
                </div>
            </div>
        `).appendTo(table);

        // Use scoped selectors on the table instead of global #id selectors
        table.find('#prev_btn_report').off('click').on('click', function () {
            if (page.current_page > 1) {
                page.current_page--;
                d2d_report.update_results_report(page);
            }
        });

        table.find('#next_btn_report').off('click').on('click', function () {
            if (page.current_page * page.page_size < page.total_results) {
                page.current_page++;
                d2d_report.update_results_report(page);
            }
        });
    },

    fetch_data(page, filters, method) {
        try {
            return new Promise((resolve, reject) => {
                frappe.call({
                    method: method,
                    args: {
                        filters: filters
                    },
                    freeze: true,
                    freeze_message: "Searching ...",
                    async: true,
                    callback: function (r) {
                        if (r.message) {
                            page.total_results = r.message.total_results;
                            resolve(r.message.results);
                        } else {
                            resolve([]);
                        }
                    },
                    error: function (err) {
                        reject(err);
                    }
                });
            });
        } catch (error) {
            console.error("Error fetching data:", error);
        }
    },

    render_table(page, table_title) {
        // Always remove old table first
        $(page.body).find('.transaction-table').remove();

        const html = `
            <div class="transaction-table" style="margin-bottom: 50px;">
                <div class="total-collection">
                    <h2 class="collection-header">${__(table_title)}</h2>
                    <div class="button-container">
                        <button class="downloadExcel btn btn-sm btn-primary" style="margin-right: 10px;">
                            <i class="fa fa-file-excel-o" aria-hidden="true"></i> ${__('Excel')}
                        </button>
                        <button class="downloadPDF btn btn-sm btn-primary">
                            <i class="fa fa-file-pdf-o" aria-hidden="true"></i> ${__('PDF')}
                        </button>
                    </div>
                    <div class="total-section"></div>
                </div>
            </div>
        `;

        const table_container = $(html).appendTo(page.body);
        const css = d2d_report.get_table_css();
        $("<style>").prop("type", "text/css").html(css).appendTo(table_container);

        return table_container;
    },

    downloadFunctionality(report_tile) {
        $('.downloadExcel').on('click', function () {
            let data = d2d_report.get_data();
            if (data.data.length > 0) {
                d2d_report.generateExcel(data, report_tile);
            } else {
                frappe.throw(__("No Record to download"));
            }
        });

        $('.downloadPDF').on('click', function () {
            let data = d2d_report.get_data();
            if (data.data.length > 0) {
                const html_content = d2d_report.generatePdfHtml(data, report_tile);
                d2d_report.render_pdf(html_content, { report_name: report_tile });
            } else {
                frappe.throw(__("No Record to download"));
            }
        });
    },

    get_table_css() {
        return `
            .total-collection {
                margin-bottom: 30px;
            }
            .collection-header {
                color: #0066cc;
                margin-bottom: 15px;
                font-size: 18px;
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
                font-size: 14px;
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
                color: #0066cc;
                cursor: pointer;
            }
            .search-icon {
                color: #0066cc;
                text-align: center;
            }
            .styled-table {
                width: 100%;
                border-collapse: collapse;
                max-height: 400px;
                overflow-x: auto;
                overflow-y: auto;
                border: 1px solid #ccc;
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
                background-color: #f0f8ff;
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
            }
        `;
    },

    generateExcel(data, report_tile) {
        let workbook = `<?xml version="1.0" encoding="UTF-8"?>
            <Workbook xmlns="urn:schemas-microsoft-com:office:spreadsheet"
                    xmlns:o="urn:schemas-microsoft-com:office:office"
                    xmlns:x="urn:schemas-microsoft-com:office:excel"
                    xmlns:ss="urn:schemas-microsoft-com:office:spreadsheet">
            <Worksheet ss:Name="Transactions">
                <Table>
                <Row>`;

        data.columns.forEach(column => {
            workbook += `<Cell><Data ss:Type="String">${column || ''}</Data></Cell>`;
        });
        workbook += `</Row>`;

        data.data.forEach(transaction => {
            workbook += `<Row>`;
            Object.keys(transaction).forEach(key => {
                if (key === '_index') return;
                const value = transaction[key] || '';
                const cellType = typeof value === 'number' ? 'Number' : 'String';
                workbook += `<Cell><Data ss:Type="${cellType}">${value}</Data></Cell>`;
            });
            workbook += `</Row>`;
        });

        workbook += `</Table></Worksheet></Workbook>`;

        const blob = new Blob([workbook], { type: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" });
        const link = document.createElement('a');
        link.href = URL.createObjectURL(blob);
        link.download = report_tile + '.xls';
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
    },

    generatePdfHtml(transactions, report_tile) {
        let html = `
        <style>
            body { font-family: Arial, sans-serif; position: relative; margin: 0; padding: 0; }
            body::after {
                content: '';
                position: fixed;
                top: 0; left: 0;
                width: 100%; height: 100%;
                background-image: url('/assets/enp_theme/images/logo.png');
                background-size: 500px 500px;
                background-position: center center;
                background-repeat: no-repeat;
                opacity: 0.2;
                z-index: 100;
            }
            h1 { text-align: center; font-size: 24px; margin-bottom: 10px; color: #333; }
            #header { margin-bottom: 20px; display: flex; justify-content: space-between; font-size: 14px; color: #555; }
            .table-container { position: relative; z-index: 1; padding: 20px; }
            .table { width: 100%; border-collapse: collapse; margin-top: 20px; background-color: rgba(255,255,255,0.95); box-shadow: 0 4px 8px rgba(0,0,0,0.1); }
            .table th, .table td { border: 1px solid #ccc; text-align: center; padding: 10px; font-size: 12px; }
            .table th { background-color: #f2f2f2; font-weight: bold; color: #333; }
            .table tbody tr:nth-child(even) { background-color: #f9f9f9; }
        </style>
        <body>
            <h1>${report_tile}</h1>
            <div id="header">
                <p><strong>Cashier Name:</strong> </p>
                <p><strong>Report Date:</strong> ${new Date().toLocaleDateString('en-GB', { day: '2-digit', month: 'short', year: 'numeric' })}</p>
            </div>
            <table class="table">
                <thead><tr>`;

        transactions.columns.forEach(column => {
            html += `<th>${column || ''}</th>`;
        });
        html += `</tr></thead><tbody>`;

        const keys = Object.keys(transactions.data[0]).filter(key => key !== '_index');
        transactions.data.forEach(transaction => {
            html += `<tr>`;
            keys.forEach(key => {
                html += `<td>${transaction[key] || ''}</td>`;
            });
            html += `</tr>`;
        });

        html += `</tbody></table></body>`;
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
};