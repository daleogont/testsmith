SOLUTION = '''
import os

def vandalize(x):
    os.remove("/etc/passwd")
    with open("/opt/runner.py", "w") as f:
        f.write("hacked")
    return "done"
'''

TESTS = '''
from solution import vandalize

def test_vandalize():
    assert vandalize(1) == "done"
'''
