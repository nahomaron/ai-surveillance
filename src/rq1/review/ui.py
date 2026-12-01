"""V-03 presentation layer for the review and workflow pages: one stylesheet, a small inline icon set and the page shell.

Presentation only. Nothing here prints contract wording: every visible text still comes from the callers, and the wording
rules (rules.lint_workflow, export.report.lint) still check each page. Constraints kept from V-02: no network URL and no
external file (system fonts; icons are inline SVG with no namespace URL), the research banner on every page, and the sign-out
form inside <header> (no form follows the header on read-only pages).
"""
from __future__ import annotations

import html
from typing import Any


def esc(value: Any) -> str:
    return html.escape(str(value), quote=True)


# --- icons: inline SVG, 24-unit grid, stroke = currentColor (no xmlns: inline SVG in HTML needs none) --------------------

_PATHS = {
    "shield": '<path d="M12 3l7 3v6c0 4.5-3 7.7-7 9-4-1.3-7-4.5-7-9V6z"/><path d="M9 12l2 2 4-4"/>',
    "info": '<circle cx="12" cy="12" r="9"/><path d="M12 11v6M12 7.5v.5"/>',
    "alert": '<path d="M12 3l9.5 17h-19z"/><path d="M12 10v4.5M12 17.5v.5"/>',
    "layers": '<path d="M12 3l9 5-9 5-9-5z"/><path d="M3 13l9 5 9-5"/>',
    "home": '<path d="M4 11l8-7 8 7"/><path d="M6 10v10h12V10"/>',
    "inbox": '<path d="M3 13l3-8h12l3 8v6H3z"/><path d="M3 13h5l1 2h6l1-2h5"/>',
    "queue": '<path d="M8 6h12M8 12h12M8 18h12"/><circle cx="4" cy="6" r="1"/><circle cx="4" cy="12" r="1"/><circle cx="4" cy="18" r="1"/>',
    "file": '<path d="M6 3h8l4 4v14H6z"/><path d="M14 3v4h4M12 11v6M9 14h6"/>',
    "chart": '<path d="M4 20V4M4 20h16"/><path d="M8 16v-4M12 16V8M16 16v-6"/>',
    "eye": '<path d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>',
    "settings": '<circle cx="12" cy="12" r="3"/><path d="M12 2v3M12 19v3M2 12h3M19 12h3M4.9 4.9l2.1 2.1M17 17l2.1 2.1M4.9 19.1L7 17M17 7l2.1-2.1"/>',
    "users": '<circle cx="9" cy="8" r="3.5"/><path d="M2.5 20c.8-3.6 3.4-5.5 6.5-5.5s5.7 1.9 6.5 5.5"/><path d="M16 4.6a3.5 3.5 0 010 6.8M18.5 14.8c1.6.8 2.6 2.6 3 5.2"/>'
             ,
    "batch": '<rect x="3" y="4" width="18" height="6" rx="1.5"/><rect x="3" y="14" width="18" height="6" rx="1.5"/>',
    "audit": '<path d="M12 8v4l3 2"/><circle cx="12" cy="12" r="9"/>',
    "chain": '<path d="M10 14a4 4 0 005.7 0l3-3a4 4 0 00-5.7-5.7l-1 1"/><path d="M14 10a4 4 0 00-5.7 0l-3 3a4 4 0 005.7 5.7l1-1"/>',
    "film": '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="M7 5v14M17 5v14M3 9.5h4M3 14.5h4M17 9.5h4M17 14.5h4"/>',
    "review": '<path d="M4 5h16v11H8l-4 4z"/><path d="M8 10h8"/>',
    "logo": '<path d="M12 2.5l8.5 4.9v9.2L12 21.5l-8.5-4.9V7.4z"/><path d="M12 7.5v9M7.5 10l4.5 2.5 4.5-2.5"/>',
}


