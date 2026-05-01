// Copyright (c) 2024, SRIT and contributors
// For license information, please see license.txt

// frappe.ui.form.on("D2D Connection", {
// 	refresh(frm) {

// 	},
// });


// 	refresh(frm) {
// 		frm.fields_dict.mobile_number.$wrapper.find('input').on('keypress', function (e) {
//             if (this.value.length >= 10) {
//                 e.preventDefault();
//             }
//         });
//         frm.fields_dict.aadhaar_number.$wrapper.find('input').on('keypress', function (e) {
//             if (this.value.length >= 12) {
//                 e.preventDefault();
//             }
//         });
// 		var fileLinks = document.querySelectorAll('.attached-file-link');
        
//         fileLinks.forEach(function(link) {
//             link.style.whiteSpace = 'normal'; 
//             link.style.wordWrap = 'break-word';
//         });
// 	},
//     after_save: function(frm) {
//         frappe.msgprint({
//             title: __('Door to Door ID ' + frm.doc.name),
//             indicator: 'green',
//             message: __('Has been updated successfully')
//         });
//         setTimeout(() => {
//             window.location.href = "/app/door-to-door"; 
//         }, 2000);  

//     },
    

//     is_correspondence_address_same_as_connection_address: function(frm) {
//         const address_fields = ['corresondence_house_no', 'corresondence_locality', 'corresondence_ward', 'corresondence_city', 'corresondence_zone', 'corresondence_postal_code', 'corresondence_colony','colony_name_correspondence'];
//         const connection_fields = ['house_number_in_english', 'localityin_english', 'ward', 'city', 'zone', 'postal_code', 'colony','colony_name'];

//         address_fields.forEach((field, index) => {
//             frm.set_value(field, frm.doc.is_correspondence_address_same_as_connection_address ? frm.doc[connection_fields[index]] : "");
//         });

//     },

// 	aadhaar_number: function (frm) {
// 		let aadhaar_number = frm.doc.aadhaar_number || "";

// 		// Regular expression to match only numeric values
// 		const aadhaarPattern = /^[0-9]+$/;

// 		let correctedNumber = aadhaar_number.replace(/[^0-9]/g, ''); // Remove non-numeric characters

// 		// Show the message only if corrections are made
// 		if (aadhaar_number !== correctedNumber) {
// 			frappe.model.set_value(frm.doctype, frm.docname, "aadhaar_number", correctedNumber);
// 			frappe.msgprint(__('Only numeric values are allowed for Aadhaar number.'));
// 			return; // Exit to prevent further checks
// 		}

// 		// Restrict the length to 12 digits
// 		if (aadhaar_number.length > 12) {
// 			let truncatedNumber = aadhaar_number.slice(0, 12);
// 			frappe.model.set_value(frm.doctype, frm.docname, "aadhaar_number", truncatedNumber);

// 			if (aadhaar_number !== truncatedNumber) { // Show the message only when truncation occurs
// 				frappe.msgprint(__('Aadhaar number can only be 12 digits long.'));
// 			}
// 		}
// 	},
// 	mobile_number: function (frm) {
// 		let mobile_number = frm.doc.mobile_number || "";

// 		// Regular expression to match only numeric values
// 		const aadhaarPattern = /^[0-9]+$/;

// 		let correctedNumber = mobile_number.replace(/[^0-9]/g, ''); // Remove non-numeric characters

// 		if (mobile_number !== correctedNumber) {
// 			frappe.model.set_value(frm.doctype, frm.docname, "mobile_number", correctedNumber);
// 			frappe.msgprint(__('Only numeric values are allowed for mobile number.'));
// 			return; 
// 		}

// 		if (mobile_number.length > 10) {
// 			let truncatedNumber = mobile_number.slice(0, 10);
// 			frappe.model.set_value(frm.doctype, frm.docname, "mobile_number", truncatedNumber);

// 			if (mobile_number !== truncatedNumber) { // Show the message only when truncation occurs
// 				frappe.msgprint(__('Mobile number can only be 10 digits long.'));
// 			}
// 		}
// 	},
// 	calculation_based_on: function(frm) {        
// 		frm.set_value('rate', '');
// 		frm.set_value('rate_type', '');
// 		frm.set_value('property_type', '');
// 		frm.set_value('rate_zone', '');
// 		frm.set_value('connection_type', '');
// 		frm.set_value('usage_factor', '');
// 	},
// 	rate_zone: function(frm) {
//         if (frm.doc.calculation_based_on=="Fixed Rate"){
//             if (frm.doc.mapping_date="undefined"){
//                 frm.set_value('rate', '');
//             }
//         }
//         check_and_fetch_start_dates(frm);
       
//     },
 
//     property_type: function(frm) {
//         check_and_fetch_start_dates(frm);
//         if (frm.doc.calculation_based_on=="Fixed Rate"){
//             frm.set_value('rate_zone', '');
//             if (frm.doc.mapping_date="undefined"){
//                 frm.set_value('rate', '');
//             }
//         }
// 		if (frm.doc.ulb != '0152' && frm.doc.property_type_name == 'RES') {

