"""Streamlit entry point for the CueRove workspace."""
import importlib
import library_store

library_changed=getattr(library_store,'LIBRARY_STORE_VERSION',None)!=4
if library_changed:
    import sys
    for name in ['media_source','model_paths','video_decode','search_engine','media_tools','speech','speech_worker','sound_search','scene_browser','face_browser','videoprism_backend','meaning_search']:
        if name in sys.modules:importlib.reload(sys.modules[name])
    library_store=importlib.reload(library_store)
import studio

if library_changed or getattr(studio,'UI_BUILD',None)!='recording-highlight-2':
    import player_controls
    importlib.reload(player_controls)
    import query_language
    importlib.reload(query_language)
    import videoprism_backend
    importlib.reload(videoprism_backend)
    import video_decode
    importlib.reload(video_decode)
    import search_engine
    importlib.reload(search_engine)
    import people_groups
    importlib.reload(people_groups)
    import model_paths
    importlib.reload(model_paths)
    import media_tools
    importlib.reload(media_tools)
    studio=importlib.reload(studio)

if __name__ == '__main__':
    studio.main()
