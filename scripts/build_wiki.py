#!/usr/bin/env python3
"""Combine the project Markdown documents into one self-contained HTML wiki: docs/wiki.html."""
import os, re, html, base64
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = [('Overview', 'README.md'), ('Requirements', 'requirements.md'), ('Architecture', 'architecture.md'),
        ('Design decisions', 'design_decisions.md'), ('Power budget', 'calculations/power_budget.md'),
        ('Thermal', 'calculations/thermal_analysis.md'), ('Protection', 'calculations/protection_analysis.md'),
        ('Isolation', 'calculations/isolation_analysis.md'), ('Simulation', 'simulation/results/summary.md'),
        ('Cost', 'bom/cost_analysis.md'), ('Datasheets', 'datasheets/README.md'),
        ('Fabrication', 'manufacturing/fabrication_notes.md'), ('Test plan', 'testing/validation_plan.md'),
        ('Safety review & FMEA', 'safety/safety_review.md'), ('Risks', 'safety/design_risks.md')]
def inline(s, base):
    s = html.escape(s, quote=False)
    def img(m):
        p = os.path.join(R, os.path.dirname(base), m.group(2))
        return f'<img alt="{m.group(1)}" src="data:image/png;base64,{base64.b64encode(open(p,"rb").read()).decode()}">' if os.path.exists(p) else m.group(0)
    s = re.sub(r'!\[([^\]]*)\]\(([^)]+)\)', img, s)
    s = re.sub(r'\[([^\]]+)\]\(([^)]+)\)', r'<a href="\2">\1</a>', s)
    s = re.sub(r'`([^`]+)`', r'<code>\1</code>', s)
    s = re.sub(r'\*\*([^*]+)\*\*', r'<b>\1</b>', s)
    return re.sub(r'(?<![\w*])\*([^*\n]+)\*(?![\w*])', r'<i>\1</i>', s)
def md(text, base, sid):
    out, lines, i = [], text.splitlines(), 0
    while i < len(lines):
        l = lines[i]
        if l.startswith('```'):
            j = i + 1
            while j < len(lines) and not lines[j].startswith('```'): j += 1
            out.append('<pre>' + html.escape('\n'.join(lines[i+1:j])) + '</pre>'); i = j + 1; continue
        m = re.match(r'(#{1,4}) (.*)', l)
        if m:
            n = len(m.group(1)) + 1; out.append(f'<h{n}>{inline(m.group(2), base)}</h{n}>'); i += 1; continue
        if l.startswith('|'):
            rows = []
            while i < len(lines) and lines[i].startswith('|'): rows.append(lines[i]); i += 1
            cells = lambda r: [c.strip() for c in r.strip().strip('|').split('|')]
            t = ['<table><tr>' + ''.join(f'<th>{inline(c, base)}</th>' for c in cells(rows[0])) + '</tr>']
            t += ['<tr>' + ''.join(f'<td>{inline(c, base)}</td>' for c in cells(r)) + '</tr>' for r in rows[2:]]
            out.append(''.join(t) + '</table>'); continue
        if l.startswith('>'):
            b = []
            while i < len(lines) and lines[i].startswith('>'): b.append(lines[i].lstrip('> ')); i += 1
            out.append('<blockquote>' + inline(' '.join(b), base) + '</blockquote>'); continue
        m = re.match(r'(\s*)([*-]|\d+\.) (.*)', l)
        if m:
            tag = 'ol' if m.group(2)[0].isdigit() else 'ul'; items = []
            while i < len(lines) and (re.match(r'\s*([*-]|\d+\.) ', lines[i]) or (lines[i].startswith('   ') and items)):
                mm = re.match(r'\s*([*-]|\d+\.) (.*)', lines[i])
                if mm: items.append(mm.group(2))
                else: items[-1] += ' ' + lines[i].strip()
                i += 1
            out.append(f'<{tag}>' + ''.join(f'<li>{inline(x, base)}</li>' for x in items) + f'</{tag}>'); continue
        if l.strip():
            p = []
            while i < len(lines) and lines[i].strip() and not re.match(r'(#|\||>|```|\s*([*-]|\d+\.) )', lines[i]): p.append(lines[i]); i += 1
            out.append('<p>' + inline(' '.join(p), base) + '</p>'); continue
        i += 1
    return '\n'.join(out)
nav, body = [], []
for k, (title, f) in enumerate(DOCS):
    sid = f's{k}'; nav.append(f'<a href="#{sid}">{title}</a>')
    body.append(f'<section id="{sid}"><div class="src">{f}</div>{md(open(os.path.join(R, f)).read(), f, sid)}</section>')
css = """body{margin:0;font:14px/1.5 system-ui,sans-serif;color:#1d232b;display:flex}
nav{position:sticky;top:0;height:100vh;overflow:auto;width:210px;flex:none;background:#20303f;padding:16px 0}
nav b{display:block;color:#fff;padding:0 16px 10px;font-size:15px}nav a{display:block;color:#c9d6e2;padding:5px 16px;text-decoration:none}
nav a:hover{background:#2e4458;color:#fff}main{padding:8px 32px 60px;max-width:1150px;overflow-x:auto}
section{border-bottom:3px solid #dde3ea;padding-bottom:24px}.src{color:#7a8693;font:12px monospace;margin-top:24px}
h2{margin-top:4px}table{border-collapse:collapse;margin:10px 0;font-size:13px}th,td{border:1px solid #cfd7df;padding:4px 7px;vertical-align:top}
th{background:#eef2f6;text-align:left}tr:nth-child(even) td{background:#f8fafb}code{background:#eef1f4;padding:0 3px;border-radius:3px;font-size:12px}
pre{background:#f3f5f7;padding:10px;overflow:auto;font-size:12px}blockquote{margin:10px 0;padding:8px 14px;border-left:4px solid #d9822b;background:#fdf5ec}
img{max-width:100%}"""
os.makedirs(os.path.join(R, 'docs'), exist_ok=True)
open(os.path.join(R, 'docs', 'wiki.html'), 'w').write(f'<!DOCTYPE html><html><head><meta charset="utf-8"><title>EPS-24DC v1 wiki</title><style>{css}</style></head>'
    f'<body><nav><b>EPS-24DC v1 wiki</b>{"".join(nav)}</nav><main>{"".join(body)}</main></body></html>')
print('docs/wiki.html', os.path.getsize(os.path.join(R, 'docs', 'wiki.html')) // 1024, 'KiB')
