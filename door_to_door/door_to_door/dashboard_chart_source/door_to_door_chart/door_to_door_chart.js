frappe.dashboards.chart_sources["Door to Door Chart"] = {
    method: "door_to_door.door_to_door.dashboard_chart_source.door_to_door_chart.door_to_door_chart.get",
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
