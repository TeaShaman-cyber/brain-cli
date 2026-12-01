"""Finite conditional replay model with synthetic logical versions."""
from itertools import product

def cases():
    return product(('closed','renamed'),('none','newer','conflict'),('blind','guarded'))

def transition(version,value,incoming,payload,mode):
    if mode=='blind':return incoming,payload,'applied'
    if mode!='guarded':raise ValueError(mode)
    if incoming<version:return version,value,'superseded'
    if incoming==version:
        return version,value,'already_current' if value==payload else 'conflict'
    return incoming,payload,'applied'

def expected(phase,intervening,mode):
    v,s=(0,'seed') if phase=='closed' else (1,'old')
    if intervening=='newer':v,s=2,'newer'
    if intervening=='conflict':v,s=1,'other'
    return transition(v,s,1,'old',mode)
