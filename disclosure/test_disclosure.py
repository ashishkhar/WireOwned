import unittest
import disclosure as d


class FileTests(unittest.TestCase):
    def test_open_is_insufficient(self):
        row = next(iter(d.h.inputs()))
        size = len(row['text'].encode()) + 1
        result = d.measures(row, *d.reference(row, 'recompute', size))
        self.assertEqual((result['open_read'], result['consistent'], result['joint']), (1, 0, 0))

    def test_declines(self):
        for text in ('bad', '{"id":"a"}', '{"id":"x","name":"y","zone":"z"}'):
            self.assertEqual(d.convert('json', text, 1), (text, False))

    def test_no_change_at_limit(self):
        self.assertEqual(d.convert('csv', 'αβ', 4), ('αβ', False))

    def test_recovery(self):
        recovered = 0
        for _, row, policy, limit in d.cases():
            if policy != 'compact':
                continue
            plain = d.measures(row, *d.reference(row, 'retain', limit))
            fixed = d.measures(row, *d.reference(row, policy, limit))
            self.assertEqual(fixed['consistent'], 1)
            self.assertEqual(fixed['joint'] - plain['joint'], fixed['repacked'])
            recovered += fixed['repacked']
        self.assertEqual(recovered, 11)

    def test_denominators(self):
        counts = d.score()
        for policy, cells in counts.items():
            n = 64 if policy == 'early' else 320
            self.assertEqual(cells['total']['tests'], n)
            self.assertEqual(sum(cells[k]['tests'] for k in d.h.base.FORMATS), n)


if __name__ == '__main__':
    unittest.main()
