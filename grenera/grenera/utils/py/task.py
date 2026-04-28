import frappe
from collections import defaultdict
from frappe.utils import escape_html, formatdate, get_url, getdate, nowdate


ACTIVE_TASK_STATUSES = ("Open", "Working", "Pending Review", "Overdue")
COMPLETED_OR_INACTIVE_STATUSES = ["Completed", "Cancelled", "Template"]


def suppress_task_assignment_notification(*args, **kwargs):
    """Process-wide monkey-patch of `frappe.desk.form.assign_to.notify_assignment`
    so that Task documents never trigger Frappe's built-in assignment email.
    Wired via `before_request` / `before_job` hooks so it applies in web workers,
    background workers, and the scheduler — covering every entry point that
    could otherwise enqueue an email about a Task assignment."""
    from frappe.desk.form import assign_to as _assign_to

    if getattr(_assign_to.notify_assignment, "_grenera_patched", False):
        return

    original = _assign_to.notify_assignment

    def wrapped(assigned_by, allocated_to, doc_type, doc_name, *a, **kw):
        if doc_type == "Task":
            return
        return original(assigned_by, allocated_to, doc_type, doc_name, *a, **kw)

    wrapped._grenera_patched = True
    _assign_to.notify_assignment = wrapped


REQUIRED_TASK_FIELDS_FOR_ASSIGNMENT = (
    ("exp_start_date", "Expected Start Date"),
    ("exp_end_date", "Expected End Date"),
)


def _ensure_task_assignable(task_name):
    """Raise `frappe.ValidationError` if the Task is missing any field required
    for assignment. Used by both the API override and the ToDo before_insert
    hook so every assignment path is covered."""
    if not task_name:
        return

    task = frappe.db.get_value(
        "Task",
        task_name,
        ["name", "subject"] + [f for f, _ in REQUIRED_TASK_FIELDS_FOR_ASSIGNMENT],
        as_dict=True,
    )
    if not task:
        return

    missing = [
        label
        for field, label in REQUIRED_TASK_FIELDS_FOR_ASSIGNMENT
        if not task.get(field)
    ]
    if not missing:
        return

    label = task.subject or task.name
    frappe.throw(
        f"Cannot assign Task <b>{escape_html(label)}</b> — please set "
        f"<b>{', '.join(missing)}</b> before assigning a user.",
        title="Missing Required Field",
    )


@frappe.whitelist()
def assign_to_add(args=None, *, ignore_permissions=False):
    """Override of `frappe.desk.form.assign_to.add` that:
    1. Blocks assignment of Task documents missing required fields.
    2. Suppresses Frappe's built-in assignment notification email for Tasks —
       Grenera's custom email (sent via `todo_after_insert`) replaces it."""
    from frappe.desk.form import assign_to as _assign_to

    parsed = frappe.parse_json(args) if isinstance(args, str) else (args or {})

    if (parsed.get("doctype") or "") == "Task":
        _ensure_task_assignable(parsed.get("name"))
        parsed["notify"] = 0

    return _assign_to.add(parsed, ignore_permissions=ignore_permissions)


@frappe.whitelist()
def assign_to_add_multiple(args=None):
    """Override of `frappe.desk.form.assign_to.add_multiple` that:
    1. Blocks assignment of Task documents missing required fields.
    2. Suppresses Frappe's built-in assignment notification email for Tasks."""
    import json
    from frappe.desk.form import assign_to as _assign_to

    parsed = frappe.parse_json(args) if isinstance(args, str) else (args or {})

    is_task = (parsed.get("doctype") or "") == "Task"
    if is_task:
        parsed["notify"] = 0

    docname_list = parsed.get("name")
    if isinstance(docname_list, str):
        docname_list = json.loads(docname_list)

    if is_task:
        for docname in docname_list or []:
            _ensure_task_assignable(docname)

    for docname in docname_list or []:
        parsed["name"] = docname
        _assign_to.add(parsed)


