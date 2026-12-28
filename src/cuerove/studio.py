"""Local retrieval workspace: library, search results and source review."""
from dataclasses import dataclass,replace
from html import escape
from pathlib import Path
import hashlib
import logging
import json
import base64

import streamlit as st
from feedback import FeedbackStore
from face_browser import scan_faces,read_gallery,clear_gallery,gallery_path
from library import VideoEntry, broaden_library, export_library_result, search_library
from media_tools import browser_video, export_clip, timecode,clip_timecode,parse_clip_time
from presentation import highlighted_excerpt, load_reference_image, prepare_thumbnails, thumbnail
from query_language import equivalent_descriptions
from search_engine import SearchModel, VideoCache, MAX_BYTES
from similarity import find_similar
from speech import ACTIVE_PROFILES, cache_path, export_speech, export_subtitles, read_cached, search_transcripts, transcribe
from library_store import LibraryStore,PreparationQueue
from meaning_search import TextEncoder,meaning_search,combine_rankings
from sound_search import SoundEncoder,prepare_sound,read_index as read_sound_index,search_sounds
from people_groups import FaceEncoder,group_appearances
from scene_browser import scene_ranges
from moment_bundle import validate_moments,export_moment_bundle

ROOT = Path(__file__).parent
BRAND_IMAGE=base64.b64encode((ROOT/'assets/cuerove.png').read_bytes()).decode('ascii')
UI_BUILD = 'cuerove-0.2.0-preview.3'
import os
from model_paths import model_dir
DATA = Path(os.environ.get('CUEROVE_DATA_HOME') or os.environ.get('CUESEEK_DATA_HOME') or str(ROOT/'data'))
CACHE = VideoCache(DATA/'samples')
FEEDBACK = FeedbackStore(DATA/'feedback.sqlite3')
LOGGER = logging.getLogger(__name__)
LANGUAGES = {'Auto-detect':None,'English':'en','Swahili':'sw','Somali':'so','Arabic':'ar','Malay':'ms'}
MODEL_RUNTIME_REVISION = 8


@st.cache_resource
def _model_generation():
    return {'revision':0}


def refresh_model_runtime():
    """Discard obsolete model objects after an engine update; retain session uploads."""
    previous_revision=_model_generation()['revision']
    if previous_revision!=MODEL_RUNTIME_REVISION:
        st.cache_resource.clear()
        _model_generation()['revision']=MODEL_RUNTIME_REVISION
        if previous_revision:
            clear_results('Visual')
            clear_results('Combined')
        import gc
        import sys
        gc.collect()
        loaded_torch=sys.modules.get('torch')
        if loaded_torch is not None and hasattr(loaded_torch,'cuda') and loaded_torch.cuda.is_initialized():
            loaded_torch.cuda.empty_cache()


@dataclass
class Asset:
    source_id: str
    name: str
    raw: bytes
    entry: VideoEntry | None = None
    error: str = ''
    upload_token: str = ''
    source_path: str = ''


@st.cache_resource
def persistent_library(root,library_generation=4):return LibraryStore(Path(root)/'library.sqlite3')


@st.cache_resource
def preparation_queue(root,library_generation=4):return PreparationQueue(persistent_library(root),root)


@st.cache_resource
def load_text_encoder():return TextEncoder()


@st.cache_resource
def load_sound_encoder():return SoundEncoder()


@st.cache_resource
def load_face_encoder(root):return FaceEncoder(root)


def asset_bytes(asset):
    return asset.raw if asset.raw is not None else persistent_library(DATA).source_path(asset.source_id)


@st.cache_resource
def media_stream():
    from media_stream import MediaStream
    return MediaStream()


@st.cache_resource(max_entries=1)
def load_model(device='cpu',engine='videoprism'):
    return SearchModel(device,engine=engine)


def selected_model(device='cpu'):
    return load_model(device,engine='videoprism')


def search_descriptions(query,extra=''):
    """Keep the request verbatim; alternative wording requires an explicit entry."""
    return list(dict.fromkeys(text.strip() for text in (query,extra) if text.strip()))


@st.cache_resource(max_entries=1)
def load_verifier(device='cpu', check_revision=7, profile='quality'):
    raise RuntimeError('The optional checker was retired to keep CueRove small. Review the suggested clips directly.')


def text_html(value, css='quiet'):
    st.markdown(f'<div class="{css}">{escape(str(value))}</div>',unsafe_allow_html=True)


def show_video(asset, start=0., end=None,full_recording=False):
    try:
        data=browser_video(asset_bytes(asset),Path(asset.name).suffix,asset.source_id,asset.entry.duration,DATA/'playback')
        if isinstance(data,Path):data=media_stream().register(data)
        seek=st.session_state.get('studio_seek_time')
        lower=0. if full_recording else start
        upper=asset.entry.duration if full_recording or end is None else end
        playback_start=seek[1] if seek and seek[0]==asset.source_id and lower<=seek[1]<upper else start
        from math import ceil
        from player_controls import seek_script,full_recording_controls
        playback_end=None if full_recording else end
        selector='.st-key-playback-'+asset.source_id+' video'
        with st.container(key='playback-'+asset.source_id):
            st.video(data,start_time=playback_start,end_time=None if playback_end is None else ceil(playback_end))
            controls=seek_script(selector,playback_start,playback_end,st.session_state.get('studio_seek_revision',0))
            if full_recording:controls+=full_recording_controls(selector,start,end if end is not None else asset.entry.duration,asset.entry.duration)
            st.html(controls,unsafe_allow_javascript=True)
        return True
    except (OSError,RuntimeError,ValueError):
        LOGGER.exception('Video playback preparation failed')
        st.error('This recording could not be prepared for playback. Try an H.264 MP4.')
        return False


def navigate(page):
    st.session_state['studio_page'] = page
    st.rerun()


def set_page(page):
    """Navigation callback updates the destination before the single page render."""
    st.session_state['studio_page']=page


def clear_results(mode=None):
    modes = [mode] if mode else ['Visual','Speech','Sound','Combined','Screen text']
    for name in modes:
        st.session_state.pop('studio_result_'+name,None)
    if not mode or st.session_state.get('studio_active_mode')==mode:
        st.session_state.pop('studio_hit',None)
        st.session_state.pop('studio_preview_range',None)


def ingest_uploads(uploads):
    assets = st.session_state.setdefault('studio_assets',{})
    candidates = {}
    for upload in uploads or []:
        if Path(upload.name).suffix.lower() not in ('.mp4','.mov','.avi','.mkv'):
            raise ValueError('Choose MP4, MOV, AVI or MKV videos.')
        if upload.size > MAX_BYTES:
            raise ValueError('Each video must be 200 MB or smaller.')
        raw = upload.getvalue()
        identity = hashlib.sha256(raw).hexdigest()
        token = getattr(upload,'file_id',identity)
        if token in st.session_state.get('studio_removed_uploads',set()):
            continue
        if identity not in assets:
            candidates[identity] = Asset(identity,upload.name,raw,upload_token=token)
    combined = list(assets.values())+list(candidates.values())
    uploaded=[a for a in combined if not getattr(a,'source_path','')]
    if len(uploaded)>5 or sum(len(a.raw) for a in uploaded)>500*1024*1024:
        raise ValueError('Keep the library to five videos and 500 MB total.')
    if candidates:
        assets.update(candidates)
        clear_results()
    return len(candidates)


def remove_asset(source_id):
    asset = st.session_state['studio_assets'].pop(source_id)
    st.session_state.setdefault('studio_removed_uploads',set()).add(asset.upload_token or source_id)
    st.session_state['studio_scope_saved'] = [s for s in st.session_state.get('studio_scope_saved',[]) if s!=source_id]
    st.session_state['studio_scope'] = list(st.session_state['studio_scope_saved'])
    clear_results()
    if st.session_state.get('studio_review_source')==source_id:
        st.session_state.pop('studio_review_source',None)


def index_assets(length, source_ids=None):
    all_assets = st.session_state.get('studio_assets',{})
    assets = all_assets if source_ids is None else {identity:all_assets[identity] for identity in source_ids}
    previous_scope=list(st.session_state.get('studio_scope_saved',[]))
    if not assets:
        raise ValueError('Import a video first.')
    progress = st.progress(0,text='Preparing videos for searchâ€¦')
    for i,asset in enumerate(assets.values()):
        try:
            key,(frames,ranges) = CACHE.prepare(asset_bytes(asset),Path(asset.name).suffix,length,
                progress=lambda value:progress.progress((i+min(1.,max(0.,value)))/len(assets),text=f'Preparing {asset.name} Â· {round(value*100)}%'))
            prepare_thumbnails(key,frames,ranges,DATA/'previews')
            asset.entry = VideoEntry(asset.source_id,asset.name,key,float(ranges[-1,1]))
            asset.error = ''
        except Exception as exc:
            LOGGER.exception('Video indexing failed')
            asset.entry = None
            asset.error = str(exc)
        ready=sum(item.entry is not None for item in assets.values())
        progress.progress((i+1)/len(assets),text=f'{ready} of {len(assets)} videos ready to search')
    progress.empty()
    clear_results()
    selected=([a.source_id for a in all_assets.values() if a.entry] if source_ids is None
              else list(dict.fromkeys(previous_scope+list(source_ids))))
    st.session_state['studio_scope'] = [identity for identity in selected if all_assets[identity].entry]
    st.session_state['studio_scope_saved'] = list(st.session_state['studio_scope'])
    st.session_state['studio_index_signature'] = tuple(a.source_id for a in all_assets.values() if a.entry)


def indexed_entries():
    return [a.entry for a in st.session_state.get('studio_assets',{}).values() if a.entry]


def ensure_visual_samples(entries):
    """Upgrade legacy crops and coarse caches without changing imported sources."""
    selected=[]
    for entry in entries:
        frames,ranges=CACHE.load(entry.cache_key)
        if frames.shape[1:]!=(16,288,288,3) or max(ranges[:,1]-ranges[:,0])>2.000001:
            asset=st.session_state['studio_assets'][entry.source_id]
            key,(frames,ranges)=CACHE.prepare(asset_bytes(asset),Path(asset.name).suffix,2)
            prepare_thumbnails(key,frames,ranges,DATA/'previews')
            entry=VideoEntry(entry.source_id,entry.name,key,float(ranges[-1,1]))
            asset.entry=entry
        selected.append(entry)
    return selected


def speech_transcripts(entries,profile,language):
    records = {}
    for entry in entries:
        cached = read_cached(cache_path(DATA/'speech',entry.source_id,profile,language),entry.source_id)
        if cached is not None:
            records[entry.source_id] = cached
    return records


