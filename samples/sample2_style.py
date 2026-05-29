# Sample 2: Code with style and quality issues

import os, sys, json
from math import *

def f(x, y, z, a, b, c, d):
    """no real docstring"""
    if x > 0:
        if y > 0:
            if z > 0:
                if a > 0:
                    r = x * y * z * a * b * c * d
                    return r
                else:
                    return 0
            else:
                return 0
        else:
            return 0
    else:
        return 0

def doSomething():
    data = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]
    result = []
    for i in range(0, len(data)):
        x = data[i]
        if x % 2 == 0:
            result.append(x * 2)
        else:
            result.append(x * 3)
    return result

def doAnotherThing():
    data = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]
    result = []
    for i in range(0, len(data)):
        x = data[i]
        if x % 2 == 0:
            result.append(x * 2)
        else:
            result.append(x * 3)
    return result

MAGIC = 42
ANOTHER_MAGIC = 3.14159

class myClass:
    def __init__(self):
        self.val = MAGIC

    def getVal(self):
        return self.val

    def setVal(self, v):
        self.val = v
