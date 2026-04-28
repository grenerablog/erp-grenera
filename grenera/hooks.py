app_name = "grenera"
app_title = "Grenera"
app_publisher = "Thirvusoft"
app_description = "grenera"
app_email = "thirvusoft@gmail.com"
app_license = "mit"

# Apps
# ------------------

# required_apps = []

# Each item in the list will be shown as an app in the apps page
# add_to_apps_screen = [
# 	{
# 		"name": "grenera",
# 		"logo": "/assets/grenera/logo.png",
# 		"title": "Grenera",
# 		"route": "/grenera",
# 		"has_permission": "grenera.api.permission.has_app_permission"
# 	}
# ]

# Includes in <head>
# ------------------

# include js, css files in header of desk.html
# app_include_css = "/assets/grenera/css/grenera.css"
# app_include_js = "/assets/grenera/js/grenera.js"

# include js, css files in header of web template
# web_include_css = "/assets/grenera/css/grenera.css"
# web_include_js = "/assets/grenera/js/grenera.js"

# include custom scss in every website theme (without file extension ".scss")
# website_theme_scss = "grenera/public/scss/website"

# include js, css files in header of web form
# webform_include_js = {"doctype": "public/js/doctype.js"}
# webform_include_css = {"doctype": "public/css/doctype.css"}

# include js in page
# page_js = {"page" : "public/js/file.js"}

# include js in doctype views
doctype_js = {"Lead" : "grenera/utils/js/lead.js"}
# doctype_list_js = {"doctype" : "public/js/doctype_list.js"}
# doctype_tree_js = {"doctype" : "public/js/doctype_tree.js"}
# doctype_calendar_js = {"doctype" : "public/js/doctype_calendar.js"}

# Svg Icons
# ------------------
# include app icons in desk
# app_include_icons = "grenera/public/icons.svg"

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
# 	"methods": "grenera.utils.jinja_methods",
# 	"filters": "grenera.utils.jinja_filters"
# }

# Installation
# ------------

# before_install = "grenera.install.before_install"
# after_install = "grenera.install.after_install"

# Uninstallation
# ------------

# before_uninstall = "grenera.uninstall.before_uninstall"
# after_uninstall = "grenera.uninstall.after_uninstall"

# Integration Setup
# ------------------
# To set up dependencies/integrations with other apps
# Name of the app being installed is passed as an argument

# before_app_install = "grenera.utils.before_app_install"
# after_app_install = "grenera.utils.after_app_install"

# Integration Cleanup
# -------------------
# To clean up dependencies/integrations with other apps
# Name of the app being uninstalled is passed as an argument

# before_app_uninstall = "grenera.utils.before_app_uninstall"
# after_app_uninstall = "grenera.utils.after_app_uninstall"

# Desk Notifications
# ------------------
# See frappe.core.notifications.get_notification_config

# notification_config = "grenera.notifications.get_notification_config"

# Permissions
# -----------
# Permissions evaluated in scripted ways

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

doc_events = {
	"Lead": {
		"validate":"grenera.grenera.utils.py.lead.validate",
        "before_save":"grenera.grenera.utils.py.lead.before_save"
	},
	"ToDo": {
		"before_insert": "grenera.grenera.utils.py.task.todo_before_insert",
		"after_insert": "grenera.grenera.utils.py.task.todo_after_insert"
	}
}

# Scheduled Tasks
# ---------------

# scheduler_events = {
# 	"all": [
# 		"grenera.tasks.all"
# 	],
# 	"daily": [
# 		"grenera.tasks.daily"
# 	],
# 	"hourly": [
# 		"grenera.tasks.hourly"
# 	],
# 	"weekly": [
# 		"grenera.tasks.weekly"
# 	],
# 	"monthly": [
# 		"grenera.tasks.monthly"
# 	],
# }

scheduler_events = {
	"cron": {
		"0 8 * * *": [
			"grenera.grenera.utils.py.email.send_daily_follow_up_emails",
			"grenera.grenera.utils.py.task.send_daily_task_reminders"
		]
	}
}

# Testing
# -------

# before_tests = "grenera.install.before_tests"

# Overriding Methods
# ------------------------------
#
# override_whitelisted_methods = {
# 	"frappe.desk.doctype.event.event.get_events": "grenera.event.get_events"
# }

override_whitelisted_methods = {
	"frappe.desk.form.assign_to.add": "grenera.grenera.utils.py.task.assign_to_add",
	"frappe.desk.form.assign_to.add_multiple": "grenera.grenera.utils.py.task.assign_to_add_multiple",
}
#
# each overriding function accepts a `data` argument;
# generated from the base implementation of the doctype dashboard,
# along with any modifications made in other Frappe apps
# override_doctype_dashboards = {
# 	"Task": "grenera.task.get_dashboard_data"
# }

# exempt linked doctypes from being automatically cancelled
#
# auto_cancel_exempted_doctypes = ["Auto Repeat"]

# Ignore links to specified DocTypes when deleting documents
# -----------------------------------------------------------

# ignore_links_on_delete = ["Communication", "ToDo"]

# Request Events
# ----------------
# before_request = ["grenera.utils.before_request"]
# after_request = ["grenera.utils.after_request"]

before_request = ["grenera.grenera.utils.py.task.suppress_task_assignment_notification"]

# Job Events
# ----------
# before_job = ["grenera.utils.before_job"]
# after_job = ["grenera.utils.after_job"]

before_job = ["grenera.grenera.utils.py.task.suppress_task_assignment_notification"]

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
# 	"grenera.auth.validate"
# ]

# Automatically update python controller files with type annotations for this app.
# export_python_type_annotations = True

# default_log_clearing_doctypes = {
# 	"Logging DocType Name": 30  # days to retain logs
# }

# Translation
# ------------
# List of apps whose translatable strings should be excluded from this app's translations.
# ignore_translatable_strings_from = []
