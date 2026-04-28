(function () {
	const CREATED_COLOR = "#16a34a";
	const MODIFIED_COLOR = "#f59e0b";

	const existing = frappe.listview_settings["Lead"] || {};

	const fmt_dt = (v) => {
		if (!v) return "-";
		try {
			const formatted = frappe.format(v, { fieldtype: "Datetime" });
			if (formatted) return formatted;
		} catch (e) {}
		return frappe.datetime.str_to_user(v);
	};

	const merged_add_fields = Array.from(
		new Set([...(existing.add_fields || []), "creation", "modified", "name"])
	);

	function inject_styles() {
		if (document.getElementById("grenera-lead-list-style")) return;
		const style = document.createElement("style");
		style.id = "grenera-lead-list-style";
		style.textContent = `
			@keyframes grenera-eye-glow {
				0%, 100% {
					box-shadow: 0 0 0 0 rgba(37, 99, 235, 0.45);
				}
				50% {
					box-shadow: 0 0 0 7px rgba(37, 99, 235, 0);
				}
			}
			@keyframes grenera-eye-ripple {
				0% {
					transform: scale(1);
					opacity: 0.65;
				}
				100% {
					transform: scale(2);
					opacity: 0;
				}
			}
			.grenera-lead-eye {
				position: relative;
				display: inline-flex;
				align-items: center;
				justify-content: center;
				width: 24px;
				height: 24px;
				margin-right: 6px;
				padding: 1.2mm;
				border-radius: 50%;
				color: #2563eb;
				background: linear-gradient(135deg, rgba(37, 99, 235, 0.18), rgba(99, 102, 241, 0.10));
				cursor: pointer;
				vertical-align: middle;
				box-sizing: border-box;
				line-height: 0;
				transition: color 0.18s ease, background 0.18s ease, transform 0.18s ease;
				animation: grenera-eye-glow 2.2s ease-in-out infinite;
			}
			.grenera-lead-eye::before {
				content: "";
				position: absolute;
				inset: 0;
				border-radius: 50%;
				border: 1.5px solid rgba(37, 99, 235, 0.55);
				pointer-events: none;
				animation: grenera-eye-ripple 2.2s ease-out infinite;
			}
			.grenera-lead-eye > svg {
				display: block;
				margin: auto;
				flex-shrink: 0;
			}
			.grenera-lead-eye:hover {
				color: #fff;
				background: linear-gradient(135deg, #2563eb, #6366f1);
				transform: scale(1.12);
				animation: none;
				box-shadow: 0 4px 12px rgba(37, 99, 235, 0.35);
			}
			.grenera-lead-eye:hover::before {
				animation: none;
				opacity: 0;
			}
			/* Tooltip detached and appended to <body> so it is not clipped by
			   any list-view parent with overflow:hidden. */
			.grenera-lead-list-tooltip {
				display: none;
				position: fixed;
				z-index: 100000;
				width: max-content;
				min-width: 280px;
				background: #ffffff;
				color: var(--text-color, #1e293b);
				border: 1px solid var(--border-color, #e2e8f0);
				border-radius: 8px;
				padding: 10px 12px;
				box-shadow: 0 8px 24px rgba(0,0,0,0.12);
				font-size: 12px;
				line-height: 1.5;
				white-space: nowrap;
				text-align: left;
				opacity: 0;
				transform: translateY(4px);
				transition: opacity 0.12s ease, transform 0.12s ease;
				pointer-events: none;
			}
			.grenera-lead-list-tooltip.show {
				opacity: 1;
				transform: translateY(0);
			}
			.grenera-lead-list-tooltip .gle-arrow {
				position: absolute;
				width: 14px;
				height: 14px;
				background: #ffffff;
				border-right: 1px solid var(--border-color, #e2e8f0);
				border-bottom: 1px solid var(--border-color, #e2e8f0);
				transform: rotate(45deg);
				bottom: -8px;
				left: 50%;
				margin-left: -7px;
			}
			.grenera-lead-list-tooltip.below .gle-arrow {
				bottom: auto;
				top: -8px;
				transform: rotate(225deg);
			}
			.grenera-lead-list-tooltip .gle-row {
				display: flex;
				align-items: center;
				gap: 8px;
				padding: 3px 0;
			}
			.grenera-lead-list-tooltip .gle-row + .gle-row {
				border-top: 1px dashed var(--border-color, #e2e8f0);
				margin-top: 4px;
				padding-top: 6px;
			}
			.grenera-lead-list-tooltip .gle-dot {
				width: 9px;
				height: 9px;
				border-radius: 50%;
				flex: 0 0 9px;
			}
			.grenera-lead-list-tooltip .gle-label {
				font-weight: 600;
				color: var(--text-muted, #64748b);
				min-width: 80px;
			}
			.grenera-lead-list-tooltip .gle-value {
				font-weight: 600;
			}
			.grenera-lead-list-tooltip .gle-row.gle-created .gle-dot { background: ${CREATED_COLOR}; }
			.grenera-lead-list-tooltip .gle-row.gle-created .gle-value { color: ${CREATED_COLOR}; }
			.grenera-lead-list-tooltip .gle-row.gle-modified .gle-dot { background: ${MODIFIED_COLOR}; }
			.grenera-lead-list-tooltip .gle-row.gle-modified .gle-value { color: ${MODIFIED_COLOR}; }
		`;
		document.head.appendChild(style);
	}

	function eye_icon_html(created_str, modified_str) {
		return `
			<span class="grenera-lead-eye"
				title="${__("View Created & Last Edited")}"
				data-created="${frappe.utils.escape_html(created_str)}"
				data-modified="${frappe.utils.escape_html(modified_str)}">
				<svg width="15" height="15" viewBox="0 0 24 24" fill="none"
					stroke="currentColor" stroke-width="2"
					stroke-linecap="round" stroke-linejoin="round">
					<path d="M2 12s3-7 10-7 10 7 10 7-3 7-10 7-10-7-10-7Z"/>
					<circle cx="12" cy="12" r="3"/>
				</svg>
			</span>
		`;
	}

	function ensure_global_tooltip() {
		let $tip = $(document.body).children(".grenera-lead-list-tooltip");
		if (!$tip.length) {
			$tip = $(`
				<div class="grenera-lead-list-tooltip" role="tooltip">
					<div class="gle-row gle-created">
						<span class="gle-dot"></span>
						<span class="gle-label">${__("Created")}:</span>
						<span class="gle-value"></span>
					</div>
					<div class="gle-row gle-modified">
						<span class="gle-dot"></span>
						<span class="gle-label">${__("Last Edited")}:</span>
						<span class="gle-value"></span>
					</div>
					<span class="gle-arrow"></span>
				</div>
			`);
			$(document.body).append($tip);
		}
		return $tip;
	}

	function show_global_tooltip(eyeEl) {
		const $tip = ensure_global_tooltip();
		const created = eyeEl.getAttribute("data-created") || "-";
		const modified = eyeEl.getAttribute("data-modified") || "-";

		$tip.find(".gle-created .gle-value").text(created);
		$tip.find(".gle-modified .gle-value").text(modified);

		// Show off-screen first to measure
		$tip.css({ display: "block", top: "-9999px", left: "-9999px" });

		const rect = eyeEl.getBoundingClientRect();
		const tipWidth = $tip.outerWidth();
		const tipHeight = $tip.outerHeight();
		const margin = 8;
		const gap = 14;

		let top = rect.top - tipHeight - gap;
		let left = rect.left + rect.width / 2 - tipWidth / 2;
		let placement = "above";

		if (top < margin) {
			// Not enough room above — flip below the eye
			top = rect.bottom + gap;
			placement = "below";
		}

		// Keep horizontally inside viewport
		if (left < margin) left = margin;
		if (left + tipWidth > window.innerWidth - margin) {
			left = window.innerWidth - tipWidth - margin;
		}

		// Position the arrow pointer over the eye's horizontal center
		const arrowOffset = rect.left + rect.width / 2 - left;
		$tip.find(".gle-arrow").css({
			left: Math.max(12, Math.min(tipWidth - 12, arrowOffset)) + "px",
			"margin-left": "-7px",
		});

		$tip.toggleClass("below", placement === "below");
		$tip.css({ top: top + "px", left: left + "px" });

		// Trigger transition
		requestAnimationFrame(() => $tip.addClass("show"));
	}

	function hide_global_tooltip() {
		const $tip = $(document.body).children(".grenera-lead-list-tooltip");
		if (!$tip.length) return;
		$tip.removeClass("show");
		setTimeout(() => {
			if (!$tip.hasClass("show")) $tip.css("display", "none");
		}, 150);
	}

	function bind_tooltip_events() {
		if (window.__grenera_lead_tooltip_bound) return;
		window.__grenera_lead_tooltip_bound = true;
		$(document)
			.on("mouseenter", ".grenera-lead-eye", function () {
				show_global_tooltip(this);
			})
			.on("mouseleave", ".grenera-lead-eye", hide_global_tooltip);
		$(window).on("scroll resize", hide_global_tooltip);
	}

	function inject_eye_icons(listview) {
		if (!listview || !listview.data || !listview.$result) return;

		const by_name = {};
		listview.data.forEach((d) => {
			by_name[d.name] = d;
		});

		listview.$result.find(".list-row-container").each(function () {
			const $row = $(this);
			if ($row.find(".grenera-lead-eye").length) return;

			const name =
				$row.find(".list-row-checkbox").attr("data-name") ||
				$row.find("[data-name]").attr("data-name");
			if (!name) return;
			const doc = by_name[name];
			if (!doc) return;

			const created = fmt_dt(doc.creation);
			const modified = fmt_dt(doc.modified);

			const $like = $row.find(".list-row-like").first();
			if ($like.length) {
				$like.before(eye_icon_html(created, modified));
			} else {
				$row.find(".list-row-activity").append(eye_icon_html(created, modified));
			}
		});
	}

	function refresh_ui(listview) {
		inject_styles();
		bind_tooltip_events();
		inject_eye_icons(listview);
	}

	frappe.listview_settings["Lead"] = Object.assign({}, existing, {
		add_fields: merged_add_fields,

		onload: function (listview) {
			if (typeof existing.onload === "function") {
				try {
					existing.onload(listview);
				} catch (e) {
					console.warn(e);
				}
			}

			inject_styles();

			const original_refresh = listview.refresh.bind(listview);
			listview.refresh = function () {
				const ret = original_refresh.apply(this, arguments);
				const done = () => setTimeout(() => refresh_ui(listview), 50);
				if (ret && typeof ret.then === "function") {
					ret.then(done);
				} else {
					done();
				}
				return ret;
			};
		},

		refresh: function (listview) {
			if (typeof existing.refresh === "function") {
				try {
					existing.refresh(listview);
				} catch (e) {
					console.warn(e);
				}
			}
			setTimeout(() => refresh_ui(listview), 50);
		},
	});
})();