def prepare_speech(entries,profile,language):
    if not entries:
        raise ValueError('Prepare a video for search first.')
    records = speech_transcripts(entries,profile,language)
    assets = st.session_state['studio_assets']
    bar = st.progress(0,text='Preparing speechâ€¦')
    errors = []
    for i,entry in enumerate(entries):
        if entry.source_id not in records:
            try:
                asset = assets[entry.source_id]
                with st.spinner('Transcribing on this computerâ€¦',show_time=True):
                    records[entry.source_id] = transcribe(asset_bytes(asset),Path(asset.name).suffix,entry.source_id,
                        entry.duration,DATA/'speech',profile,language)
            except Exception as exc:
                LOGGER.exception('Speech preparation failed')
                errors.append((entry.name,str(exc)))
        bar.progress((i+1)/len(entries))
    bar.empty()
    return records,errors


def set_result(mode,result,group=None):
    st.session_state['studio_result_'+mode] = result
    st.session_state.pop('studio_hit',None)
    if mode in {'Visual','Sound','Combined'}:
        group = group or ('similar' if result.get('similar') else 'direct')
        if mode=='Visual':
            from result_sections import image_search
            if group in ('nearest','direct') or image_search(result):group='best'
            st.session_state.pop('studio_visible_visual_hits',None)
        st.session_state.update(studio_result_group=group,studio_visual_group=group)
    st.session_state.pop('studio_seek_time',None)


def select_hit(hit,mode,group='direct'):
    st.session_state.pop('studio_seek_time',None)
    st.session_state.pop('studio_preview_range',None)
    st.session_state.update(studio_hit=hit,studio_active_mode=mode,studio_group=group,
        studio_review_source=hit.source_id,studio_mode_saved=mode)
    navigate('Find')


def workspace_data():
    st.download_button('Export feedback',FEEDBACK.export,'cuerove-feedback.json','application/json',width='stretch',on_click='ignore')
    st.caption('Session reset removes uploads and selections. Prepared video data, transcripts and exported clips remain on disk.')
    with st.expander('Storage',key='studio-storage',on_change='rerun') as storage:
        if storage.open:storage_controls()
    if st.button('Reset session library',width='stretch'):
        st.session_state.update(studio_assets={},studio_scope=[],studio_scope_saved=[],studio_removed_uploads=set(),
            studio_clip_ranges={},studio_clip_errors={},studio_import_epoch=st.session_state.get('studio_import_epoch',0)+1)
        clear_results()
        st.session_state.pop('studio_review_source',None)
        navigate('Library')
    with st.expander('Local automation API'):
        from local_api import start_api,stop_api,get_api
        api=get_api(DATA)
        st.caption('For scripts on this computer. Uses saved folder references and prepared indexes; it is not a public hosting service.')
        if api is None:
            if st.button('Start local API'):
                try:start_api(DATA,persistent_library(DATA),preparation_queue(DATA),automation_search);st.rerun()
                except OSError:st.error('The local API port is already in use.')
        else:
            try:
                st.code(f'http://127.0.0.1:{api.port}')
                with st.expander('Show local access token'):st.code(api.token)
                st.caption('Use cuerove_cli.py for library, prepare, search and clip commands. Keep the token private.')
                if st.button('Stop local API'):stop_api(DATA);st.rerun()
            except OSError:st.error('The local API could not be updated.')
        with st.expander('Connect through MCP'):
            from mcp_server import connection_config
            st.caption('Connect a compatible MCP client to this same search service. No additional AI model is loaded. Keep CueRove running and start its local API above.')
            st.code('./Setup-MCP.ps1',language='powershell')
            writes=st.checkbox('Include preparation and clip-export tools',key='mcp-include-writes',value=False)
            st.caption('The default connection can search and read saved data. This option also lets the client prepare saved videos and create local clips; it cannot delete originals.')
            st.download_button('Download MCP configuration',json.dumps(connection_config(ROOT,writes),indent=2),
                file_name='cuerove-mcp.json',mime='application/json',on_click='ignore',width='stretch')
            st.caption('Clients receive video names, matching transcript excerpts and bookmark notes. Their selected provider may process those results. The CueRove MCP server does not upload video files.')


def storage_controls():
    sizes={name:sum(p.stat().st_size for p in (DATA/name).rglob('*') if p.is_file()) if (DATA/name).exists() else 0 for name in ['samples','exports','previews','speech']}
    st.caption('Prepared videos: '+f"{sizes['samples']/1e9:.2f} GB"+' Â· saved clip files: '+f"{sizes['exports']/1e9:.2f} GB")
    limit_path=DATA/'storage-limit.json'
    try:current=int(json.loads(limit_path.read_text())['prepared_gb'])
    except (OSError,ValueError,KeyError,TypeError):current=3
    with st.form('storage-limit',border=False):
        limit=st.number_input('Prepared-video cache limit (GB)',min_value=1,max_value=20,value=max(1,min(20,current)),step=1)
        st.caption('Controls derived video samples, not your originals or model files. The default is 3 GB.')
        if st.form_submit_button('Save storage limit'):
            limit_path.write_text(json.dumps({'prepared_gb':int(limit)}))
            st.toast('Prepared-video cache limit saved.',duration=5)


def automation_search(body):
    from dataclasses import asdict
    rows=[row for row in persistent_library(DATA).sources() if row['status']=='ready']
    ids=body.get('source_ids') or [row['id'] for row in rows]
    if not isinstance(ids,list) or not 1<=len(ids)<=50:raise ValueError('Select one to fifty prepared folder sources.')
    selected=[row for row in rows if row['id'] in ids]
    if len(selected)!=len(set(ids)):raise ValueError('Some source IDs are not prepared in the saved library.')
    entries=[VideoEntry(row['id'],row['name'],row['cache_key'],row['duration']) for row in selected]
    query=body['query'];mode=body.get('mode','visual');models=[]
    if mode in {'visual','combined'}:
        import torch
        model=load_model('cuda' if torch.cuda.is_available() else 'cpu')
        visual=search_library(entries,CACHE,model,None,query,descriptions=[query],candidate_limit=12,advisory=True,allow_fallback=False)['nearest'];models.append(model.model_id)
    if mode in {'speech','meaning','combined'}:
        records=speech_transcripts(entries,ACTIVE_PROFILES[0],None)
        if mode=='speech':spoken=search_transcripts(entries,records,query)
        else:
            spoken=meaning_search(entries,records,query,load_text_encoder(),DATA/'text-vectors');models.append(TextEncoder.model_id)
    if mode=='visual':hits=visual
    elif mode in {'speech','meaning'}:hits=spoken
    elif mode=='combined':hits=combine_rankings(visual,spoken,query)
    elif mode=='sound':
        encoder=load_sound_encoder();hits=search_sounds(entries,query,encoder,DATA/'sounds');models.append(encoder.model_id)
    else:raise ValueError('Choose visual, speech, meaning, sound or combined search.')
    return dict(query=query,mode=mode,models=models,human_verified=False,matches=[asdict(hit) for hit in hits],
                note='Speech and sound modes search prepared indexes only. Empty or partial indexes are not evidence that the event is absent.')


def header():
    current=st.session_state.setdefault('studio_page','Library')
    with st.container(key='console-header'):
        brand,nav,imports,options=st.columns([1.6,3.2,1.3,1],vertical_alignment='center')
        with brand:
            st.html('<style>.st-key-brand-home button::before{content:"";display:block;flex-shrink:0;width:29px;height:29px;background:url("data:image/png;base64,'+BRAND_IMAGE+'") center/contain no-repeat}</style>')
            st.button('CueRove',key='brand-home',type='tertiary',help='Back to Library',width='content',on_click=set_page,args=('Library',))
        with nav:
            columns=st.columns(3,gap='small')
            for col,(name,label) in zip(columns,[('Find','Find moments'),('Library','Library'),('Review','Review')]):
                with col:
                    st.button(label,key='nav-'+name,width='stretch',type='primary' if current==name else 'tertiary',
                              on_click=set_page,args=(name,))
        with imports,st.popover('Import footage',icon=':material/add:',width='stretch'):
            st.subheader('Add recordings')
            uploads=st.file_uploader('Add videos',type=['mp4','mov','avi','mkv'],accept_multiple_files=True,
                key=f'studio-import-{st.session_state.get("studio_import_epoch",0)}')
            st.caption('Five videos Â· 200 MB per file Â· 500 MB total Â· ten minutes per video')
            try:
                count=ingest_uploads(uploads)
                if count: st.success(f'Added {count} video(s). Open Library and click Prepare videos to search them.')
            except ValueError as exc: st.error(str(exc))
        with options,st.popover('Workspace',width='stretch'):
            st.caption('Local processing Â· '+str(len(indexed_entries()))+' videos ready to search')
            workspace_data()


def library_view():
    assets = st.session_state['studio_assets']
    title,action,settings = st.columns([4,1,1],vertical_alignment='center')
    with title:
        st.markdown('<h1 class="display-title">Library</h1>',unsafe_allow_html=True)
        st.caption('Upload recordings, prepare them for search, then find a moment.')
    with action:
        if st.button('Prepare videos',type='primary',disabled=not assets,width='stretch',icon=':material/auto_awesome_motion:'):
            index_assets(st.session_state.get('studio_section_length_saved',2))
            st.rerun()
    with settings,st.popover('Preparation settings',icon=':material/tune:',width='stretch'):
        length = st.select_slider('Section length',options=[2,4,6,8,10,12],value=st.session_state.get('studio_section_length_saved',2),key='studio_section_length')
        st.session_state['studio_section_length_saved'] = length
        st.caption('Choose the length of each search section. Prepare the videos again to apply a change.')
    folder_library_view()
    if not assets:
        with st.container(key='welcome-import'):
            uploads=st.file_uploader('Start with a video',type=['mp4','mov','avi','mkv'],accept_multiple_files=True,
                label_visibility='collapsed',key=f'welcome-import-{st.session_state.get("studio_import_epoch",0)}')
            try:
                if ingest_uploads(uploads): st.rerun()
            except ValueError as exc: st.error(str(exc))
        st.caption('Click anywhere in the box to choose videos, or drag them in. Prepare once, then search scenes and speech.')
        return
    pending=sum(asset.entry is None for asset in assets.values())
    if pending:
        st.info(f'{pending} uploaded '+('video needs' if pending==1 else 'videos need')+' preparation. Click Prepare videos above to enable search.')
    columns = st.columns(3,gap='medium')
    for i,asset in enumerate(assets.values()):
        with columns[i%3],st.container(border=True,key='asset-'+asset.source_id):
            preview = thumbnail(asset.entry,DATA/'previews') if asset.entry else None
            if preview:
                st.image(preview,width='stretch')
            else:
                st.markdown('<div class="unindexed-preview">Uploaded video Â· Prepare to search</div>',unsafe_allow_html=True)
            text_html(asset.name,'asset-name')
            text_html(f'{timecode(asset.entry.duration)} Â· Ready to search' if asset.entry else 'Uploaded Â· Ready to prepare','asset-meta')
            if asset.error:
                st.error('Preparation could not finish for this video. '+asset.error[:250])
                st.caption('Retry preparation below. Completed sections will be reused; your original file is unchanged.')
                if st.button('Retry preparation',key='retry-'+asset.source_id,width='stretch'):
                    index_assets(st.session_state.get('studio_section_length_saved',2),source_ids=[asset.source_id])
                    st.rerun()
                with st.expander('Preparation details'):st.text(asset.error[:400])
            a,b = st.columns(2,gap='small')
            with a:
                if st.button('Find moments',key='find-'+asset.source_id,disabled=not asset.entry,width='stretch'):
                    st.session_state['studio_scope'] = [asset.source_id]
                    st.session_state['studio_scope_saved'] = [asset.source_id]
                    navigate('Find')

            with b:
                if st.button('Open video',key='open-'+asset.source_id,disabled=not asset.entry,width='stretch'):
                    st.session_state.pop('studio_hit',None)
                    st.session_state.pop('studio_preview_range',None)
                    st.session_state.update(studio_review_source=asset.source_id)
                    navigate('Review')
            if st.button('Browse faces',key='faces-'+asset.source_id,disabled=not asset.entry,width='stretch',icon=':material/face:'):
                st.session_state.pop('studio_hit',None)
                st.session_state.pop('studio_preview_range',None)
                st.session_state.update(studio_review_source=asset.source_id,studio_faces_open=True)
                navigate('Review')
            if st.button('Remove from library',key='remove-'+asset.source_id,type='tertiary',width='stretch'):
                remove_asset(asset.source_id)
                st.rerun()
    if indexed_entries():
        if st.button('Search the whole library',icon=':material/arrow_forward:',type='primary'):
            st.session_state['studio_scope'] = [e.source_id for e in indexed_entries()]
            st.session_state['studio_scope_saved'] = list(st.session_state['studio_scope'])
            navigate('Find')