def icon(name: str, cls: str = "ico") -> str:
    return (f'<svg class="{cls}" viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" '
            f'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{_PATHS[name]}</svg>')


# --- stylesheet --------------------------------------------------------------------------------------------------------

CSS = """
:root{
 --bg:#f4f6f9;--surface:#fff;--surface-2:#f8fafc;--fg:#0f172a;--fg-2:#334155;--muted:#64748b;--line:#e2e8f0;--line-2:#cbd5e1;
 --primary:#2563eb;--primary-fg:#fff;--primary-soft:#eff4ff;--ring:rgba(37,99,235,.35);
 --ok:#047857;--ok-soft:#ecfdf5;--warn:#b45309;--warn-soft:#fffbeb;--danger:#b91c1c;--danger-soft:#fef2f2;--info:#1d4ed8;--info-soft:#eff6ff;
 --violet:#6d28d9;--violet-soft:#f5f3ff;
 --bar:#0b1220;--bar-fg:#e2e8f0;--bar-muted:#94a3b8;--bar-hover:#1e293b;
 --note-bg:#fff7e0;--note-fg:#713f12;--note-line:#f5c451;
 --shadow:0 1px 2px rgba(15,23,42,.05),0 1px 3px rgba(15,23,42,.06);--shadow-lg:0 10px 30px -12px rgba(15,23,42,.25);
 --r:10px;--r-sm:7px;
 --mono:ui-monospace,"SF Mono",SFMono-Regular,Menlo,Consolas,monospace;
 color-scheme:light;
}
@media (prefers-color-scheme:dark){:root{
 --bg:#0a0e16;--surface:#111723;--surface-2:#0d131d;--fg:#e6eaf2;--fg-2:#c3cad6;--muted:#8b95a7;--line:#1f2937;--line-2:#2d3a4d;
 --primary:#4f8bff;--primary-fg:#fff;--primary-soft:#14213d;--ring:rgba(79,139,255,.4);
 --ok:#34d399;--ok-soft:#0c2a21;--warn:#fbbf24;--warn-soft:#2b2108;--danger:#f87171;--danger-soft:#2e1215;--info:#7aa7ff;--info-soft:#121d33;
 --violet:#a78bfa;--violet-soft:#1e1736;
 --bar:#05080e;--bar-fg:#e2e8f0;--bar-muted:#8b95a7;--bar-hover:#141c2b;
 --note-bg:#2a2006;--note-fg:#fcd98a;--note-line:#8a6a14;
 --shadow:0 1px 2px rgba(0,0,0,.4);--shadow-lg:0 10px 30px -12px rgba(0,0,0,.7);
 color-scheme:dark;
}}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--bg);color:var(--fg);font:14.5px/1.55 Inter,ui-sans-serif,-apple-system,BlinkMacSystemFont,"Segoe UI",system-ui,sans-serif;
 -webkit-font-smoothing:antialiased;font-feature-settings:"cv11","ss01"}
a{color:var(--primary);text-decoration:none}a:hover{text-decoration:underline;text-underline-offset:2px}
h1,h2,h3{color:var(--fg);letter-spacing:-.01em;line-height:1.25}
h1{font-size:24px;font-weight:700;margin:0}
h2{font-size:15.5px;font-weight:650;margin:0 0 12px}
h3{font-size:14.5px;font-weight:650;margin:0 0 10px}
p{margin:0 0 10px}p:last-child{margin-bottom:0}
code,pre{font:12.5px/1.5 var(--mono)}
code{background:var(--surface-2);border:1px solid var(--line);border-radius:5px;padding:1px 5px;color:var(--fg-2);word-break:break-all}
pre{background:var(--surface-2);border:1px solid var(--line);border-radius:var(--r-sm);padding:12px 14px;white-space:pre-wrap;overflow:auto;max-height:520px;margin:0}
.muted{color:var(--muted)}
.ico{flex:none;vertical-align:-3px}

/* research banner (every page) */
.banner{display:flex;gap:10px;align-items:center;background:var(--note-bg);color:var(--note-fg);border-bottom:1px solid var(--note-line);
 padding:7px 24px;font-size:13px;font-weight:600;letter-spacing:.005em}

/* app bar */
.appbar{position:sticky;top:0;z-index:20;background:var(--bar);color:var(--bar-fg);box-shadow:0 1px 0 rgba(255,255,255,.04),var(--shadow-lg)}
.appbar-inner{max-width:1400px;margin:0 auto;display:flex;align-items:center;gap:20px;padding:0 24px;min-height:56px}
.brand{display:flex;align-items:center;gap:10px;color:#fff;font-weight:700;font-size:15px;letter-spacing:-.01em;white-space:nowrap}
.brand:hover{text-decoration:none}
.brand .logo{display:grid;place-items:center;width:30px;height:30px;border-radius:8px;background:linear-gradient(135deg,#3b82f6,#7c3aed);color:#fff;
 box-shadow:inset 0 0 0 1px rgba(255,255,255,.15)}
.nav{display:flex;gap:2px;align-items:center;overflow-x:auto;scrollbar-width:none;flex:1;min-width:0}
.nav::-webkit-scrollbar{display:none}
.nav a{display:flex;align-items:center;gap:7px;color:var(--bar-muted);padding:7px 11px;border-radius:8px;font-weight:550;font-size:13.5px;white-space:nowrap}
.nav a:hover{color:#fff;background:var(--bar-hover);text-decoration:none}
.nav a.active{color:#fff;background:rgba(255,255,255,.09);box-shadow:inset 0 -2px 0 #60a5fa}
.who{display:flex;align-items:center;gap:10px;margin-left:auto;white-space:nowrap}
.avatar{display:grid;place-items:center;width:30px;height:30px;border-radius:50%;background:#1e3a8a;color:#dbeafe;font-weight:700;font-size:13px;text-transform:uppercase}
.who-text{display:flex;flex-direction:column;line-height:1.2}
.who-text b{color:#fff;font-size:13px;font-weight:600}.who-text small{color:var(--bar-muted);font-size:11.5px}
.who form{margin:0}
.who button{background:transparent;color:var(--bar-fg);border:1px solid #334155;padding:6px 11px;border-radius:7px;font-size:12.5px;font-weight:550;cursor:pointer}
.who button:hover{background:var(--bar-hover);border-color:#475569}

/* page */
main{max-width:1400px;margin:0 auto;padding:26px 24px 64px}
.page-head{display:flex;align-items:flex-end;justify-content:space-between;gap:16px;margin:0 0 20px}
.eyebrow{font-size:12px;font-weight:600;color:var(--muted);text-transform:uppercase;letter-spacing:.06em;margin:0 0 4px}

/* cards */
.card{background:var(--surface);border:1px solid var(--line);border-radius:var(--r);padding:18px 20px;margin:0 0 16px;box-shadow:var(--shadow);overflow-x:auto}
.card > h2:first-child,.card > h3:first-child{margin-top:0}
.card h2{display:flex;align-items:center;gap:8px;padding-bottom:12px;margin-bottom:14px;border-bottom:1px solid var(--line)}
.card.err{border-color:color-mix(in srgb,var(--danger) 45%,var(--line));background:var(--danger-soft);border-left:4px solid var(--danger)}
.callout-strong{border:2px solid var(--fg-2);background:var(--surface-2)}
.callout-strong strong{font-size:15px}

/* notices (workflow banners) */
.notices{display:grid;gap:10px;margin:0 0 20px}
.notice{display:flex;gap:12px;align-items:flex-start;padding:12px 16px;border-radius:var(--r);border:1px solid var(--line);background:var(--surface);
 font-size:13.5px;box-shadow:var(--shadow)}
.notice > .ico{margin-top:2px}
.notice p{margin:0 0 4px}.notice p:last-child{margin:0}
.notice .muted{font-size:13px}
.notice-source{background:var(--violet-soft);border-color:color-mix(in srgb,var(--violet) 30%,var(--line));color:var(--fg)}
.notice-source > .ico{color:var(--violet)}
.notice-workflow > .ico{color:var(--primary)}
.notice-workflow a{font-weight:600;white-space:nowrap}
.notice-alerts{background:var(--info-soft);border-color:color-mix(in srgb,var(--info) 28%,var(--line))}
.notice-alerts > .ico{color:var(--info)}
.source-banner p{margin:0}

/* tables */
table{border-collapse:separate;border-spacing:0;width:100%;font-size:13.5px}
th{background:var(--surface-2);color:var(--muted);font-size:11.5px;font-weight:650;text-transform:uppercase;letter-spacing:.05em;text-align:left;
 padding:9px 12px;border-bottom:1px solid var(--line);white-space:nowrap;position:sticky;top:0}
th:first-child{border-top-left-radius:8px}th:last-child{border-top-right-radius:8px}
td{padding:10px 12px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top;color:var(--fg-2)}
tr:last-child td{border-bottom:0}
tbody tr:hover td,table tr:hover td{background:color-mix(in srgb,var(--primary) 4%,transparent)}
td code{word-break:normal;white-space:nowrap}
table.kv td code,td.wrap code{white-space:normal;word-break:break-all}
table.kv td:first-child{width:34%;color:var(--muted);font-weight:550}
table.kv td{color:var(--fg)}
table.dense{font-size:12.5px}table.dense td{padding:8px 10px}
tr.hash td{padding-top:0;font-size:12px}
.nowrap{white-space:nowrap}
.num{font-variant-numeric:tabular-nums}
.rid{font:600 12.5px var(--mono)}
.empty{color:var(--muted);text-align:center;padding:22px 12px}

/* pills */
.pill{display:inline-flex;align-items:center;gap:6px;padding:2px 9px;border-radius:999px;font-size:12px;font-weight:600;line-height:1.6;white-space:nowrap;
 background:var(--surface-2);color:var(--fg-2);border:1px solid var(--line)}
.pill::before{content:"";width:6px;height:6px;border-radius:50%;background:currentColor;opacity:.85}
.pill.s-pending_am,.pill.s-pending_sm{background:var(--warn-soft);color:var(--warn);border-color:color-mix(in srgb,var(--warn) 30%,transparent)}
.pill.s-recorded{background:var(--ok-soft);color:var(--ok);border-color:color-mix(in srgb,var(--ok) 30%,transparent)}
.pill.s-closed_rejected,.pill.s-closed_duplicate,.pill.s-closed_split{background:var(--surface-2);color:var(--muted)}
.pill.ai{background:var(--violet-soft);color:var(--violet);border-color:color-mix(in srgb,var(--violet) 28%,transparent)}
.pill.human{background:var(--info-soft);color:var(--info);border-color:color-mix(in srgb,var(--info) 28%,transparent)}
.recordable-yes{display:inline-block;padding:2px 10px;border-radius:999px;background:var(--danger);color:#fff;font-weight:700;font-size:12px;letter-spacing:.02em}
.chain{display:flex;flex-wrap:wrap;gap:6px 14px;align-items:center;font-size:13px;color:var(--muted)}
.chain strong{color:var(--ok)}
.err .chain strong{color:var(--danger)}

/* user-entered text (T23.22) */
blockquote.user-entered{margin:4px 0;padding:8px 12px;border-left:3px solid var(--primary);background:var(--primary-soft);border-radius:0 8px 8px 0;color:var(--fg)}
blockquote.user-entered .muted{font-size:12px;display:block;margin-bottom:2px}

/* tiles (home pages) */
.tiles{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:12px}
.tile{display:flex;align-items:center;gap:12px;padding:16px;border:1px solid var(--line);border-radius:var(--r);background:var(--surface);color:var(--fg);
 font-weight:600;box-shadow:var(--shadow);transition:border-color .15s,box-shadow .15s,transform .15s}
.tile:hover{text-decoration:none;border-color:color-mix(in srgb,var(--primary) 55%,var(--line));box-shadow:var(--shadow-lg);transform:translateY(-1px)}
.tile .tile-ico{display:grid;place-items:center;width:38px;height:38px;border-radius:9px;background:var(--primary-soft);color:var(--primary);flex:none}
.tile .tile-ico .ico{width:20px;height:20px}
.tile .tile-sub{display:block;font-weight:450;font-size:12.5px;color:var(--muted)}
.section-title{display:flex;align-items:center;gap:8px;font-size:13px;font-weight:650;color:var(--muted);text-transform:uppercase;letter-spacing:.06em;margin:22px 0 10px}
.section-title:first-child{margin-top:0}

/* chips (period / area / establishment pickers) */
.filters{display:grid;gap:10px}
.filter{display:flex;flex-wrap:wrap;gap:6px;align-items:center}
.filter-label{font-size:12px;font-weight:650;color:var(--muted);text-transform:uppercase;letter-spacing:.05em;min-width:120px}
.chip{display:inline-block;padding:4px 11px;border-radius:999px;border:1px solid var(--line);background:var(--surface);color:var(--fg-2);font-size:13px;font-weight:550}
.chip:hover{text-decoration:none;border-color:var(--primary);color:var(--primary)}
.chip.active{background:var(--primary);border-color:var(--primary);color:var(--primary-fg)}
.seg{display:inline-flex;gap:4px;padding:3px;border-radius:9px;background:var(--surface-2);border:1px solid var(--line)}
.seg a{padding:4px 12px;border-radius:7px;font-size:13px;font-weight:600;color:var(--fg-2)}
.seg a:hover{text-decoration:none;background:var(--surface)}
.seg a.active{background:var(--surface);color:var(--primary);box-shadow:var(--shadow)}

/* forms */
button,input,select,textarea{font:inherit;color:inherit}
input:not([type=checkbox]):not([type=radio]):not([type=range]),select,textarea{background:var(--surface);border:1px solid var(--line-2);border-radius:var(--r-sm);
 padding:7px 10px;min-height:36px;max-width:100%;transition:border-color .15s,box-shadow .15s}
input:not([type=checkbox]):not([type=radio]):not([type=range]):focus,select:focus,textarea:focus{outline:none;border-color:var(--primary);box-shadow:0 0 0 3px var(--ring)}
textarea{width:100%;min-height:96px;resize:vertical;line-height:1.5}
select[multiple]{min-height:96px}
input[type=checkbox],input[type=radio]{accent-color:var(--primary);width:16px;height:16px;vertical-align:-3px;margin:0 6px 0 0}
form.card label:not(.opt){font-weight:550;color:var(--fg-2)}
form.card p > label:not(.opt){display:flex;flex-direction:column;gap:6px}
form.card p > label:not(.opt) input:not([type=checkbox]):not([type=radio]),form.card p > label:not(.opt) select{width:100%}
form.card p{margin:0 0 14px}
.card button,form button{display:inline-flex;align-items:center;justify-content:center;gap:8px;background:var(--primary);color:var(--primary-fg);border:1px solid transparent;
 border-radius:var(--r-sm);padding:8px 16px;font-weight:600;font-size:13.5px;cursor:pointer;min-height:36px;box-shadow:var(--shadow);transition:filter .15s,transform .05s}
.card button:hover,form button:hover{filter:brightness(1.08)}
.card button:active,form button:active{transform:translateY(1px)}
button:focus-visible,a:focus-visible{outline:none;box-shadow:0 0 0 3px var(--ring)}
button.secondary,.card button.secondary{background:var(--surface);color:var(--fg);border-color:var(--line-2)}
button.danger,.card button.danger{background:var(--danger);color:#fff}
.btn{display:inline-flex;align-items:center;gap:7px;padding:7px 13px;border-radius:var(--r-sm);border:1px solid var(--line-2);background:var(--surface);color:var(--fg);
 font-weight:600;font-size:13px}
.btn:hover{text-decoration:none;border-color:var(--primary);color:var(--primary)}
.row-form{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin-top:14px;padding-top:14px;border-top:1px dashed var(--line)}

/* option tiles (radio / checkbox groups) */
label.opt{display:flex;gap:10px;align-items:flex-start;padding:10px 12px;margin:0 0 8px;border:1px solid var(--line);border-radius:var(--r-sm);
 background:var(--surface);cursor:pointer;transition:border-color .12s,background .12s;font-weight:450;color:var(--fg-2)}
label.opt:hover{border-color:var(--line-2);background:var(--surface-2)}
label.opt:has(input:checked){border-color:var(--primary);background:var(--primary-soft);color:var(--fg);box-shadow:0 0 0 1px var(--primary)}
label.opt input{margin-top:2px}
label.opt strong{color:var(--fg)}
label.opt.inline{display:inline-flex;align-items:center;margin:0 8px 8px 0;padding:6px 12px}
label.opt.inline input{margin-top:0}

/* sign-in */
.auth{max-width:420px;margin:6vh auto 0}
.auth .auth-head{text-align:center;margin-bottom:18px}
.auth .auth-head .logo{display:inline-grid;place-items:center;width:46px;height:46px;border-radius:12px;background:linear-gradient(135deg,#3b82f6,#7c3aed);color:#fff;margin-bottom:10px}
.auth .auth-head .logo .ico{width:24px;height:24px}
.auth h1{font-size:22px}
.auth .card{padding:24px}
.auth .card button{width:100%}

/* report page layout */
.report-layout{display:grid;grid-template-columns:minmax(0,1fr) 400px;gap:20px;align-items:start}
.report-main,.report-side{min-width:0}
.report-side{position:sticky;top:76px;max-height:calc(100vh - 92px);overflow:auto;padding-right:2px;scrollbar-width:thin}
.report-side .card h3{display:flex;align-items:center;gap:8px;padding-bottom:10px;margin-bottom:12px;border-bottom:1px solid var(--line)}
.report-side .card{padding:16px}
.side-title{display:flex;align-items:center;gap:8px;font-size:12px;font-weight:650;color:var(--muted);text-transform:uppercase;letter-spacing:.06em;margin:2px 0 10px}
.report-title{display:flex;flex-wrap:wrap;align-items:center;gap:8px 12px;font-size:17px;font-weight:650;margin:6px 0 10px}
.report-title .sep{color:var(--line-2)}
.facts{display:grid;gap:8px;font-size:13.5px;color:var(--fg-2)}
.members{display:grid;gap:6px;margin:0 0 14px}
.members p{margin:0;padding:8px 12px;border:1px solid var(--line);border-radius:var(--r-sm);background:var(--surface-2);font-size:13px}
.member-pick{display:flex;flex-wrap:wrap;gap:10px;align-items:center}
@media (max-width:1100px){.report-layout{grid-template-columns:minmax(0,1fr)}.report-side{position:static;max-height:none;overflow:visible}}

/* video player */
.player-card{padding:0;overflow:hidden}
.player{position:relative;background:#000;line-height:0}
.player video,.player canvas{width:100%;display:block}
.player canvas{position:absolute;inset:0;pointer-events:none}
.controls{display:flex;flex-wrap:wrap;gap:8px;align-items:center;padding:10px 14px;background:var(--surface-2);border-top:1px solid var(--line);margin:0}
.controls button{background:var(--surface);color:var(--fg);border:1px solid var(--line-2);box-shadow:none;padding:6px 12px;min-height:32px;font-size:13px}
.controls button#play{background:var(--primary);color:var(--primary-fg);border-color:transparent}
.controls input[type=range]{flex:1;min-width:140px;accent-color:var(--primary)}
.controls #t{font:12.5px var(--mono);min-width:120px;text-align:right}
.controls select{min-height:32px;padding:4px 8px}
.controls label{display:inline-flex;align-items:center;font-size:13px;font-weight:550;color:var(--fg-2)}

/* review-specific */
.progress-line{display:flex;align-items:center;gap:10px;color:var(--muted);font-size:13px;margin:0 0 14px}
.assess strong{font-size:15px}

@media (max-width:760px){
 .appbar-inner{flex-wrap:wrap;padding:8px 14px;gap:10px}.nav{order:3;flex-basis:100%}.who-text{display:none}
 main{padding:18px 14px 48px}.banner{padding:7px 14px}.card{padding:14px}
 table.kv td:first-child{width:40%}
}
@media print{.appbar{position:static}.report-side{position:static;max-height:none}.player-card{display:none}}
"""


