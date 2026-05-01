// Copyright (c) 2025, SRIT India Pvt Ltd and contributors
// For license information, please see license.txt

frappe.ui.form.on("D2D Freeze", {
    refresh(frm) {
        frm.page.set_title("Freeze/Unfreeze Connection")
        frm.disable_save()
        frm.fields_dict.freeze_id.$input.addClass('btn-primary btn-md px-5').removeClass("btn-xs btn-default");
        frm.fields_dict.unfreeze_id.$input.addClass('btn-primary btn-md px-5').removeClass("btn-xs btn-default");
        frm.fields_dict.back.$input.addClass('btn btn-outline-danger border border-danger clear-btn btn-md px-5 mr-2').removeClass("btn-xs btn-default");
    },

    door_to_door_id(frm) {
        
        if(!frm.doc.door_to_door_id || !frm.doc.__islocal){
            return
        }
        frappe.call({
            method: "set_connection_value",
            doc: frm.doc,
            freeze: true,
            freeze_message: __("Fetching d2d connection data..."),
            callback: function (r) {
                frm.refresh_fields()
            }
        })
    },

    freeze_id: function (frm) {
        FreezeOrUnfreeze(frm)
    },

    unfreeze_id: function (frm) {
        FreezeOrUnfreeze(frm)
    },

    back: function (frm) {
        frappe.set_route('/app/d2d-freeze-connection')
    }
});


function FreezeOrUnfreeze(frm) {
    let nextStatus = (frm.doc.action_type === "Freeze") ? "Unfreeze" : "Freeze";

    door_to_door.show_confirmation_dialog(
        `Confirm ${nextStatus}`,
        `Do you want to ${nextStatus} Connection`,
        "Confirm",
        () => {
            door_to_door.save_and_call(frm, "save_connection").then(function (r) {
                
                frappe.call({
                    method: "freeze_unfreeze_sms",
                    doc: frm.doc,
                    freeze: true,
                    freeze_message: __("Fetching d2d connection data..."),
                    callback: function (r) {
                        frm.refresh_fields()
                    }
                })

                if (r.message) {
                    door_to_door.show_completion_dialog(
                        'Success',
                        __(`
                                <p> Your connection ${nextStatus} successfully. You’re good to go!</p>
                            `),
                        'Ok',
                        () => frappe.set_route('/app/d2d-freeze-connection')
                    );
                }
            }).catch(function () {
                frappe.msgprint(__('Error saving document. Please try again.'));
            });
        }
    );
}