def restore_saved_search(query,mode):
    mode,_,matching=mode.partition(':')
    st.session_state.update(studio_page='Find',studio_mode_saved=mode,studio_mode=mode)
    key={'Visual':'visual','Speech':'speech','Sound':'sound','Combined':'combined','Screen text':'ocr'}[mode]
    st.session_state['studio_'+key+'_query']=query
    st.session_state['studio_'+key+'_query_saved']=query
    if matching:st.session_state['studio_speech_match']=matching


@st.fragment(run_every=3)
def preparation_status():
    queue=preparation_queue(DATA);jobs=queue.jobs()
    for job in jobs[:3]:
        st.progress(max(job['done']/max(1,job['total']),job.get('progress',0)),text=f"{job['status'].replace('_',' ').title()} Â· {job['done']} of {job['total']} videos")
        if job.get('detail'):st.caption(job['detail'])
        if job['status'] in {'queued','running'}:
            if st.button('Pause after current block',key='cancel-job-'+job['id']):queue.cancel(job['id'])
        if job['error']:st.caption(job['error'])
    if not any(job['status'] in {'queued','running'} for job in jobs):st.rerun(scope='app')


def folder_library_view():
    store=persistent_library(DATA)
    # Refresh references completed by the background worker, without loading originals.
    rows=store.sources()
    for row in rows:
        asset=st.session_state['studio_assets'].get(row['id'])
        if asset and getattr(asset,'source_path','') and row['status']=='ready':
            asset.entry=VideoEntry(row['id'],row['name'],row['cache_key'],row['duration'])
            asset.error=''
        elif asset and getattr(asset,'source_path','') and row['status']=='error':
            if asset.entry is not None:clear_results()
            asset.entry=None;asset.error=row['error']
    with st.expander('Folders, collections & bookmarks'):
        st.caption('Reference local files without copying them. Up to 200 new files per import; folder recordings can be up to 2 GB and sixty minutes. Browser uploads remain limited to 200 MB and ten minutes.')
        with st.form('folder-import',border=False):
            folder=st.text_input('Local folder path',placeholder='C:/Users/YourName/Videos')
            collection=st.text_input('Collection name',max_chars=80)
            recursive=st.checkbox('Include subfolders')
            if st.form_submit_button('Add folder'):
                try:
                    with st.spinner('Reading video metadataâ€¦',show_time=True):result=store.import_folder(folder,collection,recursive)
                    st.session_state['studio_notice']=folder_refresh_notice(result)
                    st.rerun()
                except (OSError,ValueError) as exc:st.error(str(exc))
        folders=store.folders()
        if folders:
            with st.expander('Saved folders'):
                st.caption('Refresh to find new, changed or missing videos. Originals stay in their folders; preparation starts only when you choose it.')
                folder_names={row['id']:row['collection']+' Â· '+row['path'] for row in folders}
                folder_id=st.selectbox('Folder to refresh',list(folder_names),format_func=folder_names.get)
                if st.button('Refresh saved folder',width='stretch'):
                    try:
                        with st.spinner('Checking this folderâ€¦',show_time=True):result=store.refresh_folder(folder_id)
                        st.session_state['studio_notice']=folder_refresh_notice(result);st.rerun()
                    except (OSError,ValueError) as exc:st.error(str(exc))
        if rows:
            collections=['All collections']+sorted({row['collection'] for row in rows})
            chosen=st.selectbox('Collection',collections)
            visible=[row for row in rows if chosen=='All collections' or row['collection']==chosen]
            names={row['id']:row['name']+' Â· '+row['status'].replace('_',' ') for row in visible}
            selected=st.multiselect('Saved videos',list(names),format_func=names.get,default=list(names)[:5])
            prepare,load=st.columns(2)
            with prepare:
                if st.button('Prepare selected in background',disabled=not selected,width='stretch'):
                    try:preparation_queue(DATA).start(selected);st.rerun()
                    except ValueError as exc:st.error(str(exc))
            with load:
                if st.button('Open selected in workspace',disabled=not selected,width='stretch'):
                    opened=[]
                    for row in visible:
                        if row['id'] not in selected:continue
                        if not Path(row['path']).is_file():st.error('File unavailable: '+row['name']);continue
                        entry=VideoEntry(row['id'],row['name'],row['cache_key'],row['duration']) if row['status']=='ready' else None
                        st.session_state['studio_assets'][row['id']]=Asset(row['id'],row['name'],None,entry,source_path=row['path'])
                        if entry:opened.append(row['id'])
                    st.session_state.update(studio_scope=opened,studio_scope_saved=opened)
                    st.rerun()
            queue=preparation_queue(DATA)
            if any(job['status'] in {'queued','running'} for job in queue.jobs()):preparation_status()
            else:
                st.caption(f'{len(rows)} saved file references. Folder originals remain where they are.')
                jobs=queue.jobs()
                if jobs:st.caption(f"Last preparation: {jobs[0]['status'].replace('_',' ')} Â· {jobs[0]['done']} of {jobs[0]['total']} videos")
                for job in jobs:
                    if job['status'] in {'interrupted','cancelled','completed_with_errors'} and json.loads(job.get('items','[]')):
                        if st.button('Resume unfinished preparation',key='resume-job-'+job['id']):
                            try:queue.resume(job['id']);st.rerun()
                            except ValueError as exc:st.info(str(exc))
        bookmarks=store.bookmarks()
        if bookmarks:
            st.markdown('**Bookmarked moments**')
            for saved in bookmarks[:30]:
                data=json.loads(saved['hit'])
                from library import Hit
                hit=Hit(**data)
                label=hit.source_name+' Â· '+timecode(hit.start)+'â€“'+timecode(hit.end)
                if st.button(label,key='open-bookmark-'+saved['id'],width='stretch'):
                    asset=st.session_state['studio_assets'].get(hit.source_id)
                    if asset is None:
                        row=next((row for row in rows if row['id']==hit.source_id and row['status']=='ready'),None)
                        if row:
                            asset=Asset(row['id'],row['name'],None,VideoEntry(row['id'],row['name'],row['cache_key'],row['duration']),source_path=row['path'])
                            st.session_state['studio_assets'][row['id']]=asset
                    if asset and asset.entry:
                        st.session_state.update(studio_hit=hit,studio_review_source=hit.source_id,studio_active_mode='Visual')
                        navigate('Review')
                    else:st.info('Add and prepare this original video again to open its bookmark.')
                with st.expander('Note & remove',key='bookmark-options-'+saved['id']):
                    with st.form('bookmark-note-'+saved['id'],border=False):
                        note=st.text_area('Moment note',value=saved['note'],max_chars=2000,key='bookmark-note-text-'+saved['id'])
                        if st.form_submit_button('Save note'):
                            store.bookmark(hit,note);st.session_state['studio_notice']='Bookmark note saved.';st.rerun()
                    if st.button('Remove bookmark',key='remove-bookmark-'+saved['id'],help='Removes this saved reference. Your original video stays where it is.'):
                        store.remove_bookmark(saved['id']);st.rerun()
            st.download_button('Download bookmark list (JSON)',store.export_bookmarks(),'cuerove-bookmarks.json','application/json',on_click='ignore')
            bookmark_bundle_view(bookmarks,store)


def folder_refresh_notice(result):
    message=f"Added or updated {result['added']} references; {result['unchanged']} unchanged; {result['skipped']} skipped."
    if result['limit_reached']:message+=' This scan reached its limit. Refresh again for further changes.'
    return message


