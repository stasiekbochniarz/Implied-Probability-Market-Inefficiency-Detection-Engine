import numpy as np
from scipy.optimize import brentq
import math as m

def shins_method(odds: np.ndarray) -> np.ndarray:
    pis = [1 / odd for odd in odds]
    M = sum(pis)
    
    def f(z):
        return sum((2 * (pi**2) / M) / (z + m.sqrt(z**2 + 4 * (1 - z) * (pi**2) / M)) for pi in pis) - 1

    z = brentq(f, a = 0, b = 1)
    return np.array([(2 * (pi**2) / M) / (z + m.sqrt(z**2 + 4 * (1 - z) * (pi**2) / M)) for pi in pis])

def power_method(odds: np.ndarray) -> np.ndarray:
    pi = 1.0 / np.asarray(odds, dtype=float)
    if np.isclose(pi.sum(), 1.0):
        return pi
    k = brentq(lambda x: np.sum(pi ** x) - 1.0, a=1.0, b=100.0)
    return pi ** k

def multiplicative_method(odds: np.ndarray) -> np.ndarray:
    pi = 1.0 / np.asarray(odds, dtype=float)
    return pi / np.sum(pi)