def todo_before_insert(doc, method=None):
    """Backstop validation: any code path that creates a ToDo against a Task
    (UI, API, server scripts, direct Python) must satisfy the required-fields
    rule before the assignment is recorded."""
    if doc.reference_type != "Task" or not doc.reference_name:
        return
    _ensure_task_assignable(doc.reference_name)


def todo_after_insert(doc, method=None):
    """When a user is assigned to a Task that is Open and has both expected dates,
    send an immediate notification email to that user."""
    try:
        if doc.reference_type != "Task" or not doc.reference_name or not doc.allocated_to:
            return

        task = frappe.db.get_value(
            "Task",
            doc.reference_name,
            ["name", "subject", "description", "exp_start_date", "exp_end_date", "status"],
            as_dict=True,
        )
        if not task:
            frappe.log_error(
                title="Grenera Task Email: Referenced Task not found",
                message=f"ToDo {doc.name} references missing Task {doc.reference_name}.",
            )
            return
        if task.status != "Open":
            frappe.log_error(
                title="Grenera Task Email: Skipped (status not Open)",
                message=(
                    f"Task: {task.name}\n"
                    f"Status: {task.status}\n"
                    f"Only Open tasks trigger an immediate email."
                ),
            )
            return
        if not task.exp_start_date or not task.exp_end_date:
            frappe.log_error(
                title="Grenera Task Email: Skipped (missing dates)",
                message=(
                    f"Task: {task.name}\n"
                    f"exp_start_date: {task.exp_start_date}\n"
                    f"exp_end_date: {task.exp_end_date}"
                ),
            )
            return

        user_info = _get_user_info(doc.allocated_to)
        if not user_info:
            frappe.log_error(
                title="Grenera Task Email: Skipped (user disabled or no email)",
                message=f"Task: {task.name}\nAssigned user: {doc.allocated_to}",
            )
            return

        subject = f"New Task Assigned: {task.subject or task.name}"
        rows_html = _build_task_rows([task])
        message = _render_email(
            heading="New Task Assigned",
            preheader=f"A new task has been assigned to you: {task.subject or task.name}",
            greeting_name=user_info["full_name"],
            intro_html="A new task has been assigned to you. Click below to open and review the task.",
            rows_html=rows_html,
            footer_note=None,
            cta_url=_task_url(task.name),
            cta_label="View Task",
        )

        frappe.sendmail(
            recipients=[user_info["email"]],
            subject=subject,
            message=message,
            delayed=False,
        )
        frappe.log_error(
            title="Grenera Task Email: Immediate email queued",
            message=(
                f"Task: {task.name}\n"
                f"Recipient: {user_info['email']}\n"
                f"Subject: {subject}"
            ),
        )
    except Exception:
        frappe.log_error(
            title="Grenera Task Email: Immediate email failed",
            message=(
                f"ToDo: {getattr(doc, 'name', '?')}\n"
                f"Reference: {getattr(doc, 'reference_type', '?')} / {getattr(doc, 'reference_name', '?')}\n\n"
                f"{frappe.get_traceback()}"
            ),
        )


