import unittest
from repack import repack, h


class RecordTests(unittest.TestCase):
    def test_preserve_unexpected_values(self):
        # Correct formatting cannot repair a wrong field value.
        d = dict(id="X01", name="桜", zone="Other")
        for fmt in h.base.FORMATS:
            b = h.base.canonical(fmt, d)
            for n in (len(b), len(b)+1, len(b)+96):
                out = repack(fmt, b.decode(), n)
                self.assertEqual(len(out), n)
                self.assertEqual(h.base.parse(fmt, out), d)
            self.assertIsNone(repack(fmt, b.decode(), len(b)-1))

    def test_decline_invalid(self):
        for item in ('[]', '{}', 'bad', '{"name":"a","id":"1","zone":0}',
                     '{"id":"1","id":"2","name":"a","zone":"1"}',
                     '{"id":"1","name":"a","zone":"1","extra":""}'):
            self.assertIsNone(repack('json', item, 100))
        self.assertIsNone(repack('csv', 'id,name,zone\n1,"a,b",c', 100))
        self.assertIsNone(repack('xml', '<item><id>2</id></item>', 100))
        self.assertIsNone(repack('ini', 'id=2', 100))

    def test_budget_and_fences(self):
        text = '{"zone":"1","name":"a","id":"1"}'
        for n in (-1, 0, 65537):
            self.assertIsNone(repack('json', text, n))
        self.assertIsNone(repack('json', '```json\n'+text+'\n```', 200))


if __name__ == '__main__':
    unittest.main()