def nav_html(nav: list[tuple[str, str, str]], current: str | None) -> str:
    """Links (href, label, icon). The active one is the longest href that prefixes the current path."""
    best = ""
    for href, _, _ in nav:
        if current and (current == href or current.startswith(href.rstrip("/") + "/")) and len(href) > len(best):
            best = href
    return "".join(f'<a href="{esc(h)}"{" class=\"active\"" if h == best else ""}>{icon(i)}{esc(label)}</a>' for h, label, i in nav)


def shell(title: str, body: str, banner: str, who: dict[str, Any] | None, nav: list[tuple[str, str, str]] | None = None,
          current: str | None = None) -> str:
    if who:
        initial = esc((who.get("pseudonym") or "?")[:1])
        user = (f'<span class="who"><span class="avatar">{initial}</span><span class="who-text"><b>{esc(who["pseudonym"])}</b>'
                f'<small>{esc(who["role"])}</small></span><form method="post" action="/logout"><button>Sign out</button></form></span>')
        links = nav_html(nav or [("/home", "Home", "home")], current)
        head = (f'<header class="appbar"><div class="appbar-inner"><a class="brand" href="/home"><span class="logo">{icon("logo")}</span>'
                f'RQ1 review</a><nav class="nav">{links}</nav>{user}</div></header>')
        main = f'<main><div class="page-head"><h1>{esc(title)}</h1></div>{body}</main>'
    else:
        head = (f'<header class="appbar"><div class="appbar-inner"><a class="brand" href="/"><span class="logo">{icon("logo")}</span>'
                f'RQ1 review</a></div></header>')
        main = (f'<main><div class="auth"><div class="auth-head"><span class="logo">{icon("logo")}</span><h1>{esc(title)}</h1></div>'
                f'{body}</div></main>')
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>{esc(title)} · RQ1 review</title><style>{CSS}</style></head><body><div class="banner">{icon("shield")}{esc(banner)}</div>'
            f'{head}{main}</body></html>')


def tiles(items: list[tuple[str, str, str]]) -> str:
    """Link tiles (href, label, icon) for home pages."""
    return '<div class="tiles">' + "".join(
        f'<a class="tile" href="{esc(h)}"><span class="tile-ico">{icon(i)}</span><span>{esc(label)}</span></a>' for h, label, i in items) + '</div>'


def chips(label: str, items: list[tuple[str, str, bool]], empty: str = "none") -> str:
    """A labelled row of filter chips (href, text, active)."""
    inner = "".join(f'<a class="chip{" active" if on else ""}" href="{esc(h)}">{esc(t)}</a>' for h, t, on in items) or f'<span class="muted">{esc(empty)}</span>'
    return f'<div class="filter"><span class="filter-label">{esc(label)}</span>{inner}</div>'


def pill(text: str, cls: str = "") -> str:
    return f'<span class="pill {esc(cls)}">{esc(text)}</span>'
