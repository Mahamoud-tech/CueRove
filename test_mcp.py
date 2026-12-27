from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock
import json,tempfile,unittest
from local_api import LocalAPI
from mcp_bridge import CueRoveBridge,BridgeError,source_ids
from mcp_server import connection_config


class MCPBridgeTests(unittest.TestCase):
    def setUp(self):
        self.folder=tempfile.TemporaryDirectory();self.root=Path(self.folder.name)
        self.identity='a'*64
        hit=dict(source_id=self.identity,source_name='example.mp4',start=1.,end=2.,query='hello',kind='speech')
        store=SimpleNamespace(sources=lambda:[dict(id=self.identity,name='example.mp4',path='C:/private/original.mp4',collection='Demo',duration=5.,status='ready')],
                              bookmarks=lambda:[dict(id='bookmark',hit=json.dumps(hit),note='A user note')])
        queue=SimpleNamespace(jobs=lambda:[dict(id='job',status='error',total=1,done=1,error='C:/private/unavailable.mp4')],start=Mock(return_value='new-job'))
        self.search=Mock(return_value=dict(query='hello',matches=[hit,hit],human_verified=True))
        self.api=LocalAPI(self.root,store,queue,self.search,port=0)
        self.bridge=CueRoveBridge(self.root,self.api.port)

    def tearDown(self):self.api.stop();self.folder.cleanup()

    def test_status_and_source_listing_hide_original_paths_and_token(self):
        self.assertTrue(self.bridge.status()['connected'])
        data=self.bridge.videos('Demo');self.assertEqual(data['total'],1)
        self.assertNotIn('path',data['videos'][0]);self.assertNotIn(self.api.token,json.dumps(data))
        self.assertEqual(self.bridge.videos('Other')['videos'],[])

    def test_search_preserves_description_limits_results_and_uncertainty(self):
        result=self.bridge.search('a person lifting a charger','visual',[self.identity],limit=1)
        self.search.assert_called_once_with(dict(query='a person lifting a charger',mode='visual',source_ids=[self.identity]))
        self.assertEqual(len(result['matches']),1);self.assertFalse(result['human_verified'])
        self.assertIn('not proof',result['note'])

    def test_read_only_mode_blocks_writes_and_enabled_preparation_uses_existing_service(self):
        with self.assertRaisesRegex(BridgeError,'disabled'):self.bridge.prepare([self.identity])
        bridge=CueRoveBridge(self.root,self.api.port,True)
        self.assertEqual(bridge.prepare([self.identity]),{'job_id':'new-job'})
        self.api.queue.start.assert_called_once_with([self.identity])

    def test_invalid_sources_modes_and_clip_times_fail_before_service_calls(self):
        for ids in [[],['../escape'],[123],['a'*64]*51]:
            with self.assertRaises(BridgeError):source_ids(ids)
        with self.assertRaises(BridgeError):self.bridge.search('x','invalid')
        with self.assertRaises(BridgeError):self.bridge.export(self.identity,0.,float('nan'))
        with self.assertRaises(BridgeError):self.bridge.export(self.identity,0.,31.)
        with self.assertRaises(BridgeError):self.bridge.export(self.identity,3.,2.)
        self.search.assert_not_called()

    def test_read_bookmarks_and_jobs_without_returning_source_error_paths(self):
        self.assertEqual(self.bridge.bookmarks()['bookmarks'][0]['note'],'A user note')
        jobs=self.bridge.jobs();self.assertTrue(jobs['jobs'][0]['has_error'])
        self.assertNotIn('private',json.dumps(jobs))

    def test_offline_and_invalid_token_return_actionable_errors_without_secret(self):
        (self.root/'api-token.txt').write_text('wrong-secret')
        result=self.bridge.status();self.assertFalse(result['connected'])
        self.assertNotIn('wrong-secret',json.dumps(result))
        (self.root/'api-token.txt').unlink()
        self.assertIn('Start local API',self.bridge.status()['message'])

    def test_client_configuration_has_no_token_and_writes_are_explicit(self):
        config=connection_config(self.root)
        self.assertNotIn('--allow-writes',config['mcpServers']['cuerove']['args'])
        self.assertNotIn(self.api.token,json.dumps(config))
        self.assertIn('--allow-writes',connection_config(self.root,True)['mcpServers']['cuerove']['args'])
