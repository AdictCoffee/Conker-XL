"""Four manually verified retail checks and their dependency order."""
import struct,functools,operator
GUARDS=[
    {'name':'Graphics task integrity','start':0x1ddc20,'end':0x1de7d4,
     'constant':0x1e7f38,'operation':'sum','original':0xbfc924e3},
    {'name':'Code page table integrity','start':0xa11c4,'end':0xa1da0,
     'constant':0x193d18,'operation':'xor','original':0xa3c35d52},
    {'name':'Page checker integrity','start':0x193ca0,'end':0x1942b0,
     'constant':0xca258,'operation':'not_xor','original':0x79844c6b},
    {'name':'Graphics checker integrity','start':0x1e7ef8,'end':0x1e7f60,
     'constant':0xb9f24,'operation':'not_sum','original':0x3843095e},
]
def reduce_words(span,operation):
    words=struct.unpack('>'+str(len(span)//4)+'I',span)
    if operation.startswith('not_'): words=[(~w)&0xffffffff for w in words]
    return (sum(words) if operation.endswith('sum') else functools.reduce(operator.xor,words,0))&0xffffffff
