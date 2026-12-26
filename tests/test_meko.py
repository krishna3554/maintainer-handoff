import json
from types import SimpleNamespace
import unittest
from handoff.cli import fixtures
from handoff.meko import Meko, MemoryError

class FakeSession:
    def __init__(self, responses): self.responses=iter(responses);self.calls=[]
    async def call_tool(self,name,arguments,**kwargs):
        self.calls.append((name,arguments))
        p=next(self.responses)
        return SimpleNamespace(isError=False,structuredContent={'result':json.dumps(p)},content=[])

class MekoContractTests(unittest.IsolatedAsyncioTestCase):
    async def test_write_returns_real_receipt_shape(self):
        d=fixtures('run')[0]
        s=FakeSession([{'results':[{'id':'mem-1','memory':d.encode(),'event':'ADD'}]}])
        result=await Meko(s,'demo-pack').add(d,'codex','conv-a')
        self.assertEqual(result['memory_id'],'mem-1')
        self.assertEqual(s.calls[0][1]['datapack_id'],'demo-pack')
    async def test_inventory_and_search_response_shapes(self):
        d1,d2=fixtures('run')[:2]
        s=FakeSession([{'results':[{'id':'m1','memory':d1.encode()}]},
            {'memories':[{'id':'m1','data':d1.encode()}],'total':2,'total_pages':2},
            {'memories':[{'id':'m2','data':d2.encode()}],'total':2,'total_pages':2}])
        m=Meko(s,'demo-pack')
        self.assertEqual(await m.search('run',d1.issue,'reader','conv-b'),[d1.decision_id])
        self.assertEqual(await m.all('reader','conv-b'),[d1,d2])
        self.assertEqual(s.calls[-1][1]['page'],2)
    async def test_inventory_detects_changed_count(self):
        d=fixtures('run')[0]
        s=FakeSession([{'memories':[{'id':'m1','data':d.encode()}],'total':2,'total_pages':2},
            {'memories':[],'total':1,'total_pages':1}])
        with self.assertRaises(MemoryError): await Meko(s,'demo').all('reader','conv')
    async def test_missing_write_receipt_fails(self):
        with self.assertRaises(MemoryError): await Meko(FakeSession([{'status':'ok'}]),'demo').add(fixtures('run')[0],'a','c')
    async def test_error_is_not_empty_search(self):
        with self.assertRaises(MemoryError): await Meko(FakeSession([{'error':'free_tier_limit_reached'}]),'demo').search('r','i','a','c')
