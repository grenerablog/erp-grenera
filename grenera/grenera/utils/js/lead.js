frappe.ui.form.on("Lead", {
    refresh(frm) {
        setTimeout(() => {
            render_remarks_history(frm);
        }, 200);
    },
});


function render_remarks_history(frm) {
    let history = (frm.doc.custom_remarks_history_table || []).slice().reverse();
    let field = frm.get_field("custom_remarks_html");
    if (!field) return;

    if (!history.length) {
        field.$wrapper.html(`
            <div style="
                padding:20px;
                text-align:center;
                color:#94a3b8;
                font-size:13px;
                border:1px dashed #e2e8f0;
                border-radius:10px;
                background:linear-gradient(145deg,#f8fafc,#f1f5f9);
            ">
                No remarks history
            </div>
        `);
        return;
    }

    let html = `
        <div style="
            padding:14px;
            background:linear-gradient(145deg,#f9fbff,#f1f5ff);
            border:1px solid #e2e8f0;
            border-radius:12px;
            box-shadow:0 4px 10px rgba(0,0,0,0.04);
            font-family:Inter, system-ui, sans-serif;
            max-height:320px;        
            overflow-y:auto;       
            overflow-x:hidden;
        ">
    `;

    history.forEach((row) => {

        html += `
            <div style="
                padding:14px;
            ">

                <div style="text-align:left;font-size:12px;color:#64748b;">
                    ${row.date || ""} &nbsp;&nbsp;&nbsp;
                    ${row.time || ""} &nbsp;&nbsp;&nbsp;
                    ${row.user|| ""}
                </div>

                <div style="font-size:14px;color:#1e293b;line-height:1.6;word-break:break-word;">
                    ${row.remarks || ""}
                </div>

            </div>
        `;
    });

    html += `</div>`;

    field.$wrapper.html(html);

    setTimeout(() => {
        let container = field.$wrapper.children()[0];
        if (container) container.scrollTop = 0;
    }, 100);
}