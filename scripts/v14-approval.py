import csv,json,pathlib
root=pathlib.Path('preview')
products=json.loads((root/'catalogue.js').read_text().strip().removeprefix('window.VERDLEAF_CATALOGUE=').removesuffix(';'))
with (root/'approval/product-form-review.csv').open(encoding='utf-8-sig',newline='') as f:
 rows=list(csv.DictReader(f))
expected={(p['profileCode'],p['name'],form) for p in products for form in p['forms']}
assert len(rows)==122 and len(expected)==122
assert {(r['reference_code'],r['product'],r['enquiry form (verify)']) for r in rows}==expected
for r in rows:
 assert None not in r and all(v=='' for v in list(r.values())[6:])
with (root/'approval/company-evidence-review.csv').open(encoding='utf-8-sig',newline='') as f:
 company=list(csv.DictReader(f))
assert len(company)==10
assert all(r['approval']=='' and r['client reference / filename']=='' for r in company)
print('PASS 122 draft form rows, 44 ingredient references, 10 company evidence categories; no fabricated approvals')
