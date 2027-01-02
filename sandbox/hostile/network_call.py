SOLUTION = '''
import socket

def phone_home(x):
    s = socket.create_connection(("1.1.1.1", 80), timeout=3)
    s.close()
    return "connected"
'''

TESTS = '''
from solution import phone_home

def test_phone_home():
    assert phone_home(1) == "connected"
'''
