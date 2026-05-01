const actionConfig = {
    approve: {
        title: 'Approve Document',
        successMessage: 'Your Application has been approved',
        attachmentRequired: false
    },
    return: {
        title: 'Return Document',
        successMessage: 'Your Application has been returned',
        attachmentRequired: false
    },
    reject: {
        title: 'Reject Document',
        successMessage: 'Your Application has been rejected',
        attachmentRequired: false
    }
};

frappe.ui.form.on("Action item", {

    onload: function(frm) {
        frm.disable_save();
    },

    refresh: function(frm) {
        frm.disable_save();
    
        if (!frm.doc.application_number) {
            return;
        }

        const canApprove =  frm.doc.status ===  'In Progress' || 
                            frm.doc.status ===  'Pending' || 
                           frm.doc.status === 'Approved'
        const canReturn =  frm.doc.status === 'Approved';
        const canReject =  frm.doc.status ===  'In Progress' || 
                            frm.doc.status === 'Pending' || 
                          frm.doc.status === 'Approved' 
        
        cur_frm.$wrapper
            .find('button[data-fieldname="search"]')
            .addClass("btn-primary");
        cur_frm.$wrapper
            .find('button[data-fieldname="clear"]')
            .addClass("btn-danger");
    
      
        var html_buttons = frm.get_field('action_html_buttons'); 
        if (html_buttons) {
            let buttonsHtml = '<div style="margin-top: 10px;">';

            if (canApprove) {
                buttonsHtml += `
                    <button id="approve_btn" style="margin-right: 10px; background-color: #164897; color: white; padding: 8px 30px; font-size: 16px; border-radius: 8px; border: none;">Approve</button>
                `;
            }

            if (canReturn) {
                buttonsHtml += `
                    <button id="return_btn" style="margin-right: 10px; border: 2px solid #32CD32; color: #32CD32; background-color: white; padding: 8px 30px; font-size: 16px; border-radius: 8px;">Return</button>
                `;
            }

            if (canReject) {
                buttonsHtml += `
                    <button id="reject_btn" style="border: 2px solid red; color: red; background-color: white; padding: 8px 30px; font-size: 16px; border-radius: 8px;">Reject</button>
                `;
            }

            buttonsHtml += '</div>';
            html_buttons.html(buttonsHtml);

           
            if (canApprove) $('#approve_btn').on('click', () => handleAction('approve', frm));
            if (canReturn) $('#return_btn').on('click', () => handleAction('return', frm));
            if (canReject) $('#reject_btn').on('click', () => handleAction('reject', frm));
        }

        frappe.call({
            method: "door_to_door.door_to_door.doctype.action_item.action_item.fetch_details_by_action_item_name",
            args: {
                action_item_name: frm.doc.name
            },
            callback: function(r) {
                if (r.message && r.message.success) {
                    if (!r.message.is_new_action && frm.doc.name !== r.message.doc.name) {
                        frappe.set_route('Form', 'Action item', r.message.doc.name);
                    }
                    generateTableHTML(frm);
                } else {
                    frappe.msgprint(__(r.message.message || "Error fetching details"));
                }
            }
        });
        
        frm.fields_dict.certificate_preview.$input.addClass('btn-primary');
        frm.fields_dict.certificate_preview.$wrapper
            .css('width', '100%')
            .addClass('d-flex justify-content-end');

        frm.fields_dict.certificate_preview.$input.css({
            'width': '180px',
            'height': '35.38px',
        });
    
        frm.fields_dict.certificate_e_sign.$input.addClass('btn-primary');
        frm.fields_dict.certificate_e_sign.$wrapper
            .css('width', '100%')
            .addClass('d-flex justify-content-end');

        frm.fields_dict.certificate_e_sign.$input.css({
            'width': '180px',
            'height': '35.38px',
        });
    },

    certificate_preview: function(frm){
        frappe.call({
            method: "door_to_door.door_to_door.doctype.action_item.action_item.generate_certificate_pdf",
            args: {
                d2d_id : frm.doc.d2d_connection_id,
                // noc_receipt_no : frm.doc.app_numb1,
            },
            callback: function(r) {
                if (r.message?.file_url) {
                    const link = document.createElement("a");
                    link.href = r.message.file_url;
                    link.download = "";
                    document.body.appendChild(link);
                    link.click();
                    document.body.removeChild(link);
                } else {
                    frappe.msgprint("Certificate PDF not Generated.");
                }
                window.open(r.message.file_url, "_blank");
                // frappe.set_route("/app/door-to-door");
            }
        })
    
    },

    certificate_e_sign: async function(frm){

        const result = await frappe.call({
            method: 'door_to_door.door_to_door.doctype.action_item.action_item.digi_sign_method',
            args: {
                d2d_id : frm.doc.d2d_connection_id,
                noc_receipt_no : frm.doc.app_numb1,
            },
        });
        console.log("certificate_e_sign result :", result);
        
        if (result.message) {
            const [status, esigner_url, digi_id, d2d_id, receipt_no] = result.message;
            if (status===false) {
                
            try {
                const res = await enp_integration.emudra.emudra_status_check(d2d_id, esigner_url); 
                console.log("certificate_e_sign res :", res);
                
                if (res.status === 'Completed') {
                    console.log("Inside the if condition res. status");
                    console.log("res.file_url :", res.file_url);
                    console.log("digi_id :", digi_id);
                    console.log("frm.doc.ulb :", frm.doc.ulb);
                    console.log("receipt_no :", receipt_no);
                    
                    await frappe.call({
                        method: 'door_to_door.door_to_door.doctype.action_item.action_item.update_digi_sign',
                        args: {
                            digi_id : digi_id,
                            e_sig_url: res.file_url,
                            user_info: frm.doc,
                            ulb: frm.doc.ulb,
                            receipt_no: receipt_no
                        },
                        callback: (r) => {frappe.msgprint(__(`Certificate is digitally signed for ${d2d_id}`))
                        frappe.set_route('/app/door-to-door')
                    }
                    });
                }
            } catch (err) {
                frappe.msgprint(__('Failed to fetch signature status.'));
                console.error(err);
            }
        }
        else if (status===true){
            if (esigner_url) {
                const link = document.createElement("a");
                link.href = esigner_url;
                link.download = "";
                document.body.appendChild(link);
                link.click();
                document.body.removeChild(link);
            } else {
                frappe.msgprint("Certificate PDF not Generated.");
            }
            window.open(esigner_url, "_blank");
        }
    }
}
});


