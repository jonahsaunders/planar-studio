"""Host fixture only. Never touches a device."""
from main import hold
class Pin:
    IN='input'
    PULL_DOWN='down'
    def __init__(self,n,mode,pull):
        self.n=n
        assert mode=='input' and pull=='down'
assert [p.n for p in hold(Pin)]==[2,3,4,5,16]
print('Five inhibited inputs in host mock. Power-up state untested.')
