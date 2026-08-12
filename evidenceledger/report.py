"""Self-contained HTML evidence report."""

from html import escape
from pathlib import Path


def write_html(result, path):
    summary = result["summary"]
    rows = "".join(
        f"<tr><td>{escape(item['claim_id'])}</td><td>{item['importance']}</td><td>{escape(item['status'])}</td>"
        f"<td>{escape(', '.join(item['supporting_origins']) or '-')}</td><td>{'yes' if item['has_primary'] else 'no'}</td></tr>"
        for item in result["claims"])
    findings = "".join(
        f"<tr><td>{escape(item['severity'])}</td><td>{escape(item['rule_id'])}</td><td>{escape(item['claim_id'])}</td><td>{escape(item['message'])}</td></tr>"
        for item in result["findings"]) or '<tr><td colspan="4">No findings.</td></tr>'
    accent = "#fb7185" if result["verdict"] == "FAIL" else "#34d399"
    html = f"""<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Claim Evidence Ledger</title><style>
:root{{--a:{accent}}}*{{box-sizing:border-box}}body{{margin:0;background:#07151d;color:#eaf8ff;font:15px/1.5 system-ui}}main{{max-width:1200px;margin:auto;padding:48px 24px}}h1{{font-size:38px}}.cards{{display:grid;grid-template-columns:repeat(5,1fr);gap:12px}}.card,.panel{{background:#102630;border:1px solid #285164;border-radius:14px}}.card{{padding:16px}}.card span{{display:block;color:#9fc0ce}}.card strong{{color:var(--a);font-size:24px}}.panel{{padding:20px;margin-top:18px;overflow:auto}}table{{width:100%;border-collapse:collapse}}th,td{{padding:10px;border-bottom:1px solid #285164;text-align:left}}th{{color:#9ee7ff}}@media(max-width:800px){{.cards{{grid-template-columns:repeat(2,1fr)}}}}</style></head><body><main><h1>Claim Evidence Ledger</h1><p>Quotation existence, freshness, source independence, primary evidence, and contradictions.</p><section class="cards"><div class="card"><span>Verdict</span><strong>{result['verdict']}</strong></div><div class="card"><span>Weighted coverage</span><strong>{summary['weighted_coverage']:.1%}</strong></div><div class="card"><span>Supported</span><strong>{summary['supported']}</strong></div><div class="card"><span>Contested</span><strong>{summary['contested']}</strong></div><div class="card"><span>Unsupported</span><strong>{summary['unsupported']}</strong></div></section><section class="panel"><h2>Claims</h2><table><thead><tr><th>Claim</th><th>Weight</th><th>Status</th><th>Origins</th><th>Primary</th></tr></thead><tbody>{rows}</tbody></table></section><section class="panel"><h2>Findings</h2><table><thead><tr><th>Severity</th><th>Rule</th><th>Claim</th><th>Message</th></tr></thead><tbody>{findings}</tbody></table></section></main></body></html>"""
    destination = Path(path)
    destination.write_text(html, encoding="utf-8")
    return destination
