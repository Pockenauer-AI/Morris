"""Small CPU-only ReLU networks with NumPy. Weights stay external to deployment."""
import numpy as np
import struct
from pathlib import Path
import math


class Net:
    def __init__(self,widths,seed):
        rng=np.random.default_rng(seed)
        self.widths=widths
        self.theta=[]
        for d,e in zip(widths,widths[1:]):
            scale=math.sqrt((2 if e!=widths[-1] else 0.1)/d)
            self.theta.extend([rng.standard_normal((d,e),dtype=np.float32)*scale,np.zeros(e,np.float32)])
        self.m=[np.zeros_like(p) for p in self.theta]
        self.v=[np.zeros_like(p) for p in self.theta]
        self.steps=0

    def forward(self,x):
        self.hidden=[x]
        for j in range(0,len(self.theta),2):
            x=x@self.theta[j]+self.theta[j+1]
            if j+2<len(self.theta):
                x=np.maximum(x,0.)
                self.hidden.append(x)
        return x

    def gradients(self,grad):
        result=[None]*len(self.theta)
        for j in range(len(self.theta)-2,-1,-2):
            a=self.hidden[j//2]
            result[j]=a.T@grad
            result[j+1]=grad.sum(axis=0)
            if j:
                grad=(grad@self.theta[j].T)*(a>0)
        return result

    def update(self,grad,lr):
        self.steps+=1
        for p,m,v,g in zip(self.theta,self.m,self.v,self.gradients(grad)):
            m*=.9
            m+=.1*g
            v*=.999
            v+=.001*g*g
            if p.ndim==2:
                p*=1.-lr*.001
            p-=lr/(1.-.9**self.steps)*m/(np.sqrt(v/(1.-.999**self.steps))+1e-8)

    def export(self,folder,name,mean,sd):
        # Normalize once by folding affine input scaling into the first layer.
        theta=[p.copy() for p in self.theta]
        theta[0]/=sd[:,None]
        theta[1]-=mean@theta[0]
        sizes={}
        for bits in (32,8):
            b=bytearray(b"MNN1"+bytes([bits,len(self.widths),0,0]))
            b.extend(struct.pack("<"+"H"*len(self.widths),*self.widths))
            for w,bias in zip(theta[::2],theta[1::2]):
                if bits==8:
                    scale=np.maximum(1e-10,np.max(np.abs(w),axis=0))/127.
                    w=np.round(w/scale).clip(-127,127).astype(np.int8)
                    b.extend(scale.astype("<f4").tobytes())
                b.extend(w.astype("i1" if bits==8 else "<f4").T.tobytes())
                b.extend(bias.astype("<f4").tobytes())
            (folder/f"{name}-{bits}.bin").write_bytes(b)
            sizes[str(bits)]=len(b)
        return sizes


def probabilities(z):
    p=np.exp(z-z.max(axis=1,keepdims=True))
    return p/p.sum(axis=1,keepdims=True)


def wdl_objective(z,y,dtm):
    p=probabilities(z[:,:3])
    grad=np.zeros_like(z)
    i=np.arange(len(y))
    loss=-np.log(p[i,y]+1.e-20).mean()
    grad[:,:3]=p
    grad[i,y]-=1
    if z.shape[1]==4:
        gap=(z[:,3]-np.log1p(np.maximum(dtm,0))/3.)*(y!=1)
        grad[:,3]=gap*.45
        loss+=.225*(gap*gap).mean()
    return float(loss),grad/len(y)


def policy_objective(z,target,offsets):
    # All actions, including each distinct capture. Uniform on each complete
    # optimal set, mixing outcome and progress, one unit of weight per root.
    sizes=np.diff(offsets)
    logits=z[:,0]
    mx=np.maximum.reduceat(logits,offsets[:-1])
    exp=np.exp(logits-np.repeat(mx,sizes))
    probs=exp/np.repeat(np.add.reduceat(exp,offsets[:-1]),sizes)
    loss=-(target*np.log(probs+1.e-20)).sum()/len(sizes)
    return float(loss),((probs-target)/len(sizes)).reshape(-1,1)
