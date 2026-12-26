"""Minimal official Meko Streamable HTTP MCP adapter, scoped to a demo datapack."""
from __future__ import annotations
import asyncio
import json
import os
from datetime import timedelta
from contextlib import asynccontextmanager
from .policy import Decision, PREFIX

URL = 'https://mcp.mekodata.ai/mcp'
LOCAL_URL = 'http://127.0.0.1:17777/mcp'

def backend_mode():
    return 'live-meko-oss' if os.environ.get('MEKO_LOCAL') == '1' else 'live-meko'

class MemoryError(RuntimeError): pass

class Meko:
    def __init__(self, session, datapack_id):
        self.session = session
        self.datapack_id = datapack_id

    async def call(self, name, **kwargs):
        try:
            result = await self.session.call_tool(name, {'datapack_id':self.datapack_id, **kwargs}, read_timeout_seconds=timedelta(seconds=40))
            if result.isError:
                raise MemoryError(f'{name} returned an error')
            payload = result.structuredContent
            if payload is None:
                parts = [c.text for c in result.content if c.type == 'text']
                if len(parts) != 1: raise MemoryError(f'{name}: unexpected content format')
                payload = json.loads(parts[0])
            if isinstance(payload, dict) and set(payload) == {'result'}:
                payload = payload['result']
            if isinstance(payload, str):
                payload = json.loads(payload)
            if not isinstance(payload, dict) or payload.get('error') or payload.get('detail'):
                raise MemoryError(f'{name}: missing/failed response')
            return payload
        except (asyncio.CancelledError, KeyboardInterrupt):
            raise
        except Exception as e:
            # Never echo transport exceptions, which could include headers or URLs.
            raise MemoryError(f'{name}: {type(e).__name__}') from None

    async def conversation(self, agent, session_id):
        p = await self.call('conversation_create', agent_id=agent, session_id=session_id, title='Maintainer Handoff synthetic demo')
        cid = p.get('conversation_id') or p.get('id')
        if not isinstance(cid, str) or not cid: raise MemoryError('missing conversation ID')
        return cid

    async def add(self, record: Decision, agent: str, conversation_id: str):
        p = await self.call('memory_add', text=record.encode(), agent_id=agent, conversation_id=conversation_id)
        rows=p.get('results')
        if not isinstance(rows,list) or len(rows)!=1 or not isinstance(rows[0],dict):
            raise MemoryError('No verifiable memory write receipt')
        row=rows[0]
        if row.get('memory') != record.encode() or not isinstance(row.get('id'),str):
            raise MemoryError('Memory receipt does not match exact approved record')
        return {'decision_id':record.decision_id, 'memory_id':row['id']}

    async def search(self, run, issue, agent, conversation_id):
        p = await self.call('memory_search', query=f'MH1 {run} {issue} maintainer decision', agent_id=agent, conversation_id=conversation_id, limit=10)
        rows = p.get('results')
        if not isinstance(rows,list): raise MemoryError('missing search results')
        return [d.decision_id for d in decode_rows(rows) if d.run == run and d.issue == issue]

    async def all(self, agent, conversation_id):
        """Validate latest revisions against a complete paginated memory inventory.

        Dedicated synthetic datapack only; arbitrary project data is never needed.
        """
        records=[]
        total=None
        seen=set()
        for page in range(1, 51):
            p=await self.call('memory_get_all', agent_id=agent, conversation_id=conversation_id, page=page, page_size=100)
            rows = p.get('memories', p.get('results'))
            if not isinstance(rows,list): raise MemoryError('missing memory inventory')
            if total is None: total=p.get('total')
            if type(total) is not int or p.get('total')!=total: raise MemoryError('inventory changed during read')
            for row in rows:
                if not isinstance(row,dict) or not isinstance(row.get('id'),str) or row['id'] in seen:
                    raise MemoryError('invalid or duplicate inventory row; retry snapshot')
                seen.add(row['id'])
            records.extend(decode_rows(rows))
            pages=p.get('total_pages')
            if type(pages) is not int or pages < 0: raise MemoryError('missing pagination metadata')
            if page >= pages:
                if len(seen)!=total: raise MemoryError('inventory count mismatch')
                return records
        raise MemoryError('inventory scan exceeded demo limit')

    async def log(self, agent, conversation_id, issue, outcome):
        return await self.call('conversation_add_message', conversation_id=conversation_id, agent_id=agent,
                               input=f'Synthetic ticket {issue}', output=json.dumps(outcome,sort_keys=True),
                               metadata={'demo':'maintainer-handoff','source':'policy-gate'})


def decode_rows(rows):
    out=[]
    for row in rows:
        if isinstance(row, str): text=row
        elif isinstance(row,dict):
            text=next((row[k] for k in ('data','text','content','memory') if isinstance(row.get(k),str)),None)
        else: text=None
        if text is None: raise MemoryError('unrecognized memory row shape')
        if isinstance(text,str) and text.startswith(PREFIX):
            try: out.append(Decision.decode(text))
            except (ValueError,TypeError,KeyError): raise MemoryError('malformed handoff record') from None
    return out

@asynccontextmanager
async def connect():
    from mcp import ClientSession
    from mcp.client.streamable_http import streamablehttp_client
    local = backend_mode() == 'live-meko-oss'
    key=os.environ.get('MEKO_LOCAL_TOKEN' if local else 'MEKO_API_KEY','')
    datapack=os.environ.get('MEKO_DATAPACK_ID','')
    if not datapack or not key or (not local and not key.startswith('mko_tkn_')):
        raise MemoryError('Set the appropriate Meko token and MEKO_DATAPACK_ID for a dedicated demo datapack.')
    url=LOCAL_URL if local else URL
    headers={'Authorization':f'Bearer {key}','User-Agent':'maintainer-handoff/0.1'}
    try:
        async with streamablehttp_client(url,headers=headers,timeout=30,sse_read_timeout=40) as (read,write,_):
            async with ClientSession(read,write) as session:
                await session.initialize()
                yield Meko(session,datapack)
    except (asyncio.CancelledError,KeyboardInterrupt): raise
    except MemoryError: raise
    except Exception as e: raise MemoryError(f'Meko connection failed ({type(e).__name__})') from None
