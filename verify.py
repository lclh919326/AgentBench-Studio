from bench import cases, roles
from pathlib import Path
import json
rows=json.loads(Path(__file__).with_name("results.json").read_text(encoding="utf-8-sig"))
assert len(rows)==len({(r["id"],r["mode"]) for r in rows})==90
for r in rows:
    assert 1<=r["id"]<=30 and r["mode"] in range(3)
    l,q,a=cases[r["id"]-1]
    assert (q,a)==(r["question"],r["truth"])
    assert r["answer"]==r["trace"][-1]["answer"]
    assert (r["answer"]==a)==(not r["issue"])
    assert [t["role"] for t in r["trace"]]==[[roles[1]],roles,[[roles[1]],roles[1:],roles][l-1]][r["mode"]]
for m in range(3):
    group=[r for r in rows if r["mode"]==m]
    assert sum(r["tokens"] for r in group)==[4988,20101,13455][m]
    assert sum(not r["issue"] for r in group)==[24,30,30][m]
assert [(r["id"],r["mode"]) for r in rows if len(r["trace"])>1 and r["trace"][-2]["answer"]!=r["answer"]]==[(9,2)]
print("Verified 90 records and all role sequences")

