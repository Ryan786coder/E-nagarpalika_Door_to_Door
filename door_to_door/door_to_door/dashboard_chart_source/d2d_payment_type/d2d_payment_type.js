frappe.dashboards.chart_sources["D2D Payment Type"] = {
    method: "door_to_door.door_to_door.dashboard_chart_source.d2d_payment_type.d2d_payment_type.get",
    filters: [
        {
            fieldname: "user",
            label: __("User"),
            fieldtype: "Link",
            options: "User",
            default: frappe.defaults.get_user_default("user")
        }
    ]
};