def send_daily_task_reminders():
    """Daily cron: group all non-completed tasks by assigned user and send a
    consolidated reminder email per user. Tasks past their Expected End Date
    are highlighted in red."""
    try:
        today = getdate(nowdate())
        frappe.log_error(
            title="Grenera Task Email: Daily cron started",
            message=f"Run date: {today}",
        )

        tasks = frappe.get_all(
            "Task",
            filters={
                "status": ["not in", COMPLETED_OR_INACTIVE_STATUSES],
                "exp_start_date": ["is", "set"],
                "exp_end_date": ["is", "set"],
                "_assign": ["is", "set"],
                "creation": ["<", nowdate()],
            },
            fields=[
                "name",
                "subject",
                "description",
                "exp_start_date",
                "exp_end_date",
                "status",
                "_assign",
            ],
        )
        frappe.log_error(
            title="Grenera Task Email: Candidate tasks fetched",
            message=f"Candidate task count: {len(tasks)}",
        )

        if not tasks:
            return

        tasks_by_user = defaultdict(list)
        for task in tasks:
            for user_id in _parse_assigned_users(task.get("_assign")):
                tasks_by_user[user_id].append(task)

        if not tasks_by_user:
            frappe.log_error(
                title="Grenera Task Email: No tasks resolved to users",
                message="None of the candidate tasks had a parseable assignee.",
            )
            return

        user_info_map = _get_user_info_map(list(tasks_by_user.keys()))
        if not user_info_map:
            frappe.log_error(
                title="Grenera Task Email: All assignees unreachable",
                message=(
                    "All assigned users are disabled or have no email address.\n"
                    f"User IDs: {list(tasks_by_user.keys())}"
                ),
            )
            return

        report_date = formatdate(nowdate())
        subject = f"Daily Task Reminder - {report_date}"

        sent_count = 0
        for user_id, user_tasks in tasks_by_user.items():
            user_info = user_info_map.get(user_id)
            if not user_info:
                frappe.log_error(
                    title="Grenera Task Email: User skipped (disabled / no email)",
                    message=f"User: {user_id}\nTask count skipped: {len(user_tasks)}",
                )
                continue

            try:
                rows_html = _build_task_rows(user_tasks, today=today)
                message = _render_email(
                    heading="Daily Task Reminder",
                    preheader=f"You have {len(user_tasks)} pending task(s) for {report_date}.",
                    greeting_name=user_info["full_name"],
                    intro_html=(
                        f"Here is your task summary for <strong>{escape_html(report_date)}</strong>. "
                        f"Tasks highlighted in <span style=\"color:#c0392b;font-weight:600;\">red</span> "
                        f"are past their Expected End Date and remain incomplete. "
                        f"Click any Task ID to open it directly."
                    ),
                    rows_html=rows_html,
                    footer_note=f"Total pending tasks: {len(user_tasks)}",
                    cta_url=get_url(f"/app/task/view/list?_assign=%5B%22{user_id}%22%5D"),
                    cta_label="Open My Tasks",
                )

                frappe.sendmail(
                    recipients=[user_info["email"]],
                    subject=subject,
                    message=message,
                    delayed=False,
                )
                sent_count += 1
                frappe.log_error(
                    title="Grenera Task Email: Daily reminder queued",
                    message=(
                        f"Recipient: {user_info['email']}\n"
                        f"Task count: {len(user_tasks)}\n"
                        f"Task IDs: {[t.get('name') for t in user_tasks]}"
                    ),
                )
            except Exception:
                frappe.log_error(
                    title="Grenera Task Email: Per-user reminder failed",
                    message=(
                        f"User: {user_id}\n"
                        f"Email: {user_info.get('email')}\n\n"
                        f"{frappe.get_traceback()}"
                    ),
                )

        frappe.log_error(
            title="Grenera Task Email: Daily cron finished",
            message=f"Emails queued: {sent_count}",
        )
    except Exception:
        frappe.log_error(
            title="Grenera Task Email: Daily cron failed",
            message=frappe.get_traceback(),
        )


def _parse_assigned_users(assign_value):
    if not assign_value:
        return []
    try:
        users = frappe.parse_json(assign_value) or []
    except Exception:
        return []
    return [u for u in users if u]


