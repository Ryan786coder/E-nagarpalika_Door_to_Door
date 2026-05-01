// d2d_ulb_demand_collection_summary.js

frappe.ui.form.on('D2D ULB Demand Collection Summary', {
    refresh: function(frm) {
        // Add custom buttons based on document status
        if (frm.doc.docstatus === 0) {
            
            // Generate button for new documents
            if (frm.is_new()) {
                frm.add_custom_button(__('Generate Summary'), function() {
                    generate_summary_data(frm);
                }).css({'background-color': '#28a745', 'color': 'white', 'font-weight': 'bold'});
            }
            
            // Regenerate button for existing documents
            if (!frm.is_new() && frm.doc.name) {
                frm.add_custom_button(__('Regenerate Data'), function() {
                    regenerate_summary_data(frm);
                }).css({'background-color': '#ffc107', 'color': 'black'});
            }
        }
        
        // Export and Print buttons (available for all saved documents)
        if (frm.doc.ward_wise_summary && frm.doc.ward_wise_summary.length > 0) {
            frm.add_custom_button(__('Export Ward Report'), function() {
                export_ward_report(frm);
            }, __('Reports'));
            
            frm.add_custom_button(__('View Ward Details'), function() {
                view_ward_details(frm);
            }, __('Reports'));
            
            frm.add_custom_button(__('Print Summary'), function() {
                print_summary(frm);
            }, __('Reports'));
        }
        
        // Add refresh indicator based on status
        if (frm.doc.status === 'Generated') {
            frm.dashboard.add_indicator(__('Generated on {0}', [frappe.datetime.str_to_user(frm.doc.generation_date)]), 'blue');
        }
        
        // Show collection efficiency indicator
        if (frm.doc.collection_efficiency) {
            let color = frm.doc.collection_efficiency >= 80 ? 'green' : 
                       frm.doc.collection_efficiency >= 60 ? 'orange' : 'red';
            frm.dashboard.add_indicator(__('Collection Efficiency: {0}%', [frm.doc.collection_efficiency.toFixed(2)]), color);
        }
    },
    
    ulb: function(frm) {
        // Fetch and set ULB name when ULB is selected
        if (frm.doc.ulb) {
            frappe.db.get_value('ULB', frm.doc.ulb, 'ulb_name', (r) => {
                if (r && r.ulb_name) {
                    frm.set_value('ulb_name', r.ulb_name);
                }
            });
        } else {
            frm.set_value('ulb_name', '');
        }
    },
    
    assessment_year: function(frm) {
        // Clear ward data when assessment year changes
        if (frm.doc.ward_wise_summary && frm.doc.ward_wise_summary.length > 0) {
            frappe.confirm(
                __('Changing Assessment Year will clear existing ward data. Continue?'),
                function() {
                    frm.clear_table('ward_wise_summary');
                    frm.refresh_field('ward_wise_summary');
                },
                function() {
                    // Revert to previous value - This is tricky in client script
                    frappe.msgprint(__('Please regenerate the summary with new assessment year'));
                }
            );
        }
    }
});

// Child table script
frappe.ui.form.on('Ward Wise Summary', {
    ward_wise_summary_add: function(frm, cdt, cdn) {
        // When a new row is added to child table
        let row = locals[cdt][cdn];
        // You can set default values here if needed
    },
    
    ward: function(frm, cdt, cdn) {
        // Fetch ward name when ward is selected
        let row = locals[cdt][cdn];
        if (row.ward) {
            frappe.db.get_value('Ward', row.ward, 'ward_name', (r) => {
                if (r && r.ward_name) {
                    frappe.model.set_value(cdt, cdn, 'ward_name', r.ward_name);
                }
            });
        }
    }
});

function generate_summary_data(frm) {
    // Validate required fields
    if (!frm.doc.ulb || !frm.doc.assessment_year) {
        frappe.msgprint({
            title: __('Missing Information'),
            message: __('Please select ULB and Assessment Year before generating summary'),
            indicator: 'red'
        });
        return;
    }
    
    frappe.confirm(
        __('This will generate summary for {0} - {1}. Continue?', [frm.doc.ulb_name || frm.doc.ulb, frm.doc.assessment_year]),
        function() {
            // Show progress dialog
            let progress_dialog = new frappe.ui.Dialog({
                title: __('Generating Summary'),
                fields: [{
                    fieldtype: 'HTML',
                    fieldname: 'progress_html'
                }]
            });
            
            progress_dialog.fields_dict.progress_html.$wrapper.html(`
                <div class="progress">
                    <div class="progress-bar progress-bar-striped progress-bar-animated" 
                         role="progressbar" 
                         style="width: 0%" 
                         id="generation-progress">0%</div>
                </div>
                <p class="text-center mt-3" id="progress-message">Initializing...</p>
            `);
            
            progress_dialog.show();
            
            // Listen to progress updates
            frappe.realtime.on('progress', function(data) {
                $('#generation-progress').css('width', data.progress + '%');
                $('#generation-progress').text(data.progress + '%');
                $('#progress-message').text(data.message);
            });
            
            frappe.call({
                method: 'door_to_door.door_to_door.doctype.d2d_ulb_demand_collection_summary.d2d_ulb_demand_collection_summary.generate_summary',
                args: {
                    ulb: frm.doc.ulb,
                    assessment_year: frm.doc.assessment_year
                },
                freeze: false,
                callback: function(r) {
                    progress_dialog.hide();
                    frappe.realtime.off('progress');
                    
                    if (r.message) {
                        frappe.show_alert({
                            message: __('Summary Generated Successfully'),
                            indicator: 'green'
                        }, 5);
                        
                        // Navigate to the generated document
                        frappe.set_route('Form', 'D2D ULB Demand Collection Summary', r.message);
                    }
                },
                error: function(r) {
                    progress_dialog.hide();
                    frappe.realtime.off('progress');
                    frappe.msgprint({
                        title: __('Error'),
                        message: __('Failed to generate summary. Please check the error log.'),
                        indicator: 'red'
                    });
                }
            });
        }
    );
}

