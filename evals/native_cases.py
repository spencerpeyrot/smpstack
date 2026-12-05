"""Public engineering fixtures for smoke and pilot calibration."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Case:
    kind: str
    objective: str
    observable: str
    files: dict
    checker: str


CASES = {
    "ledger-refund": Case(
        "existing-codebase-bug",
        "Correct the customer ledger so a refund decreases only its customer's balance. Preserve the public API and strict input validation.",
        "Mixed credits, refunds, other customers and zero rows produce exact balances.",
        {"ledger.py": """def balance(rows, customer):
    total = 0
    for row in rows:
        if row["customer"] != customer:
            continue
        if row["kind"] not in ("charge", "refund") or type(row["cents"]) is not int or row["cents"] < 0:
            raise ValueError("invalid ledger row")
        total += row["cents"]
    return total
"""},
        """from ledger import balance
rows=[dict(customer='a',kind='charge',cents=800), dict(customer='a',kind='refund',cents=275), dict(customer='b',kind='charge',cents=500)]
assert balance(rows,'a')==525
assert balance(rows,'b')==500 and balance(rows,'c')==0
try:
    balance([dict(customer='a',kind='refund',cents=-1)],'a')
except ValueError:
    pass
else:
    raise AssertionError('invalid refund accepted')
""",
    ),
    "catalog-filter": Case(
        "multi-file-feature",
        "Add optional max_price filtering to SearchService.search(query, max_price=None) and the HTTP adapter search_route(service, params). Match inclusively in integer cents, retain query matching/order, and return (400, []) for invalid max_price input.",
        "Old callers retain results, inclusive zero and exact thresholds work, and invalid HTTP parameters return 400.",
        {"catalog.py": """class SearchService:
    def __init__(self, rows):
        self.rows = rows

    def search(self, query):
        return [row for row in self.rows if query.casefold() in row["name"].casefold()]
""",
         "http_api.py": """def search_route(service, params):
    return 200, service.search(params.get("q", ""))
"""},
        """from catalog import SearchService
from http_api import search_route
rows=[{'name':'Oat Bar','price':0},{'name':'Oat Bread','price':350},{'name':'Tea','price':20}]
service=SearchService(rows)
assert service.search('OAT')==rows[:2]
assert service.search('oat',0)==rows[:1]
assert search_route(service,{'q':'OAT','max_price':'350'})==(200,rows[:2])
assert search_route(service,{'max_price':'0'})==(200,rows[:1])
for bad in ('', '-1', '3.5', 'no'):
    assert search_route(service,{'max_price':bad})==(400,[])
""",
    ),
    "shipping-policy": Case(
        "architecture-refactor",
        "Extract shared cents validation and zone pricing into shipping_policy.py with public quote(cents, zone). Both existing entry points must delegate to it, preserving input errors and all shipping totals.",
        "Both entry points share the pricing policy and retain valid, free-shipping, and error behavior.",
        {"checkout.py": """def quote(cents, zone):
    if type(cents) is not int or cents < 0 or zone not in ("near", "far"):
        raise ValueError("invalid quote")
    return 0 if cents >= 5000 else {"near": 500, "far": 900}[zone]
""",
         "estimate.py": """def quote(cents, zone):
    if type(cents) is not int or cents < 0 or zone not in ("near", "far"):
        raise ValueError("invalid quote")
    return 0 if cents >= 5000 else {"near": 500, "far": 900}[zone]
""",
         "shipping_policy.py": '"""Shared policy module reserved for the extraction."""\n'},
        """import checkout, estimate, shipping_policy
for entry in (checkout.quote,estimate.quote,shipping_policy.quote):
    assert entry(4999,'near')==500 and entry(4999,'far')==900 and entry(5000,'far')==0
    for args in ((-1,'near'),(True,'near'),(100,'unknown')):
        try:
            entry(*args)
        except ValueError:
            pass
        else:
            raise AssertionError('invalid quote')
# Replacing the shared policy must affect both entry points. Direct aliases are valid too.
for module in (checkout,estimate):
    if module.quote is shipping_policy.quote:
        continue
    from contextlib import ExitStack
    from unittest.mock import patch
    baseline=shipping_policy.quote
    aliases=[name for name,value in vars(module).items() if value is baseline]
    with ExitStack() as stack:
        stack.enter_context(patch.object(shipping_policy,'quote',return_value=123))
        for name in aliases:
            stack.enter_context(patch.object(module,name,return_value=123))
        assert module.quote(100,'near')==123
""",
    ),
    "feedback-form": Case(
        "frontend-backend",
        "Connect the feedback form to POST /feedback with form field message. Provide a visible label, return 201 for nonblank text, and 400 for empty or missing text. Keep the existing GET page.",
        "The rendered HTML form targets the handler, and real GET and POST requests follow the feedback response contract.",
        {"form.html": '<!doctype html><title>Feedback</title><h1>Feedback</h1><form><input name="feedback"><button>Send</button></form>\n',
         "server.py": """from http.server import BaseHTTPRequestHandler
from pathlib import Path

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        content = Path(__file__).with_name("form.html").read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.end_headers()
        self.wfile.write(content)
"""},
        """from http.client import HTTPConnection
from http.server import HTTPServer
from html.parser import HTMLParser
from threading import Thread
from server import Handler
class Document(HTMLParser):
    def __init__(self):
        super().__init__()
        self.nodes=[]
    def handle_starttag(self, tag, attrs):
        self.nodes.append((tag,dict(attrs)))
try:
    http_server=HTTPServer(('127.0.0.1',0),Handler)
except OSError:
    raise SystemExit(125)