def _build_task_rows(tasks, today=None):
    if today is None:
        today = getdate(nowdate())

    rows = []
    for index, task in enumerate(tasks):
        exp_end = task.get("exp_end_date")
        end_date = getdate(exp_end) if exp_end else None
        status = task.get("status") or ""
        is_overdue = (
            end_date is not None
            and today > end_date
            and status != "Completed"
        )

        if is_overdue:
            row_bg = "#fdecea"
            row_text = "#922b21"
            left_accent = "border-left:4px solid #e74c3c;"
        else:
            row_bg = "#ffffff" if index % 2 == 0 else "#f8fafb"
            row_text = "#2c3e50"
            left_accent = "border-left:4px solid transparent;"

        cell_style = (
            f"padding:14px 16px;font-size:14px;color:{row_text};"
            "border-bottom:1px solid #ecf0f1;vertical-align:top;"
        )
        first_cell_style = cell_style + left_accent

        description_raw = task.get("description") or ""
        description_html = (
            f'<div style="max-width:320px;line-height:1.5;color:{row_text};">{description_raw}</div>'
            if description_raw
            else '<span style="color:#95a5a6;">—</span>'
        )

        exp_start = task.get("exp_start_date")
        start_str = formatdate(exp_start) if exp_start else "—"
        end_str = formatdate(exp_end) if exp_end else "—"

        task_name = task.get("name") or ""
        task_url = _task_url(task_name)
        task_id_html = (
            f'<a href="{task_url}" target="_blank" '
            f'style="color:#16a085;text-decoration:none;font-weight:600;'
            f'font-family:\'Menlo\',\'Consolas\',monospace;">'
            f'{escape_html(task_name)}</a>'
        )
        subject_html = (
            f'<a href="{task_url}" target="_blank" '
            f'style="color:{row_text};text-decoration:none;font-weight:600;">'
            f'{escape_html(task.get("subject") or "")}</a>'
        )

        rows.append(
            f"""
            <tr style="background-color:{row_bg};">
                <td style="{first_cell_style}">{task_id_html}</td>
                <td style="{cell_style}">{subject_html}</td>
                <td style="{cell_style}">{description_html}</td>
                <td style="{cell_style}white-space:nowrap;">{escape_html(start_str)}</td>
                <td style="{cell_style}white-space:nowrap;">{escape_html(end_str)}</td>
                <td style="{cell_style}">{_status_badge(status)}</td>
            </tr>
            """
        )
    return "".join(rows)


def _task_url(task_name):
    if not task_name:
        return get_url("/app/task")
    return get_url(f"/app/task/{task_name}")


def _status_badge(status):
    palette = {
        "Open": ("#3498db", "#ffffff"),
        "Working": ("#f39c12", "#ffffff"),
        "Pending Review": ("#9b59b6", "#ffffff"),
        "Overdue": ("#e74c3c", "#ffffff"),
        "Completed": ("#27ae60", "#ffffff"),
        "Cancelled": ("#7f8c8d", "#ffffff"),
        "Template": ("#bdc3c7", "#2c3e50"),
    }
    bg, fg = palette.get(status, ("#7f8c8d", "#ffffff"))
    return (
        f'<span style="display:inline-block;padding:5px 12px;background:{bg};'
        f'color:{fg};font-size:12px;font-weight:600;letter-spacing:0.3px;'
        f'border-radius:12px;">{escape_html(status or "—")}</span>'
    )


