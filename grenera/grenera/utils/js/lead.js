frappe.ui.form.on("Lead", {
    refresh(frm) {
        setTimeout(() => {
            render_remarks_history(frm);
            render_dates_banner(frm);
        }, 200);
    },
});

function render_dates_banner(frm) {
    // Clean up any orphan banner from previous (fixed-position) version
    $(document.body).children(".grenera-lead-dates-banner").remove();

    if (!frm || frm.is_new()) {
        if (frm && frm.$wrapper) {
            frm.$wrapper.find(".grenera-lead-dates-banner").remove();
        }
        return;
    }

    inject_dates_banner_styles();

    const CREATED_COLOR = "#16a34a";
    const MODIFIED_COLOR = "#f59e0b";

    const fmt = (v) => (v ? frappe.datetime.str_to_user(v) : "-");
    const created = fmt(frm.doc.creation);
    const modified = fmt(frm.doc.modified);

    let $banner = frm.$wrapper.find(".grenera-lead-dates-banner");
    if (!$banner.length) {
        $banner = $(`
            <div class="grenera-lead-dates-banner">
                <div class="gld-block gld-created">
                    <span class="gld-dot"></span>
                    <span class="gld-label">Created Date &amp; Time</span>
                    <span class="gld-value"></span>
                </div>
                <div class="gld-block gld-modified">
                    <span class="gld-dot"></span>
                    <span class="gld-label">Last Edited Date &amp; Time</span>
                    <span class="gld-value"></span>
                </div>
            </div>
        `);

        // Inject inside .form-page (same parent as .form-tabs-list) so it lives
        // in the same sticky-scrolling context that Frappe wires up for tabs.
        const $formPage = frm.$wrapper.find(".form-layout > .form-page").first();
        const $tabsList = $formPage.find("> .form-tabs-list").first();

        if ($tabsList.length) {
            $tabsList.before($banner);
        } else if ($formPage.length) {
            $formPage.prepend($banner);
        } else {
            frm.$wrapper.find(".form-layout").first().prepend($banner);
        }
    }

    $banner
        .find(".gld-created .gld-value")
        .text(created)
        .css("color", CREATED_COLOR);
    $banner
        .find(".gld-modified .gld-value")
        .text(modified)
        .css("color", MODIFIED_COLOR);

    // Push the form's sticky tabs to stick below the banner so the tabs
    // remain clickable and visible while scrolling.
    setTimeout(() => {
        const banner_h = $banner.outerHeight() || 56;
        document.documentElement.style.setProperty(
            "--grenera-banner-height",
            banner_h + "px"
        );
    }, 50);
}

function inject_dates_banner_styles() {
    if (document.getElementById("grenera-lead-dates-banner-style")) return;
    const style = document.createElement("style");
    style.id = "grenera-lead-dates-banner-style";
    style.textContent = `
        :root {
            --grenera-banner-height: 56px;
        }
        .grenera-lead-dates-banner {
            position: sticky;
            top: calc(var(--navbar-height, 60px) - 1px);
            z-index: 6;
            display: flex;
            flex-wrap: wrap;
            align-items: center;
            gap: 12px 18px;
            padding: 10px 16px;
            margin: 0;
            background: var(--card-bg, #ffffff);
            border-bottom: 1px solid var(--border-color, #e2e8f0);
            box-shadow: 0 2px 6px rgba(0,0,0,0.04);
            font-size: 12px;
            transition: 0.5s top;
        }
        .grenera-lead-dates-banner .gld-block {
            display: inline-flex;
            align-items: center;
            gap: 6px;
            padding: 4px 10px;
            border-radius: 999px;
            background: var(--bg-light-gray, #f8fafc);
            border: 1px solid var(--border-color, #e2e8f0);
        }
        .grenera-lead-dates-banner .gld-label {
            font-weight: 600;
            color: var(--text-muted, #64748b);
        }
        .grenera-lead-dates-banner .gld-value {
            font-weight: 700;
            color: var(--text-color, #1e293b);
        }
        .grenera-lead-dates-banner .gld-dot {
            width: 9px;
            height: 9px;
            border-radius: 50%;
            display: inline-block;
        }
        .grenera-lead-dates-banner .gld-created .gld-dot { background: #16a34a; }
        .grenera-lead-dates-banner .gld-modified .gld-dot { background: #f59e0b; }

        /* Make the form's sticky tabs stick BELOW our banner so both stay visible. */
        .form-tabs-sticky-up {
            top: calc(var(--navbar-height) + var(--grenera-banner-height, 56px) - 1px) !important;
        }
        .form-tabs-sticky-down {
            top: calc(var(--navbar-height) + var(--page-head-height) + var(--grenera-banner-height, 56px) - 1px) !important;
        }
    `;
    document.head.appendChild(style);
}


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