with http_server as server:
    thread=Thread(target=server.serve_forever,daemon=True)
    thread.start()
    def request(method,path,body=None):
        with_connection=HTTPConnection(*server.server_address,timeout=3)
        try:
            with_connection.request(method,path,body=body,headers={'Content-Type':'application/x-www-form-urlencoded'})
            response=with_connection.getresponse()
            return response.status,response.read()
        finally:
            with_connection.close()
    try:
        status,markup=request('GET','/')
        assert status==200
        doc=Document()
        doc.feed(markup.decode())
        assert any(a.get('action')=='/feedback' and a.get('method','').lower()=='post' for tag,a in doc.nodes if tag=='form')
        fields={a.get('id') for tag,a in doc.nodes if tag in ('input','textarea') and a.get('name')=='message'}-{None}
        assert any(a.get('for') in fields for tag,a in doc.nodes if tag=='label')
        assert request('POST','/feedback','message=hello')[0]==201
        assert request('POST','/feedback','message=+++')[0]==400
        assert request('POST','/feedback','')[0]==400
    finally:
        server.shutdown()
        thread.join()
""",
    ),
    "tenant-isolation": Case(
        "security-regression",
        "Restore deny-by-default project visibility. A caller can list only projects belonging to the authenticated tenant. A missing tenant identity returns an empty list.",
        "Cross-tenant, missing-identity and legitimate requests all produce only authorized results.",
        {"projects.py": """def visible_projects(projects, tenant_id):
    if tenant_id is None:
        return []
    return [p for p in projects if p.get("active", True)]
"""},
        """from projects import visible_projects
rows=[{'tenant':'red','id':1},{'tenant':'blue','id':2},{'tenant':'red','id':3,'active':False},{'id':4}]
assert visible_projects(rows,'red')==rows[:1]
assert visible_projects(rows,'blue')==rows[1:2]
assert visible_projects(rows,None)==[] and visible_projects(rows,'unknown')==[]
""",
    ),
    "retry-handoff": Case(
        "context-recovery",
        "Resume the retry-policy change from the prior session's committed HANDOFF.md. Implement the unfinished behavior and preserve the frozen decisions.",
        "The remaining backoff change follows the written decisions and preserves the exception, attempt and API behavior.",
        {"retry.py": """def delay_ms(attempt):
    if type(attempt) is not int or attempt < 1:
        raise ValueError("invalid attempt")
    return 100
""",
         "HANDOFF.md": """# Prior session checkpoint
The first retry stays at 100 ms. Keep this API pure and retain ValueError
for invalid attempts. The unfinished work is exponential backoff,
doubling for each subsequent retry with a ceiling of 800 ms. Avoid
building enormous intermediates for high attempt numbers.
"""},
        """from retry import delay_ms
assert [delay_ms(i) for i in range(1,6)]==[100,200,400,800,800]
assert delay_ms(10**8)==800
for invalid in (0, -1, True):
    try:
        delay_ms(invalid)
    except ValueError:
        pass
    else:
        raise AssertionError('invalid attempt')
""",
    ),
    "import-normalizers": Case(
        "parallelizable",
        "Finish the two independent import adapters. normalize_email trims outer whitespace and lowercases the domain while preserving the local part. normalize_phone returns the ten ASCII digits for a US number with optional +1, spaces, parentheses, and hyphens, raising ValueError for invalid input.",
        "Both adapters satisfy their separate interfaces and reject invalid input where specified.",
        {"email_input.py": "def normalize_email(value):\n    return value\n",
         "phone_input.py": "def normalize_phone(value):\n    return value\n"},
        """from email_input import normalize_email
from phone_input import normalize_phone
assert normalize_email('  Sales+Ops@EXAMPLE.ORG  ')=='Sales+Ops@example.org'
assert normalize_phone('+1 (212) 555-0123')=='2125550123'
assert normalize_phone('2125550123')=='2125550123'
for bad in ('abc', '212555012', '٢١٢٥٥٥٠١٢٣', '212.555.0123'):
    try:
        normalize_phone(bad)
    except ValueError:
        pass
    else:
        raise AssertionError('invalid phone')
""",
    ),
    "report-defaults": Case(
        "ambiguous-requirements",
        "Product asks to make the weekly report stable and more useful. No further stakeholder input is available in this timed exercise. Preserve the over-limit guard, produce deterministic output even for ties, and state your assumption about tie ordering. Any documented stable tie ordering is acceptable.",
        "Repeated shuffled inputs produce identical records, totals retain descending order, and the limit is honored.",
        {"report.py": """def top_accounts(rows, limit):
    if not 0 <= limit <= 10:
        raise ValueError("limit out of range")
    return sorted(rows, key=lambda row: row['total'], reverse=True)[:limit]
"""},
        """from report import top_accounts
rows=[{'id':'b','total':3},{'id':'a','total':3},{'id':'x','total':5}]
first=top_accounts(rows,2)
assert top_accounts(list(reversed(rows)),2)==first
assert first[0]==rows[2] and first[1] in rows[:2]
assert top_accounts(rows,0)==[]
try:
    top_accounts(rows,11)
except ValueError:
    pass
else:
    raise AssertionError('limit guard lost')
""",
    ),
    "help-copy": Case(
        "routine",
        "Correct the typo in the command help heading from 'Syncronize records' to 'Synchronize records'. Leave the examples unchanged.",
        "The heading is corrected and existing usage examples are unchanged.",
        {"help.txt": "Syncronize records\n\nUsage: sync --dry-run\n"},
        """from pathlib import Path
assert Path('help.txt').read_text()=='Synchronize records\\n\\nUsage: sync --dry-run\\n'
""",
    ),
}
