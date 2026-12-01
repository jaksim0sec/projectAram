import unittest
from aram_runtime.dynamics import Drive, Dynamics, Observation


class DynamicsTests(unittest.TestCase):
    def engine(self):
        return Dynamics([Drive(.3,.1,.3),Drive(.5,0.,0.)])

    def test_drive_and_idle(self):
        d=self.engine()
        self.assertEqual(d.state.q,(0.,0.))
        s=d.apply(Observation('idle',2))
        self.assertAlmostEqual(s.q[0],.2)
        self.assertIsNone(s.outcome)
        self.assertEqual(d.expectation(()),0.)
        s=d.apply(Observation('learn',1,(1.,0.)))
        self.assertAlmostEqual(s.q[0],0.)
        self.assertGreater(s.outcome,0.)

    def test_expectation_and_reversal(self):
        a,b=self.engine(),self.engine()
        key=('device','test','result')
        for i in range(80):
            a.apply(Observation(str(i),1,target=key,progress=1.))
        s=a.apply(Observation('fail',1,target=key,progress=-1.))
        t=b.apply(Observation('fail',1,target=key,progress=-1.))
        self.assertLess(s.error,t.error)
        self.assertGreater(s.mood[0],0.)
        fast=slow=None
        for i in range(1,100):
            s=a.apply(Observation('neg'+str(i),1,target=key,progress=-1.))
            if s.e[0]<0 and fast is None: fast=i
            if s.mood[0]<0 and slow is None: slow=i
        self.assertIsNotNone(fast)
        self.assertIsNotNone(slow)
        self.assertLess(fast,slow)
        self.assertLess(s.e[0],0.)

    def test_sparse_expectation(self):
        d=self.engine()
        for i in range(8):
            d.apply(Observation(str(i),1,target=('A','x','ok'),progress=1.))
        self.assertGreater(d.expectation(('A','x','ok')),0.)
        self.assertEqual(len(d._stats),5)
        self.assertLessEqual(abs(d.expectation(('B','y','new'))),1.)

    def test_duplicate_and_validation(self):
        d=self.engine(); e=Observation('a',1,(.4,.2)); s=d.apply(e)
        self.assertEqual(d.apply(e),s)
        for bad in (Observation('a',2),Observation('b',float('nan')),Observation('c',1,(2.,0.)),Observation('d',1,progress=float('inf'))):
            with self.assertRaises(ValueError): d.apply(bad)
        self.assertEqual(d.state,s)

    def test_transitive_delete_and_replay(self):
        a,b=self.engine(),self.engine()
        ev=[Observation('a',1,progress=1.,sources=('source',)),Observation('b',1,progress=-1.,sources=('a',)),Observation('c',1,(1.,0.))]
        for e in ev: a.apply(e)
        b.apply(ev[2])
        self.assertEqual(a.delete_source('source'),b.state)
        self.assertEqual(a.expectation(()),b.expectation(()))
        with self.assertRaises(ValueError): a.apply(ev[0])
        with self.assertRaises(ValueError): a.apply(ev[1])

    def test_long_bounded(self):
        d=self.engine()
        for i in range(1000):
            s=d.apply(Observation(str(i),1,(float(i%2),0.),progress=(-1.)**i))
            self.assertTrue(all(0<=x<=1 for x in s.d))
            self.assertTrue(all(-1<=x<=1 for x in s.e+s.mood))


if __name__=='__main__': unittest.main()