def bookmark_bundle_view(bookmarks,store):
    from library import Hit
    with st.expander('Download several clips'):
        st.caption('Choose up to ten bookmarked moments, totalling at most two minutes. Downloads a ZIP of separate MP4 clips and a timing list. No new models; 100 MB download limit.')
        saved_by_id={row['id']:row for row in bookmarks}
        def label(identity):
            hit=json.loads(saved_by_id[identity]['hit'])
            return hit['source_name']+' Â· '+timecode(hit['start'])+'â€“'+timecode(hit['end'])
        with st.form('bookmark-bundle-form',border=False):
            st.caption('Select the moments to include:')
            with st.container(height=240,border=True):
                selected=[identity for identity in saved_by_id if st.checkbox(label(identity),key='bundle-select-'+identity)]
            prepare=st.form_submit_button('Prepare selected clips',width='stretch')
        with st.expander('Open selections in an editor'):
            st.caption('Export an editable Final Cut Pro 7 XML sequence referencing your original local files. Choose clips in playback order. Only saved folder sources are supported; original paths are included. Verify the import in your editor, especially mixed or variable frame rates.')
            with st.form('editor-sequence-form',border=False):
                ordered_pairs=[]
                with st.container(height=240,border=True):
                    for position,identity in enumerate(saved_by_id,1):
                        pick,order=st.columns([4,1])
                        include=pick.checkbox(label(identity),key='editor-pick-'+identity)
                        rank=order.number_input('Order for '+label(identity),min_value=1,max_value=100,value=position,key='editor-order-'+identity,label_visibility='collapsed')
                        if include:ordered_pairs.append((rank,identity))
                fps=st.selectbox('Sequence frame rate',[24,25,30,50,60],index=2,key='editor-fps')
                prepare_sequence=st.form_submit_button('Prepare editor sequence')
            ordered=[identity for rank,identity in sorted(ordered_pairs)]
            if prepare_sequence:
                try:
                    if len({rank for rank,identity in ordered_pairs})!=len(ordered_pairs):raise ValueError('Give each selected clip a different order number.')
                    from editor_export import editorial_sequence
                    moments=[(Hit(**json.loads(saved_by_id[k]['hit'])),saved_by_id[k]['note']) for k in ordered]
                    content=editorial_sequence(moments,store.source_path,fps)
                    st.session_state['editor-download']=(tuple(ordered),fps,content)
                except (ValueError,OSError,RuntimeError) as exc:st.warning(str(exc))
            export=st.session_state.get('editor-download')
            if export and export[:2]==(tuple(ordered),fps):st.download_button('Download editor sequence (XML)',export[2],'cuerove-selects.xml','application/xml',on_click='ignore')
        if prepare:
            st.session_state.pop('bookmark-bundle-download',None)
            try:
                moments=[(Hit(**json.loads(saved_by_id[identity]['hit'])),saved_by_id[identity]['note']) for identity in selected]
                duration=validate_moments(moments)
                assets=dict(st.session_state['studio_assets'])
                rows={row['id']:row for row in store.sources()}
                def read_source(identity):
                    asset=assets.get(identity)
                    if asset and asset.raw is not None:return asset.raw,Path(asset.name).suffix
                    if identity not in rows:raise ValueError('Restore the original video before downloading this bookmark.')
                    return store.source_path(identity),Path(rows[identity]['name']).suffix
                with st.spinner('Preparing your clipsâ€¦',show_time=True):content=export_moment_bundle(moments,read_source,DATA/'exports')
                st.session_state['bookmark-bundle-download']=dict(content=content,selected=selected,
                    signature=[(identity,saved_by_id[identity]['hit'],saved_by_id[identity]['note']) for identity in selected],duration=duration)
            except (ValueError,OSError,RuntimeError) as exc:st.warning(str(exc))
        download=st.session_state.get('bookmark-bundle-download')
        if download:
            signature=[(identity,saved_by_id[identity]['hit'],saved_by_id[identity]['note']) for identity in download['selected'] if identity in saved_by_id]
            if signature!=download['signature']:
                st.session_state.pop('bookmark-bundle-download',None)
            else:
                st.caption(f"Ready: {len(download['selected'])} clips Â· {timecode(download['duration'])} total. Each clip keeps its original video and audio.")
                st.download_button('Download selected clips (ZIP)',data=download['content'],file_name='cuerove-moments.zip',
                                   mime='application/zip',on_click='ignore',width='stretch')


def sound_search_view(scope):
    st.caption('Find environmental sounds such as barking, knocks or rain. Results are suggestions, not proof of a sound event.')
    prepared=sum(read_sound_index(DATA/'sounds',entry.source_id) is not None for entry in scope)
    st.caption(f'{prepared} of {len(scope)} recordings prepared for sound search. Preparation is done once and reused.')
    with st.form('sound-search',border=False):
        query=st.text_input('Describe the sound',key='studio_sound_query',max_chars=500,placeholder='A dog barking')
        submit=st.form_submit_button('Find sounds' if prepared==len(scope) else 'Prepare & find sounds',type='primary')
    if submit:
        try:
            if not query.strip():raise ValueError('Describe the sound you want to find.')
            encoder=load_sound_encoder();bar=st.progress(0,text='Preparing soundâ€¦');errors=[]
            for i,entry in enumerate(scope):
                asset=st.session_state['studio_assets'][entry.source_id]
                try:prepare_sound(asset_bytes(asset),Path(asset.name).suffix,entry.source_id,entry.duration,DATA/'sounds',encoder)
                except (OSError,ValueError,RuntimeError) as exc:errors.append(asset.name+': '+str(exc))
                bar.progress((i+1)/len(scope),text=f'Prepared sound for {i+1} of {len(scope)} videos')
            bar.empty()
            for error in errors:st.warning(error)
            hits=search_sounds(scope,query,encoder,DATA/'sounds')
            set_result('Sound',dict(query=query,canonical=query,direct=hits,nearest=hits,similar=[],related=[],checks=[],checked=False,candidate_limit=12,
                retrieval_model=encoder.model_id,retrieval_revision=encoder.revision),'nearest')
        except Exception as exc:st.error('Sound search could not finish. '+str(exc)[:300])
    result_grid('Sound',scope)


def combined_search_view(scope):
    st.caption('Search visual content and the meaning of English speech together. Evidence is ranked jointly; it is not automatic confirmation.')
    strict=st.toggle('Require visual and spoken conditions',key='combined-strict')
    with st.form('combined-search',border=False):
        query=st.text_input('Describe the moment and speech',key='studio_combined_query',max_chars=500)
        phrase=st.text_input('Spoken words that must also occur',max_chars=200) if strict else ''
        tolerance=st.slider('Maximum gap between conditions (seconds)',0,10,0) if strict else 0
        if strict:st.caption('Exact recognized words in the same source, overlapping a visual candidate or within the selected gap. Visual recognition remains a suggestion.')
        submit=st.form_submit_button('Find across video & speech',type='primary')
    if submit:
        try:
            if not query.strip():raise ValueError('Describe the moment you want to find.')
            profile=ACTIVE_PROFILES[0];language=LANGUAGES[st.session_state.get('studio_language_saved','Auto-detect')]
            with st.spinner('Preparing and searching visual content and speechâ€¦',show_time=True):
                records,errors=prepare_speech(scope,profile,language)
                for name,message in errors:st.warning(name+': speech unavailable; visual results are still included.')
                import torch
                scope=ensure_visual_samples(scope);model=selected_model(st.session_state.get('studio_device_saved','cuda' if torch.cuda.is_available() else 'cpu'))
                visual=search_library(scope,CACHE,model,None,query,descriptions=[query],candidate_limit=12,advisory=True,allow_fallback=False)
                if strict:
                    from condition_search import require_conditions
                    if not phrase.strip():raise ValueError('Enter the spoken words to require.')
                    spoken=search_transcripts(scope,records,phrase)
                    hits=require_conditions(visual['nearest'],spoken,query,tolerance)
                else:
                    spoken=meaning_search(scope,records,query,load_text_encoder(),DATA/'text-vectors') if any(r.get('status')=='ready' for r in records.values()) else []
                    hits=combine_rankings(visual['nearest'],spoken,query)
            set_result('Combined',dict(query=query,canonical=query,direct=hits,nearest=hits,related=[],similar=[],checks=[],checked=False,candidate_limit=12,
                retrieval_model=model.model_id,retrieval_revision=model.revision,transcripts=records,
                retrieval_models=[model.model_id,'whisper-exact' if strict else TextEncoder.model_id],required_speech=phrase,condition_gap=tolerance),'nearest')
        except Exception as exc:st.error('Combined search could not finish. '+str(exc)[:300])
    result_grid('Combined',scope)


def search_scope(entries):
    identities = [e.source_id for e in entries]
    if st.session_state.get('studio_index_signature')!=tuple(identities):
        old = st.session_state.get('studio_scope_saved',[])
        st.session_state['studio_scope'] = [s for s in old if s in identities]+[s for s in identities if s not in st.session_state.get('studio_index_signature',())]
        st.session_state['studio_index_signature'] = tuple(identities)
    names = {e.source_id:(e.name+f' Â· Source {i+1}' if sum(x.name==e.name for x in entries)>1 else e.name)
             for i,e in enumerate(entries)}
    if 'studio_scope' not in st.session_state:
        st.session_state['studio_scope'] = [s for s in st.session_state.get('studio_scope_saved',identities) if s in identities]
    selected = st.multiselect('Videos to search',identities,format_func=names.get,key='studio_scope',
        help='Choose videos already in your library. Add video imports another recording and prepares it for search.')
    st.session_state['studio_scope_saved'] = list(selected)
    signature = tuple(selected)
    if st.session_state.get('studio_scope_signature')!=signature:
        clear_results()
        st.session_state['studio_scope_signature'] = signature
    return [e for e in entries if e.source_id in selected]


def find_view():
    pending_group=st.session_state.pop('studio_pending_group',None)
    if pending_group is not None:
        st.session_state.update(studio_result_group=pending_group,studio_visual_group=pending_group)
    title,saved_col=st.columns([4,1],vertical_alignment='center')
    with title:st.markdown('<h1 class="display-title">Search recordings</h1>',unsafe_allow_html=True)
    with saved_col,st.popover('Saved searches',width='stretch'):
        saved=persistent_library(DATA).queries()
        if not saved:st.caption('Run a search, then choose Save search in the results panel.')
        for item in saved:
            st.button(item['query'],key='saved-query-'+str(item['id']),on_click=restore_saved_search,args=(item['query'],item['mode']),width='stretch')
        st.caption('Restores the words and search mode. The current video selection is used.')
    entries = indexed_entries()
    if not entries:
        st.info('Import a recording in Library, then click Prepare videos before searching.')
        if st.button('Go to Library'): navigate('Library')
        return
    left,right,add = st.columns([2,3.25,.75],vertical_alignment='bottom')
    with left:
        modes=['Visual','Speech','Sound','Combined','Screen text','Explore']
        mode = st.radio('Search mode',modes,index=modes.index(st.session_state.get('studio_mode_saved','Visual')),horizontal=True,key='studio_mode',label_visibility='collapsed')
        st.session_state['studio_mode_saved'] = mode
    # Import before constructing the selection widget so its state can be updated safely.
    with add,st.popover('Add video',icon=':material/add:',width='stretch'):
        uploads=st.file_uploader('Add videos to library',type=['mp4','mov','avi','mkv'],accept_multiple_files=True,
            key=f'studio-scope-import-{st.session_state.get("studio_import_epoch",0)}')
        st.caption('Added videos are prepared automatically and included in this search. Five videos Â· 200 MB each Â· 500 MB total.')
        try:
            previous=set(st.session_state['studio_assets'])
            count=ingest_uploads(uploads)
            if count:
                added=[identity for identity in st.session_state['studio_assets'] if identity not in previous]
                index_assets(2,source_ids=added)
                failed=[st.session_state['studio_assets'][identity] for identity in added if not st.session_state['studio_assets'][identity].entry]
                st.session_state['studio_notice']=(f'Added {count} video(s). '+
                    ('Open Library to retry preparation for a video that could not be read.' if failed else 'Ready to search.'))
                st.rerun()
        except ValueError as exc:
            st.error(str(exc))
    with right:
        scope = search_scope(entries)
    if not scope:
        st.info('Select at least one video from your library.')
        return
    if mode=='Screen text':screen_text_view(scope)
    elif mode=='Explore':explore_view(scope)
    elif mode=='Speech':
        speech_search(scope)
    elif mode=='Sound':sound_search_view(scope)
    elif mode=='Combined':combined_search_view(scope)
    else:
        visual_search(scope)


