"""Optional MLX recurrent residual bridge; not wired into a base-model forward pass."""
try:
    import mlx.core as mx
    import mlx.nn as nn
except ImportError:
    mx=None; nn=None

def mlx_available(): return mx is not None and nn is not None

if nn is not None:
    class ContinuumRecurrentBlock(nn.Module):
        def __init__(self,hidden_size,state_size=None,recurrence_steps=2):
            super().__init__()
            if type(hidden_size) is not int or hidden_size<1: raise ValueError("Invalid hidden_size")
            self.hidden_size=hidden_size; self.state_size=state_size or hidden_size; self.recurrence_steps=recurrence_steps
            if type(self.state_size) is not int or self.state_size<1 or type(recurrence_steps) is not int or not 1<=recurrence_steps<=8: raise ValueError("Invalid recurrent dimensions")
            self.input_projection=nn.Linear(hidden_size,self.state_size,bias=False)
            self.state_projection=nn.Linear(self.state_size,self.state_size,bias=False)
            self.gate_projection=nn.Linear(hidden_size+self.state_size,self.state_size)
            self.output_projection=nn.Linear(self.state_size,hidden_size,bias=False)
            self.output_projection.weight=mx.zeros_like(self.output_projection.weight)
        def __call__(self,hidden,state=None):
            if hidden.shape[-1]!=self.hidden_size: raise ValueError("Hidden width does not match configuration")
            if state is None: state=mx.zeros((*hidden.shape[:-1],self.state_size),dtype=hidden.dtype)
            for _ in range(self.recurrence_steps):
                candidate=mx.tanh(self.input_projection(hidden)+self.state_projection(state))
                gate=mx.sigmoid(self.gate_projection(mx.concatenate((hidden,state),axis=-1)))
                state=gate*candidate+(1.0-gate)*state
            return hidden+self.output_projection(state),state
else:
    class ContinuumRecurrentBlock:
        def __init__(self,*args,**kwargs): raise RuntimeError("ContinuumRecurrentBlock requires MLX on Apple Silicon.")
