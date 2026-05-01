// Copyright (c) 2026, SRIT India Pvt Ltd and contributors
// For license information, please see license.txt

frappe.ui.form.on("D2D Credit Update Tool", {
 	refresh(frm) {
        frm.disable_save();
		frm.fields_dict.update_cashdesk.$input.addClass('btn-primary');
 	},
    update_cashdesk(frm) {
        update_total_payable_amount(frm);
    },
   
 });

 function update_total_payable_amount(frm) {
    sewerage_connection.show_confirmation_dialog(
		'COnfirm',
		__('Are you sure you want to update total payable amount? This action cannot be undone.'),
		'Update',
		() => {
			sewerage_connection.save_and_call(frm, "update_total_payable").then(function (r) {
				if (r.message) {
					sewerage_connection.show_completion_dialog(
						'Success',
						__('Updation has been queued'),
						'Ok'
					);
				}
			}).catch(function () {
				frappe.msgprint(__('Error saving document. Please try again.'));
			});
		}
	);
 }

 