@st.cache_resource(max_entries=1)
def load_explainer(device):
    from video_explore import VideoExplainer
    return VideoExplainer(device)


def explore_view(scope):
    from video_explore import anchor_description,evidence_range,explain
    st.markdown('### Explore the video')
    st.warning('Experimental: this feature misdescribed actions in development tests. Confirm every interpretation in the source video.')
    st.caption('Ask about what is visible, then review the supporting excerpt. Answers can be wrong or miss brief events.')
    names={entry.source_id:entry.name for entry in scope}
    source=st.selectbox('Recording to explore',list(names),format_func=names.get,key='explore-source')
    entry=next(item for item in scope if item.source_id==source)
    with st.form('explore-prompt',border=False):
        text,action=st.columns([5,1],vertical_alignment='bottom')
        with text:prompt=st.text_input('What would you like to understand?',placeholder='What happens after the taxi arrives?',max_chars=500,key='explore-prompt-text')
        with action:submit=st.form_submit_button('Explore video',type='primary',width='stretch')
    with st.expander('How this works & setup'):
        st.caption('Finds a possible anchor with visual search, then explains eight sampled frames from a short excerpt. Visual frames only; speech and audio are not included. Check that the selected event actually appears.')
        try:ready=(model_dir('answer-models')/'smolvlm2-500m/model.safetensors').exists()
        except RuntimeError:ready=False
        if not ready:
            st.info('Explore needs an optional 2.03 GB model. In an installed copy, open CueRove setup and select Explore.')
        else:st.caption('Explore model available on this computer. No cloud upload.')
    if submit:
        st.session_state.pop('explore-answer',None)
        st.session_state.pop('explore-candidate',None)
        if not prompt.strip():st.error('Describe what you would like to understand.')
        else:
            try:
                import torch
                query,relation=anchor_description(prompt)
                device=st.session_state.get('studio_device_saved','cuda' if torch.cuda.is_available() else 'cpu')
                with st.spinner('Finding a starting pointâ€¦',show_time=True):
                    prepared=ensure_visual_samples([entry])[0];frames,ranges=CACHE.load(prepared.cache_key)
                    hits=selected_model(device).search(frames,ranges,query)
                    start,end=evidence_range(hits[0],entry.duration,relation)
                st.session_state['explore-candidate']=dict(source=source,prompt=prompt,start=start,end=end)
            except Exception as exc:LOGGER.exception('Explore anchor failed');st.error(str(exc)[:350])
    candidate=st.session_state.get('explore-candidate')
    if not candidate or candidate['source']!=source:return
    player,panel=st.columns([3,2],gap='large')
    asset=st.session_state['studio_assets'][source]
    with panel:
        st.markdown('**Selected evidence**')
        st.caption('This is a suggested starting point, not confirmation that the event occurred. Adjust the excerpt if needed.')
        a,b=st.columns(2)
        start=a.number_input('Excerpt starts (seconds)',min_value=0.,max_value=max(0.,entry.duration-.01),value=float(candidate['start']),step=.5,key='explore-start-'+source+'-'+candidate['prompt'])
        end=b.number_input('Excerpt ends (seconds)',min_value=.01,max_value=float(entry.duration),value=float(candidate['end']),step=.5,key='explore-end-'+source+'-'+candidate['prompt'])
        valid=0<=start<end<=entry.duration and end-start<=30
        if not valid:st.warning('Choose up to thirty seconds inside the recording.')
        if st.button('Explain this excerpt',type='primary',width='stretch',disabled=not valid):
            try:
                import torch
                device=st.session_state.get('studio_device_saved','cuda' if torch.cuda.is_available() else 'cpu')
                with st.spinner('Reading the selected excerptâ€¦',show_time=True):
                    record=explain(asset_bytes(asset),Path(asset.name).suffix,source,start,end,entry.duration,candidate['prompt'],load_explainer(device),DATA/'explore')
                st.session_state['explore-answer']=record
            except Exception as exc:LOGGER.exception('Explore explanation failed');st.error(str(exc)[:350])
        record=st.session_state.get('explore-answer')
        if record and (record['source_id'],record['prompt'],record['start'],record['end'])==(source,candidate['prompt'],start,end):
            st.markdown('**Possible answer**');st.write(record['answer'])
            st.caption('Based on sampled frames from '+clip_timecode(start)+' to '+clip_timecode(end)+'. Review the video to confirm.')
            st.download_button('Download explanation & timestamps',json.dumps(record,indent=2),'cuerove-explanation.json','application/json',on_click='ignore')
    with player:
        st.markdown('**'+escape(entry.name)+'**')
        if valid:
            show_video(asset,start,end)
            clip_download_bar(asset,start,end)


def screen_text_view(scope):
    from screen_text import prepare,read_index,search
    st.caption('Find visible signs, slides or subtitles. Samples every second; short-lived or small text may be missed. Recordings up to ten minutes.')
    with st.form('screen-text-search',border=False):
        query=st.text_input('Text visible on screen',key='studio_ocr_query',max_chars=200,placeholder='Welcome home')
        submit=st.form_submit_button('Prepare & find screen text',type='primary')
    if submit:
        try:
            if not query.strip():raise ValueError('Enter some text to find.')
            records={};bar=st.progress(0,text='Preparing screen textâ€¦')
            try:
                for i,entry in enumerate(scope):
                    asset=st.session_state['studio_assets'][entry.source_id]
                    records[entry.source_id]=read_index(DATA/'ocr',entry.source_id) or prepare(asset_bytes(asset),Path(asset.name).suffix,entry.source_id,entry.duration,DATA/'ocr')
                    bar.progress((i+1)/len(scope),text=f'Prepared screen text for {i+1} of {len(scope)} videos')
            finally:bar.empty()
            hits=search(scope,records,query)
            set_result('Screen text',dict(query=query,canonical=query,direct=hits,nearest=hits,related=[],similar=[],checks=[],checked=False,candidate_limit=30,retrieval_model='RapidOCR / PP-OCRv6 small'),'nearest')
        except Exception as exc:st.error(str(exc)[:400])
    result_grid('Screen text',scope)


def speech_search(scope):
    if 'studio_speech_query' not in st.session_state:
        st.session_state['studio_speech_query']=st.session_state.get('studio_speech_query_saved','')
    setup,summary = st.columns([1.2,4],vertical_alignment='center')
    with setup,st.popover('Speech setup',icon=':material/tune:',width='stretch'):
        profile = st.selectbox('Speech model',list(ACTIVE_PROFILES),key='studio_speech_profile',disabled=True)
        language_name = st.selectbox('Recording language',list(LANGUAGES),index=list(LANGUAGES).index(st.session_state.get('studio_language_saved','Auto-detect')),key='studio_language')
        st.session_state.update(studio_profile_saved=profile,studio_language_saved=language_name)
        language = LANGUAGES[language_name]
        records = speech_transcripts(scope,profile,language)
        for entry in scope:
            status = records.get(entry.source_id,{}).get('status')
            text_html(entry.name+' Â· '+{'ready':'Transcript ready','no_audio':'No audio track','no_speech':'No speech detected',None:'Not prepared'}[status])
        st.caption('Local CPU processing. The first run downloads the selected model. Language accuracy varies.')
    matching=st.radio('Speech matching',['Exact words','Meaning (English)'],horizontal=True,key='studio_speech_match')
    if matching=='Meaning (English)':st.caption('Finds related English speech, even with different words. Suggestions can be wrong; other transcript languages are skipped in this mode.')
    params = (tuple(e.source_id for e in scope),profile,language,matching)
    if st.session_state.get('studio_speech_params')!=params:
        clear_results('Speech')
        st.session_state['studio_speech_params'] = params
    with summary:
        readiness=st.empty()
        readiness.caption(f'{len(records)} of {len(scope)} videos prepared Â· searches recognized words')
    pending=len(records)!=len(scope)
    if pending:
        with st.container(border=True,key='speech-readiness'):
            explanation,action=st.columns([3,1],vertical_alignment='center')
            with explanation:
                st.markdown('**Prepare speech to search what people said**')
                st.caption('Create a transcript once for the selected videos. You can also type a phrase below and prepare it as part of your first search.')
                st.caption('Preparation runs on this computer and can take several minutes. Later searches reuse the transcript.')
            with action:
                if st.button('Prepare speech',width='stretch'):
                    records,errors=prepare_speech(scope,profile,language)
                    readiness.caption(f'{len(records)} of {len(scope)} videos prepared Â· searches recognized words')
                    if not errors:
                        st.rerun()
                    for name,message in errors:
                        st.error('Speech could not be prepared for '+name+'. Retry preparation to continue.')
                        with st.expander('Error details'):st.text(message[:400])
        pending=len(records)!=len(scope)
    searchable=any(record.get('status')=='ready' for record in records.values())
    if not pending and not searchable:
        st.info('Preparation finished, but no spoken words were found. These videos may be silent or have no audio track. You can still use Visual search.')
    with st.form('studio-speech-search',border=False):
        q,b = st.columns([5,1],vertical_alignment='bottom')
        with q:
            query = st.text_input('Words or phrase',key='studio_speech_query',placeholder='What do you remember hearing?',max_chars=500,label_visibility='collapsed')
            st.session_state['studio_speech_query_saved']=query
        with b:
            submit = st.form_submit_button('Prepare & find speech' if pending else 'Find speech',type='primary',width='stretch',disabled=not pending and not searchable)
    if submit:
        try:
            if not query.strip():raise ValueError('Enter the words or phrase you want to find.')
            if pending:
                records,errors=prepare_speech(scope,profile,language)
                readiness.caption(f'{len(records)} of {len(scope)} videos prepared Â· searches recognized words')
                if errors:raise ValueError('Some videos could not be prepared. Retry Prepare speech; your phrase is kept.')
            if matching=='Meaning (English)':
                with st.spinner('Finding speech with similar meaningâ€¦',show_time=True):
                    hits=meaning_search(scope,records,query,load_text_encoder(),DATA/'text-vectors')
            else:hits = search_transcripts(scope,records,query)
            set_result('Speech',dict(query=query,direct=hits,related=[],similar=[],nearest=[],checked=True,
                profile=profile,language=language,transcripts=records,speech_matching=matching,
                semantic_model=TextEncoder.model_id if matching=='Meaning (English)' else None))
            if pending:st.rerun()
        except ValueError as exc:
            st.error(str(exc))
    result_grid('Speech',scope)


