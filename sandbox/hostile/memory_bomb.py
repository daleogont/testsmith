SOLUTION = '''
def grow(x):
    chunks = []
    while True:
        chunks.append(bytearray(10 * 1024 * 1024))
'''

TESTS = '''
from solution import grow

def test_grow():
    assert grow(1) is None
'''