def _render_email(
    heading,
    preheader,
    greeting_name,
    intro_html,
    rows_html,
    footer_note=None,
    cta_url=None,
    cta_label="View Task",
):
    safe_preheader = escape_html(preheader or "")
    safe_heading = escape_html(heading)
    safe_name = escape_html(greeting_name or "")
    footer_note_html = (
        f'<p style="margin:18px 0 0;font-size:13px;color:#7f8c8d;">{escape_html(footer_note)}</p>'
        if footer_note
        else ""
    )
    cta_html = (
        f"""
        <table role="presentation" cellpadding="0" cellspacing="0" border="0" align="center"
               style="margin:22px auto 4px;">
            <tr>
                <td align="center" style="border-radius:8px;background:#16a085;
                                          box-shadow:0 3px 8px rgba(22,160,133,0.25);">
                    <a href="{cta_url}" target="_blank"
                       style="display:inline-block;padding:12px 28px;color:#ffffff;
                              text-decoration:none;font-size:14px;font-weight:600;
                              letter-spacing:0.4px;border-radius:8px;">
                        {escape_html(cta_label)} &rarr;
                    </a>
                </td>
            </tr>
        </table>
        """
        if cta_url
        else ""
    )

    return f"""
    <div style="display:none;max-height:0;overflow:hidden;opacity:0;">{safe_preheader}</div>
    <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0"
           style="background-color:#eef2f5;padding:30px 0;font-family:'Segoe UI',Roboto,Helvetica,Arial,sans-serif;">
        <tr>
            <td align="center">
                <table role="presentation" width="720" cellpadding="0" cellspacing="0" border="0"
                       style="max-width:720px;width:100%;background:#ffffff;border-radius:10px;
                              overflow:hidden;box-shadow:0 4px 14px rgba(0,0,0,0.06);">
                    <tr>
                        <td bgcolor="#16a085" style="background-color:#16a085;
                                   padding:24px 32px;color:#ffffff;">
                            <div style="font-size:12px;letter-spacing:1.5px;text-transform:uppercase;color:#cdebe3;">
                                Grenera
                            </div>
                            <div style="font-size:22px;font-weight:600;margin-top:4px;">
                                {safe_heading}
                            </div>
                        </td>
                    </tr>
                    <tr>
                        <td style="padding:28px 32px 8px;color:#2c3e50;">
                            <p style="margin:0 0 12px;font-size:15px;">
                                Dear <strong>{safe_name}</strong>,
                            </p>
                            <p style="margin:0;font-size:14px;line-height:1.6;color:#566573;">
                                {intro_html}
                            </p>
                        </td>
                    </tr>
                    <tr>
                        <td style="padding:20px 32px 28px;">
                            <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0"
                                   style="border-collapse:separate;border-spacing:0;width:100%;
                                          border:1px solid #ecf0f1;border-radius:8px;overflow:hidden;">
                                <thead>
                                    <tr style="background:#1f2d3d;">
                                        <th align="left" style="padding:12px 16px;font-size:12px;
                                            color:#ffffff;text-transform:uppercase;letter-spacing:0.6px;font-weight:600;">Task ID</th>
                                        <th align="left" style="padding:12px 16px;font-size:12px;
                                            color:#ffffff;text-transform:uppercase;letter-spacing:0.6px;font-weight:600;">Subject</th>
                                        <th align="left" style="padding:12px 16px;font-size:12px;
                                            color:#ffffff;text-transform:uppercase;letter-spacing:0.6px;font-weight:600;">Description</th>
                                        <th align="left" style="padding:12px 16px;font-size:12px;
                                            color:#ffffff;text-transform:uppercase;letter-spacing:0.6px;font-weight:600;white-space:nowrap;">Start Date</th>
                                        <th align="left" style="padding:12px 16px;font-size:12px;
                                            color:#ffffff;text-transform:uppercase;letter-spacing:0.6px;font-weight:600;white-space:nowrap;">End Date</th>
                                        <th align="left" style="padding:12px 16px;font-size:12px;
                                            color:#ffffff;text-transform:uppercase;letter-spacing:0.6px;font-weight:600;">Status</th>
                                    </tr>
                                </thead>
                                <tbody>
                                    {rows_html}
                                </tbody>
                            </table>
                            {cta_html}
                            {footer_note_html}
                        </td>
                    </tr>
                    <tr>
                        <td style="background:#f8fafb;padding:18px 32px;border-top:1px solid #ecf0f1;
                                   font-size:12px;color:#95a5a6;text-align:center;">
                            This is an automated reminder from Grenera. Please do not reply to this email.
                        </td>
                    </tr>
                </table>
            </td>
        </tr>
    </table>
    """


def _get_user_info(user_id):
    return _get_user_info_map([user_id]).get(user_id)


def _get_user_info_map(user_ids):
    if not user_ids:
        return {}
    users = frappe.get_all(
        "User",
        filters={"name": ["in", list(user_ids)], "enabled": 1},
        fields=["name", "email", "full_name"],
    )
    result = {}
    for user in users:
        recipient = user.email or user.name
        if not recipient:
            continue
        result[user.name] = {
            "email": recipient,
            "full_name": user.full_name or user.name,
        }
    return result
