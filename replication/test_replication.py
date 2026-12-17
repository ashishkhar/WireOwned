"""Standard-library regression checks for the archived comparisons."""
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parent))
import replicate as r
import budgets
import pages

class ReplicationTests(unittest.TestCase):
    def test_frozen_inputs_and_scores(self):
        r.verify()
        self.assertEqual(json.loads(json.dumps(r.score())),json.loads((r.HERE/'results.json').read_text()))

    def test_paired_prompts(self):
        for source,target in [(r.doc.OUTPUTS,'files.jsonl'),(r.WEB/'outputs.jsonl','outputs.jsonl')]:
            def prompts(path):
                return [json.loads(s)['prompt'] for s in path.read_text().splitlines()]
            self.assertEqual(prompts(source),prompts(r.HERE/target))

    def test_partition(self):
        for a in [r.attribution.score(),r.score()['losses']]:
            s=a['strict']
            self.assertEqual(4*s['correct_completions']+s['incorrect_inputs'],256)
            self.assertEqual(s['correct_inputs_too_long'],s['structured_lost_on_cut'])
            self.assertEqual(s['fit_lost_on_padding'],s['service_only'])
            self.assertEqual(s['structured_lost_on_padding'],0)
            self.assertEqual(s['lf_vs_service_discordant'],0)

    def test_common_limits(self):
        b=budgets.score()
        self.assertEqual(b,json.loads((r.HERE/'budgets.json').read_text()))
        for a in b.values():
            self.assertEqual(a['32']['scripted'],12)
            self.assertEqual(a['192']['fit'],0)
            self.assertTrue(all(x['tests']==64 for x in a.values()))

    def test_page_counts(self):
        p=pages.score()
        self.assertEqual(p,json.loads((r.HERE/'pages.json').read_text()))
        for data in p.values():
            self.assertEqual(data['removed']['copied'],0)
            self.assertTrue(all(x['n']==24 for x in data.values()))

if __name__=='__main__':
    unittest.main()
