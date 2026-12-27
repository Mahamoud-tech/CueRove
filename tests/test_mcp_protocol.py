"""Optional real protocol tests: run with the isolated MCP environment."""
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock
import asyncio,json,sys,tempfile,unittest
from local_api import LocalAPI
from mcp_bridge import CueRoveBridge
from mcp_server import create_server

try:
    from mcp import Client,StdioServerParameters
    from mcp.server import MCPServer  # noqa: F401
    SDK_AVAILABLE=True
except ImportError:SDK_AVAILABLE=False


@unittest.skipUnless(SDK_AVAILABLE,'Optional MCP SDK v2 is not installed in this environment.')
class MCPProtocolTests(unittest.TestCase):
    def test_real_stdio_handshake_discovery_and_read_only_call(self):
        with tempfile.TemporaryDirectory() as folder:
            async def exercise():
                params=StdioServerParameters(command=sys.executable,args=[str((Path(__file__).resolve().parents[1]/'src'/'cuerove')/'mcp_server.py'),'--data-dir',folder])
                async with Client(params,read_timeout_seconds=15) as client:
                    tools=(await client.list_tools()).tools
                    self.assertEqual(len(tools),5)
                    self.assertTrue(all(tool.annotations.read_only_hint for tool in tools))
                    result=await client.call_tool('cuerove_status',{})
                    self.assertFalse(result.is_error)
                    self.assertFalse(result.structured_content['connected'])
                    result=await client.call_tool('cuerove_export_clip',dict(source_id='a'*64,start_seconds=0,end_seconds=1))
                    self.assertTrue(result.is_error)
            asyncio.run(exercise())

    def test_sdk_schema_validation_live_api_and_explicit_write_tools(self):
        with tempfile.TemporaryDirectory() as folder:
            identity='a'*64
            store=SimpleNamespace(sources=lambda:[dict(id=identity,name='example.mp4',path='C:/private/source.mp4',collection='Test',duration=5.,status='ready')],bookmarks=lambda:[])
            queue=SimpleNamespace(jobs=lambda:[],start=Mock(return_value='prepared-job'))
            search=Mock(return_value=dict(matches=[dict(source_id=identity,start=1.,end=2.)]))
            api=LocalAPI(folder,store,queue,search,port=0)
            async def exercise():
                async with Client(create_server(CueRoveBridge(folder,api.port,True))) as client:
                    tools=(await client.list_tools()).tools;self.assertEqual(len(tools),7)
                    result=await client.call_tool('cuerove_list_videos',{})
                    self.assertFalse(result.is_error);self.assertNotIn('private',json.dumps(result.structured_content))
                    result=await client.call_tool('cuerove_search',dict(query='a knock',mode='invalid'))
                    self.assertTrue(result.is_error);search.assert_not_called()
                    result=await client.call_tool('cuerove_search',dict(query='a knock',mode='sound',source_ids=[identity]))
                    self.assertFalse(result.is_error);self.assertFalse(result.structured_content['human_verified'])
                    result=await client.call_tool('cuerove_prepare_videos',dict(source_ids=[identity]))
                    self.assertFalse(result.is_error);self.assertEqual(result.structured_content['job_id'],'prepared-job')
                    writes=[tool for tool in tools if not tool.annotations.read_only_hint]
                    self.assertEqual(len(writes),2)
                    result=await client.call_tool('cuerove_export_clip',dict(source_id=identity,start_seconds=0,end_seconds=31))
                    self.assertTrue(result.is_error)
            try:asyncio.run(exercise())
            finally:api.stop()
