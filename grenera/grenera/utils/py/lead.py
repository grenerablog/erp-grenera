import frappe
from frappe.utils import format_datetime,now,sanitize_html

def validate(doc, method=None):
    if doc.custom_remarks and doc.custom_remarks.strip(): 
        old_doc = doc.get_doc_before_save()

        if old_doc and doc.custom_remarks != old_doc.custom_remarks:
            user = frappe.session.user
            time_str = format_datetime(now(), "dd-MM-yyyy HH:mm:ss")
            date_part, time_part = time_str.split(" ")

            remark = sanitize_html(doc.custom_remarks)
            doc.append("custom_remarks_history_table",{
                "remarks":remark,
                "date":date_part,
                "time":time_part,
                "user":frappe.db.get_value("User",user,"full_name")
            })
        doc.custom_remarks = ""

def before_save(doc, method=None):
    if doc.custom_remarks and not doc.custom_remarks.strip():
        doc.custom_remarks = ""
