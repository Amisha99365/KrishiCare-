from pathlib import Path

files = {
    'marketplace.html': {
        'insert_style_before': '@media (max-width: 720px){',
        'style_snippet': '    .lang-bar:\n      display:flex;\n      align-items:center;\n      gap:10px;\n      flex-wrap:wrap;\n      margin-bottom:18px;\n    }\n    .lang-bar .lang-label{\n      white-space:nowrap;\n      color: var(--muted);\n      font-size:14px;\n    }\n',
        'insert_html_after': '<div class="top">',
        'html_snippet': '    <div class="lang-bar">\n      <label for="langSelect" class="lang-label" data-i18n="common_language">Language</label>\n      <select id="langSelect" class="field" aria-label="Select language"></select>\n    </div>\n',
    },
    'irrigation.html': {
        'insert_style_before': '@media (max-width:420px){',
        'style_snippet': '    .lang-bar{\n      display:flex;\n      align-items:center;\n      gap:10px;\n      flex-wrap:wrap;\n      margin-bottom:18px;\n    }\n    .lang-bar .lang-label{\n      white-space:nowrap;\n      color: var(--muted);\n      font-size:14px;\n    }\n',
        'insert_html_after': '<main class="wrap">\n',
        'html_snippet': '    <div class="lang-bar">\n      <label for="langSelect" class="lang-label" data-i18n="common_language">Language</label>\n      <select id="langSelect" class="field" aria-label="Select language"></select>\n    </div>\n',
    },
    'soil.html': {
        'insert_style_before': '@media (max-width:720px){',
        'style_snippet': '    .lang-bar{\n      display:flex;\n      align-items:center;\n      gap:10px;\n      flex-wrap:wrap;\n      margin-bottom:18px;\n    }\n    .lang-bar .lang-label{\n      white-space:nowrap;\n      color: var(--muted);\n      font-size:14px;\n    }\n',
        'insert_html_after': '<div class="top">\n      <a href="./dashboard.html">← Dashboard</a>\n      <div style="text-align: center;">\n',
        'html_snippet': '    <div class="lang-bar">\n      <label for="langSelect" class="lang-label" data-i18n="common_language">Language</label>\n      <select id="langSelect" class="field" aria-label="Select language"></select>\n    </div>\n',
    },
    'forgot-password.html': {
        'insert_style_before': '.link:hover{ text-decoration:underline; }',
        'style_snippet': '    .lang-bar{\n      display:flex;\n      align-items:center;\n      gap:10px;\n      flex-wrap:wrap;\n      margin-bottom:18px;\n    }\n    .lang-bar .lang-label{\n      white-space:nowrap;\n      color: var(--muted);\n      font-size:14px;\n    }\n',
        'insert_html_after': '<div class="card">\n',
        'html_snippet': '    <div class="lang-bar">\n      <label for="langSelect" class="lang-label" data-i18n="common_language">Language</label>\n      <select id="langSelect" class="field" aria-label="Select language"></select>\n    </div>\n',
    },
    'chatbot.html': {
        'insert_style_before': '.top h1{ margin:0; font-size:26px; letter-spacing:.2px; }',
        'style_snippet': '    .lang-bar{\n      display:flex;\n      align-items:center;\n      gap:10px;\n      flex-wrap:wrap;\n      margin-top:10px;\n    }\n    .lang-bar .lang-label{\n      white-space:nowrap;\n      color: var(--muted);\n      font-size:14px;\n    }\n',
        'insert_html_after': '</div>\n      <a href="./dashboard.html">← Back to Dashboard</a>\n',
        'html_snippet': '      <div class="lang-bar">\n        <label for="langSelect" class="lang-label" data-i18n="common_language">Language</label>\n        <select id="langSelect" class="field" aria-label="Select language"></select>\n      </div>\n',
    },
    'privacy.html': {
        'insert_style_before': '.link:hover{ text-decoration:underline; }',
        'style_snippet': '    .lang-bar{\n      display:flex;\n      align-items:center;\n      gap:10px;\n      flex-wrap:wrap;\n      margin-bottom:18px;\n    }\n    .lang-bar .lang-label{\n      white-space:nowrap;\n      color: var(--muted);\n      font-size:14px;\n    }\n',
        'insert_html_after': '<div class="card">\n',
        'html_snippet': '    <div class="lang-bar">\n      <label for="langSelect" class="lang-label" data-i18n="common_language">Language</label>\n      <select id="langSelect" class="field" aria-label="Select language"></select>\n    </div>\n',
    },
    'terms.html': {
        'insert_style_before': '.link:hover{ text-decoration:underline; }',
        'style_snippet': '    .lang-bar{\n      display:flex;\n      align-items:center;\n      gap:10px;\n      flex-wrap:wrap;\n      margin-bottom:18px;\n    }\n    .lang-bar .lang-label{\n      white-space:nowrap;\n      color: var(--muted);\n      font-size:14px;\n    }\n',
        'insert_html_after': '<div class="card">\n',
        'html_snippet': '    <div class="lang-bar">\n      <label for="langSelect" class="lang-label" data-i18n="common_language">Language</label>\n      <select id="langSelect" class="field" aria-label="Select language"></select>\n    </div>\n',
    },
}

for fname, cfg in files.items():
    path = Path(fname)
    text = path.read_text(encoding='utf-8')
    if cfg['style_snippet'] not in text:
        if cfg['insert_style_before'] not in text:
            raise SystemExit(f"Missing style insertion marker in {fname}")
        text = text.replace(cfg['insert_style_before'], cfg['style_snippet'] + cfg['insert_style_before'], 1)
    if cfg['html_snippet'] not in text:
        if cfg['insert_html_after'] not in text:
            raise SystemExit(f"Missing html insertion marker in {fname}")
        text = text.replace(cfg['insert_html_after'], cfg['insert_html_after'] + cfg['html_snippet'], 1)
    if 'script src="./i18n.js"' not in text:
        if '<script>' in text:
            text = text.replace('<script>', '<script src="./i18n.js"></script>\n  <script>', 1)
        else:
            text = text.replace('</body>', '  <script src="./i18n.js"></script>\n</body>', 1)
    path.write_text(text, encoding='utf-8')
    print(f'Updated {fname}')
