"""Generate a standalone data-quality report from the input CSVs and quarantine."""
import csv
from collections import Counter
from datetime import date
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        reader = csv.DictReader(f)
        return reader.fieldnames, list(reader)


def chart(counts):
    peak = max(counts.values(), default=1)
    return ''.join(f'<div class="bar"><span>{escape(str(k))}</span><i style="width:{100*v/peak:.2f}%"></i><b>{v}</b></div>' for k, v in sorted(counts.items()))


def profile(name, values):
    present = [v.strip() for v in values if v and v.strip()]
    counts = Counter(present)
    kind = 'text'
    parsed = []
    if 'date' in name.lower():
        kind = 'date'
        for v in present:
            try:
                parsed.append(date.fromisoformat(v))
            except ValueError:
                pass
    elif present:
        try:
            parsed = [float(v) for v in present]
            kind = 'numeric'
        except ValueError:
            parsed = []
    summary = (f'{min(parsed)} to {max(parsed)}' if parsed else 'No valid values') if kind != 'text' else '; '.join(f'{v} ({n})' for v, n in counts.most_common(3))
    row = [name, kind, len(values)-len(present), len(counts), summary, len(present)-len(parsed) if kind != 'text' else '—']
    distribution = Counter(str(v)[:7] if kind == 'date' else v for v in parsed)
    return row, chart(distribution) if kind != 'text' else None


def generate(root=ROOT):
    sections = []
    for path in sorted((root / 'data').glob('*.csv')):
        fields, rows = read(path)
        table, charts = [], []
        for field in fields:
            stats, visual = profile(field, [r[field] for r in rows])
            table.append('<tr>'+''.join(f'<td>{escape(str(v))}</td>' for v in stats)+'</tr>')
            if visual is not None:
                charts.append(f'<h3>{escape(field)} distribution</h3>'+ (visual or '<p>No valid values.</p>'))
        sections.append(f'<section><h2>{escape(path.name)} · {len(rows)} rows</h2><table><thead><tr><th>Column</th><th>Type</th><th>Empty</th><th>Distinct nonempty</th><th>Range / top values</th><th>Invalid typed values</th></tr></thead><tbody>'+''.join(table)+'</tbody></table>'+''.join(charts)+'</section>')
    _, loans = read(root/'data/loans_team.csv')
    _, rejected = read(root/'output/rejected_rows.csv')
    reasons = Counter(r['ReasonCode'] for r in rejected)
    missing = sum(not r['ReturnedDate'].strip() for r in loans)
    duplicate = sum(n-1 for n in Counter(r['LoanID'] for r in loans if r['LoanID']).values())
    observations = [f'{len(rejected)} of {len(loans)} input rows ({len(rejected)/len(loans):.1%}) are in the saved quarantine; most frequent reason: {reasons.most_common(1)[0][0] if reasons else "none"}.', f'{missing} input rows have no ReturnedDate; this may represent an outstanding loan rather than a defect.', f'{duplicate} repeated nonempty LoanID occurrences beyond the first indicate duplicate identifiers.']
    html = '''<!doctype html><html lang="en"><meta charset="utf-8"><title>LoanDesk | Data quality</title><style>body{font:15px system-ui;color:#17283b;background:#eef2f6;margin:0}main{max-width:1100px;margin:auto;padding:32px}section{background:white;padding:24px;margin:20px 0;border-radius:10px}h1{font-size:36px}table{border-collapse:collapse;width:100%;font-size:13px}td,th{text-align:left;padding:10px;border-bottom:1px solid #dce3eb;overflow-wrap:anywhere}th{background:#e8eff6}.bar{display:flex;align-items:center;gap:12px;margin:6px 0}.bar span{width:110px;flex-shrink:0}.bar i{display:block;background:#347e91;height:14px;max-width:75%}.bar b{font-size:12px}</style><main><h1>LoanDesk / Data quality</h1><p>X4 · Input CSV profiles and saved validation quarantine. Date charts aggregate by month; blank values are excluded from distinct counts and distributions.</p>'''
    html += f'<section><h2>Validation overview</h2><p>{len(loans)} input rows · {len(rejected)} rejected rows</p><h3>Rejected rows by reason code</h3>'+chart(reasons)+'<h3>Three observations</h3><ol>'+''.join(f'<li>{escape(v)}</li>' for v in observations)+'</ol></section>'+''.join(sections)+'</main></html>'
    target = root/'output/data_quality.html'
    target.write_text(html, encoding='utf-8')
    return target


if __name__ == '__main__':
    print(generate())