def visual_search(scope):
    if 'studio_visual_query' not in st.session_state:
        st.session_state['studio_visual_query']=st.session_state.get('studio_visual_query_saved','')
    settings,image_col,related_col = st.columns(3,gap='small')
    with settings,st.popover('Search settings',icon=':material/tune:',width='stretch'):
        import torch
        default_device='cuda' if torch.cuda.is_available() else 'cpu'
        device = st.selectbox('Processing device',['cpu','cuda'],index=['cpu','cuda'].index(st.session_state.get('studio_device_saved',default_device)),key='studio_device')
        if st.session_state.get('studio_engine_saved','videoprism')!='videoprism' or st.session_state.get('studio_verify_saved',False):
            clear_results('Visual')
        st.session_state.update(studio_engine_saved='videoprism',studio_verify_saved=False)
        extra = st.text_input('Additional equivalent description',value=st.session_state.get('studio_extra_saved',''),max_chars=500)
        original=st.session_state.get('studio_visual_query_saved','')
        if original.strip():
            suggestions=[p for p in equivalent_descriptions(original) if p.casefold()!=original.strip().casefold()]
            if suggestions:st.caption('Equivalent wording to try: '+' Â· '.join(suggestions))
        st.session_state.update(studio_device_saved=device,studio_extra_saved=extra)
        st.caption('Ranked suggestions are not proof that an event happened. Preserve objects, direction and negation in your description.')
        st.caption('Capitalization and extra spaces do not affect visual search.')
        st.caption('VideoPrism searches full-frame samples. Review the suggested clips before marking them correct.')
    with image_col,st.popover('Use an image',icon=':material/image:',width='stretch'):
        reference = st.file_uploader('Reference image',type=['png','jpg','jpeg'],key='studio_reference')
        if st.button('Find similar footage',disabled=reference is None):
            try:
                image = load_reference_image(reference.getvalue())
                with st.spinner('Comparing visual appearanceâ€¦',show_time=True):
                    scope=ensure_visual_samples(scope)
                    model=selected_model(device)
                    hits = find_similar(scope,CACHE,model,DATA/'vectors',reference_image=image.convert('RGB'))
                set_result('Visual',dict(query='Reference image',canonical='Reference image',direct=[],related=[],similar=hits,
                    nearest=[],checks=[],phrases=[],checked=False,retrieval_model=model.model_id,retrieval_revision=model.revision),'similar')
            except Exception as exc:
                LOGGER.exception('Image search failed')
                st.error('Image search could not finish.')
                st.text(str(exc)[:400])
    existing = st.session_state.get('studio_result_Visual')
    with related_col,st.popover('Broaden search',icon=':material/travel_explore:',width='stretch'):
        with st.form('studio-related-search',border=False):
            description = st.text_input('Related description',max_chars=500)
            related_submit = st.form_submit_button('Find related moments',disabled=not existing)
        if related_submit and not description.strip():
            st.error('Enter a related description.')
        elif related_submit:
            try:
                with st.spinner('Checking related momentsâ€¦',show_time=True):
                    scope=ensure_visual_samples(scope)
                    expanded = broaden_library(existing,scope,CACHE,selected_model(device),None,[description],candidate_limit=12,advisory=True)
                set_result('Visual',expanded,'related')
                st.session_state['studio_result_group'] = 'related'
            except Exception as exc:
                st.error('Related search could not finish.')
                st.text(str(exc)[:400])
    with st.form('studio-visual-search',border=False):
        q,b = st.columns([5,1],vertical_alignment='bottom')
        with q:
            query = st.text_input('Describe the moment',key='studio_visual_query',placeholder='Someone raising their hands',max_chars=500,label_visibility='collapsed')
            st.session_state['studio_visual_query_saved']=query
        with b:
            submit = st.form_submit_button('Find moments',type='primary',width='stretch')
    if submit:
        if not query.strip():
            st.error('Enter an action, object or scene.')
        else:
            descriptions = search_descriptions(query,extra)
            bar = st.progress(0,text='Searching selected footageâ€¦')
            try:
                with st.spinner('Preparing full-frame action samplesâ€¦',show_time=True):
                    scope=ensure_visual_samples(scope)
                result = search_library(scope,CACHE,selected_model(device),None,query,
                    descriptions=descriptions,allow_fallback=False,candidate_limit=12,advisory=True,progress=lambda v,label:bar.progress(v,text=label))
                result['similar'] = []
                # Literal evidence is kept separate from unverified visual similarity.
                from screen_text import prepare as prepare_text, read_index, search as search_text
                text_records={}
                if (Path(__file__).parent/'.ocr-venv/Scripts/python.exe').exists():
                    with st.spinner('Checking visible text...',show_time=True):
                        for entry in scope:
                            if entry.duration>600:continue
                            asset=st.session_state['studio_assets'][entry.source_id]
                            try:
                                text_records[entry.source_id]=read_index(DATA/'ocr',entry.source_id) or prepare_text(asset_bytes(asset),Path(asset.name).suffix,entry.source_id,entry.duration,DATA/'ocr')
                            except (RuntimeError,ValueError,OSError) as exc:
                                st.warning('Screen text unavailable for '+entry.name+': '+str(exc)[:160])
                    result['text_matches']=search_text(scope,text_records,query)
                else:st.caption('For exact signs or plates, enable Screen text in Setup.')
                set_result('Visual',result,'nearest')
                st.session_state['studio_result_group'] = 'text' if result.get('text_matches') else 'best'
                st.session_state['studio_visual_group'] = st.session_state['studio_result_group']
            except Exception as exc:
                LOGGER.exception('Visual search failed')
                st.error('Visual search could not finish.')
                st.text(str(exc)[:400])
            finally:
                bar.empty()
    result_grid('Visual',scope)


