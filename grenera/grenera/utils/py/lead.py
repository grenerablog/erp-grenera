import frappe
from frappe.utils import format_datetime,now,escape_html

def validate(doc, method=None):
    if doc.custom_remarks and doc.custom_remarks.strip(): 
        old_doc = doc.get_doc_before_save()

        if old_doc and doc.custom_remarks != old_doc.custom_remarks:
            user = frappe.session.user
            time_str = format_datetime(now(), "dd-MM-yyyy HH:mm:ss")
            date_part, time_part = time_str.split(" ")

            remark = escape_html(doc.custom_remarks)

            new_row = f"""
            <details style="border-bottom:1px solid black;">
                <summary style="cursor:pointer; list-style:none;">
                    <div style="display:flex;">
                        <p style="max-width:70%;white-space:nowrap;">
                            {remark}
                        </p>
                    </div>
                </summary>

                <div style="display:flex; justify-content:space-between; margin-top:6px;border-bottom:1px solid black;">
                    <div style="text-align:right; white-space:nowrap; font-size:12px; color:#6c7680;">
                        <div>{date_part}</div>
                        <div>{time_part}</div>
                        <div>{user}</div>
                    </div>
                </div>
            </details><br>
            """

            doc.custom_remarks_history = new_row + (doc.custom_remarks_history or "")
            doc.custom_remarks = ""

def before_save(doc, method=None):
    if doc.custom_remarks and not doc.custom_remarks.strip():
        doc.custom_remarks = ""
