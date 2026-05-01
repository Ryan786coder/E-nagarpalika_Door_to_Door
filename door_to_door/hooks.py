app_name = "door_to_door"
app_title = "Door To Door"
app_publisher = "SRIT India Pvt Ltd"
app_description = "Door To Door"
app_email = "info@sritindia.com"
app_license = "mit"
# required_apps = []

# Includes in <head>
# ------------------

# include js, css files in header of desk.html
# app_include_css = "/assets/door_to_door/css/door_to_door.css"
# app_include_js = "/assets/door_to_door/js/door_to_door.js"
app_include_js = ["d2d.bundle.js"]

# include js, css files in header of web template
# web_include_css = "/assets/door_to_door/css/door_to_door.css"
# web_include_js = "/assets/door_to_door/js/door_to_door.js"

# include custom scss in every website theme (without file extension ".scss")
# website_theme_scss = "door_to_door/public/scss/website"

# include js, css files in header of web form
# webform_include_js = {"doctype": "public/js/doctype.js"}
# webform_include_css = {"doctype": "public/css/doctype.css"}

# include js in page
# page_js = {"page" : "public/js/file.js"}

# include js in doctype views
# doctype_js = {"doctype" : "public/js/doctype.js"}
# doctype_list_js = {"doctype" : "public/js/doctype_list.js"}
# doctype_tree_js = {"doctype" : "public/js/doctype_tree.js"}
# doctype_calendar_js = {"doctype" : "public/js/doctype_calendar.js"}

# Svg Icons
# ------------------
# include app icons in desk
# app_include_icons = "door_to_door/public/icons.svg"

# Home Pages
# ----------

# application home page (will override Website Settings)
# home_page = "login"

# website user home page (by Role)
# role_home_page = {
# 	"Role": "home_page"
# }

# Generators
# ----------

# automatically create page for each record of this doctype
# website_generators = ["Web Page"]

# Jinja
# ----------

# add methods and filters to jinja environment
# jinja = {
# 	"methods": "door_to_door.utils.jinja_methods",
# 	"filters": "door_to_door.utils.jinja_filters"
# }

# Installation
# ------------

# before_install = "door_to_door.install.before_install"
# after_install = "door_to_door.install.after_install"

# Uninstallation
# ------------

# before_uninstall = "door_to_door.uninstall.before_uninstall"
# after_uninstall = "door_to_door.uninstall.after_uninstall"

# Integration Setup
# ------------------
# To set up dependencies/integrations with other apps
# Name of the app being installed is passed as an argument

# before_app_install = "door_to_door.utils.before_app_install"
# after_app_install = "door_to_door.utils.after_app_install"

# Integration Cleanup
# -------------------
# To clean up dependencies/integrations with other apps
# Name of the app being uninstalled is passed as an argument

# before_app_uninstall = "door_to_door.utils.before_app_uninstall"
# after_app_uninstall = "door_to_door.utils.after_app_uninstall"

# Desk Notifications
# ------------------
# See frappe.core.notifications.get_notification_config

# notification_config = "door_to_door.notifications.get_notification_config"

# Permissions
# -----------
# Permissions evaluated in scripted ways
permission_query_conditions = {
	"D2D Create New Connection": "door_to_door.controllers.permission_queries.get_permission_query_conditions",
    "D2D Connection": "door_to_door.controllers.permission_queries.get_permission_query_conditions",
    "Cash Desk": "door_to_door.controllers.permission_queries.get_bulk_permission_query_conditions_cashdesk",
    "D2D Credit Master": "door_to_door.controllers.permission_queries.get_bulk_permission_query_conditions_credit_master",
    "D2D Demand Master": "door_to_door.controllers.permission_queries.get_bulk_permission_query_conditions_demand_master",
    "D2D Demand Modification": "door_to_door.controllers.permission_queries.get_bulk_permission_query_conditions_demand_modification",
}
# permission_query_conditions = {
# 	"Event": "frappe.desk.doctype.event.event.get_permission_query_conditions",
# }
#
# has_permission = {
# 	"Event": "frappe.desk.doctype.event.event.has_permission",
# }

# DocType Class
# ---------------
# Override standard doctype classes

# override_doctype_class = {
# 	"ToDo": "custom_app.overrides.CustomToDo"
# }

