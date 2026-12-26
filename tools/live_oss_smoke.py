"""Repeat the live OSS proof with actual Meko CLI and Python SDK.

Run in a disposable cloud environment with a fresh Meko OSS instance on
127.0.0.1:17777, a synthetic-only default datapack and the generated local token.
This does not call or require Meko Cloud or any model provider.
"""
from __future__ import annotations
import argparse
import asyncio
import json
import os
from dataclasses import asdict
from pathlib import Path
import subprocess
import time
import uuid
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client
from handoff.cli import fixtures, load
from handoff.policy import resolve, ask
from handoff.meko import Meko, LOCAL_URL

async def read(token: str, run: str):
    header={'Authorization':'Bearer '+token,'User-Agent':'maintainer-handoff-smoke'}
    async with streamablehttp_client(LOCAL_URL,headers=header) as (r,w,_):
        async with ClientSession(r,w) as s:
            await s.initialize()
            agent='sdk-independent-reader'
            raw=await s.call_tool('datapack_list',{})
            if raw.isError: raise RuntimeError('datapack listing failed')
            p=raw.structuredContent or json.loads(raw.content[0].text)
            if isinstance(p,dict) and set(p)=={'result'}: p=p['result']
            if isinstance(p,str): p=json.loads(p)
            if not isinstance(p,list): raise RuntimeError('unexpected datapack response')
            defaults=[d for d in p if d.get('datapack_name')=='default']
            if len(defaults)!=1: raise RuntimeError('Use a fresh synthetic-only local default datapack')
            m=Meko(s,defaults[0]['datapack_id'])
            cid=await m.conversation(agent,uuid.uuid4().hex)
            records=await m.all(agent,cid)
            if len([x for x in records if x.run==run])!=6: raise RuntimeError('Expected six seeded records')
            out={}
            for issue,exp in load('expected.json').items():
                start=time.monotonic()
                matching=await m.search(run,issue,agent,cid)
                outcome=resolve(run,issue,records)
                if outcome.action!='ask_maintainer' and outcome.decision_id not in matching:
                    outcome=ask('Latest approved record not retrieved',outcome.matched_ids)
                out[issue]={**asdict(outcome),'expected':exp,'elapsed_ms':round((time.monotonic()-start)*1000)}
            return out


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--meko-cli',type=Path,required=True)
    p.add_argument('--meko-home',type=Path,required=True)
    p.add_argument('--run',default=None)
    args=p.parse_args()
    run=args.run or 'smoke-'+uuid.uuid4().hex
    token=(args.meko_home/'client.token').read_text().strip()
    # Pass only our synthetic fixture and scoped Meko home, not account credentials.
    env={'PATH':os.environ['PATH'],'MEKO_HOME':str(args.meko_home)}
    for record in fixtures(run):
        completed=subprocess.run([str(args.meko_cli.absolute()),'add_memory',record.encode()],env=env,
                                 capture_output=True,text=True,timeout=45)
        if completed.returncode: raise RuntimeError('CLI writer failed; do not blindly retry partial writes')
    results=asyncio.run(read(token,run))
    print(json.dumps({'mode':'live-meko-oss','writer':'meko-cli','reader':'python-sdk','run':run,'results':results},indent=2))
    return 0 if all(r['action']==r['expected'] for r in results.values()) else 1

if __name__=='__main__':
    raise SystemExit(main())
