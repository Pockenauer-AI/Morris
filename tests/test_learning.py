"""Gradient and overfit tests without reading labels from disk."""
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"training"))
from learn import pack_policy
from net import Net,wdl_objective,policy_objective
import numpy as np


class TestGradient(unittest.TestCase):
    def test_ties(self):
        y=pack_policy([dict(m=[0,1,2],y=[1,1,-1],t=[3,1,2],w=1,d=1),
                       dict(m=[0,1],y=[0,0],t=[-1,-1],w=0,d=-1)])
        self.assertTrue(np.allclose(y[0],[.125,.875,0,.5,.5]))
        self.check(lambda z:policy_objective(z,*y[:2]),5,1)

    def test_distance_mask(self):
        y=np.array([0,1,2])
        loss=lambda z:wdl_objective(z,y,np.array([6,-1,1],np.float32))
        self.check(loss,3,4)
        self.assertEqual(loss(np.ones((3,4),np.float32))[1][1,3],0)

    def check(self,loss,n,outputs):
        net=Net([3,5,outputs],57)
        x=np.random.default_rng(104).normal(size=(n,3)).astype(np.float32)
        g=net.gradients(loss(net.forward(x))[1])
        for ix,w in enumerate(net.theta):
            for i in range(w.size):
                before=w.flat[i]
                w.flat[i]=before+.001
                a=loss(net.forward(x))[0]
                w.flat[i]=before-.001
                b=loss(net.forward(x))[0]
                w.flat[i]=before
                self.assertAlmostEqual(g[ix].flat[i],(a-b)/.002,delta=.003)

    def test_tiny_fit(self):
        net=Net([6,48,3],13)
        rng=np.random.default_rng(57)
        x=rng.normal(size=(24,6)).astype(np.float32)
        y=rng.integers(3,size=24)
        for _ in range(180):
            _,grad=wdl_objective(net.forward(x),y,None)
            net.update(grad,.02)
        self.assertTrue((net.forward(x).argmax(axis=1)==y).all())


if __name__=="__main__":
    unittest.main()
