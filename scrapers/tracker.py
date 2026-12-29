import argparse,json,os
from datetime import datetime,timezone
from pathlib import Path
from playwright.sync_api import sync_playwright
from .sources import official,store
from .notifications import send,configured
DATA=Path("public/data/stock.json")
def now(): return datetime.now(timezone.utc).isoformat()
def merge(previous, incoming, source, complete, stamp):
    result={p["id"]:dict(p) for p in previous}
    changes=[]
    for p in incoming:
        p=dict(p,checked_at=stamp,stale=False)
        old=result.get(p["id"])
        prior=(old or {}).get("last_known_status",(old or {}).get("status"))
        p["last_known_status"]=p["status"] if p["status"]!="unknown" else prior
        if p["status"]=="in_stock" and prior!="in_stock":
            changes.append(p)
        result[p["id"]]=p
    seen={p["id"] for p in incoming}
    for key,p in result.items():
        if p["source"]==source and key not in seen:
            if complete and source=="hmtwatches.store":
                p.update(status="out_of_stock",last_known_status="out_of_stock",evidence="Absent from complete in-stock catalogue",checked_at=stamp,stale=False)
            else: p["stale"]=True
    return list(result.values()),changes
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--dry-run",action="store_true",help="Scan and save without sending messages")
    parser.add_argument("--browser",default=os.getenv("CHROMIUM_PATH"))
    args=parser.parse_args()
    state=json.loads(DATA.read_text()) if DATA.exists() else {"products":[],"sources":{},"history":[],"pending":[]}
    stamp=now()
    pending=state.get("pending",[])
    history=state.get("history",[])
    channels=configured()
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=args.browser,headless=True)
        context=browser.new_context()
        for source,adapter in [("hmtwatches.in",official),("hmtwatches.store",store)]:
            try:
                items,complete,message=adapter(context)
                state["products"],events=merge(state["products"],items,source,complete,stamp)
                state["sources"][source]={"state":"ok" if complete else "partial","message":message,"checked_at":stamp}
                for p in events:
                    history.append({"id":p["id"],"name":p["name"],"source":source,"status":"in_stock","at":stamp})
                    if not args.dry_run:
                        for ch in channels: pending.append({"channel":ch,"product":p,"at":stamp})
            except Exception as exc:
                # Never log secrets or raw request URLs.
                state["sources"][source]={"state":"error","message":type(exc).__name__+": scan failed; previous results retained","checked_at":stamp}
                for p in state["products"]:
                    if p["source"]==source: p["stale"]=True
            print(source,state["sources"][source],flush=True)
        browser.close()
    state.update(updated_at=stamp,history=history[-300:],pending=pending)
    def persist():
        DATA.parent.mkdir(parents=True,exist_ok=True)
        tmp=DATA.with_suffix(".tmp")
        tmp.write_text(json.dumps(state,indent=2,ensure_ascii=False)+"\n")
        tmp.replace(DATA)
    persist()
    if not args.dry_run:
        for event in list(pending):
            p=event["product"]
            if event["channel"] not in channels: continue
            try:
                send(event["channel"],f"HMT stock alert: {p['name']}\n₹{p['price'] or '—'} • {p['source']}\n{p['url']}")
                pending.remove(event)
                persist()
            except Exception: print("Notification failed; queued for retry",flush=True)
    print(f"Saved {len(state['products'])} products")
if __name__=="__main__":main()
