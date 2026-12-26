"""Synthetic webhook projection, no network or external actions."""
from __future__ import annotations
import argparse, hashlib, json, re, sys
from collections import defaultdict

STATES=("created","packed","dispatched","delivered")
KEYS={"event_id","entity_id","sequence","state"}
ID=re.compile(r"^[a-z][a-z0-9-]{0,39}$")
GUIDES={"DUPLICATE":"retry-identity","ID_CONFLICT":"retry-identity","STALE":"monotonic-state",
        "VERSION_COLLISION":"version-collision","INVALID_TRANSITION":"version-collision","GAP":"missing-predecessor",
        "RELEASED":"missing-predecessor","ACCEPTED":None}

def parse(raw):
    if not isinstance(raw,str) or not raw.strip() or len(raw.encode())>48_000: raise ValueError("Nonempty JSONL ≤48 KB")
    events=[]
    for row,line in enumerate(raw.splitlines(),1):
        if not line.strip(): continue
        e=json.loads(line)
        if not isinstance(e,dict) or set(e)!=KEYS: raise ValueError(f"row {row}: invalid fields")
        if any(not isinstance(e[k],str) or not ID.fullmatch(e[k]) for k in ("event_id","entity_id")): raise ValueError(f"row {row}: invalid ID")
        if type(e["sequence"]) is not int or not 1<=e["sequence"]<=4: raise ValueError(f"row {row}: invalid sequence")
        if not isinstance(e["state"],str) or e["state"] not in STATES: raise ValueError(f"row {row}: invalid state")
        events.append({**e,"row":row})
    if len(events)>100:raise ValueError("At most 100 events")
    return events

def digest(e):
    return hashlib.sha256(json.dumps({k:e[k] for k in KEYS},sort_keys=True,separators=(",",":")).encode()).hexdigest()

def reconcile(raw):
    seen={}; current={}; accepted=defaultdict(dict); frozen=defaultdict(dict); pending=defaultdict(lambda:defaultdict(list))
    findings=[]
    def result(e,decision,**more):
        findings.append({"row":e["row"],"event_id":e["event_id"],"entity_id":e["entity_id"],"sequence":e["sequence"],
                         "decision":decision,"guide":GUIDES[decision],**more})
    def apply(e,release_row=None):
        key=e["entity_id"]; v=e["sequence"]
        if e["state"]!=STATES[v-1]:
            result(e,"INVALID_TRANSITION",expected=STATES[v-1]);return False
        accepted[key][v]=e;current[key]=v
        result(e,"RELEASED" if release_row is not None else "ACCEPTED",**({"trigger_row":release_row} if release_row is not None else {}))
        return True
    def drain(key,trigger):
        while True:
            nxt=current.get(key,0)+1
            group=pending[key].pop(nxt,[])
            if not group:return
            if len(group)>1:
                frozen[key][nxt]=[x["row"] for x in group]
                for e in group:result(e,"VERSION_COLLISION",competing_rows=[x["row"] for x in group if x is not e])
                return
            if not apply(group[0],trigger):return
    for e in parse(raw):
        ident=e["event_id"]; key=e["entity_id"]; v=e["sequence"]; d=digest(e)
        if ident in seen:
            prev,old=seen[ident]
            result(e,"DUPLICATE" if old==d else "ID_CONFLICT",original_row=prev["row"])
            continue
        seen[ident]=(e,d)
        cv=current.get(key,0)
        if v in frozen[key]:
            result(e,"VERSION_COLLISION",competing_rows=frozen[key][v]);continue
        if v<cv:
            result(e,"STALE",current_row=accepted[key][cv]["row"],current_sequence=cv)
        elif v==cv:
            result(e,"VERSION_COLLISION",competing_rows=[accepted[key][cv]["row"]])
        elif v>cv+1:
            pending[key][v].append(e);result(e,"GAP",expected_sequence=cv+1)
        else:
            if apply(e):drain(key,e["row"])
    return {"findings":findings,"projection":{k:{"sequence":v,"state":accepted[k][v]["state"]} for k,v in sorted(current.items())},
            "pending_rows":sorted(e["row"] for groups in pending.values() for group in groups.values() for e in group),
            "scope":"Synthetic example, not producer authority or external side effects."}

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("path");a=p.parse_args()
    try:
        with open(a.path,encoding="utf-8") as f: print(json.dumps(reconcile(f.read()),indent=2,sort_keys=True))
    except (ValueError,OSError) as e:print(f"Invalid input: {e}",file=sys.stderr);sys.exit(2)
