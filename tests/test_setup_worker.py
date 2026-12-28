from pathlib import Path
import importlib.metadata as metadata
import sys,tempfile,unittest
from unittest.mock import Mock,patch
from setup_worker import environment_ready,cpu_runtime_requirements,prepare_cpu_runtime


class SetupResumeTests(unittest.TestCase):
    def test_current_runtime_uses_application_pins_and_resume_does_not_reinstall(self):
        requirements=(Path(__file__).resolve().parents[1]/'src/cuerove/requirements.txt').read_text()
        pins=cpu_runtime_requirements(requirements)
        run,progress=Mock(),Mock()
        with patch('setup_worker.environment_ready',return_value=True) as check:
            prepare_cpu_runtime('python.exe',requirements,run,progress)
        check.assert_called_once_with('python.exe','\n'.join(pins),cpu=True)
        run.assert_not_called();progress.assert_not_called()

    def test_missing_runtime_installs_exact_requirements_without_a_second_pin_list(self):
        run,progress=Mock(),Mock()
        requirements='numpy==1.0\ntorchvision==9.2.0\n# comment\ntorch==9.1.0\n'
        with patch('setup_worker.environment_ready',return_value=False):
            prepare_cpu_runtime('python.exe',requirements,run,progress)
        command=run.call_args.args[0]
        self.assertIn('torch==9.1.0',command);self.assertIn('torchvision==9.2.0',command)
        self.assertEqual(command[-2:],['--index-url','https://download.pytorch.org/whl/cpu'])
        self.assertNotIn('numpy==1.0',command)

    def test_missing_or_duplicate_runtime_pins_fail_before_downloading(self):
        for requirements in ['torch==1.0','torch>=1.0\ntorchvision==2.0','torch==1.0\ntorch==2.0\ntorchvision==2.0']:
            with self.subTest(requirements=requirements),self.assertRaises(ValueError):
                cpu_runtime_requirements(requirements)

    def test_local_pin_check_accepts_installed_versions_and_rejects_mismatch(self):
        pin='pip=='+metadata.version('pip').split('+')[0]
        self.assertTrue(environment_ready(sys.executable,pin))
        self.assertFalse(environment_ready(sys.executable,'pip==0.0.1'))
        self.assertFalse(environment_ready(sys.executable,'cuerove-not-installed==1.0'))

    def test_missing_runtime_or_unpinned_requirements_need_setup(self):
        with tempfile.TemporaryDirectory() as folder:self.assertFalse(environment_ready(Path(folder)/'missing.exe','pip==1.0'))
        self.assertFalse(environment_ready(sys.executable,'pip>=1.0'))


if __name__=='__main__':unittest.main()
