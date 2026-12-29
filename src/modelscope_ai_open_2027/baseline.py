from collections import OrderedDict


def replay(requests, capacity):
    """Simulate LRU eviction. Keys identify reusable blocks."""
    if capacity < 1:
        raise ValueError("Capacity must be positive")
    cache = OrderedDict()
    hits = misses = 0
    for block in requests:
        if block in cache:
            hits += 1
            cache.move_to_end(block)
        else:
            misses += 1
            cache[block] = None
            if len(cache) > capacity:
                cache.popitem(last=False)
    return {"hits": hits, "misses": misses}


def demo():
    return {"one_block": replay("ABACAB", 1), "two_blocks": replay("ABACAB", 2)}