//             frm.set_query('usage_factor', function(doc) {
//                 return {
//                     filters: {
//                         usage_factor_test: "RESIDENTIAL",
//                         ulb: frm.doc.ulb
//                     }
//                 };
//             });
//         } else if (frm.doc.ulb != '0152' && frm.doc.property_type_name == 'COM') {
//             frm.set_query('usage_factor', function(doc) {
//                 return {
//                     filters: {
//                         usage_factor_test: ["!=", "RESIDENTIAL"],
//                         ulb: frm.doc.ulb
//                     }
//                 };
//             });
//         }
     
//         if (frm.doc.calculation_based_on=="Fixed Rate"){
//             frm.set_value('rate_zone', '');
//         }
//         if (frm.doc.ulb === '0152') {
//             frm.set_query("property_type", function() {
//                 if (frm.doc.calculation_based_on === "Quantity") {
//                     return {
//                         filters: { connection_type: "BUL" ,
//                             ulb: frm.doc.ulb
//                         },
//                         distinct: true
//                     };
                   
//                 } else if (frm.doc.calculation_based_on === "Fixed Rate") {
//                     return {
//                         filters: { connection_type: ["in", ["COM", "RES"]] ,
//                           ulb: frm.doc.ulb
//                         },
//                         distinct: true
//                     };
//                 }
//             });
//         }else{
			
//             frm.set_df_property('usage_factor', 'read_only', 0);
//             frm.set_df_property('rate_zone', 'read_only', 0);
// 			frm.set_query("property_type", function() {
//                 return {
//                     filters: { connection_type: ["in", ["COM", "RES"]],
//                       ulb: frm.doc.ulb
//                     },
//                     distinct: true
//                 };
                
//             });
//         }
//         if (frm.doc.ulb != '0152') {
//             if (frm.doc.property_type_name == 'RES') {
//                 return {
//                     filters: { bhavan_type: "RES" ,
//                         ulb: frm.doc.ulb
//                     },
//                     distinct: true
//                 };
//             }
//         }
  
//         frappe.db.get_value('D2D Property Type', frm.doc.property_type, 'connection_type')
//         .then(response => {
//             const connectionTypeText = response.message?.connection_type;

//             if (connectionTypeText) {
//                 frm.set_value('property_type_name', connectionTypeText);
//                 frm.refresh_field('property_type_name');
//             } 
//         })
//     },
// 	mapping_date: function(frm) {
     
// 		if (frm.doc.ulb === '0152' && frm.doc.calculation_based_on=="Fixed Rate") {
		   

// 			frappe.call({
// 				method: "door_to_door.door_to_door.doctype.d2d_connection.d2d_connection.indore_fixed_rate",
// 				args: {
// 					doc: frm.doc
// 				},
// 				callback: function(r) {
// 					if (r.message && r.message.length > 0) {
// 						if (frm.doc.mapping_date){
// 							frm.set_value('rate', r.message[0]['rate']);
// 						}
// 					} else {
						
// 						frappe.msgprint(__('No rates found for the selected criteria.'));
// 					}
// 				}
// 			});
// 		}
// 	},
// 	ulb: function(frm) {
//         if (frm.doc.ulb === '0152') {
//             fetch_quantity_rate_type(frm);
//         }
//     },
// 	rate_type: function(frm) {
// 		if (frm.doc.ulb === '0152' && frm.doc.calculation_based_on === 'Quantity') {
// 			frappe.call({
// 				method: "door_to_door.door_to_door.doctype.d2d_create_new_connection.d2d_create_new_connection.set_indore_rate",
// 				args: {
// 					doc: frm.doc
// 				},
// 				callback: function(r) {
// 					if (r.message && r.message.length > 0) {
// 						frm.set_value('rate', r.message[0]['rate']);
// 						frm.set_value('from_quantity', r.message[0]['from_quantity']);
// 						frm.set_value('to_quantity', r.message[0]['to_quantity']);
// 						frm.set_value('uom', r.message[0]['uom']);
// 						frm.set_value('quantity_rate_type', r.message[0]['quantity_rate_type']);
// 					} else {
						
// 					}
// 				},
// 				error: function(err) {
// 					frappe.msgprint(__('An error occurred while fetching the rate data.'));
// 					console.error(err);
// 				}
// 			});
// 		}
// 	},
	
// });

// function check_and_fetch_start_dates(frm) {
//     if (frm.doc.ulb === '0152' && frm.doc.rate_zone && frm.doc.property_type) {
      
//         fetch_start_dates(frm);
//     }
// }
// function fetch_start_dates(frm) {
//     frappe.call({
//         method: "door_to_door.door_to_door.doctype.d2d_connection.d2d_connection.get_start_dates",
//         args: {
//             doc: frm.doc
//         },
//         callback: function(r) {
//             if (r.message) {
//                 frm.set_df_property('mapping_date', 'options', r.message.map(date => ({
//                     label: date,
//                     value: date
//                 })));
//             }
//         }
//     });
// }

// function fetch_quantity_rate_type(frm) {
//     frappe.call({
//         method: "door_to_door.door_to_door.doctype.d2d_create_new_connection.d2d_create_new_connection.get_indor_rate_type",
//         args: {
//             doc: frm.doc
//         },
//         callback: function(r) {
//             if (r.message) {
//                 const rateTypes = r.message.map(item => item.rate_type);
//                 frm.set_df_property('rate_type', 'options', rateTypes);
//             } else {
//                 frappe.msgprint(__('No rate types found for the selected ULB.'));
//             }
//         }
//     });
// }
