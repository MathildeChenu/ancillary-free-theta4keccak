from base64 import urlsafe_b64encode
from binascii import hexlify
from functools import partial
import numpy as np
import random
from random import randint, choice

def uint64_list_to_bit_list(l):
    """
    Convert a list of 25 numpy.uint64 values into a list of 1600 booleans.

    Layout (n = len(l), here 25, so each value yields n_bits = 64 booleans):
      b[0]        = bit 0 of l[0]        (least significant bit)
      b[1]        = bit 0 of l[1]
      ...
      b[n-1]      = bit 0 of l[n-1]
      b[n]        = bit 1 of l[0]        (second least significant bit)
      b[n+1]      = bit 1 of l[1]
      ...
      b[64*n - 1] = bit 63 of l[n-1]     (most significant bit)
    """
    n = len(l)
    n_bits = 64
    b = [False] * (n * n_bits)
    for i in range(n):
        x = int(l[i])          # cast to Python int: avoids uint64 shift quirks
        for j in range(n_bits):
            b[j * n + i] = bool((x >> j) & 1)
    return b

def bit_list_to_uint64_list(b):
    """
    Convert a list of 1600 booleans back into a list of 25 numpy.uint64 values.

    Inverse of uint64_list_to_bit_list (n = len(b) // 64, here 25):
      bit j of l[i] is stored at b[j * n + i], for i in [0, n) and j in [0, 64).
    """
    n_bits = 64
    n = len(b) // n_bits                       # number of packed values (25)
    if len(b) != n * n_bits:
        raise ValueError("bit list length must be a multiple of 64")

    l = [None] * n
    for i in range(n):
        x = 0                                  # accumulate in a Python int
        for j in range(n_bits):
            if b[j * n + i]:
                x |= (1 << j)
        l[i] = np.uint64(x)                    # cast to numpy.uint64 at the end
    return l

def rol(x, s):
  """Rotate x left by s."""
  return ((np.uint64(x) << np.uint64(s)) ^ (np.uint64(x) >> np.uint64(64 - s)))


class Keccak(object):
    """The Keccak-F[1600] permutation."""
    def __init__(self, state=None):
        if state is None:
            self.state = np.zeros(25, dtype=np.uint64)
        else:
            if len(state) != 25:
                raise ValueError("state must contain exactly 25 lanes")
            # & 0xFFFF... keeps values in [0, 2**64) (matters for NumPy >= 2,
            # which raises an OverflowError for out-of-range Python ints)
            self.state = np.array(
                [int(v) & 0xFFFFFFFFFFFFFFFF for v in state],
                dtype=np.uint64
            )
            
    def Theta_classic(self):
        state = self.state
        bc = np.zeros(5, dtype=np.uint64)
        # Parity
        for x in range(5):
            bc[x] = 0
            for y in range(0, 25, 5):
                bc[x] ^= state[x + y]
        for x in range(5):
            t = bc[(x + 4) % 5] ^ rol(bc[(x + 1) % 5], 1)
            for y in range(0, 25, 5):
                state[y + x] ^= t
        self.state = state
        
    def __repr__(self):
        state = self.state
        lines = []
        for x in range(0, 25, 5):
            lines.append(' '.join('{:016x}'.format(state[x + y]).replace('0', '-') for y in range(5)))
        return '\n'.join(lines)
