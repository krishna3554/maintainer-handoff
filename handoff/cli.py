"""Run the controlled handoff demo and export reproducible evidence."""
from __future__ import annotations
import argparse
import asyncio
from dataclasses import asdict
import json
from pathlib import Path
import sys
import time
import uuid
from .meko import connect, MemoryError, backend_mode
from .policy import Decision, resolve, ask

ROOT=Path(__file__).resolve().parent.parent
FIXTURES=ROOT/'fixtures'

def load(name): return json.loads((FIXTURES/name).read_text())
def fixtures(run): return [Decision(run=run,**d) for d in load('approved.json')]
def emit(data): print(json.dumps(data, indent=2, sort_keys=True))

def score(rows):
    return {'cases':len(rows), 'correct':sum(r['actual']==r['expected'] for r in rows),
            'unnecessary_patch_proposals':sum(r['actual']=='prepare_patch' and r['expected']!='prepare_patch' for r in rows),
            'unnecessary_clarifications':sum(r['actual']=='ask_maintainer' and r['expected']!='ask_maintainer' for r in rows)}

def comparison(run, outcomes, mode):
    expected=load('expected.json')
    variants={}
    for label in ('stateless-ask-all','stateless-patch-all','handoff'):
        rows=[]
        for issue, exp in expected.items():
            actual=outcomes[issue]['action'] if label=='handoff' else ('ask_maintainer' if label=='stateless-ask-all' else 'prepare_patch')
            rows.append({'issue':issue,'actual':actual,'expected':exp})
        variants[label]={'metrics':score(rows),'cases':rows}
    return {'run':run,'mode':mode,'description':'Synthetic policy comparison, not an LLM or production benchmark.',
            'variants':variants,'handoff_evidence':outcomes}

async def seed(run, writer):
    receipts=[]
    async with connect() as meko:
        cid=await meko.conversation(writer, f'{run}-{writer}-seed')
        # Never rerun seed after an ambiguous write failure; start a new run ID.
        for d in fixtures(run):
            receipts.append(await meko.add(d,writer,cid))
    return {'run':run,'writer':writer,'conversation_id':cid,'receipts':receipts}

async def live_decide(run, issue, reader, *, log=False):
    started=time.monotonic()
    try:
        async with connect() as meko:
            cid=await meko.conversation(reader,f'{run}-{reader}-{uuid.uuid4().hex}')
            matching=None
            # Search may be eventually indexed. Bounded retry only on no matches.
            for pause in (0,2,4):
                if pause: await asyncio.sleep(pause)
                matching=await meko.search(run,issue,reader,cid)
                if matching: break
            inventory=await meko.all(reader,cid)
            outcome=resolve(run,issue,inventory)
            if outcome.action!='ask_maintainer' and outcome.decision_id not in (matching or []):
                outcome=ask('Latest approved record was not retrieved by search. Check indexing or ask the maintainer.',outcome.matched_ids)
            out={**asdict(outcome),'agent':reader,'conversation_id':cid,'search_ids':matching,'mode':backend_mode(),'elapsed_ms':round((time.monotonic()-started)*1000)}
            if log:
                await meko.log(reader,cid,issue,out)
            return out
    except MemoryError as exc:
        return {**asdict(ask(str(exc))), 'agent':reader,'mode':'blocked','elapsed_ms':round((time.monotonic()-started)*1000)}

async def main_async(args):
    if args.command=='demo':
        rec=fixtures(args.run)
        outcomes={t['issue']:asdict(resolve(args.run,t['issue'],rec)) for t in load('tickets.json')}
        emit(comparison(args.run,outcomes,'offline-fixture'))
    elif args.command=='seed':
        emit(await seed(args.run,args.writer))
    elif args.command=='decide':
        outcome=await live_decide(args.run,args.issue,args.reader,log=args.log)
        emit(outcome)
        if outcome['mode']=='blocked': return 2
    elif args.command=='live-benchmark':
        outcomes={}
        for t in load('tickets.json'):
            outcomes[t['issue']]=await live_decide(args.run,t['issue'],args.reader,log=args.log)
        emit(comparison(args.run,outcomes,backend_mode() if all(x['mode']==backend_mode() for x in outcomes.values()) else 'blocked-live-meko'))
        if any(x['mode']=='blocked' for x in outcomes.values()): return 2
    elif args.command=='check':
        async with connect() as meko:
            tools=await meko.session.list_tools()
            names={t.name for t in tools.tools}
            required={'conversation_create','memory_add','memory_search','memory_get_all','conversation_add_message'}
            missing=required-names
            if missing: raise MemoryError('Missing required Meko tools: '+', '.join(sorted(missing)))
            cid=await meko.conversation('connection-check',f'check-{uuid.uuid4().hex}')
            p=await meko.call('datapack_describe',include_status=True,conversation_id=cid)
            # Do not dump datapack contents or credentials.
            emit({'connected':True,'required_tools':sorted(required),'datapack_describe_received':bool(p)})
    return 0

def parse_args():
    p=argparse.ArgumentParser(prog='maintainer-handoff')
    sub=p.add_subparsers(dest='command',required=True)
    for name in ('demo','seed','decide','live-benchmark','check'):
        s=sub.add_parser(name)
        if name!='check': s.add_argument('--run',required=True,help='Unique synthetic experiment ID')
        if name=='seed': s.add_argument('--writer',default='codex-writer')
        if name in ('decide','live-benchmark'):
            s.add_argument('--reader',default='independent-reader')
            s.add_argument('--log',action='store_true',help='Store synthetic decision traces in Meko')
        if name=='decide': s.add_argument('--issue',required=True)
    return p.parse_args()

def main():
    try: return asyncio.run(main_async(parse_args()))
    except MemoryError as exc:
        print(f'Blocked: {exc}',file=sys.stderr)
        return 2

if __name__=='__main__': raise SystemExit(main())
