frappe.provide('frappe.d2d_commonFilters');

frappe.d2d_commonFilters = {
	set_default_ulb_based_on_user_permission(page) {
		if(frappe.session.user != "Administrator") {
            frappe.call({
                method: 'frappe.client.get_value',
                args: {
                    'doctype': 'User Permission',
                    'filters': {'user': frappe.session.user, 'allow': "ULB"},
                    'fieldname': ['for_value']
                },
                callback: function(r) {
                    if (!r.exc) {
                        // Set the value of the field
                        if (page["ulb"]) {
                            page["ulb"].set_value(r.message.for_value);
                            page["ulb"].$input.prop("disabled", true);
                        }else{
                            page["ulb"].set_value(r.message.for_value);
                            page["ulb"].$input.prop("disabled", true);
                        }
                       
                    }
                }
            });
        }
	},
}

frappe.provide('common_filters');
common_filters.attachment = function (frm) {
    if (frm.__file_validation_in_progress) return;
    frm.__file_validation_in_progress = true;

    frappe.call({
        method: "frappe.client.get",
        args: {
            doctype: "File",
            filters: { file_url: frm.doc.attachment }
        },
        callback: function (r) {
            if (r.message && r.message.file_size) {
                let file_size = r.message.file_size;
                let max_size = 10 * 1024 * 1024; // 10 MB in bytes
                if (file_size > max_size) {
                    frappe.msgprint({
                        title: __("File Too Large"),
                        message: __("The file exceeds the 10 MB size limit. Please upload a smaller file."),
                        indicator: "red",
                    });
                    frm.set_value("attachment", null);
                }
            }
            frm.__file_validation_in_progress = false;
        },
        error: function(err) {
            console.error("Error fetching file details:", err);
            frappe.msgprint(__('Failed to validate the attached document.'));
            frm.__file_validation_in_progress = false;
        }
    });
};
