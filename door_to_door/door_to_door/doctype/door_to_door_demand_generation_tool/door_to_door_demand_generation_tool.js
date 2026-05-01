// Copyright (c) 2025, SRIT India Pvt Ltd and contributors
// For license information, please see license.txt

frappe.ui.form.on("Door To Door Demand Generation Tool", {
    refresh(frm) {
        frm.disable_save()
        frm.fields_dict.start_renewal.$input.addClass('btn-primary btn-md px-5').removeClass("btn-xs btn-default");
        frm.fields_dict.back.$input.addClass('btn btn-outline-danger border border-danger clear-btn btn-md px-5 mr-2').removeClass("btn-xs btn-default");
    },
    create_job(frm) {
        if (frm.doc.create_job == 1) {
            frm.set_value('indore_bulk', 0);
            frm.set_value('specific_demands', 0);
        }
    },
    specific_demands(frm) {
        if (frm.doc.specific_demands == 1) {
            frm.set_value('create_job', 0);
        }
    },
    indore_bulk(frm) {
        if (frm.doc.indore_bulk == 1) {
            frm.set_value('create_job', 0);
        }
    },

    start_renewal: function (frm) {

        trade_license.show_confirmation_dialog(
            __('Confirm Demand'),
            __(`Do you want to Create Demand on ULB ${frm.doc.ulb}`),
            __('Confirm'),
            () => {
                trade_license.save_and_call(frm, "d2d_demand_generate").then(function (r) {
                    if (r.message) {
                        trade_license.show_completion_dialog(
                            __('Notification'),
                            __('Demand Generation initiated in background. Will be completed soon.'),
                            __('Ok'),
                            () => frappe.set_route('/app/door-to-door')
                        );
                    }
                }
                );
            },
        )
    }
});