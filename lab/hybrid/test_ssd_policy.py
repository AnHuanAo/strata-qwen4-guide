"""Tests use in-memory fixtures and never open service data."""
import copy
import unittest
from ssd_policy import prepare, options, capture_bound, GIB

class PolicyTests(unittest.TestCase):
    def setUp(self):
        self.cfg = {'engine':{'args':['--conversation-spill-mib','0','--prompt-cache','2'],
             'session_cache':{'root':'usb','marker':'fake','agent_scratch':'local',
                 'guard_agent_capture':True,'daily':15000000000,'idle_seconds':45,
                 'switch_mode':'prompt','pressure_fallback':True,'resident_sessions':2}}}

    def test_default_removes_only_local_scratch(self):
        before=copy.deepcopy(self.cfg)
        no=prepare(self.cfg)
        self.assertEqual(before,self.cfg)
        del before['engine']['session_cache']['agent_scratch']
        self.assertEqual(no,before)
        self.assertEqual(no,prepare(no))

    def test_restore_is_the_exact_original(self):
        self.assertEqual(prepare(self.cfg,'original'),self.cfg)
        self.assertIsNot(prepare(self.cfg,'original'),self.cfg)

    def test_limit_cannot_be_increased(self):
        self.assertEqual(options(prepare(self.cfg,'limited'))['agent_daily_bytes'],2*GIB)
        options(self.cfg)['agent_daily_bytes']=GIB
        self.assertEqual(options(prepare(self.cfg,'limited'))['agent_daily_bytes'],GIB)
        self.assertNotIn('agent_daily_bytes',options(prepare(self.cfg)))

    def test_98k(self):
        self.assertLess(capture_bound(98304), 2*GIB)
        self.assertGreater(capture_bound(98304), GIB)
        self.assertGreater(capture_bound(131072),2*GIB)

    def test_no_new_scratch_directory(self):
        with self.assertRaises(ValueError):
            prepare(prepare(self.cfg),'limited')

    def test_fail_closed(self):
        for args in ([],['--conversation-spill-mib','1'],['--conversation-spill-mib'],
                     ['--conversation-spill-mib','0']*2,['--conversation-spill-mib','0','--conversation-spill-mib=1']):
            self.cfg['engine']['args']=args
            with self.assertRaises(ValueError):
                prepare(self.cfg)

    def test_ambiguous(self):
        with self.assertRaises(ValueError):
            prepare({'a':self.cfg,'b':self.cfg})

    def test_invalid_budget(self):
        for limit in (False,0,-1,9*GIB):
            options(self.cfg)['agent_daily_bytes']=limit
            with self.assertRaises(ValueError):
                prepare(self.cfg,'limited')

if __name__=='__main__':
    unittest.main()