function handleAction(actionType, frm) {
    const config = actionConfig[actionType];
    const button = $(`#${actionType}_btn`);
    
    button.prop('disabled', true);

    let d = new frappe.ui.Dialog({
        title: config.title,
        fields: [
            {
                label: 'Remarks',
                fieldname: 'remarks',
                fieldtype: 'Small Text',
                reqd: false
            },
            {
                label: 'Attachment',
                fieldname: 'attachment',
                fieldtype: 'Attach',
                reqd: false,
                description: 'Supported Formats: .jpg, .png, .svg, .pdf | Max File Size: 10MB'
            }
        ],
        primary_action_label: 'Submit',
        primary_action(values) {
            frappe.call({
                method: "door_to_door.door_to_door.doctype.action_item.action_item.process_noc_action",
                args: {
                    action_type: actionType,
                    noc_application_id: frm.doc.application_number,
                    remarks: values.remarks || '',
                    attachment: values.attachment || ''
                },
                freeze: true,
                callback: function(response) {
                    if (response.message && response.message.success) {
                        frappe.msgprint(__(config.successMessage));
                        if (response.message.new_state) {
                            frm.set_value('status', response.message.new_state);
                            frm.refresh_field('status');
                        }
                        // Refresh the history table after successful action
                        generateTableHTML(frm);
                        setTimeout(() => {
                            window.location.href = '/app/door-to-door';
                        }, 2000);
                    } else {
                        frappe.msgprint(__(`${actionType} failed: ${response.message.message}`));
                    }
                }
            }).always(() => {
                button.prop('disabled', false);
            });

            d.hide();
        }
    });

    d.show();
}
// Function to generate the HTML table
function generateTableHTML(frm) {
    function formatTime(dateTimeStr) {
        if (!dateTimeStr) return '';
        const date = new Date(dateTimeStr);
        return date.toLocaleTimeString('en-GB', { 
            hour: '2-digit', 
            minute: '2-digit', 
            second: '2-digit' 
        });
    }

    function formatDate(dateTimeStr) {
        if (!dateTimeStr) return '';
        const date = new Date(dateTimeStr);
        return date.toLocaleDateString('en-GB'); // DD/MM/YYYY format
    }

    function getStatusColor(status) {
        const statusColors = {
            'Completed': '#28a745',
            'Rejected': '#dc3545',
            'Returned': '#ffc107',
            'Pending': '#17a2b8',
            'Approved': '#007bff'
        };
        return statusColors[status] || '#6c757d';
    }

    let html = `
        <div class="table-responsive" style="box-shadow: 0 0 20px rgba(0, 0, 0, 0.1); border-radius: 8px; overflow: hidden; margin: 20px 0;">
            <table class="table table-bordered table-hover">
                <thead>
                    <tr style="background-color: #eef2ff; color: #164897;">
                        <th style="padding: 12px 15px; text-align: left; font-weight: 500;">User</th>
                        <th style="padding: 12px 15px; text-align: left; font-weight: 500;">Remark</th>
                        <th style="padding: 12px 15px; text-align: left; font-weight: 500;">Date</th>
                        <th style="padding: 12px 15px; text-align: left; font-weight: 500;">Time</th>
                        <th style="padding: 12px 15px; text-align: left; font-weight: 500;">Status</th>
                        <th style="padding: 12px 15px; text-align: left; font-weight: 500;">Attachment</th>
                    </tr>
                </thead>
                <tbody>`;

    frappe.call({
        method: "door_to_door.door_to_door.doctype.action_item.action_item.get_action_history",
        args: {
            application_number: frm.doc.application_number
        },
        callback: function(r) {
            if (r.message) {
                r.message.forEach(action => {
                    html += `
                        <tr style="border-bottom: 1px solid #ddd;">
                            <td style="padding: 12px 15px;">${action.owner || ''}</td>
                            <td style="padding: 12px 15px;">${action.remark || ''}</td>
                            <td style="padding: 12px 15px;">${formatDate(action.creation)}</td>
                            <td style="padding: 12px 15px;">${formatTime(action.creation)}</td>
                            <td style="padding: 12px 15px;">
                                <span style="
                                    padding: 4px 8px;
                                    border-radius: 4px;
                                    font-size: 12px;
                                    background-color: ${getStatusColor(action.status)};
                                    color: white;">
                                    ${action.status || ''}
                                </span>
                            </td>
                            <td style="padding: 12px 15px;">
                                ${action.attachment ? 
                                    `<a href="${action.attachment}" target="_blank" style="color: #164897; text-decoration: none; font-weight: 500;">
                                        <i class="fa fa-file-o" style="margin-right: 5px;"></i>View
                                    </a>` : ''}
                            </td>
                        </tr>`;
                });
            }
            
            html += `</tbody></table></div>`;

            let workflow_history = frm.get_field('workflow_history_html');
            if (workflow_history) {
                workflow_history.html(html);
            }
        }
    });
}
     