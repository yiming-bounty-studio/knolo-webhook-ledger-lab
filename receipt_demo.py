"""Build and mount actual Knolo image; query each rule with stdio, export/verify/cite.
Only caller-redacted synthetic receipts are copied into the evidence directory.
"""
from pathlib import Path
import hashlib,json,os,shutil,subprocess,tempfile,threading,queue
from ledger import reconcile

ROOT=Path(__file__).resolve().parent
EVID=ROOT/"evidence"
QUERIES={
 "retry-identity":"webhook retry identity",
 "monotonic-state":"webhook monotonic state",
 "version-collision":"webhook version collision",
 "missing-predecessor":"webhook missing predecessor",
}
BINS={name:ROOT/f"node_modules/@knolo/{package}/bin/{name}.mjs" for name,package in [("knolo","cli"),("knolo-box","box"),("knolo-mcp","mcp")]}
def call(bin,args,home,ok=True):
 p=subprocess.run(["node",str(BINS[bin]),*map(str,args)],capture_output=True,text=True,timeout=30,
                  env={"PATH":os.environ["PATH"],"HOME":str(home),"LANG":"C.UTF-8"})
 if ok and p.returncode:raise RuntimeError(f"{bin} failed: {p.stderr[:400]}")
 return p
def jsoncall(bin,args,home):
 return json.loads(call(bin,args,home).stdout)

def build():
 EVID.mkdir(exist_ok=True)
 for bin in BINS.values():
  if not bin.exists():raise SystemExit("Install pinned dependencies first: npm ci --ignore-scripts --no-audit --no-fund")
 with tempfile.TemporaryDirectory(prefix="webhook-ledger-",dir=ROOT) as temp:
  lab=Path(temp); pub=lab/"publisher"; rec=lab/"receiver"; out=lab/"export"
  for x in [pub/"managed-skills",rec/"audit",rec/"image",out]:x.mkdir(parents=True)
  cfg=pub/"box.config.json"
  jsoncall("knolo-box",["init","--config",cfg,"--skills",ROOT/"skills","--managed-skills",pub/"managed-skills","--agent","publisher"],pub)
  jsoncall("knolo-box",["build","--config",cfg],pub)
  exp=jsoncall("knolo-box",["export","--config",cfg,"--out",out,"--license","Apache-2.0"],pub)
  assert exp["ok"] and exp["findings"]==[] and len(exp["images"])==1 and exp["images"][0]["scope"]=="skills"
  image=rec/"image/skills.v5";policy=rec/"image/policy.json"
  shutil.copy(out/"skills.v5",image);shutil.copy(pub/".knolo/box/policy.json",policy)
  pin=hashlib.sha256(image.read_bytes()).hexdigest(); root=jsoncall("knolo",["verify",image],rec)["stateRoot"]
  assert pin==exp["images"][0]["sha256"] and root==exp["images"][0]["stateRoot"]
  config=rec/"knolo-mcp.json"
  mounted=jsoncall("knolo",["mount","add","sha256:"+pin,"--path",image,"--policy",policy,"--config",config,"--id","skills","--agent","receiver","--audit-dir",rec/"audit"],rec)
  assert mounted["ok"] and mounted["stateRoot"]==root
  # New subprocess uses only isolated receiver HOME and explicit config.
  proc=subprocess.Popen(["node",str(BINS["knolo-mcp"]),"--config",str(config)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,
                        env={"PATH":os.environ["PATH"],"HOME":str(rec),"LANG":"C.UTF-8"})
  replies=queue.Queue()
  def reader():
   for line in proc.stdout:replies.put(json.loads(line))
  threading.Thread(target=reader,daemon=True).start()
  counter=0
  def rpc(method,params,notify=False):
   nonlocal counter
   counter+=1
   req={"jsonrpc":"2.0","method":method,"params":params}
   if not notify:req["id"]=counter
   proc.stdin.write(json.dumps(req)+"\n");proc.stdin.flush()
   if notify:return
   reply=replies.get(timeout=15)
   assert reply.get("id")==counter and "error" not in reply,reply
   return reply["result"]
  def tool(name,arguments):
   result=rpc("tools/call",{"name":name,"arguments":arguments})
   assert not result.get("isError"),result
   return result["structuredContent"]
  summary={"imageSha256":pin,"stateRoot":root,"versions":{"cli":"6.2.11","box":"0.1.2","mcp":"0.2.4"},"queries":{},"export":{"ok":True,"scope":"skills","findingCount":0}}
  try:
   rpc("initialize",{"protocolVersion":"2025-11-25","capabilities":{},"clientInfo":{"name":"webhook-ledger-lab","version":"0.1.0"}})
   rpc("notifications/initialized",{},notify=True)
   assert {"knolo_search","knolo_get","knolo_verify","knolo_status"} <= {t["name"] for t in rpc("tools/list",{})["tools"]}
   for guide,term in QUERIES.items():
    searched=tool("knolo_search",{"query":f'"{term}"',"imageIds":["skills"],"limit":3})
    hit=next(h for h in searched["hits"] if f"skills/{guide}/SKILL.md" in h["excerpt"] and h["match"]=="all")
    assert hit["stateRoot"]==root
    fetched=tool("knolo_get",{"imageId":"skills","objectId":hit["objectId"],"stateRoot":root})
    # Assert get returned same actual content, not merely a search success.
    assert term.upper() in json.dumps(fetched,ensure_ascii=False).upper()
    receipt_id=hit["receiptId"]
    bundle=lab/(guide+".receipt.json")
    jsoncall("knolo",["receipt","export",receipt_id,"--config",config,"--out",bundle,"--redact"],rec)
    verified=jsoncall("knolo",["receipt","verify",bundle,"--pack",image],rec)
    cited=jsoncall("knolo",["receipt","cite",bundle,"--pack",image],rec)
    assert verified["ok"] and verified["redactedCaller"] and verified["stateRoot"]==root and verified["byteSha256"]==pin and verified["integrity"]=="record-and-replay"
    assert cited["pack"]["stateRoot"]==root and cited["pack"]["byteSha256"]==pin
    # A receipt pin binds the image. Test tamper refusal separately; no fabricated evidence.
    shutil.copy(bundle,EVID/(guide+".receipt.json"))
    (EVID/(guide+".verify.json")).write_text(json.dumps(verified,indent=2)+"\n")
    (EVID/(guide+".cite.json")).write_text(json.dumps(cited,indent=2)+"\n")
    summary["queries"][guide]={"query":term,"receiptId":receipt_id,"match":"all","verified":True,"cited":True,"source":f"skills/{guide}/SKILL.md"}
   for name in ("knolo_verify","knolo_status"):
    r=tool(name,{})
    assert root in json.dumps(r),r
    summary[name+"PinMatches"]=True
  finally:
   proc.terminate();proc.communicate(timeout=5)
  tampered=lab/"tampered.v5"; bytes_=bytearray(image.read_bytes());bytes_[-1]^=1;tampered.write_bytes(bytes_)
  rejected=call("knolo",["receipt","verify",EVID/"retry-identity.receipt.json","--pack",tampered],rec,ok=False)
  assert rejected.returncode!=0
  summary["tamperedImageRejected"]=True
  shutil.copy(image,EVID/"skills.v5");shutil.copy(policy,EVID/"policy.json")
  (EVID/"receipt-summary.json").write_text(json.dumps(summary,indent=2)+"\n")
  (EVID/"ledger-result.json").write_text(json.dumps(reconcile((ROOT/"fixtures/parcel.jsonl").read_text()),indent=2)+"\n")
  print(json.dumps(summary,indent=2))
if __name__=="__main__":build()
