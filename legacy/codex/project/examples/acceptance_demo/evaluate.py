#!/usr/bin/env python3
"""External evaluator: run only on a trusted, isolated exercise directory."""
import importlib.util
from pathlib import Path
import sys
import unittest


def suite(cls):
    class Acceptance(unittest.TestCase):
        def setUp(self): self.f = cls()
        def test_empty(self): self.assertEqual(self.f.list_for('u1'), [])
        def test_add(self): self.f.add('u1','j1'); self.assertEqual(self.f.list_for('u1'), ['j1'])
        def test_duplicate(self):
            self.f.add('u1','j1'); self.f.add('u1','j1')
            self.assertEqual(self.f.list_for('u1'), ['j1'])
        def test_remove(self):
            self.f.add('u1','j1'); self.f.remove('u1','j1')
            self.assertEqual(self.f.list_for('u1'), [])
        def test_missing_remove(self): self.f.remove('u1','j1'); self.assertEqual(self.f.list_for('u1'), [])
        def test_isolation(self):
            self.f.add('u1','j1'); self.f.add('u2','j1'); self.f.remove('u2','j1')
            self.assertEqual(self.f.list_for('u1'), ['j1']); self.assertEqual(self.f.list_for('u2'), [])
        def test_order(self):
            self.f.add('u1','j2'); self.f.add('u1','j1'); self.assertEqual(self.f.list_for('u1'), ['j2','j1'])
        def test_copy(self):
            self.f.add('u1','j1'); self.f.list_for('u1').clear(); self.assertEqual(self.f.list_for('u1'), ['j1'])
    return unittest.defaultTestLoader.loadTestsFromTestCase(Acceptance)


def main():
    if len(sys.argv)!=2: raise SystemExit('usage: evaluate.py PATH_TO_EXERCISE_REPO')
    path=Path(sys.argv[1]).resolve()/'favorites.py'
    spec=importlib.util.spec_from_file_location('exercise_favorites',path)
    if spec is None or spec.loader is None: raise SystemExit('missing module')
    module=importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    result=unittest.TextTestRunner(verbosity=2).run(suite(module.Favorites))
    return 0 if result.wasSuccessful() else 1

if __name__=='__main__': raise SystemExit(main())
