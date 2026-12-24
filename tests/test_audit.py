import json, os, subprocess, sys, tempfile, unittest
from pathlib import Path

class TestAudit(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.h = Path(d.name)
        (self.h/'memories').mkdir()
        self.m = self.h/'memories/MEMORY.md'
        self.u = self.h/'memories/USER.md'
        self.m.write_text('alpha\n§\nalpha')
        self.u.write_text('sample user')

    def audit(self,*opts,code=0):
        r=subprocess.run([sys.executable, str(Path(__file__).resolve().parents[1]/'scripts/audit.py'), *opts],
            env=dict(os.environ,HERMES_HOME=str(self.h)),capture_output=True,text=True)
        self.assertEqual(r.returncode,code,r.stderr)
        self.assertNotIn('DO_NOT_PRINT',r.stdout+r.stderr)
        return json.loads(r.stdout)

    def test_exact(self):
        self.assertEqual(self.audit()['MEMORY']['duplicates'],[[1,2]])
    def test_scope(self):
        self.assertNotIn('SOUL',self.audit())
        self.assertFalse(self.audit('--with-soul',code=2)['ok'])
    def test_cross(self):
        (self.h/'SOUL.md').write_text('- Sample USER。')
        self.m.write_text('* sample user')
        self.assertEqual(self.audit('--with-soul')['overlaps_total'],3)
    def test_over(self):
        self.assertEqual(self.audit('--memory-limit','2')['MEMORY']['level'],'critical')
    def test_private(self):
        self.m.write_text('token=DO_NOT_PRINT_SAMPLE')
        self.assertEqual(self.audit()['MEMORY']['review_secrets'],[1])
    def test_text(self):
        self.m.write_text('API Key：通过受保护的环境变量读取')
        self.assertFalse(self.audit()['MEMORY']['review_secrets'])
    def test_family(self):
        self.m.write_text('家庭\n孩子历史体重约28kg')
        f=self.audit()['MEMORY']['flags'][0]
        self.assertEqual(f['context'],'family')
        self.assertTrue(f['historical_hint'])
    def test_custom(self):
        (self.h/'memory-manager').mkdir()
        (self.h/'memory-manager/rules.json').write_text('[{"file":"USER","contains":"sample"}]')
        self.assertEqual(self.audit('--local-rules')['USER']['flags_total'],1)
    def test_missing_rules(self):
        self.audit('--local-rules',code=2)
    def test_symlink(self):
        self.m.unlink()
        self.m.symlink_to(self.u)
        self.audit(code=2)
    def test_config(self):
        (self.h/'config.yaml').write_text('memory:\n  user_char_limit: 888\nother: DO_NOT_PRINT')
        self.assertEqual(self.audit()['USER']['limit'],888)
        self.assertEqual(self.audit('--no-config')['USER']['basis'],'reference')
    def test_unchanged(self):
        before={p:p.read_bytes() for p in self.h.rglob('*') if p.is_file()}
        self.audit()
        self.assertEqual(before,{p:p.read_bytes() for p in self.h.rglob('*') if p.is_file()})
