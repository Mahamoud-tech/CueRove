from pathlib import Path
import hashlib,json,tempfile,unittest,zipfile
from unittest.mock import patch
from release_install import install
import model_paths


def package(path):
    contents={'app.py':b'print("CueRove")','requirements.txt':b''}
    manifest=[dict(file=name,bytes=len(value),sha256=hashlib.sha256(value).hexdigest()) for name,value in contents.items()]
    with zipfile.ZipFile(path,'w') as archive:
        for name,value in contents.items():archive.writestr('cuerove/'+name,value)
        archive.writestr('cuerove/SOURCE-MANIFEST.json',json.dumps(manifest))


class ReleaseInstallTests(unittest.TestCase):
    def test_rebrand_updates_legacy_install_without_moving_models_or_recordings(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);archive=root/'source.zip';package(archive)
            app=root/'application';models=root/'existing-models'
            install(archive,app,models,['visual'])
            marker=app/'.cueseek-install.json'
            record=json.loads(marker.read_text());record['application']='CueSeek';marker.write_text(json.dumps(record))
            (models/'keep.bin').write_bytes(b'existing model')
            (app/'data').mkdir();(app/'data/recording.mp4').write_bytes(b'original video')
            install(archive,app,models,['visual'])
            self.assertEqual(json.loads(marker.read_text())['application'],'CueRove')
            self.assertEqual((models/'keep.bin').read_bytes(),b'existing model')
            self.assertEqual((app/'data/recording.mp4').read_bytes(),b'original video')

    def test_rebrand_model_environment_supports_old_setting_and_prefers_new_name(self):
        with tempfile.TemporaryDirectory() as folder:
            old=Path(folder)/'old';new=Path(folder)/'new'
            with patch.dict('os.environ',{'CUESEEK_MODEL_HOME':str(old)},clear=True):
                self.assertEqual(model_paths.model_home(),old.resolve())
            with patch.dict('os.environ',{'CUESEEK_MODEL_HOME':str(old),'CUEROVE_MODEL_HOME':str(new)},clear=True):
                self.assertEqual(model_paths.model_home(),new.resolve())

    def test_install_preserves_models_and_unmanaged_user_data_on_update(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);archive=root/'source.zip';package(archive);models=root/'models';models.mkdir();(models/'keep.bin').write_bytes(b'model')
            result=install(archive,root/'application',models,['visual'])
            data=root/'application/data';data.mkdir();(data/'recording.mp4').write_bytes(b'user original')
            install(archive,root/'application',models,['visual','speech'])
            self.assertEqual((models/'keep.bin').read_bytes(),b'model');self.assertEqual((data/'recording.mp4').read_bytes(),b'user original')
            self.assertEqual(result['files'],3)
            manifest=json.loads((root/'application/.cueseek-install.json').read_text())
            self.assertNotIn('data/recording.mp4',manifest['owned_files'])

    def test_rejects_unrelated_nonempty_folder_and_nested_model_directory(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);archive=root/'source.zip';package(archive);app=root/'existing';app.mkdir();(app/'keep.txt').write_text('keep')
            with self.assertRaisesRegex(ValueError,'not empty'):install(archive,app,root/'models',['visual'])
            with self.assertRaisesRegex(ValueError,'outside'):install(archive,root/'app',root/'app/models',['visual'])
            self.assertEqual((app/'keep.txt').read_text(),'keep')

    def test_rejects_tampered_source_package(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);archive=root/'source.zip';package(archive)
            with zipfile.ZipFile(archive,'a') as file:file.writestr('cuerove/unlisted.py','not in manifest')
            with self.assertRaisesRegex(ValueError,'manifest'):install(archive,root/'app',root/'models',['visual'])
            self.assertFalse((root/'app').exists())

    def test_model_storage_choice_does_not_move_existing_files(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);models=root/'models';(root/'model-location.json').write_text(json.dumps(dict(model_home=str(models))))
            with patch.object(model_paths,'ROOT',root),patch.dict('os.environ',{},clear=True):
                self.assertEqual(model_paths.model_dir('speech-models'),models.resolve()/'speech-models')
                self.assertFalse(models.exists())
