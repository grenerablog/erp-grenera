import frappe
from collections import defaultdict
from frappe.utils import getdate, nowdate


def send_daily_follow_up_emails():
    follow_ups = frappe.get_all(
        "Follow-Up",
        filters={
            "parenttype": "Lead",
            "next_follow_up_date": getdate(nowdate()),
            "next_follow_up_by": ["is", "set"],
        },
        fields=[
            "parent as lead_id",
            "next_follow_up_by as user_id",
            "mode_of_communication",
            "description",
        ],
        order_by="parent asc, idx asc",
    )

    if not follow_ups:
        return

    lead_ids = list({row.lead_id for row in follow_ups if row.lead_id})
    if not lead_ids:
        return

    leads = frappe.get_all(
        "Lead",
        filters={"name": ["in", lead_ids]},
        fields=["name", "lead_name", "company_name", "mobile_no", "phone"],
    )
    lead_map = {lead.name: lead for lead in leads}

    rows_by_user = defaultdict(list)
    for row in follow_ups:
        if not row.user_id or row.lead_id not in lead_map:
            continue

        lead = lead_map[row.lead_id]
        rows_by_user[row.user_id].append(
            {
                "lead_id": lead.name or "",
                "lead_name": lead.lead_name or "",
                "organization_name": lead.company_name or "",
                "mobile_number": lead.mobile_no or lead.phone or "",
                "mode_of_communication": row.mode_of_communication or "",
                "description": row.description or "",
            }
        )

    if not rows_by_user:
        return

    user_ids = list(rows_by_user.keys())
    users = frappe.get_all(
        "User",
        filters={"name": ["in", user_ids]},
        fields=["name", "email", "full_name", "enabled"],
    )
    user_map = {user.name: user for user in users}

    report_date = frappe.utils.formatdate(nowdate())
    subject = f"Daily Follow-Up Report - {report_date}"

    for user_id, rows in rows_by_user.items():
        user = user_map.get(user_id)
        if not user or not user.enabled:
            continue

        recipient = user.email or user.name
        if not recipient:
            continue

        rows_html = "".join(
            f"""
            <tr>
                <td>{frappe.utils.escape_html(row['lead_id'])}</td>
                <td>{frappe.utils.escape_html(row['lead_name'])}</td>
                <td>{frappe.utils.escape_html(row['organization_name'])}</td>
                <td>{frappe.utils.escape_html(row['mobile_number'])}</td>
                <td>{frappe.utils.escape_html(row['mode_of_communication'])}</td>
                <td>{frappe.utils.escape_html(row['description'])}</td>
            </tr>
            """
            for row in rows
        )

        message = f"""
        <p>Dear {frappe.utils.escape_html(user.full_name or user.name)},</p>
        <p>Kindly find your follow-up schedule for today ({frappe.utils.escape_html(report_date)}).</p>
        <table border="1" cellpadding="6" cellspacing="0" style="border-collapse: collapse; width: 100%;">
            <thead>
                <tr>
                    <th>Lead ID</th>
                    <th>Lead Name</th>
                    <th>Organization Name</th>
                    <th>Mobile Number</th>
                    <th>Mode of Communication</th>
                    <th>Description</th>
                </tr>
            </thead>
            <tbody>
                {rows_html}
            </tbody>
        </table>
        """

        frappe.sendmail(
            recipients=[recipient],
            subject=subject,
            message=message,
            delayed=False,
        )
