(() => {
  // ../door_to_door/door_to_door/public/js/d2d.bundle.js
  frappe.provide("door_to_door");
  door_to_door.show_confirmation_dialog = function(title, message, action_label, callback) {
    let dialog = new frappe.ui.Dialog({
      title: __(title),
      static: true,
      fields: [{
        fieldtype: "HTML",
        options: __(message)
      }],
      primary_action_label: __(action_label),
      primary_action: function() {
        callback();
        dialog.hide();
      },
      secondary_action_label: __("Close"),
      secondary_action: function() {
        dialog.hide();
      }
    });
    dialog.show();
  };
  door_to_door.save_and_call = function(frm, method, args = {}) {
    return frm.save().then(function() {
      return frm.call({
        method,
        doc: frm.doc,
        args
      });
    });
  };
  door_to_door.show_completion_dialog = function(title, message, action_label, callback) {
    let dialog = new frappe.ui.Dialog({
      title: __(title),
      static: true,
      fields: [{
        fieldtype: "HTML",
        options: __(message)
      }],
      primary_action_label: __(action_label),
      primary_action: function() {
        callback();
        dialog.hide();
      }
    });
    dialog.show();
  };
  door_to_door.set_ward_filter = function(frm, set_field = "ward", ulb_field = "ulb") {
    property_tax.set_ward_filter(frm, set_field, ulb_field);
  };
  door_to_door.set_zone_filter = function(frm, set_field = "zone", ulb_field = "ulb") {
    property_tax.set_zone_filter(frm, set_field, ulb_field);
  };
  door_to_door.set_colony_filter = function(frm, set_field = "colony", ulb_field = "ulb") {
    frm.set_query(set_field, function(doc) {
      return {
        query: "property_tax.controllers.queries.get_colony_filter",
        filters: {
          "ulb_city_code": frm.doc[ulb_field],
          "ward": frm.doc.ward
        }
      };
    });
  };
  door_to_door.validate_pincode = function(frm) {
    if (frm.doc.pin_code) {
      const mobilePattern = /^[0-9]{6}$/;
      if (!mobilePattern.test(frm.doc.pin_code)) {
        frappe.throw(__("Invalid Pincode number. Please provide a valid Pincode."));
        frm.set_value("pin_code", "");
      }
    }
  };
  door_to_door.getRedFlagFieldsAndOpenDialog = function(doctype, docname, correctionRequiredCount, page) {
    frappe.call({
      method: "door_to_door.door_to_door.page.d2d_cash_desk_search.d2d_cash_desk_search.get_red_flagged_fields",
      args: {
        "reference_doctype": doctype,
        "d2d_id_registration_number": docname,
        "ulb_city_code": page.ulb.get_value()
      },
      callback: function(response) {
        const red_flag_fields = response.message;
        if (red_flag_fields && red_flag_fields.length > 0) {
          door_to_door.openDataCorrectionDialog(`${doctype} ID`, docname, red_flag_fields, correctionRequiredCount, page);
        }
      },
      error: function(error) {
        frappe.msgprint(__("Failed to fetch red-flag fields."));
      }
    });
  };
  door_to_door.openDataCorrectionDialog = function(dialog_main_field_label, dialog_main_field_value, red_flag_fields, correctionRequiredCount, page) {
    const fieldMapping = {
      "ward": "Ward",
      "zone": "Zone",
      "property_type": "D2D Property Type",
      "usage_factor": "D2D Usage Factor",
      "rate_zone": "Rate Zone",
      "rate_type": "D2D Rate Type"
    };
    const customFieldTypes = ["applicant_name_in_english", "mobile_number"];
    const fieldsWithViewButton = ["applicant_name_in_english", "mobile_number"];
    const fields = [
      { fieldname: "id", label: __(dialog_main_field_label), fieldtype: "Data", default: dialog_main_field_value, read_only: 1, columns: 12 }
    ];
    red_flag_fields.forEach((field) => {
      const link_doctype = fieldMapping[field.field_name] || "";
      const isCustomField = customFieldTypes.includes(field.field_name);
      const uniqueIdentifier = getUniqueIdentifier(field, fieldsWithViewButton);
      fields.push(
        { fieldname: `${uniqueIdentifier}_section`, fieldtype: "Section Break" },
        { fieldname: uniqueIdentifier, label: __("Field"), fieldtype: "Data", default: field.field_name, read_only: 1 },
        { fieldname: `${uniqueIdentifier}_break`, fieldtype: "Column Break" },
        { fieldname: `${uniqueIdentifier}_current`, label: __("Current Value"), fieldtype: "Data", default: field.current_field_name_value ? field.current_field_name_value : field.current_value, read_only: 1 },
        { fieldname: `${uniqueIdentifier}_break`, fieldtype: "Column Break" },
        {
          fieldname: `${uniqueIdentifier}_new`,
          label: __("New Value"),
          fieldtype: isCustomField ? "Data" : "Link",
          options: isCustomField ? void 0 : link_doctype,
          get_query: !isCustomField && link_doctype === "D2D Property Type" ? function() {
            return {
              filters: {
                "ulb": page.ulb.get_value()
              }
            };
          } : void 0,
          onchange: function() {
            let val = this.value;
            if (field.field_name === "mobile_number") {
              if (!/^\d*$/.test(val)) {
                frappe.msgprint(__("Please enter numbers only for Mobile Number"));
                this.set_value(val.replace(/\D/g, ""));
              } else if (val.length > 10) {
                frappe.msgprint(__("Mobile Number cannot be more than 10 digits"));
                this.set_value(val.substring(0, 10));
              }
            }
            if (field.field_name === "applicant_name_in_english") {
              if (!/^[A-Za-z\s]*$/.test(val)) {
                frappe.msgprint(__("Please enter alphabets only for Applicant Name"));
                this.set_value(val.replace(/[^A-Za-z\s]/g, ""));
              }
            }
          }
        }
      );
    });
    const isGarbage = correctionRequiredCount > 0 ? 1 : 0;
    const module = dialog_main_field_label.split(" ")[0];
    const dialog = new frappe.ui.Dialog({
      title: __("Update Garbage Data"),
      static: true,
      fields,
      primary_action_label: __("Update"),
      primary_action: function() {
        let allFieldsValid = true;
        const updates = [];
        red_flag_fields.forEach((field) => {
          const uniqueIdentifier = getUniqueIdentifier(field, fieldsWithViewButton);
          const newValue = dialog.get_value(`${uniqueIdentifier}_new`);
          if (!newValue) {
            allFieldsValid = false;
            frappe.msgprint(__(`Please fill all "New Value" for "${field.field_name}" before updating.`));
            return;
          }
          updates.push({
            "ulb_city_code": field.ulb_city_code,
            "reference_doctype": field.reference_doctype,
            "d2d_id_registration_number": field.d2d_id_registration_number,
            "field_name": field.field_name,
            "old_value": field.current_value,
            "new_value": newValue,
            "d2d_child_table_number": field.d2d_child_table_number
          });
        });
        function extractDialogData(fields_dict) {
          const dialogData2 = {};
          for (const fieldname in fields_dict) {
            const field = fields_dict[fieldname];
            if (typeof field.get_value === "function") {
              dialogData2[fieldname] = field.get_value();
            } else if (field.value !== void 0) {
              dialogData2[fieldname] = field.value;
            }
          }
          return dialogData2;
        }
        const dialogData = extractDialogData(dialog.fields_dict);
        const data = {
          "updates": updates,
          "dialog_data": dialogData
        };
        if (allFieldsValid) {
          frappe.confirm(__("Are you sure you want to update these fields?"), function() {
            frappe.call({
              method: "door_to_door.door_to_door.page.d2d_cash_desk_search.d2d_cash_desk_search.update_garbage_data",
              args: { data },
              callback: function(response) {
                dialog.hide();
                if (response.message.status === "success") {
                  frappe.msgprint({
                    title: __("Success"),
                    message: __("Garbage data has been updated successfully."),
                    indicator: "green"
                  });
                  setTimeout(function() {
                    location.reload();
                  }, 2e3);
                }
              },
              error: function(error) {
                frappe.msgprint(__("Failed to update fields."));
              }
            });
          });
        }
      },
      secondary_action_label: __("Close"),
      secondary_action: function() {
        dialog.hide();
      }
    });
  };
  function getUniqueIdentifier(field, fieldsWithViewButton) {
    const d2dDetailsFields = fieldsWithViewButton.includes(field.field_name);
    return d2dDetailsFields ? `${field.d2d_child_table_number}${field.field_name}` : field.field_name;
  }
})();
//# sourceMappingURL=d2d.bundle.AEHBD7CP.js.map