function regenerate_summary_data(frm) {
    frappe.confirm(
        __('This will regenerate all data for this summary. Any manual changes will be lost. Continue?'),
        function() {
            // Show progress dialog
            let progress_dialog = new frappe.ui.Dialog({
                title: __('Regenerating Summary'),
                fields: [{
                    fieldtype: 'HTML',
                    fieldname: 'progress_html'
                }]
            });
            
            progress_dialog.fields_dict.progress_html.$wrapper.html(`
                <div class="progress">
                    <div class="progress-bar progress-bar-striped progress-bar-animated bg-warning" 
                         role="progressbar" 
                         style="width: 0%" 
                         id="regeneration-progress">0%</div>
                </div>
                <p class="text-center mt-3" id="progress-message">Initializing...</p>
            `);
            
            progress_dialog.show();
            
            // Listen to progress updates
            frappe.realtime.on('progress', function(data) {
                $('#regeneration-progress').css('width', data.progress + '%');
                $('#regeneration-progress').text(data.progress + '%');
                $('#progress-message').text(data.message);
            });
            
            frappe.call({
                method: 'door_to_door.door_to_door.doctype.d2d_ulb_demand_collection_summary.d2d_ulb_demand_collection_summary.regenerate_summary',
                args: {
                    name: frm.doc.name
                },
                freeze: false,
                callback: function(r) {
                    progress_dialog.hide();
                    frappe.realtime.off('progress');
                    
                    frm.reload_doc();
                    frappe.show_alert({
                        message: __('Summary Regenerated Successfully'),
                        indicator: 'green'
                    }, 5);
                },
                error: function(r) {
                    progress_dialog.hide();
                    frappe.realtime.off('progress');
                }
            });
        }
    );
}

function export_ward_report(frm) {
    // Export ward-wise data to Excel
    frappe.call({
        method: 'door_to_door.door_to_door.doctype.d2d_ulb_demand_collection_summary.d2d_ulb_demand_collection_summary.get_ward_details',
        args: {
            name: frm.doc.name
        },
        callback: function(r) {
            if (r.message) {
                // Create CSV content
                let csv_content = 'Ward,Ward Name,Total Consumers,Active Consumers,Defaulters,Total Demand,Current Demand,Arrear Demand,Total Collection,Current Collection,Arrear Collection,Total Outstanding,Current Outstanding,Arrear Outstanding,Collection Efficiency\n';
                
                r.message.forEach(function(ward) {
                    csv_content += `"${ward.ward}","${ward.ward_name}",${ward.total_consumers},${ward.active_consumers},${ward.defaulter_consumers},${ward.total_demand},${ward.current_demand},${ward.arrear_demand},${ward.total_collection},${ward.current_collection},${ward.arrear_collection},${ward.total_outstanding},${ward.current_outstanding},${ward.arrear_outstanding},${ward.collection_efficiency}\n`;
                });
                
                // Download CSV
                let blob = new Blob([csv_content], { type: 'text/csv' });
                let url = window.URL.createObjectURL(blob);
                let a = document.createElement('a');
                a.href = url;
                a.download = `Ward_Report_${frm.doc.ulb}_${frm.doc.assessment_year}.csv`;
                a.click();
                
                frappe.show_alert({
                    message: __('Ward report exported successfully'),
                    indicator: 'green'
                });
            }
        }
    });
}

function view_ward_details(frm) {
    // Show ward details in a dialog
    let ward_dialog = new frappe.ui.Dialog({
        title: __('Ward-wise Details'),
        size: 'extra-large',
        fields: [{
            fieldtype: 'HTML',
            fieldname: 'ward_html'
        }]
    });
    
    // Build HTML table
    let html = '<table class="table table-bordered table-hover"><thead><tr>';
    html += '<th>Ward</th><th>Ward Name</th><th>Consumers</th><th>Defaulters</th>';
    html += '<th>Total Demand</th><th>Total Collection</th><th>Outstanding</th><th>Efficiency %</th>';
    html += '</tr></thead><tbody>';
    
    frm.doc.ward_wise_summary.forEach(function(ward) {
        html += '<tr>';
        html += `<td>${ward.ward}</td>`;
        html += `<td>${ward.ward_name}</td>`;
        html += `<td>${ward.total_consumers}</td>`;
        html += `<td>${ward.defaulter_consumers}</td>`;
        html += `<td>${format_currency(ward.total_demand)}</td>`;
        html += `<td>${format_currency(ward.total_collection)}</td>`;
        html += `<td>${format_currency(ward.total_outstanding)}</td>`;
        html += `<td>${ward.collection_efficiency.toFixed(2)}%</td>`;
        html += '</tr>';
    });
    
    html += '</tbody></table>';
    
    ward_dialog.fields_dict.ward_html.$wrapper.html(html);
    ward_dialog.show();
}

function print_summary(frm) {
    // Print the summary
    frappe.set_route('print', frm.doctype, frm.doc.name);
}