def result_grid(mode,scope):
    result=st.session_state.get('studio_result_'+mode)
    viewer,results=st.columns([2.25,1],gap='large')
    with results,st.container(key='console-results'):
        st.subheader('Search results')
        if not result:
            st.caption('Search a scene or spoken phrase to see timestamped candidates here.')
            hits=[]
            group='direct'
        else:
            labels={'direct':'Possible matches','related':'Related','similar':'Similar','nearest':'Other candidates'}
            if st.button('Save search',key='save-query-'+mode,width='stretch',disabled=bool(result.get('required_speech'))):
                saved_mode=mode+(':'+result.get('speech_matching','Exact words') if mode=='Speech' else '')
                persistent_library(DATA).save_query(result['query'],saved_mode)
                st.toast('Search saved. Find it under Saved searches.',duration=5)
            if result.get('candidate_limit'):
                labels={'nearest':'Suggested moments','direct':'Model-reviewed' if result.get('checked') else 'Ranked moments','related':'Related','similar':'Similar'}
            ratings={}
            if mode=='Visual':
                from result_sections import visual_sections,image_search
                for bucket in ('direct','nearest','related','similar'):
                    for hit in result.get(bucket,[]):
                        saved=FEEDBACK.get(hit.identity)
                        if saved:ratings[hit.identity]=saved['rating']
                views=visual_sections(result,ratings)
                labels={'text':'Text matches','best':'Visual suggestions','more':'More possibilities','related':'Broader descriptions','similar':'Looks similar','wrong':'Marked wrong'}
                requested=st.session_state.get('studio_visual_group',st.session_state.get('studio_result_group','best'))
                if requested in ('nearest','direct'):requested='best'
                options=[key for key in labels if key=='best' or views[key] or key==requested]
                if requested not in options:requested='best'
                st.session_state['studio_visual_group']=requested
                group=st.radio('Results',options,format_func=lambda k:f'{labels[k]} Â· {len(views[k])}',horizontal=True,key='studio_visual_group')
                st.session_state['studio_result_group']=group
                hits=views[group]
                st.session_state['studio_visible_visual_hits']=(result.get('query'),hits)
                explanations={
                    'text':'Recognized words matching your query. Review the source to confirm the lettering.',
                    'best':'Closest to your search. Check the video: the item or action may still be missing.',
                    'more':'Other ranked possibilities. These may show a different item or action.',
                    'related':'Results for a broader description. These do not confirm the exact action or item you searched for.',
                    'similar':'Visual resemblance only. A similar-looking clip may show a different item or action.',
                    'wrong':'You marked these clips as wrong. They are excluded from Best matches.'}
                st.caption(explanations[group] if not image_search(result) else 'Closest visual resemblance to your image. This does not confirm an object or action.')
                if not hits:st.info('No clips in this view. Try another description or review your library.')
            else:
                if mode=='Speech':group='direct'
                else:
                    default=st.session_state.get('studio_result_group','direct')
                    if st.session_state.get('studio_visual_group') not in labels:
                        st.session_state['studio_visual_group']='nearest' if result.get('candidate_limit') else 'direct'
                    initial_index=None if 'studio_visual_group' in st.session_state else (list(labels).index(default) if default in labels else 0)
                    group=st.radio('Results',list(labels),index=initial_index,
                        format_func=lambda k:f'{labels[k]} Â· {len(result.get(k,[]))}',horizontal=True,key='studio_visual_group')
                    st.session_state['studio_result_group']=group
                hits=result.get(group,[])
            text_html(f'{len(hits)} '+('moment' if len(hits)==1 else 'moments'),'result-summary')
            selected=st.session_state.get('studio_hit')
            if hits and (not selected or selected.identity not in {h.identity for h in hits}
                         or st.session_state.get('studio_active_mode')!=mode):
                st.session_state.pop('studio_preview_range',None)
                st.session_state.pop('studio_seek_time',None)
                st.session_state.update(studio_hit=hits[0],studio_active_mode=mode,studio_group=group,
                    studio_review_source=hits[0].source_id)
            if mode!='Visual':
                if not hits:st.info('No matches in this view. Try another description or review your library.')
                elif mode=='Speech' and result.get('speech_matching')!='Meaning (English)':st.caption('Matches recognized words. Listen to the clip to confirm what was said.')
                else:st.caption('Ranked suggestions; review the source to confirm what happened.')
            per_page=6
            digest=hashlib.sha256('|'.join(h.identity for h in hits).encode()).hexdigest()[:12]
            page=st.number_input('Result page',min_value=1,max_value=(len(hits)+per_page-1)//per_page,value=1,key='studio-page-'+digest) if len(hits)>per_page else 1
            entries={e.source_id:e for e in scope}
            for hit in hits[(page-1)*per_page:page*per_page]:
                selected=st.session_state.get('studio_hit')
                active=bool(selected and selected.identity==hit.identity and st.session_state.get('studio_active_mode')==mode)
                with st.container(border=True,key=('selected-moment-' if active else 'moment-')+hit.identity):
                    thumb,copy=st.columns([1,2.4],gap='small')
                    with thumb:
                        preview=thumbnail(entries[hit.source_id],DATA/'previews',(hit.start+hit.end)/2)
                        if preview: st.image(preview,width='stretch')
                    with copy:
                        text_html(f'{timecode(hit.start)} â€” {timecode(hit.end)}','moment-time')
                        text_html(hit.source_name,'moment-source')
                        if mode=='Speech':
                            st.markdown('<div class="moment-excerpt">'+highlighted_excerpt(hit.description,hit.query)+'</div>',unsafe_allow_html=True)
                        elif mode=='Visual':
                            badges={'text':'Recognized text - review lettering','best':'Needs review','more':'Other possibility','related':'Broader search','similar':'Visual resemblance','wrong':'Marked wrong by you'}
                            text_html('Confirmed by you' if ratings.get(hit.identity)=='Correct' else badges[group],'kind-tag')
                            text_html('Search: '+hit.description,'moment-excerpt')
                        else:text_html(hit.description,'moment-excerpt')
                    if st.button('Review moment',key='review-'+mode+'-'+hit.identity,width='stretch',
                        type='primary' if active else 'secondary',icon=':material/play_circle:'):
                        select_hit(hit,mode,group)
            if hits: st.caption('Review the source before marking a result correct.')
    with viewer,st.container(key='console-viewer'):
        selected=st.session_state.get('studio_hit')
        if hits and selected and selected.identity in {h.identity for h in hits}:
            review_view(inline=True)
        else:
            asset=st.session_state['studio_assets'].get(scope[0].source_id) if scope else None
            if asset:
                text_html(asset.name,'review-title')
                show_video(asset)
                st.caption('Source preview. Search above to select a moment and export a clip.')
            else: st.info('Import a recording, then click Prepare videos to start.')


def play_face_appearance(member,duration=None):
    st.session_state.pop('studio_hit',None)
    st.session_state.pop('studio_seek_time',None)
    start,end=member['start'],member['end']
    if duration is not None:start,end=max(0.,start-.25),min(duration,end+.5)
    st.session_state.update(studio_review_source=member['source_id'],studio_faces_open=True,
        studio_preview_range=(member['source_id'],start,end))
    navigate('Review')


def face_gallery(asset):
    from face_edits import FaceEdits,member_id
    from cv2 import error as FaceModelError
    import uuid
    root=DATA/'face-previews';record=read_gallery(root,asset.source_id)
    st.caption('Open a person to see when they appear. Matches can be mistaken: you can combine duplicate cards or separate different people.')
    if record is None:
        st.caption('Scan this recording once to browse the people who appear in it.')
        if st.button('Find faces in this video',key='scan-faces-'+asset.source_id,width='stretch',icon=':material/face:'):
            bar=st.progress(0,text='Finding face appearancesâ€¦')
            try:record=scan_faces(asset_bytes(asset),Path(asset.name).suffix,asset.source_id,root,model_dir('face-models'),progress=lambda v:bar.progress(v,text='Finding face appearancesâ€¦'))
            except (ValueError,OSError,RuntimeError) as exc:LOGGER.exception('Face scanning failed');st.error('Face scan could not finish: '+str(exc)[:250])
            finally:bar.empty()
    if record is None:return
    appearances=record['appearances']
    st.caption(f"{len(appearances)} recorded appearances. The same person can appear more than once.")
    if record.get('limit_reached'):st.warning('This scan reached the 2,000-appearance limit.')
    view=st.radio('Face view',['People','Every appearance'],horizontal=True,key='face-view-'+asset.source_id)
    if not appearances:
        st.info('No faces were detected in the sampled frames.')
    elif view=='People':
        matching=st.selectbox('Face matching',['balanced','strict'],format_func=lambda value:'Allow different angles' if value=='balanced' else 'Only close matches',key='face-match-'+asset.source_id)
        signature=(asset.source_id,matching,tuple((f['number'],f['start'],f['end']) for f in appearances))
        cache_key='face-groups-'+asset.source_id
        cached=st.session_state.get(cache_key)
        if not cached or cached[0]!=signature:
            with st.spinner('Matching repeat appearancesâ€¦',show_time=True):
                try:
                    grouped=group_appearances([asset.entry],root,load_face_encoder(model_dir('face-models')),DATA/'face-vectors',matching=matching)
                    st.session_state[cache_key]=(signature,grouped)
                except (ValueError,OSError,RuntimeError,FaceModelError):
                    LOGGER.exception('Face grouping is unavailable')
                    st.warning('Automatic face matching is unavailable. You can still play appearances or combine duplicate cards manually. Check the face feature in Setup.')
                    members=[dict(source_id=asset.source_id,source_name=asset.name,number=f['number'],start=f['start'],end=f['end'],thumbnail=str(gallery_path(root,asset.source_id)/f['thumbnail'])) for f in appearances]
                    grouped=dict(groups=[dict(members=[m],source_count=1,unmatched=True) for m in members],limit_reached=False)
        else:grouped=cached[1]
        edits=FaceEdits(DATA/'face-edits.sqlite3');groups=edits.apply(grouped['groups'])
        st.markdown('**People in this video**')
        st.caption('Each card is a suggested match across the video. The same person may still have more than one card. Names are only added by you.')
        if grouped['limit_reached']:st.warning('Face matching is limited to the first 1,000 appearances.')
        if len(groups)>50:st.caption('Showing the first 50 person cards. Every appearance remains available in the detailed view.')
        for number,group in enumerate(groups[:50],1):
            members=sorted(group['members'],key=lambda m:(m['source_id'],m['start']));title=group['label'] or f'Person {number}'
            seen='Seen once' if len(members)==1 else f'Seen {len(members)} times'
            with st.expander(f"{title} Â· {seen}",expanded=number<=3):
                picture,actions=st.columns([1,2])
                with picture:st.image(members[0]['thumbnail'],width=96)
                with actions:
                    first=members[0];st.caption('First seen at '+timecode(first['start']))
                    if st.button('Play',key='person-first-'+group['id'],width='stretch'):play_face_appearance(first,asset.entry.duration)
                with st.expander('When they appear'):
                    for member in members:
                        if st.button(timecode(member['start'])+' â€“ '+timecode(member['end']),key='person-visit-'+group['id']+'-'+member_id(member),width='stretch'):
                            play_face_appearance(member,asset.entry.duration)
                with st.expander('Fix a mistaken match'):
                    with st.form('face-edit-'+group['id'],border=False):
                        label=st.text_input('Name or nickname (optional)',value=group['label'],max_chars=80)
                        choices={member_id(m):m for m in members}
                        selected=st.multiselect('Choose appearances',list(choices),default=list(choices),format_func=lambda k:timecode(choices[k]['start'])+' Â· Appearance '+str(choices[k]['number']))
                        destinations={'new':'A different person',**{g['id']:g['label'] or f'Person {i}' for i,g in enumerate(groups,1) if g['id']!=group['id']}}
                        destination=st.selectbox('These appearances belong to',list(destinations),format_func=destinations.get)
                        rename=st.form_submit_button('Save name');move=st.form_submit_button('Update person');restore=st.form_submit_button('Restore automatic matches')
                    if rename or move or restore:
                        try:
                            picked=[choices[k] for k in selected]
                            if rename:edits.assign(members,group['id'],label)
                            elif restore:edits.reset(picked)
                            else:edits.assign(picked,'manual-'+uuid.uuid4().hex if destination=='new' else destination)
                            st.rerun()
                        except ValueError as exc:st.warning(str(exc))
    else:
        st.caption('Each card is a separate time someone appeared. The same person can appear on several cards.')
        size=12;pages=list(range((len(appearances)+size-1)//size))
        page=st.selectbox('Face appearances page',pages,format_func=lambda n:f'{n*size+1}â€“{min(len(appearances),(n+1)*size)} of {len(appearances)}',key='face-page-'+asset.source_id) if len(pages)>1 else 0
        columns=st.columns(2,gap='small')
        for index,face in enumerate(appearances[page*size:(page+1)*size]):
            with columns[index%2],st.container(border=True):
                st.image(str(gallery_path(root,asset.source_id)/face['thumbnail']),width=120)
                st.caption(f"Appearance {face['number']} Â· {timecode(face['start'])}â€“{timecode(face['end'])}")
                if st.button('Play',key=f"face-play-{asset.source_id}-{face['number']}",width='stretch'):
                    play_face_appearance(dict(source_id=asset.source_id,start=max(0.,face['start']-.25),end=min(asset.entry.duration,face['end']+.5)))
    if st.button('Remove face previews',key='clear-faces-'+asset.source_id,type='tertiary',width='stretch'):
        clear_gallery(root,asset.source_id);st.session_state.pop('face-groups-'+asset.source_id,None);st.session_state.pop('face-page-'+asset.source_id,None);st.rerun()


def review_view(inline=False):
    assets = st.session_state['studio_assets']
    hit = st.session_state.get('studio_hit')
    source_id = hit.source_id if hit else st.session_state.get('studio_review_source')
    asset = assets.get(source_id)
    if not asset or not asset.entry:
        st.markdown('<h1 class="display-title">Closer to the moment.</h1>',unsafe_allow_html=True)
        st.info('Open a video from Library or choose a moment from your search results.')
        if st.button('Find a moment',type='primary'): navigate('Find')
        return
    mode = st.session_state.get('studio_active_mode','Visual') if hit else None
    result = st.session_state.get('studio_result_'+str(mode),{})
    saved = FEEDBACK.get(hit.identity) if hit else None
    clip_ranges=st.session_state.get('studio_clip_ranges',{})
    clip_identity=hit.identity if hit else asset.source_id
    if clip_identity in clip_ranges and clip_ranges[clip_identity] is not None:
        start,end=clip_ranges[clip_identity]
    elif saved and saved['corrected_start'] is not None and clip_identity not in clip_ranges:
        start,end = saved['corrected_start'],saved['corrected_end']
    elif hit:
        start,end = (max(0.,hit.start-.35),min(asset.entry.duration,hit.end+.5)) if mode=='Speech' else (hit.start,hit.end)
    else:
        start,end = 0.,asset.entry.duration
    preview_range = st.session_state.get('studio_preview_range')
    if preview_range and preview_range[0]==source_id:
        start,end = preview_range[1:]
    if not inline:
        if st.button('Back to results',icon=':material/arrow_back:'): navigate('Find')
    text_html(asset.name,'review-title')
    if inline:
        viewer,inspector=st.container(),st.container()
    else:
        viewer,inspector=st.columns([2.5,1],gap='large')
    with viewer:
        clip_download_bar(asset,start,end)
        show_video(asset,start,end,full_recording=True)
        preview_strip_view(asset,start,end)
        if hit:
            if mode=='Speech':
                st.markdown('<div class="review-quote">'+highlighted_excerpt(hit.description,hit.query)+'</div>',unsafe_allow_html=True)
            else:
                text_html(('Search description: ' if mode=='Visual' else '')+hit.description,'review-quote')
        else:
            st.caption('Source preview. Search for a scene or spoken phrase to find specific moments.')
        clip_range_editor(asset,hit,start,end)
        export_bar(asset,start,end,hit,result)
    with inspector:
        st.markdown('<div class="inspector-heading">Feedback and source details</div>',unsafe_allow_html=True)
        open_faces=st.session_state.pop('studio_faces_open',False)
        if open_faces:st.session_state['studio-inspector-'+source_id]='Faces'
        details,transcript_tab,faces_tab,scenes_tab = st.tabs(['Details','Transcript','Faces','Scenes'],
            default='Details',
            key='studio-inspector-'+source_id,on_change='rerun')
        with faces_tab:
            if faces_tab.open:face_gallery(asset)
        with scenes_tab:
            if scenes_tab.open:
                st.caption('Approximate visual scene breaks from prepared samples. Fades, camera motion and very short cuts can be missed or split incorrectly.')
                for index,(a,b) in enumerate(scene_ranges(asset.entry,CACHE,DATA/'scenes')):
                    if st.button(timecode(a)+' â€“ '+timecode(b),key=f'scene-{source_id}-{index}',width='stretch'):
                        st.session_state.pop('studio_hit',None)
                        st.session_state.update(studio_review_source=source_id,studio_preview_range=(source_id,a,b))
                        navigate('Review')
        with details:
            if hit:
                text_html({'unconfirmed':'Suggested moment','direct':'Automatically reviewed','related':'Related description','similar':'Similar appearance','speech':'Spoken phrase','semantic_speech':'Related speech','sound':'Suggested sound','combined':'Visual + speech suggestion'}.get(hit.kind,hit.kind),'kind-tag')
                text_html(f'{timecode(hit.start)} â€” {timecode(hit.end)}','inspector-time')
                st.caption('Model timing is approximate. Check the original before marking a result correct.')
                feedback_editor(asset,hit,start,end,saved)
                if st.button('Bookmark moment',key='bookmark-'+hit.identity,width='stretch',help='Keep a timestamp reference for later. This does not download the video.'):
                    persistent_library(DATA).bookmark(replace(hit,start=start,end=end))
                    st.toast('Moment bookmarked; the video was not copied.',duration=5)
                if mode=='Visual' and st.button('More like this',width='stretch'):
                    try:
                        with st.spinner('Finding visual resemblanceâ€¦',show_time=True):
                            hits = find_similar(ensure_visual_samples(indexed_entries()),CACHE,selected_model(st.session_state.get('studio_device','cpu')),
                                DATA/'vectors',reference_hit=hit)
                        result['similar'] = hits
                        st.session_state['studio_pending_group'] = 'similar'
                        navigate('Find')
                    except Exception as exc:
                        st.error('Similarity search could not finish.')
                        st.text(str(exc)[:400])
            else:
                st.caption('Previewing the full video. Choose a search result to rate it or refine its range.')
        with transcript_tab:
            if not transcript_tab.open:return
            transcript = result.get('transcripts',{}).get(source_id,{})
            if not transcript:
                st.caption('Prepare speech in Find moments to see a transcript for this source.')
            else:
                st.caption(f"Detected language: {transcript.get('language') or 'â€”'}")
                if transcript.get('recognition_gain_db',0)>=12:
                    st.caption('Recognition used a volume boost. Playback keeps the original audio.')
                with st.container(height=470):
                    for i,segment in enumerate(transcript.get('segments',[])):
                        if st.button(timecode(segment['start']),key=f'studio-segment-{source_id}-{i}',type='tertiary'):
                            st.session_state['studio_preview_range'] = (source_id,max(0.,segment['start']-.25),min(asset.entry.duration,segment['end']+.5))
                            st.rerun()
                        text_html(segment['text'],'transcript-line')


def preview_strip_view(asset,start,end):
    with st.expander('Preview frames â€” optional visual guide',key='preview-frames-'+asset.source_id,on_change='rerun') as previews:
        if not previews.open:return
        st.caption('Frames from the selected moment: '+clip_timecode(start)+' to '+clip_timecode(end)+'. Clicking a frame seeks within the full recording.')
        from preview_strip import preview_frames
        try:
            rows=preview_frames(asset_bytes(asset),Path(asset.name).suffix,asset.source_id,start,end,asset.entry.duration,DATA/'preview-strips')
            columns=st.columns(3,gap='small')
            for index,(timestamp,path) in enumerate(rows):
                with columns[index%3]:
                    st.image(str(path),width='stretch')
                    st.button('Go to '+clip_timecode(timestamp),key=f'strip-{asset.source_id}-{start:.4f}-{end:.4f}-{timestamp:.4f}',width='stretch',on_click=seek_preview,args=(asset.source_id,timestamp))
            st.caption('Sampled frames from the selected moment. Your download range stays unchanged.')
        except (ValueError,OSError,RuntimeError):st.caption('Preview frames are unavailable for this excerpt.')


def seek_preview(source,timestamp):
    st.session_state['studio_seek_time']=(source,timestamp)
    st.session_state['studio_seek_revision']=st.session_state.get('studio_seek_revision',0)+1


def clip_range_editor(asset,hit,start,end):
    identity=hit.identity if hit else asset.source_id
    with st.expander('Adjust clip times'):
        st.caption('Times are minutes:seconds. For example, 00:09.5 means 9.5 seconds into the video.')
        st.caption('Apply clip times updates the preview and the video you download.')
        with st.form('clip-range-'+identity,border=False):
            a,b=st.columns(2,gap='small')
            with a:st.text_input('Clip starts at',value=clip_timecode(start),max_chars=20,key='clip-start-'+identity)
            with b:st.text_input('Clip ends at',value=clip_timecode(end),max_chars=20,key='clip-end-'+identity)
            st.form_submit_button('Apply clip times',width='stretch',on_click=apply_clip_times,args=(identity,asset.entry.duration))
        error=st.session_state.get('studio_clip_errors',{}).get(identity)
        if error:st.error(error)
        st.button('Reset to suggested times',key='reset-clip-'+identity,width='stretch',on_click=reset_clip_times,args=(identity,))


def apply_clip_times(identity,duration):
    errors=st.session_state.setdefault('studio_clip_errors',{})
    try:
        begin=parse_clip_time(st.session_state['clip-start-'+identity])
        finish=parse_clip_time(st.session_state['clip-end-'+identity])
        if not 0<=begin<finish<=duration:
            raise ValueError('Start must be before end, within the video length of '+clip_timecode(duration)+'.')
        st.session_state.setdefault('studio_clip_ranges',{})[identity]=(begin,finish)
        errors.pop(identity,None)
        st.session_state.pop('studio_preview_range',None)
        st.session_state.pop('studio_seek_time',None)
    except ValueError as exc:errors[identity]=str(exc)


def reset_clip_times(identity):
    st.session_state.setdefault('studio_clip_ranges',{})[identity]=None
    st.session_state.setdefault('studio_clip_errors',{}).pop(identity,None)
    for key in ['clip-start-'+identity,'clip-end-'+identity,'studio_preview_range','studio_seek_time']:
        st.session_state.pop(key,None)


def clip_download_bar(asset,start,end):
    with st.container(key='clip-actions'):
        label,action=st.columns([1.3,1],gap='small',vertical_alignment='center')
        with label:
            st.markdown('**Selected video clip**')
            st.caption(f'{clip_timecode(start)} â†’ {clip_timecode(end)} Â· {end-start:.1f} seconds Â· MP4 video')
        # Deferred generation encodes only on click and does not rerun the player.
        clip_data=lambda:export_clip(asset_bytes(asset),Path(asset.name).suffix,asset.source_id,start,end,DATA/'exports').read_bytes()
        with action:
            st.download_button('Download video clip',clip_data,Path(asset.name).stem+f'-{start:.1f}-{end:.1f}s.mp4',
                'video/mp4',type='primary',width='stretch',icon=':material/download:',on_click='ignore',
                key=f'clip-download-{asset.source_id}-{start:.6f}-{end:.6f}')
        st.caption('Downloads only this time range. Your original video is unchanged.')


def export_bar(asset,start,end,hit,result):
    with st.popover('Search data & subtitles',width='stretch',icon=':material/description:'):
        st.caption('These files contain search information or subtitles, not video. Use Download video clip for an MP4.')
        if result.get('transcripts') and not result.get('retrieval_models'):
            all_hits = result.get('direct',[])
            st.download_button('Transcript & matches (JSON)',export_speech(all_hits,result['transcripts'],result['query'],result.get('speech_matching','Exact words'),result.get('semantic_model')),
                'speech-search.json','application/json',width='stretch',on_click='ignore')
            transcript = result['transcripts'].get(asset.source_id,{})
            if transcript.get('segments'):
                st.download_button('Subtitles (SRT)',export_subtitles(transcript),Path(asset.name).stem+'.srt',
                    'application/x-subrip',width='stretch',on_click='ignore')
        elif result:
            st.download_button('Search results (JSON)',export_library_result(result),'visual-search.json','application/json',width='stretch',on_click='ignore')
        else:
            st.caption('Search result details become available after you select a moment.')


@st.fragment
def feedback_editor(asset,hit,start,end,saved):
    saved=FEEDBACK.get(hit.identity)
    st.caption('Rate this search result. Saving feedback does not download a video.')
    with st.form('studio-feedback-'+hit.identity,border=False):
        ratings = ['Unsure','Correct','Wrong']
        rating = st.radio('Is this a match?',ratings,index=ratings.index(saved['rating']) if saved else 0,horizontal=True)
        note = st.text_input('Review note',value=saved['note'] if saved else '',max_chars=4000)
        if st.form_submit_button('Save feedback',width='stretch'):
            try:
                bounds=st.session_state.get('studio_clip_ranges',{})
                corrected=(bounds[hit.identity] if hit.identity in bounds else
                           (saved['corrected_start'],saved['corrected_end']) if saved and saved['corrected_start'] is not None else None)
                FEEDBACK.save(hit,rating,note,*(corrected or (None,None)),duration=asset.entry.duration)
                saved=FEEDBACK.get(hit.identity)
                st.toast('Feedback saved on this computer.',icon=':material/check_circle:',duration=5)
                if st.session_state.get('studio_active_mode')=='Visual' and st.session_state.get('studio_page')=='Find' and st.session_state.get('studio_visible_visual_hits'):st.rerun(scope='app')
            except ValueError as exc: st.error(str(exc))
    status=st.empty()
    if saved:
        with status.container():
            st.caption('Saved feedback: '+saved['rating'])
            if st.button('Remove feedback',width='stretch'):
                st.session_state.setdefault('studio_clip_ranges',{}).setdefault(hit.identity,(start,end))
                FEEDBACK.remove(hit.identity)
                status.empty()
                st.toast('Feedback removed.',duration=5)
                if st.session_state.get('studio_active_mode')=='Visual' and st.session_state.get('studio_page')=='Find' and st.session_state.get('studio_visible_visual_hits'):st.rerun(scope='app')


def main():
    st.set_page_config(page_title='CueRove â€” Search recordings',page_icon=str(ROOT/'assets/cuerove.png'),layout='wide',initial_sidebar_state='auto')
    refresh_model_runtime()
    st.html(ROOT/'style.css')
    st.session_state.setdefault('studio_assets',{})
    header()
    notice = st.session_state.pop('studio_notice',None)
    if notice: st.toast(notice,icon=':material/check_circle:',duration=5)
    page = st.session_state['studio_page']
    if page=='Library': library_view()
    elif page=='Find': find_view()
    else: review_view()
