"""Move competitive.lailarallc.com from the Fly app to the Pages forward.

Run by .github/workflows/forward.yml. Standard library only. Prints the old
address records first, so they can be put back by hand, and never the token.
"""
import json
import os
import urllib.error
import urllib.request

API = "https://api.cloudflare.com/client/v4"
ACCOUNT = os.environ["CF_ACCOUNT_ID"]
HOST = "competitive.lailarallc.com"
PROJECT = "competitive-forward"


def call(method, path, body=None):
    request = urllib.request.Request(
        API + path,
        method=method,
        data=None if body is None else json.dumps(body).encode(),
        headers={
            "Authorization": "Bearer " + os.environ["CF_API_TOKEN"],
            "Content-Type": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.load(response)["result"]
    except urllib.error.HTTPError as error:
        errors = json.load(error).get("errors", [])
        raise SystemExit(f"{method} failed: {[(e.get('code'), e.get('message')) for e in errors]}")


domains = f"/accounts/{ACCOUNT}/pages/projects/{PROJECT}/domains"
if HOST not in [d["name"] for d in call("GET", domains)]:
    call("POST", domains, {"name": HOST})
    print("address attached to the forward")

zone = call("GET", "/zones?name=lailarallc.com")[0]["id"]
records = [
    r for r in call("GET", f"/zones/{zone}/dns_records?name={HOST}")
    if r["type"] in ("A", "AAAA", "CNAME")
]
for r in records:
    print("old record:", r["type"], r["content"], "proxied" if r["proxied"] else "not proxied")

new = {"type": "CNAME", "name": HOST, "content": f"{PROJECT}.pages.dev", "proxied": True, "ttl": 1}
# A CNAME cannot sit beside other address records, so the extras go first.
for r in records[1:]:
    call("DELETE", f"/zones/{zone}/dns_records/{r['id']}")
if records:
    call("PUT", f"/zones/{zone}/dns_records/{records[0]['id']}", new)
else:
    call("POST", f"/zones/{zone}/dns_records", new)
print("new record: CNAME", new["content"])
