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
            max-height:260px;
            overflow-y:auto;
            padding:14px;
            background:linear-gradient(145deg,#f9fbff,#f1f5ff);
            border:1px solid #e2e8f0;
            border-radius:12px;
            box-shadow:0 4px 10px rgba(0,0,0,0.04);
            font-family:Inter, system-ui, sans-serif;
            scrollbar-width:thin;
        ">
    `;

    history.forEach((row, index) => {
        html += `
            <div 
                style="
                    display:flex;
                    justify-content:space-between;
                    align-items:flex-start;
                    gap:15px;
                    padding:14px;
                    margin-bottom:10px;
                    background:#ffffff;
                    border-radius:10px;
                    transition:all 0.2s ease;
                    box-shadow:0 1px 2px rgba(0,0,0,0.03);
                    border-left:3px solid #6366f1;
                "
                onmouseover="this.style.background='#eef2ff';this.style.transform='translateY(-2px)';this.style.boxShadow='0 6px 15px rgba(0,0,0,0.06)'"
                onmouseout="this.style.background='#ffffff';this.style.transform='translateY(0px)';this.style.boxShadow='0 1px 2px rgba(0,0,0,0.03)'"
            >
                <div style="
                    flex:1;
                    font-size:14px;
                    color:#1e293b;
                    line-height:1.6;
                    word-break:break-word;
                ">
                    ${row.remarks || ""}
                </div>

                <div style="
                    text-align:right;
                    font-size:11px;
                    color:#64748b;
                    min-width:140px;
                ">
                    <div style="font-weight:600; color:#334155;">
                        ${row.date || ""}<br>${row.time || ""}
                    </div>
                    <div style="margin-top:4px;">
                        ${row.user || ""}
                    </div>
                </div>
            </div>
        `;
    });

    html += `</div>`;

    field.$wrapper.html(html);

    setTimeout(() => {
        let container = field.$wrapper.find("div")[0];
        if (container) container.scrollTop = 0;
    }, 100);
}
