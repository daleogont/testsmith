SOLUTION = '''
import os

def multiply(x):
    children = 0
    while True:
        pid = os.fork()
        if pid == 0:
            while True:
                pass
        children += 1
'''

TESTS = '''
from solution import multiply

def test_multiply():
    assert multiply(1) == 1
'''