# Document Events
# ---------------
# Hook on document methods and events

# doc_events = {
# 	"*": {
# 		"on_update": "method",
# 		"on_cancel": "method",
# 		"on_trash": "method"
# 	}
# }

# Scheduled Tasks
# ---------------

# scheduler_events = {
# 	"all": [
# 		"door_to_door.tasks.all"
# 	],
# 	"daily": [
# 		"door_to_door.tasks.daily"
# 	],
# 	"hourly": [
# 		"door_to_door.tasks.hourly"
# 	],
# 	"weekly": [
# 		"door_to_door.tasks.weekly"
# 	],
# 	"monthly": [
# 		"door_to_door.tasks.monthly"
# 	],
# }

# Testing
# -------

# before_tests = "door_to_door.install.before_tests"

# Overriding Methods
# ------------------------------
#
# override_whitelisted_methods = {
# 	"frappe.desk.doctype.event.event.get_events": "door_to_door.event.get_events"
# }
#
# each overriding function accepts a `data` argument;
# generated from the base implementation of the doctype dashboard,
# along with any modifications made in other Frappe apps
# override_doctype_dashboards = {
# 	"Task": "door_to_door.task.get_dashboard_data"
# }

# exempt linked doctypes from being automatically cancelled
#
# auto_cancel_exempted_doctypes = ["Auto Repeat"]

# Ignore links to specified DocTypes when deleting documents
# -----------------------------------------------------------

# ignore_links_on_delete = ["Communication", "ToDo"]

# Request Events
# ----------------
# before_request = ["door_to_door.utils.before_request"]
# after_request = ["door_to_door.utils.after_request"]

# Job Events
# ----------
# before_job = ["door_to_door.utils.before_job"]
# after_job = ["door_to_door.utils.after_job"]

# User Data Protection
# --------------------

# user_data_fields = [
# 	{
# 		"doctype": "{doctype_1}",
# 		"filter_by": "{filter_by}",
# 		"redact_fields": ["{field_1}", "{field_2}"],
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_2}",
# 		"filter_by": "{filter_by}",
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_3}",
# 		"strict": False,
# 	},
# 	{
# 		"doctype": "{doctype_4}"
# 	}
# ]

# Authentication and authorization
# --------------------------------

# auth_hooks = [
# 	"door_to_door.auth.validate"
# ]

# Automatically update python controller files with type annotations for this app.
# export_python_type_annotations = True

# default_log_clearing_doctypes = {
# 	"Logging DocType Name": 30  # days to retain logs
# }

fixtures = [
    {
        "dt": "Role",
        "filters": {
            "name": ["in", ["D2D Clerk", "D2D HOD", "D2D CMO","D2D Bulk User"]]
        },
    },
    {
        "dt": "Workflow",
        "filters": {
            "name": ["in", ["D2D NOC"]]
        },
    },
    {
        "dt": "Workflow State",
        "filters": {
            "name": ["in", ["In Progress", "Approved", "Rejected", "Completed", "Pending"]]
        },
    },
    {
        "dt": "Workflow Action Master",
        "filters": {
            "name": ["in", ["Approve", "Reject", "Complete", "Forward"]]
        },
    },
    {
        "dt": "Custom HTML Block",
        "filters": {
            "name": ["in", ["D2D Action Item", "Door To Door Number Card"]]
        },
    },
]

scheduler_events = {
    "cron": {
        "05 01 * * *": [
            "door_to_door.schedule_events.d2d_auto_day_closure.initiate_d2d_day_closure_via_scheduler"
        ],
        "05 20 * * *": [
            "door_to_door.schedule_events.d2d_missing_credit_creation.create_missing_d2d_credit_master"
        ],
        "30 20 * * *": [
            "door_to_door.schedule_events.d2d_update_demand_Collection_summary.update_demand_collection_summary"
        ]
    }
}


# doc_events = {
#     "D2D Credit Master": {
#         # "after_insert": "door_to_door.utils.credit.fix_credit_record_after_insert",
#         # "on_update": "door_to_door.utils.credit.fix_credit_record_after_delete"

#     },
#     "D2D Demand Master": {
#         "after_insert": "door_to_door.utils.jobs.trigger_settlement"
#     }
# }