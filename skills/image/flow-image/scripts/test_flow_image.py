import importlib.util,unittest,tempfile,contextlib,io,sys,json,subprocess
from unittest.mock import patch
from pathlib import Path
from urllib.parse import urlencode
class DriverTests(unittest.TestCase):
 def dom(self,source,ambiguous=False,**options):
  fixture=Path(__file__).with_name('dom_fixture.cjs')
  result=subprocess.run(['node',str(fixture)],input=json.dumps({'source':source,'ambiguous':ambiguous,**options}),text=True,capture_output=True,check=True)
  return json.loads(result.stdout)
 def test_asb_asset_and_composer_chip_resolve_to_exact_grid_media_id(self):
  m=self.load();mid='cd82b996-cc81-40f8-bd2a-fee0f96556f0'
  self.assertEqual(self.dom(m.ASSET_OPTIONS_JS),[{'name':'reference.jpg','id':mid}])
  self.assertEqual(self.dom(m.REFS_JS),[{'busy':False,'width':896,'height':1200,'id':mid}])
 def test_verified_asb_identity_survives_grid_virtualization(self):
  m=self.load()
  self.assertEqual(self.dom(m.ASSET_OPTIONS_JS,hideGridAfterFirstResolution=True),[{'name':'reference.jpg','id':'cd82b996-cc81-40f8-bd2a-fee0f96556f0'}])
 def test_offscreen_cached_reference_is_verified_in_library_and_search_is_restored(self):
  m=self.load();wanted='11111111-1111-4111-8111-111111111111';state={'picker':True,'exposed':False,'attached':False,'query':''}
  def snap(page):
   text='uid=library textbox "搜索"\nuid=back button "返回"\nuid=add button "在提示框中添加素材"'
   return text+('\nuid=picker listbox "资源列表"\nuid=search textbox "搜索资源"' if state['picker'] else '')
  def cli(command,page,*args,**kw):
   if command=='press_key':state['picker']=False
   elif command=='click' and args[0]=='back':state.update(query='',exposed=False)
   elif command=='click':state['picker']=True
   elif command=='fill' and args[0]=='library':state.update(query=args[1],exposed=True)
  def browser(page,source):
   if source==m.ASSET_OPTIONS_JS:return [{'name':'reference.jpg','id':wanted if state['exposed'] else None}]
   if source==m.REFS_JS:return [{'id':wanted,'busy':False,'width':896,'height':1200}] if state['attached'] else []
   if 'matches[0].click()' in source:state['attached']=True;return wanted
   if 'input[aria-label' in source:return {'url':m.PROJECT_URL,'value':'','active':False}
   return state['exposed']
  m.snapshot=snap;m.run_cli=cli;m.evaluate=browser
  import itertools
  ticks=itertools.count()
  with patch.object(m.time,'sleep'),patch.object(m.time,'monotonic',side_effect=lambda:next(ticks)):
   try:result=m.select_reference(8,{'media_id':wanted,'name':'reference.jpg'},1)
   except RuntimeError as e:self.fail('A cached ASB asset outside the current grid must be resolved through verified library IDs: '+str(e))
  self.assertEqual(result['media_id'],wanted);self.assertTrue(state['attached']);self.assertEqual(state['query'],'')
 def test_library_recovery_does_not_restore_over_user_navigation(self):
  m=self.load();states=iter([{'url':m.PROJECT_URL,'value':'','active':False},None]);actions=[]
  m.evaluate=lambda page,source:next(states) if source==m.PROJECT_SEARCH_JS else True
  m.snapshot=lambda page:'uid=search textbox "搜索"\nuid=back button "返回"'
  m.run_cli=lambda *a,**k:actions.append(a)
  with self.assertRaisesRegex(RuntimeError,'changed'):
   with m.reference_library_identity(8,{'name':'reference.jpg','media_id':'known'}):pass
  self.assertNotIn(('click',8,'back'),actions)
 def test_asb_images_are_included_in_result_baseline_alongside_legacy_urls(self):
  m=self.load()
  self.assertEqual([r['id'] for r in self.dom(m.MEDIA_JS)],['cd82b996-cc81-40f8-bd2a-fee0f96556f0','22222222-2222-4222-8222-222222222222'])
 def test_ambiguous_asb_thumbnail_never_guesses_a_media_id(self):
  m=self.load()
  self.assertIsNone(self.dom(m.ASSET_OPTIONS_JS,ambiguous=True)[0]['id'])
  self.assertIsNone(self.dom(m.REFS_JS,ambiguous=True)[0]['id'])
 def test_asb_rpc_response_retains_its_own_output_identity(self):
  m=self.load();mid='11111111-1111-4111-8111-111111111111';url='https://flow.google.com/asb/opaque-result=s1200-rw'
  body=json.dumps([['wrb.fr','ogiZ0b',json.dumps([[[mid,None,None,None,None,None,[None,None,[896,1200],None,None,[url]]]]])]])
  self.assertEqual(m.rpc_result(body),{'id':mid,'src':url,'width':896,'height':1200})
 def test_asb_download_uses_existing_browser_session_and_preserves_output(self):
  m=self.load();import base64
  blob=b'RIFF'+bytes(4)+b'WEBP'+b'image-data';m.page_id=lambda:8
  m.evaluate=lambda page,source:base64.b64encode(blob).decode()
  with tempfile.TemporaryDirectory() as d:
   try:output=m.download('https://flow.google.com/asb/opaque-result=s1200-rw',Path(d)/'image.jpg')
   except ValueError as e:self.fail('A verified Flow asb image must be downloadable: '+str(e))
   self.assertEqual(output,Path(d)/'image.webp');self.assertEqual(output.read_bytes(),blob)
   with self.assertRaises(FileExistsError):m.download('https://flow.google.com/asb/opaque-result=s1200-rw',Path(d)/'image.jpg')
 def test_asb_download_rejects_other_origins_before_browser_access(self):
  m=self.load();m.evaluate=lambda *a:self.fail('Untrusted image URL must not reach the browser')
  with self.assertRaises(ValueError):m.download('https://flow.google.com.evil.test/asb/opaque',Path('/unused.jpg'))
 def test_asb_download_requests_original_instead_of_grid_thumbnail(self):
  m=self.load()
  self.assertEqual(m.full_image_url('https://flow.google.com/asb/opaque=s512-rw'),'https://flow.google.com/asb/opaque=s0')
  self.assertEqual(m.full_image_url('https://flow.google.com/asb/opaque=s3200-rw'),'https://flow.google.com/asb/opaque=s0')
  self.assertEqual(m.full_image_url('https://flow-content.google/image/id?signed=test'),'https://flow-content.google/image/id?signed=test')
 def load(self):
  p=Path(__file__).with_name('flow_image.py');self.assertTrue(p.exists(),'Flow CLI driver is not implemented yet')
  s=importlib.util.spec_from_file_location('flow_image',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
 def test_prepare_selects_one_image_when_ratio_closes_settings(self):
  for closes_panel in (False, True):
   with self.subTest(closes_panel=closes_panel):
    m=self.load()
    trigger='uid=settings button "设置触发器"'
    panel=trigger+'\nuid=ratio radio "3:4"\nuid=count radio "x1"'
    after_ratio=trigger if closes_panel else panel
    snapshots=[panel,after_ratio]+([panel] if closes_panel else [])+[trigger]
    state={'url':m.PROJECT_URL,'account_ok':True,'model_text':'🍌 Nano Banana 3\ncrop_3_4\nx1','draft':''}
    actions=[('click',8,'ratio')]+([('click',8,'settings')] if closes_panel else [])
    with patch.object(m,'snapshot',side_effect=snapshots), patch.object(m,'evaluate',return_value=state), patch.object(m,'run_cli') as cli:
     self.assertEqual(m.prepare(8,'3:4'),trigger)
     self.assertEqual([call.args for call in cli.call_args_list],actions+[('click',8,'count'),('press_key',8,'Escape')])
 def test_prepare_selects_exact_ratio_in_new_settings_submenu(self):
  for settings_open,label,ratio_label in ((False,'宽高比：','纵向'),(True,'Aspect ratio: ','Portrait')):
   with self.subTest(settings_open=settings_open):
    m=self.load()
    trigger='uid=settings button "设置触发器"'
    panel=f'{trigger}\nuid=aspect button "{label}1:1" expandable haspopup="menu"\nuid=count radio "x1"'
    submenu=panel+f'\nuid=wrong menuitemradio "3:40"\nuid=ratio menuitemradio "3:4 {ratio_label}"'
    snapshots=([] if settings_open else [trigger])+[panel,submenu,panel.replace('1:1','3:4'),trigger]
    state={'url':m.PROJECT_URL,'account_ok':True,'model_text':'🍌 Nano Banana 3\ncrop_3_4\nx1','draft':''}
    actions=[] if settings_open else [('click',8,'settings')]
    with patch.object(m,'snapshot',side_effect=snapshots), patch.object(m,'evaluate',return_value=state), patch.object(m,'run_cli') as cli:
     self.assertEqual(m.prepare(8,'3:4'),trigger)
     self.assertEqual([call.args for call in cli.call_args_list],actions+[
      ('click',8,'aspect'),('click',8,'ratio'),('click',8,'count'),('press_key',8,'Escape')])
 def test_prepare_waits_for_late_panel_or_consumed_settings_click(self):
  m=self.load()
  trigger='uid=settings button "设置触发器"'
  panel=trigger+'\nuid=aspect button "宽高比：1:1"\nuid=count radio "x1"'
  menu=panel+'\nuid=ratio menuitemradio "9:16 纵向"'
  state={'url':m.PROJECT_URL,'account_ok':True,'model_text':'Nano Banana 3\ncrop_9_16\nx1'}
  for missed in (1,4):
   snaps=[trigger]*(1+missed)+[panel,panel,menu,panel,trigger]
   with patch.object(m,'snapshot',side_effect=snaps), patch.object(m,'evaluate',return_value=state), patch.object(m,'run_cli') as cli, patch.object(m.time,'sleep'):
    self.assertEqual(m.prepare(8,'9:16'),trigger)
    self.assertEqual([c.args[2] for c in cli.call_args_list],['settings']*(1 if missed==1 else 2)+['aspect','ratio','count','Escape'])
 def test_prepare_never_clicks_through_download_menu(self):
  m=self.load()
  snap='uid=settings button "设置触发器"\nuid=d menuitem "下载" expandable expanded'
  state={'url':m.PROJECT_URL,'account_ok':True,'model_text':'Nano Banana 3\ncrop_9_16\nx1'}
  with patch.object(m,'snapshot',return_value=snap), patch.object(m,'evaluate',return_value=state), patch.object(m,'run_cli') as cli:
   with self.assertRaisesRegex(RuntimeError,'download menu'):m.prepare(8,'9:16')
   cli.assert_not_called()
 def test_download_can_acquire_composer_while_submission_waits(self):
  import fcntl
  m=self.load()
  with tempfile.TemporaryDirectory() as d:
   m.ROOT=Path(d);m.PENDING=m.ROOT/'pending.json'
   def download(_):
    with (m.ROOT/'generation.lock').open('a') as lock:
     fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
   with patch.object(m,'ensure_daemon',return_value='daemon'), patch.object(m,'page_id',return_value=8), patch.object(m,'run_cli'), patch.object(m.time,'sleep',side_effect=download) as pause, patch.object(m,'prepare',side_effect=[m.DownloadMenuOpen(),'ready']):
    with m.prepared_composer(m.ROOT/'out.jpg','9:16') as prepared:
     self.assertEqual(prepared,('daemon',8,'ready'))
    pause.assert_called_once()
 def test_selection_accepts_actual_flow_crop_icons(self):
  m=self.load()
  for aspect,icon in [('1:1','square'),('3:4','portrait'),('4:3','landscape'),('9:16','9_16'),('16:9','16_9')]:
   state={'url':m.PROJECT_URL,'account_ok':True,'model_text':f'Nano Banana 3\ncrop_{icon}\nx1'}
   with patch.object(m,'evaluate',return_value=state):m.verify_selection(8,aspect)
 def test_prepare_rejects_unapplied_selection(self):
  m=self.load()
  panel='uid=ratio radio "9:16"\nuid=count radio "x1"'
  for label in ('crop_16_9\nx1','crop_9_16\nx2'):
   state={'url':m.PROJECT_URL,'account_ok':True,'model_text':'Nano Banana 3\n'+label}
   with patch.object(m,'snapshot',return_value=panel), patch.object(m,'evaluate',return_value=state), patch.object(m,'run_cli'), patch.object(m.time,'sleep'):
    with self.assertRaisesRegex(ValueError,'9:16.*x1'):m.prepare(8,'9:16')
 def test_upload_reference_accepts_current_and_legacy_button_labels(self):
  for label in ('上传媒体','上传媒体内容','Upload media'):
   with self.subTest(label=label), tempfile.TemporaryDirectory() as directory:
    m=self.load();m.ROOT=Path(directory)
    original=m.ROOT/'original.jpg';original.write_bytes(b'reference')
    entry={'name':'reference.jpg'};staged=m.ROOT/'uploads'/entry['name'];selected={'media_id':'verified'}
    def upload(command,page,uid,path):
     self.assertEqual((command,page,uid,path),('upload_file',8,'upload',staged))
     self.assertEqual(path.read_bytes(),b'reference')
    with patch.object(m,'open_reference_menu'), patch.object(m,'snapshot',return_value=f'uid=upload button "{label}"'), patch.object(m,'run_cli',side_effect=upload) as cli, patch.object(m,'select_reference',return_value=selected) as select:
     self.assertEqual(m.upload_reference(8,original,entry,2),selected)
     cli.assert_called_once()
     select.assert_called_once_with(8,entry,2)
     self.assertFalse(staged.exists())
 def test_model_is_verified_before_submit(self):
  m=self.load()
  state={'url':m.PROJECT_URL,'account_ok':True,'model_text':'🍌 Nano Banana 3\ncrop_9_16\nx1','draft':''}
  m.validate_state(state)
  for model in ('Nano Banana 2.1','Nano Banana Pro','Nano Banana 30','Nano Banana 3.1','Nano Banana 3 Pro'):
   with self.subTest(model=model), self.assertRaisesRegex(ValueError,'Nano Banana 3'):
    m.validate_state(dict(state,model_text=f'🍌 {model}\ncrop_9_16\nx1'))
  with self.assertRaisesRegex(ValueError,'unfinished prompt'):
   m.validate_state(dict(state,draft='unfinished user prompt'))
 def test_prepare_switches_from_old_model_to_exact_nano_banana_3_option(self):
  m=self.load()
  trigger='uid=settings button "设置触发器"'
  settings=trigger+'\nuid=family button "选择模型系列"'
  menu=settings+'\nuid=wrong menuitem "🍌 Nano Banana 3.1"\nuid=model menuitem "🍌 Nano Banana 3"'
  panel=settings+'\nuid=ratio radio "1:1"\nuid=count radio "x1"'
  current={'url':m.PROJECT_URL,'account_ok':True,'model_text':'🍌 Nano Banana 3\ncrop_1_1\nx1','draft':''}
  old=dict(current,model_text='🍌 Nano Banana 2.1\ncrop_1_1\nx1')
  with patch.object(m,'snapshot',side_effect=[trigger,settings,menu,panel,panel,trigger]), patch.object(m,'evaluate',side_effect=[old,current]), patch.object(m,'run_cli') as cli:
   self.assertEqual(m.prepare(8,'1:1'),trigger)
  self.assertEqual([call.args for call in cli.call_args_list],[
   ('click',8,'settings'),('click',8,'family'),('click',8,'model'),
   ('click',8,'ratio'),('click',8,'count'),('press_key',8,'Escape')])
 def test_does_not_mistake_old_or_unready_images_for_results(self):
  m=self.load();baseline={'old'}
  rows=[{'id':'new','position':0,'width':1024,'height':1024},{'id':'old','position':1,'width':1024,'height':1024},{'id':'late-old','position':2,'width':1024,'height':1024}]
  self.assertEqual(m.new_images(rows,baseline)[0]['id'],'new')
  self.assertEqual(m.new_images([dict(rows[0],width=0),rows[1]],baseline),[])
  self.assertEqual(m.new_images([rows[1],rows[2]],baseline),[])
 def test_accepts_cli_serialized_auto_connect_flag_without_restart(self):
  m=self.load();calls=[]
  def fake(*args,**kwargs):
   calls.append(args)
   return 'daemon is running.\npid=44561 version=1.12.0\nargs=["--auto-connect"]'
  m.run_cli=fake
  self.assertIn('44561',m.ensure_daemon())
  self.assertEqual(calls,[('status',)])
 def test_stopped_daemon_can_start_with_submitted_job_on_disk(self):
  m=self.load()
  stopped='chrome-devtools-mcp daemon is not running.'
  running='chrome-devtools-mcp daemon is running.\npid=44561 version=1.12.0\nargs=["--auto-connect"]'
  with tempfile.TemporaryDirectory() as d:
   m.ROOT=Path(d)
   job_id='a'*32
   m.save_job({'request_id':job_id,'state':'submitted','daemon_pid':123,'network_request_id':1,'page_id':8})
   receipt=m.job_path(job_id).read_bytes()
   with patch.object(m,'run_cli',side_effect=[stopped,stopped,'',running]) as cli:
    self.assertEqual(m.ensure_daemon(),running)
   self.assertEqual([c.args[0] for c in cli.call_args_list],['status','status','start','status'])
   self.assertIn('--autoConnect',cli.call_args_list[2].args)
   with patch.object(m,'run_cli',return_value=running) as cli:
    with patch.object(m,'network_requests') as network:
     with self.assertRaisesRegex(RuntimeError,'request IDs cannot be reused'):
      m.wait_job(job_id)
     network.assert_not_called()
   self.assertEqual(m.job_path(job_id).read_bytes(),receipt)
 def test_rechecks_stopped_daemon_before_starting_it(self):
  m=self.load()
  stopped='chrome-devtools-mcp daemon is not running.'
  running='chrome-devtools-mcp daemon is running.\npid=44561 version=1.12.0\nargs=["--auto-connect"]'
  with tempfile.TemporaryDirectory() as d:
   m.ROOT=Path(d)
   with patch.object(m,'run_cli',side_effect=[stopped,running]) as cli:
    self.assertEqual(m.ensure_daemon(),running)
  self.assertEqual([c.args[0] for c in cli.call_args_list],['status','status'])
 def test_bad_reference_is_rejected_before_browser_or_submission(self):
  m=self.load()
  with self.assertRaisesRegex(ValueError,'Reference'):
   m.validate_reference(Path('/missing-reference.jpg'))
 def test_uploaded_reference_is_not_treated_as_a_generated_result(self):
  m=self.load()
  rows=[{'id':'result','position':0,'width':1024,'height':1024},{'id':'upload','position':1,'width':1024,'height':1024},{'id':'old','position':2,'width':1024,'height':1024}]
  self.assertEqual([r['id'] for r in m.new_images(rows,{'upload','old'})],['result'])
 def test_ready_reference_requires_a_loaded_nonbusy_chip(self):
  m=self.load()
  self.assertFalse(m.references_ready([]))
  self.assertFalse(m.references_ready([{'busy':True,'width':1024,'height':1024}]))
  self.assertFalse(m.references_ready([{'busy':False,'width':0,'height':0}]))
  self.assertTrue(m.references_ready([{'busy':False,'width':1024,'height':1024}]))
 def test_old_failure_does_not_fail_a_new_request(self):
  m=self.load()
  self.assertFalse(m.has_new_failure(1,1))
  self.assertTrue(m.has_new_failure(2,1))
 def test_every_reference_must_be_ready_before_submission(self):
  m=self.load();ready={'busy':False,'width':1024,'height':1024}
  self.assertTrue(m.references_ready([ready,ready],expected=2))
  self.assertFalse(m.references_ready([ready],expected=2))
  self.assertFalse(m.references_ready([ready,dict(ready,busy=True)],expected=2))
  self.assertFalse(m.references_ready([ready,dict(ready,width=0)],expected=2))
  self.assertFalse(m.references_ready([ready,ready,ready],expected=2))
 def test_repeated_ref_arguments_reach_generation_in_order(self):
  m=self.load();seen=[]
  with tempfile.TemporaryDirectory() as d:
   m.ROOT=Path(d);m.CONFIG={'account':'test','project':'test'}
   m.generate=lambda *args:seen.append(args) or {'ok':True}
   with patch.object(sys,'argv',['flow-image','image','combine','--ref','/a.jpg','--ref','/b.png','--output','/out.jpg']),contextlib.redirect_stdout(io.StringIO()):
    self.assertEqual(m.main(),0)
  self.assertEqual(seen[0][3],[Path('/a.jpg'),Path('/b.png')])
 def test_invalid_second_reference_stops_before_browser_activity(self):
  m=self.load()
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);first=root/'a.jpg';first.write_bytes(b'\xff\xd8\xff'+b'0'*16)
   m.PENDING=root/'pending.json'
   m.ensure_daemon=lambda:self.fail('Browser must not be touched for an invalid second reference')
   with self.assertRaisesRegex(ValueError,'Reference'):
    m.generate('combine',root/'output.jpg','1:1',[first,root/'missing.png'])
 def test_network_response_is_attributed_to_its_own_media(self):
  m=self.load();import json
  def body(media):
   return json.dumps([['wrb.fr','ogiZ0b',json.dumps([[[media,None,None,None,None,None,[None,None,[1024,1024],None,None,['https://flow-content.google/image/'+media+'?signed=test']]]]]),None]])
  a='11111111-1111-4111-8111-111111111111';b='22222222-2222-4222-8222-222222222222'
  # B may complete before A; each response must keep its own output identity.
  self.assertEqual(m.rpc_result(body(b))['id'],b)
  self.assertEqual(m.rpc_result(body(a))['id'],a)
  self.assertIsNone(m.rpc_result('not a complete response'))
 def test_exact_prompt_match_handles_nested_form_encoded_payload(self):
  m=self.load();import json,urllib.parse,hashlib
  prompt='a fox & a cabin + snow'*2000
  body=urllib.parse.urlencode({'f.req':json.dumps([[['rpc',json.dumps([None,[prompt]])]]])})
  self.assertTrue(m.request_matches(body,hashlib.sha256(prompt.encode()).hexdigest()))
  self.assertFalse(m.request_matches(body,hashlib.sha256((prompt+'!').encode()).hexdigest()))
 def test_second_job_can_submit_while_first_waits_and_output_is_reserved(self):
  m=self.load();import fcntl,json
  with tempfile.TemporaryDirectory() as d:
   m.ROOT=Path(d);m.PENDING=m.ROOT/'pending.json'
   m.ensure_daemon=lambda:'pid=44561 version=1.12.0 auto-connect'
   m.page_id=lambda:8;m.prepare=lambda *a:'uid=1 textbox "What do you want"'
   m.run_cli=lambda *a,**kw:{}
   m.network_requests=lambda *a:[]
   m.evaluate=lambda *a:[]
   serial=iter([101,102]);m.find_submission=lambda *a:next(serial)
   a=m.submit_job('first',m.ROOT/'first.jpg','1:1',[])
   self.assertEqual(a['state'],'submitted')
   self.assertEqual(a['model'],'Nano Banana 3')
   with (m.ROOT/'generation.lock').open('w') as lock:
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
   b=m.submit_job('second',m.ROOT/'second.jpg','1:1',[])
   self.assertNotEqual(a['request_id'],b['request_id'])
   self.assertEqual(a['network_request_id'],101);self.assertEqual(b['network_request_id'],102)
   with self.assertRaisesRegex(FileExistsError,'reserved'):
    m.submit_job('third',m.ROOT/'first.jpg','1:1',[])
 def test_ambiguous_submission_blocks_resubmit_but_known_inflight_jobs_do_not(self):
  m=self.load();import json
  with tempfile.TemporaryDirectory() as d:
   m.ROOT=Path(d);m.PENDING=m.ROOT/'pending.json'
   m.save_job({'request_id':'a'*32,'state':'submitting','output':str(m.ROOT/'a.jpg')})
   with self.assertRaisesRegex(RuntimeError,'unconfirmed'):
    m.submit_job('next',m.ROOT/'b.jpg','1:1',[])
 def test_ui_recovery_requires_one_exact_prompt_not_the_newest_image(self):
  m=self.load();import hashlib
  digest=hashlib.sha256(b'cactus').hexdigest()
  rows=[{'id':'newest-other','prompt':'grapes'},{'id':'mine','prompt':'cactus'}]
  self.assertEqual(m.choose_ui_result(rows,digest)['id'],'mine')
  self.assertIsNone(m.choose_ui_result([rows[0]],digest))
  with self.assertRaisesRegex(RuntimeError,'ambiguous'):
   m.choose_ui_result([rows[1],dict(rows[1],id='second-cactus')],digest)
 def test_aborted_connection_can_recover_its_verified_ui_result(self):
  m=self.load()
  with tempfile.TemporaryDirectory() as d:
   m.ROOT=Path(d);m.PENDING=m.ROOT/'pending.json';out=m.ROOT/'image.jpg'
   job={'request_id':'b'*32,'state':'submitted','network_request_id':1,'page_id':8,'daemon_pid':44561,'output':str(out),'mode':'text-to-image','reference_count':0,'model':'Nano Banana 2.1','project':'test','submitted_at':0}
   m.save_job(job)
   m.run_cli=lambda *a,**kw:'pid=44561'
   m.network_requests=lambda *a:[{'requestId':1,'status':'net::ERR_ABORTED'}]
   m.find_ui_result=lambda j:{'id':'verified','src':'test','width':1024,'height':1024}
   def save(url,path):path.write_bytes(b'\xff\xd8\xff');return path
   m.download=save
   result=m.wait_job(job['request_id'],timeout=1)
   self.assertEqual(result['media_id'],'verified')
   self.assertEqual(result['model'],'Nano Banana 2.1')
   self.assertTrue(out.exists())
 def test_reference_content_reused_across_paths_and_scoped_to_project(self):
  m=self.load()
  with tempfile.TemporaryDirectory() as d:
   m.ROOT=Path(d);a=m.ROOT/'first.jpg';b=m.ROOT/'renamed.jpg';a.write_bytes(b'\xff\xd8\xffsame-image');b.write_bytes(a.read_bytes())
   uploads=[];selections=[];m.lookup_historical_reference=lambda *args:None
   def upload(page,path,entry,count):
    uploads.append((m.PROJECT,path));return dict(entry,media_id='1'*8+'-1111-4111-8111-'+'1'*12,state='ready')
   m.upload_reference=upload;m.select_reference=lambda page,entry,count:selections.append(entry['media_id'])
   m.PROJECT='project-a';m.reference_digest(a);m.attach_reference(8,a);m.attach_reference(8,b)
   self.assertEqual(len(uploads),1);self.assertEqual(len(selections),1)
   # Loading the cache again must retain reuse; a different project cannot borrow it.
   self.assertEqual(m.cached_reference(m.reference_digest(b))['media_id'],selections[0])
   m.PROJECT='project-b';m.attach_reference(8,b);self.assertEqual(len(uploads),2)
 def test_cached_reference_failure_never_silently_uploads_again(self):
  m=self.load()
  with tempfile.TemporaryDirectory() as d:
   m.ROOT=Path(d);p=m.ROOT/'a.jpg';p.write_bytes(b'\xff\xd8\xffsame-image')
   m.store_reference(m.reference_digest(p),{'media_id':'old','name':'old.jpg','state':'ready'})
   m.upload_reference=lambda *a:self.fail('A cached reference must not be uploaded again')
   def missing(*a):raise RuntimeError('cached material missing')
   m.select_reference=missing
   with self.assertRaisesRegex(RuntimeError,'missing'):m.attach_reference(8,p)
 def test_cached_timeout_preserves_mapping_without_reupload(self):
  m=self.load()
  with tempfile.TemporaryDirectory() as d:
   m.ROOT=Path(d);p=m.ROOT/'a.jpg';p.write_bytes(b'\xff\xd8\xffsame-image')
   entry={'media_id':'known','name':'known.jpg','state':'ready'}
   m.store_reference(m.reference_digest(p),entry)
   m.upload_reference=lambda *a:self.fail('Timeout must not create another upload')
   def timeout(*a):raise TimeoutError('reference not ready')
   m.select_reference=timeout
   with self.assertRaises(TimeoutError):m.attach_reference(8,p)
   self.assertEqual(m.cached_reference(m.reference_digest(p)),entry)
 def test_unverifiable_history_does_not_start_a_new_upload(self):
  m=self.load()
  with tempfile.TemporaryDirectory() as d:
   m.ROOT=Path(d);p=m.ROOT/'a.jpg';p.write_bytes(b'\xff\xd8\xffsame-image')
   def unverified(*a):raise RuntimeError('history cannot be verified')
   m.lookup_historical_reference=unverified
   m.upload_reference=lambda *a:self.fail('Unverified history must not create another upload')
   with self.assertRaisesRegex(RuntimeError,'history'):m.attach_reference(8,p)
   self.assertIsNone(m.cached_reference(m.reference_digest(p)))
 def test_same_name_material_is_clicked_by_exact_media_id(self):
  m=self.load();wanted='22222222-2222-4222-8222-222222222222';attached=[]
  m.snapshot=lambda page:'uid=1 listbox "资源列表"\nuid=2 textbox "搜索资源"\nuid=3 option "reference.jpg 图片"\nuid=4 option "reference.jpg 图片"'
  m.run_cli=lambda *a,**k:{}
  def browser(page,source):
   if source==m.REFS_JS:return [{'id':mid,'busy':False,'width':896,'height':1200} for mid in attached]
   observation=self.dom(source,duplicateNames=True,captureClick=True)
   attached.extend(observation['clicked'])
   return observation['result']
  m.evaluate=browser
  try:result=m.select_reference(8,{'media_id':wanted,'name':'reference.jpg'},1)
  except ValueError as e:self.fail('A verified media ID must remain selectable among same-name siblings: '+str(e))
  self.assertEqual(result['media_id'],wanted)
  self.assertEqual(attached,[wanted])
 def test_unidentified_duplicate_materials_stop_before_clicking(self):
  m=self.load();clicked=[]
  m.snapshot=lambda page:'uid=1 listbox "资源列表"\nuid=2 textbox "搜索资源"\nuid=3 option "reference.jpg 图片"\nuid=4 option "reference.jpg 图片"'
  m.run_cli=lambda *a,**k:{}
  def browser(page,source):
   observation=self.dom(source,duplicateNames=True,captureClick=True);clicked.extend(observation['clicked']);return observation['result']
  m.evaluate=browser
  with self.assertRaises((RuntimeError,ValueError)):m.select_reference(8,{'media_id':None,'name':'reference.jpg','state':'uploading'},1)
  self.assertEqual(clicked,[])
 def test_unavailable_network_body_stops_history_verification(self):
  m=self.load()
  with tempfile.TemporaryDirectory() as d:
   m.ROOT=Path(d)
   for response in ([],[{'type':'text','text':'body unavailable'}],{'networkRequest':None}):
    with self.subTest(response=response):
     m.run_cli=lambda *a,**k:response
     try:
      with self.assertRaises(m.BodyUnavailable):m.read_network_body(8,1,'request')
     except (TypeError,KeyError,AttributeError) as e:self.fail('Missing body must report BodyUnavailable: '+str(e))
 def test_reference_menu_waits_for_its_search_control(self):
  m=self.load();snapshots=iter(['uid=1 button "在提示框中添加素材"','uid=1 button "在提示框中添加素材"','uid=2 listbox "资源列表"\nuid=3 textbox "搜索资源"']);calls=[]
  m.snapshot=lambda page:next(snapshots)
  m.run_cli=lambda *a,**k:calls.append(a)
  with patch.object(m.time,'sleep'):m.open_reference_menu(8)
  self.assertEqual(calls,[('click',8,'1')])
  with self.assertRaises(StopIteration):next(snapshots)
 def test_historical_reference_ids_require_exact_prompt_and_count(self):
  m=self.load();import json,urllib.parse,hashlib
  prompt='use both images';sha=hashlib.sha256(prompt.encode()).hexdigest()
  ids=['11111111-1111-4111-8111-111111111111','22222222-2222-4222-8222-222222222222']
  payload=[None,[[None,None,[[x,None] for x in ids],prompt]]]
  body=urllib.parse.urlencode({'f.req':json.dumps([[['ogiZ0b',json.dumps(payload)]]])})
  self.assertEqual(m.historical_reference_ids(body,sha,2),ids)
  self.assertEqual(m.historical_reference_ids(body,'wrong',2),[])
  self.assertEqual(m.historical_reference_ids(body,sha,3),[])
 def test_existing_asset_can_attach_directly_without_add_button(self):
  m=self.load();mid='11111111-1111-4111-8111-111111111111'
  snap='uid=1 listbox "资源列表"\nuid=2 textbox "搜索资源"\nuid=3 option "existing.jpg 图片"'
  m.snapshot=lambda page:snap;m.run_cli=lambda *a,**k:{}
  m.evaluate=lambda page,js:([{'name':'existing.jpg','id':mid}] if js==m.ASSET_OPTIONS_JS else ([{'id':mid,'busy':False,'width':1024,'height':1024}] if js==m.REFS_JS else mid))
  self.assertEqual(m.select_reference(8,{'name':'existing.jpg','media_id':mid},1)['media_id'],mid)
 def test_direct_attachment_waits_for_thumbnail_when_add_button_has_closed(self):
  m=self.load();mid='11111111-1111-4111-8111-111111111111'
  snap='uid=1 listbox "资源列表"\nuid=2 textbox "搜索资源"\nuid=3 option "existing.jpg 图片"'
  m.snapshot=lambda page:snap;m.run_cli=lambda *a,**k:{}
  chips=iter([[{'id':None,'busy':False,'width':0,'height':0}],[{'id':mid,'busy':False,'width':1024,'height':1024}]])
  m.evaluate=lambda page,js:([{'name':'existing.jpg','id':mid}] if js==m.ASSET_OPTIONS_JS else (next(chips) if js==m.REFS_JS else mid))
  try:result=m.select_reference(8,{'name':'existing.jpg','media_id':mid},1)
  except ValueError as e:self.fail('A directly attached reference must be allowed to finish loading: '+str(e))
  self.assertEqual(result['media_id'],mid)
 def test_interrupted_upload_is_recovered_without_upload_retry(self):
  m=self.load()
  with tempfile.TemporaryDirectory() as d:
   m.ROOT=Path(d);p=m.ROOT/'a.jpg';p.write_bytes(b'\xff\xd8\xffsame-image')
   m.lookup_historical_reference=lambda *a:None;uploads=[]
   def interrupted(*a):uploads.append(1);raise TimeoutError('interrupted')
   m.upload_reference=interrupted
   with self.assertRaises(TimeoutError):m.attach_reference(8,p)
   self.assertEqual(m.cached_reference(m.reference_digest(p))['state'],'uploading')
   m.select_reference=lambda page,entry,count:dict(entry,media_id='recovered',state='ready')
   self.assertEqual(m.attach_reference(8,p)['media_id'],'recovered')
   self.assertEqual(len(uploads),1)
 def test_2k_capture_saves_to_requested_path_without_overwriting(self):
  import base64
  m=self.load()
  media='87723799-ba98-46a3-936b-3b702b5ddde8'
  jpeg=b'\xff\xd8\xfftest'
  m.page_id=lambda:142
  with tempfile.TemporaryDirectory() as d:
   m.ROOT=Path(d)
   output=m.ROOT/'delivery'/'image.jpg'
   artifact={'data':base64.b64encode(jpeg).decode(),'width':1792,'height':2400}
   attempt={'startedAt':m.time.time(),'beforeRequests':[]}
   with patch.object(m,'network_requests',return_value=[]), patch.object(m,'evaluate',side_effect=[{'url':m.PROJECT_URL,'account_ok':True},attempt,artifact,True]) as script:
    result=m.download_2k(media,output)
    self.assertEqual(output.read_bytes(),jpeg)
    self.assertEqual(result,{'ok':True,'media_id':media,'output':str(output),'width':1792,'height':2400})
    with self.assertRaises(FileExistsError):m.download_2k(media,output)
    self.assertEqual(script.call_count,4)
 def test_native_2k_saves_the_original_without_waiting_for_upscale(self):
  import base64
  m=self.load()
  media='87723799-ba98-46a3-936b-3b702b5ddde8'
  jpeg=b'\xff\xd8\xfftest'
  with tempfile.TemporaryDirectory() as d:
   m.ROOT=Path(d)
   output=m.ROOT/'image.jpg'
   state={'url':m.PROJECT_URL,'account_ok':True}
   attempt={'startedAt':m.time.time(),'beforeRequests':[],'original':True}
   original={'data':base64.b64encode(jpeg).decode(),'width':2048,'height':2048}
   with patch.object(m,'page_id',return_value=142), patch.object(m,'network_requests',return_value=[]), patch.object(m,'evaluate',side_effect=[state,attempt,None,original,True]) as script, patch.object(m,'upscale_error') as upscale, patch.object(m.time,'sleep'):
    result=m.download_2k(media,output)
    self.assertEqual(output.read_bytes(),jpeg)
    self.assertEqual(result,{'ok':True,'media_id':media,'output':str(output),'width':2048,'height':2048})
    self.assertEqual(script.call_count,5)
    upscale.assert_not_called()
 def test_2k_service_rejection_of_exact_media_ends_wait(self):
  m=self.load()
  media='87723799-ba98-46a3-936b-3b702b5ddde8'
  other='cd82b996-cc81-40f8-bd2a-fee0f96556f0'
  url='https://flow.google.com/_/AiSandboxAngularFrontend/data/batchexecute?rpcids=SPrCad'
  rows=[{'method':'POST','status':'200','url':url,'requestId':n} for n in (40,41,42)]
  def detail(command,page,flag,request_id,**kwargs):
   self.assertEqual((command,page,flag),('get_network_request',142,'--reqid'))
   self.assertIn(request_id,(41,42))
   media_id=media if request_id==41 else other
   request=urlencode({'f.req':json.dumps([[['SPrCad',json.dumps([media_id,1,[]]),None,'generic']]])})
   response=")]}'\n\n230\n"+json.dumps([['wrb.fr','SPrCad',None,None,None,[7,'PUBLIC_ERROR_UNUSUAL_ACTIVITY']]])
   return {'networkRequest':{'requestBody':request,'responseBody':response}}
  with tempfile.TemporaryDirectory() as d:
   m.ROOT=Path(d)
   attempt={'startedAt':m.time.time(),'beforeRequests':[40]}
   state={'url':m.PROJECT_URL,'account_ok':True}
   with patch.object(m,'page_id',return_value=142), patch.object(m,'evaluate',side_effect=[state,attempt,None,True]) as browser, patch.object(m,'network_requests',side_effect=[rows[:1],rows]), patch.object(m,'run_cli',side_effect=detail), patch.object(m.time,'sleep',side_effect=AssertionError('A rejected 2K request should stop immediately')):
    with self.assertRaisesRegex(RuntimeError,'PUBLIC_ERROR_UNUSUAL_ACTIVITY'):
     m.download_2k(media,m.ROOT/'image.jpg')
    self.assertIn('"action": "finish"',browser.call_args.args[1])
    self.assertFalse((m.ROOT/'image.jpg').exists())
 def test_2k_resume_does_not_restart_expired_wait(self):
  m=self.load()
  media='87723799-ba98-46a3-936b-3b702b5ddde8'
  with tempfile.TemporaryDirectory() as d:
   m.ROOT=Path(d)
   attempt={'startedAt':m.time.time()-121,'beforeRequests':[]}
   state={'url':m.PROJECT_URL,'account_ok':True}
   with patch.object(m,'page_id',return_value=142), patch.object(m,'evaluate',side_effect=[state,attempt,None]), patch.object(m,'network_requests',return_value=[]), patch.object(m.time,'sleep',side_effect=AssertionError('An expired 2K request started a new wait')):
    with self.assertRaisesRegex(TimeoutError,'original wait window'):
     m.download_2k(media,m.ROOT/'image.jpg')
if __name__=='__main__' :unittest.main()
