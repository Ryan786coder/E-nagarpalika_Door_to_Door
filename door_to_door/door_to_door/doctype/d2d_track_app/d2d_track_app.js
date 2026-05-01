frappe.ui.form.on("D2D Track App", {
    refresh(frm) {
        // Disable the save button
        frm.disable_save(); 
        frm.set_df_property('details_of_applicant', 'cannot_add_rows', true);
        frm.set_df_property('details_of_applicant', 'cannot_delete_rows', true);
        $('button:contains("Save & Next")').remove();
    },

    onload(frm) {
        $('button:contains("Save & Next")').remove();
        if (frm.doc.application_number) {
           
            frm.call({
                method: "door_to_door.door_to_door.doctype.d2d_track_app.d2d_track_app.fetch_details_by_application_number",
                args: {
                    application_number: frm.doc.application_number
                },
                callback: function(r) {
                    if (r.message) {
                        const { connection_details, action_details } = r.message;

                        // Set connection details
                        if (connection_details) {
                            frm.set_value('ulb', connection_details.address_details.ulb);
                            frm.set_value('property_type', connection_details.property_type);
                            frm.set_value('rate_zone', connection_details.rate_zone_name);
                            frm.set_value('usage_factor', connection_details.usage_factor);
                            frm.set_value('ulb_name', connection_details.address_details.ulb);
                           
                        }

                        // Set applicant details
                        if (connection_details.details_of_applicant) {
                            const applicantDetails = connection_details.details_of_applicant;
                            const childTable = frm.add_child('details_of_applicant');
                            frappe.model.set_value(childTable.doctype, childTable.name, 'owner_name', applicantDetails.owner_name);
                            frappe.model.set_value(childTable.doctype, childTable.name, 'email', applicantDetails.email);
                            frappe.model.set_value(childTable.doctype, childTable.name, 'mobile', applicantDetails.mobile);
                            frappe.model.set_value(childTable.doctype, childTable.name, 'samagra_id', applicantDetails.samagra_id);
                            frappe.model.set_value(childTable.doctype, childTable.name, 'aadhar_no', applicantDetails.aadhar_no);
                            frappe.model.set_value(childTable.doctype, childTable.name, 'property_id', applicantDetails.property_id);
                            frappe.model.set_value(childTable.doctype, childTable.name, 'father_name', applicantDetails.father_name);
                            frappe.model.set_value(childTable.doctype, childTable.name, 'old_id', connection_details.old_door_to_door_id);
                            // Add more fields as needed
                            frm.refresh_field('details_of_applicant');
                        }

                        if (connection_details.address_details) {
                            frm.set_value('con_house_number', connection_details.address_details.connection_address.house_number);
                            frm.set_value('zone', connection_details.address_details.connection_address.zone);
                            frm.set_value('ward', connection_details.address_details.connection_address.ward);
                            frm.set_value('colony', connection_details.address_details.connection_address.colony); 
                            frm.set_value('locality', connection_details.address_details.connection_address.locality);
                            frm.set_value('city', connection_details.address_details.connection_address.city);
                            frm.set_value('postal_code', connection_details.address_details.connection_address.postal_code);
                            frm.set_value('track_house_number', connection_details.address_details.correspondence_address.c_house_number);
                            frm.set_value('track_zone', connection_details.address_details.correspondence_address.c_zone);
                            frm.set_value('track_ward', connection_details.address_details.correspondence_address.c_ward);
                            frm.set_value('track_colony', connection_details.address_details.correspondence_address.c_colony);
                            frm.set_value('track_locality', connection_details.address_details.correspondence_address.c_locality);
                            frm.set_value('track_city', connection_details.address_details.correspondence_address.c_city);
                            frm.set_value('track_postal_code', connection_details.address_details.correspondence_address.c_postal_code);

                        }

                        if (action_details && action_details.length > 0) {
                            frm.set_value('applied_by', action_details[0].applied_by);
                            // Generate HTML table from action details
                            let html = generateTableHTML(action_details);
                            let workflow_history = frm.get_field('workflow_history_html');
                            if (workflow_history) {
                                workflow_history.html(html);
                            }
                        }

                        
                    }
                }
            });
        }

           // remove the "Save & Next" button after the form is fully rendered
            $('button:contains("Save & Next")').remove();

    }
});

// Function to generate the HTML table
function generateTableHTML(actionDetails) {
    let html = `
        <div class="table-responsive" style="box-shadow: 0 0 20px rgba(0, 0, 0, 0.1); border-radius: 8px; overflow: hidden; margin: 20px 0;">
            <table class="table table-bordered table-hover">
                <thead>
                    <tr style="background-color: #eef2ff; color: #164897;">
                        <th style="padding: 12px 15px; text-align: left; font-weight: 500;">User ID / Name</th>
                        <th style="padding: 12px 15px; text-align: left; font-weight: 500;">Remark</th>
                        <th style="padding: 12px 15px; text-align: left; font-weight: 500;">Date</th>
                        <th style="padding: 12px 15px; text-align: left; font-weight: 500;">Time</th>
                        <th style="padding: 12px 15px; text-align: left; font-weight: 500;">Status</th>
                        <th style="padding: 12px 15px; text-align: left; font-weight: 500;">Display Attachment</th>
                    </tr>
                </thead>
                <tbody>
    `;

    actionDetails.forEach(detail => {
        const statusColor = getStatusColor(detail.status);
        html += `
            <tr style="border-bottom: 1px solid #ddd;">
                <td style="padding: 12px 15px;">${detail.user || ''}</td>
                <td style="padding: 12px 15px;">${detail.remark || ''}</td>
                <td style="padding: 12px 15px;">${formatDate(detail.date) || ''}</td>
                <td style="padding: 12px 15px;">${formatTime(detail.date) || ''}</td>
                <td style="padding: 12px 15px;">
                    <span style="
                        padding: 4px 8px;
                        border-radius: 4px;
                        font-size: 12px;
                        background-color: ${statusColor};
                        color: white;">
                        ${detail.status || ''}
                    </span>
                </td>
                <td style="padding: 12px 15px;">
                    ${detail.attachment ? 
                        `<a href="${detail.attachment}" target="_blank" style="color: #164897; text-decoration: none; font-weight: 500;">
                            <i class="fa fa-file-o" style="margin-right: 5px;"></i>View
                        </a>` : 'None'}
                </td>
            </tr>
        `;
    });

    html += `
                </tbody>
            </table>
        </div>
    `;

    return html;
}

// Function to get status color
function getStatusColor(status) {
    const statusColors = {
        'Approved': '#28a745',
        'Rejected': '#dc3545',
        'Returned': '#ffc107',
        'Pending': '#17a2b8',
        'Approved': '#007bff'
    };
    return statusColors[status] || '#6c757d';
}

// Helper functions to format date and time
function formatDate(dateStr) {
    if (!dateStr) return '';
    const date = new Date(dateStr);
    return date.toLocaleDateString('en-GB');  //  DD-MM-YYYY
}

function formatTime(dateStr) {
    if (!dateStr) return '';
    const date = new Date(dateStr);
    return date.toLocaleTimeString('en-GB', { hour: '2-digit', minute: '2-digit', second: '2-digit' });  // This will show HH:MM:SS
}