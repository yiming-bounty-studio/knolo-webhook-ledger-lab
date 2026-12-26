"""Independently verify immutable shipped receipts and their expected guide mapping."""
import hashlib,json,tempfile
from pathlib import Path
from receipt_demo import ROOT,EVID,QUERIES,call,jsoncall
from ledger import reconcile

def check_mapping(bundle,term):
    receipt=bundle["receipt"]
    actual=receipt["queryResult"]["plan"]["textQuery"]
    if receipt["query"]!=f'"{term}"' or actual["mode"]!="all" or actual["terms"]!=[{"text":term,"phrase":True}]:
        raise ValueError("Receipt belongs to another rule query")
    if receipt["match"]!="all" or receipt["hitCount"]!=1 or bundle["redacted"]!={"caller":True} or "caller" in receipt:
        raise ValueError("Receipt did not return exact caller-redacted match")

def main():
    summary=json.loads((EVID/"receipt-summary.json").read_text())
    image=EVID/"skills.v5"
    assert hashlib.sha256(image.read_bytes()).hexdigest()==summary["imageSha256"]
    parsed={}
    with tempfile.TemporaryDirectory(prefix="webhook-ledger-check-",dir=ROOT) as tmp:
        home=Path(tmp)
        for guide,term in QUERIES.items():
            path=EVID/(guide+".receipt.json")
            bundle=json.loads(path.read_text());check_mapping(bundle,term);parsed[guide]=bundle
            verified=jsoncall("knolo",["receipt","verify",path,"--pack",image],home)
            cited=jsoncall("knolo",["receipt","cite",path,"--pack",image],home)
            assert verified==json.loads((EVID/(guide+".verify.json")).read_text())
            assert cited==json.loads((EVID/(guide+".cite.json")).read_text())
        substitutions=0
        for guide,term in QUERIES.items():
            for other,bundle in parsed.items():
                if other==guide:continue
                try:check_mapping(bundle,term)
                except ValueError:substitutions+=1
                else:raise AssertionError("Wrong-query receipt accepted")
        tampered=home/"changed.v5";raw=bytearray(image.read_bytes());raw[-1]^=1;tampered.write_bytes(raw)
        first=EVID/"retry-identity.receipt.json"
        for action in ("verify","cite"):
            assert call("knolo",["receipt",action,first,"--pack",tampered],home,ok=False).returncode!=0
    model=reconcile((ROOT/"fixtures/parcel.jsonl").read_text())
    assert model==json.loads((EVID/"ledger-result.json").read_text())
    print(f"PASS: four immutable shipped receipts verify + cite, {substitutions} wrong-query pairs rejected, verify AND cite reject changed image, deterministic fixture result unchanged.")
if __name__=="__main__":main()
