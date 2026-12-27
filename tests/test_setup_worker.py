from pathlib import Path
import importlib.metadata as metadata
import sys,tempfile,unittest
from setup_worker import environment_ready


class SetupResumeTests(unittest.TestCase):
    def test_local_pin_check_accepts_installed_versions_and_rejects_mismatch(self):
        pin='pip=='+metadata.version('pip').split('+')[0]
        self.assertTrue(environment_ready(sys.executable,pin))
        self.assertFalse(environment_ready(sys.executable,'pip==0.0.1'))
        self.assertFalse(environment_ready(sys.executable,'cuerove-not-installed==1.0'))

    def test_missing_runtime_or_unpinned_requirements_need_setup(self):
        with tempfile.TemporaryDirectory() as folder:self.assertFalse(environment_ready(Path(folder)/'missing.exe','pip==1.0'))
        self.assertFalse(environment_ready(sys.executable,'pip>=1.0'))


if __name__=='__main__':unittest.main()
