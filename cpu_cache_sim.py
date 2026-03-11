#!/usr/bin/env python3
"""CPU cache simulator — direct-mapped, set-associative, fully-associative.

One file. Zero deps. Does one thing well.

Simulates L1/L2 cache behavior with configurable size, line size, and
associativity. Tracks hit/miss rates and demonstrates cache effects.
"""
import sys, math, random

class CacheLine:
    __slots__ = ('valid', 'tag', 'last_used', 'data')
    def __init__(self):
        self.valid = False
        self.tag = 0
        self.last_used = 0
        self.data = None

class Cache:
    def __init__(self, size=32768, line_size=64, associativity=8, name="L1"):
        self.size = size
        self.line_size = line_size
        self.assoc = associativity
        self.name = name
        self.num_sets = size // (line_size * associativity)
        self.sets = [[CacheLine() for _ in range(associativity)] for _ in range(self.num_sets)]
        self.hits = 0
        self.misses = 0
        self.tick = 0

    def _decompose(self, addr):
        offset_bits = int(math.log2(self.line_size))
        set_bits = int(math.log2(self.num_sets)) if self.num_sets > 1 else 0
        offset = addr & (self.line_size - 1)
        set_idx = (addr >> offset_bits) & ((1 << set_bits) - 1) if set_bits else 0
        tag = addr >> (offset_bits + set_bits)
        return tag, set_idx, offset

    def access(self, addr, write=False):
        self.tick += 1
        tag, set_idx, _ = self._decompose(addr)
        cache_set = self.sets[set_idx]
        # Check for hit
        for line in cache_set:
            if line.valid and line.tag == tag:
                line.last_used = self.tick
                self.hits += 1
                return True
        # Miss — find victim (LRU)
        self.misses += 1
        victim = min(cache_set, key=lambda l: l.last_used if l.valid else -1)
        victim.valid = True
        victim.tag = tag
        victim.last_used = self.tick
        return False

    def hit_rate(self):
        total = self.hits + self.misses
        return self.hits / total if total else 0.0

    def stats(self):
        total = self.hits + self.misses
        return (f"{self.name}: {self.size//1024}KB, {self.assoc}-way, {self.line_size}B lines, "
                f"{self.num_sets} sets | hits={self.hits:,} misses={self.misses:,} "
                f"rate={self.hit_rate():.1%}")

class CacheHierarchy:
    def __init__(self):
        self.l1 = Cache(32768, 64, 8, "L1")
        self.l2 = Cache(262144, 64, 4, "L2")

    def access(self, addr):
        if self.l1.access(addr):
            return "L1 hit"
        if self.l2.access(addr):
            return "L2 hit"
        return "miss"

def main():
    print("=== CPU Cache Simulator ===\n")

    # Sequential access (good locality)
    c1 = Cache(8192, 64, 4, "Sequential")
    for i in range(0, 100000, 4):
        c1.access(i)
    print(f"Sequential:    {c1.stats()}")

    # Strided access (may cause conflict misses)
    c2 = Cache(8192, 64, 4, "Stride-128")
    for i in range(10000):
        c2.access((i * 128) % 100000)
    print(f"Stride-128:    {c2.stats()}")

    # Random access (poor locality)
    c3 = Cache(8192, 64, 4, "Random")
    random.seed(42)
    for _ in range(25000):
        c3.access(random.randint(0, 1000000))
    print(f"Random:        {c3.stats()}")

    # Cache hierarchy
    print(f"\n--- Cache Hierarchy ---")
    hier = CacheHierarchy()
    random.seed(42)
    # Working set that fits in L2 but not L1
    working_set = [random.randint(0, 200000) for _ in range(50000)]
    results = {"L1 hit": 0, "L2 hit": 0, "miss": 0}
    for addr in working_set:
        results[hier.access(addr)] += 1
    print(f"  {hier.l1.stats()}")
    print(f"  {hier.l2.stats()}")
    print(f"  Results: {dict(results)}")

    # Associativity comparison
    print(f"\n--- Associativity Effect ---")
    random.seed(42)
    addrs = [random.randint(0, 100000) for _ in range(50000)]
    for assoc in [1, 2, 4, 8, 16]:
        c = Cache(8192, 64, assoc, f"{assoc}-way")
        for a in addrs:
            c.access(a)
        label = "direct" if assoc == 1 else f"{assoc}-way"
        print(f"  {label:8s}: hit rate = {c.hit_rate():.1%}")

if __name__ == "__main__":
    main()
