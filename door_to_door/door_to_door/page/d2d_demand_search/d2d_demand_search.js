
frappe.pages['d2d-demand-search'].on_page_show = function(wrapper) {
    $(wrapper).empty();
	var page = frappe.ui.make_app_page({
		parent: wrapper,
		title: 'D2D-Search',
		single_column: true
	});
	page.start = 0;
	page.clear_actions();
	page.clear_menu();
	page.clear_custom_actions();
    frappe.call({
        method: "door_to_door.utils.common.is_bulk_user",
        freeze:true,
        asynch:false,
        callback: function(r) {
            page.is_bulk_user = r.message;
        }
    });;
    $('<hr><h4 class="form-section-heading">Search Criteria</h4>').appendTo(page.body);
    const ulb_filter = [
        {fieldname: 'ulb', label: __("ULB"), fieldtype: 'Link', options: 'ULB', reqd: true}
    ];

    ulb_group = $('<div class="row"></div>').appendTo(page.body);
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

    $('<hr><h4 class="form-section-heading"></h4>').appendTo(page.body);
	const filters = [        
        {fieldname: 'door_to_door_id', label: __("Door to Door ID"), fieldtype: 'Data'},
        {fieldname: 'old_door_to_door_id', label: __("Old Door to Door ID"), fieldtype: 'Data'},
        {fieldname: 'property_id', label: __("Property ID"), fieldtype: 'Data'},
        {fieldname: 'old_property_id', label: __("Old Property ID"), fieldtype: 'Data'},
        {fieldname: 'ward', label: __("Ward"), fieldtype: 'Link', options: 'Ward'},
        {fieldname: 'zone', label: __("Zone"), fieldtype: 'Link', options: 'Zone'},
        {fieldname: 'colony', label: __("Colony"), fieldtype: 'Link',options: 'Colony'},
        {fieldname: 'mobile_number', label: __("Mobile Number"), fieldtype: 'Data'},
        {fieldname: 'consumer_name', label: page.is_bulk_user ? __('Proprietor Name') : __('Consumer Name'), fieldtype: 'Data'},
    ]; 

	const filter_group = $('<div class="row"></div>').appendTo(page.body);
    filters.forEach(filter => {
        const field_wrapper = $('<div class="col-md-3"></div>').appendTo(filter_group);
        const field = frappe.ui.form.make_control({
            df: filter,
            parent: field_wrapper,
            render_input: true
        });
        field.refresh();
        page[filter.fieldname] = field;
    });

    // Create buttons
    const button_group = $(`
        <div class="form-group row">
            <div class="col-sm-12 text-right">
                <button class="btn btn-danger" id="clear_btn">Clear</button>
                <button class="btn btn-primary" id="search_btn">Search</button>
            </div>
        </div><hr>
    `).appendTo(page.body);

    $('#search_btn').on('click', function() {
        const filters = {};
        filters.ulb = page.ulb.get_value();
        filters.name = page.door_to_door_id.get_value();
        filters.old_door_to_door_id = page.old_door_to_door_id.get_value();
        filters.property_id = page.property_id.get_value();
        filters.old_property_id = page.old_property_id.get_value();
        filters.c_ward = page.ward.get_value();
        filters.c_zone = page.zone.get_value();
        filters.c_colony = page.colony.get_value();
        filters.mobile_no = page.mobile_number.get_value();
        filters.p_name = page.consumer_name.get_value();

        // Perform search action
        search_Door_to_Door(filters, page);
    });

    $('#clear_btn').on('click', function() {
        page.body.find('.result-container').remove();
        filters.forEach(filter => {
            page[filter.fieldname].set_value('');
        });

    });
}

function search_Door_to_Door(filters, page) {
    page.body.find('.result-container').remove();
    frappe.call({
        method: 'door_to_door.door_to_door.page.d2d_demand_search.d2d_demand_search.search_Door_to_Door',
        args: filters,
        callback: function(r) {
            if (r.message) {
                display_results(r.message, page);
            }
            else {
                display_no_results_message(page);
            }
        }
    });
}

function display_results(results, page) {
    const result_container = $('<div class="result-container"></div>').appendTo(page.body);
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
                    <th>Consumer ID</th>
                    <th>Old ID</th>
                    <th>Name</th>
                    <th>Owner Address</th>
                    <th>Ward</th>
                    <th>Zone</th>
                    <th>Colony</th>
                    <th>Connection Type</th>
                    <th>Mobile No.</th>
					<th>Rate</th>
                    <th>Area</th>

                </tr>
            </thead>
            <tbody></tbody>
        </table>
    `).appendTo(result_container);

    results.forEach(result => {
        const row = $(`
            <tr>
                <td>${result.name || ""}</td>
                <td>123</td>
                <td>${result.p_name || ""}</td>
                <td>${result.address || ""}</td>
                <td>${result.c_ward || ""}</td>
                <td>${result.c_zone || ""}</td>
                <td>${result.c_colony || ""}</td>
                <td>Residencial</td>
                <td>${result.mobile_no || ""}</td>
                <td>${result.rate || ""}</td>
                <td>${result.area || ""}</td>
            </tr>
        `).appendTo(table.find('tbody'));
        row.on('click', function() {
            const characters = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789';
            let random_string = '';
            const charactersLength = characters.length;
            for (let i = 0; i < 10; i++) {
                random_string += characters.charAt(Math.floor(Math.random() * charactersLength));
            }
            const params = new URLSearchParams({
                consumer_id:result.name
            });
            const newUrl = `/app/d2d-demand-modification/new-d2d-demand-modification-${random_string}?${params.toString()}`;
            window.location.href = newUrl;
        });
    });
}

function display_no_results_message(page) {
    const result_container = $('<div class="result-container"></div>').appendTo(page.body);
    const message = $('<div>No Door to Door data found based on the selected filter.</div>').css({
        'text-align': 'center',
        'font-weight': 'bold',
        'padding': '200px',
        'color': '#000000',
        'background-color': '#eef2ff',
        'border': '2px solid #000000',
        'border-radius': '5px'
    }).appendTo(result_container);
}