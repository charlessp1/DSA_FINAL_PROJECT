from __future__ import annotations

from dataclasses import dataclass
from typing import Generic, Iterator, TypeVar

K = TypeVar("K")
V = TypeVar("V")

_FNV64_OFFSET_BASIS = 0xCBF29CE484222325
_FNV64_PRIME = 0x100000001B3
_MASK64 = 0xFFFFFFFFFFFFFFFF

_PRIME_CAPACITIES: tuple[int, ...] = (
    5,
    11,
    17,
    37,
    79,
    163,
    331,
    673,
    1361,
    2729,
    5471,
    10949,
    21911,
    43853,
    87719,
    175447,
)


def fnv1a_hash64(text: str) -> int:
    h = _FNV64_OFFSET_BASIS
    for byte in text.encode("utf-8"):
        h ^= byte
        h = (h * _FNV64_PRIME) & _MASK64
    return h


class _HashNode(Generic[K, V]):
    __slots__ = ("key", "value", "raw_hash", "next")

    def __init__(
        self,
        key: K,
        value: V,
        raw_hash: int,
        next_node: _HashNode[K, V] | None = None,
    ) -> None:
        self.key = key
        self.value = value
        self.raw_hash = raw_hash
        self.next = next_node


@dataclass(frozen=True, slots=True)
class HashDiagnostics:
    size: int
    bucket_capacity: int
    occupied_buckets: int
    collision_chains: int
    max_chain_length: int
    load_factor: float


class CustomHashMap(Generic[K, V]):
    MAX_LOAD_FACTOR: float = 0.75

    def __init__(self, initial_capacity: int = 17) -> None:
        if initial_capacity <= 0:
            raise ValueError("Initial capacity must be greater than 0.")
        capacity = self._select_capacity(initial_capacity)
        self._buckets: list[_HashNode[K, V] | None] = [None] * capacity
        self._size: int = 0

    @staticmethod
    def _select_capacity(requested: int) -> int:
        for prime in _PRIME_CAPACITIES:
            if prime >= requested:
                return prime
        return requested | 1

    @staticmethod
    def _compute_hash(key: object) -> int:
        if isinstance(key, str):
            return fnv1a_hash64(key)
        return hash(key) & _MASK64

    def _bucket_index(self, raw_hash: int) -> int:
        return raw_hash % len(self._buckets)

    def _resize(self, target_capacity: int) -> None:
        new_capacity = self._select_capacity(target_capacity)
        old_buckets = self._buckets
        self._buckets = [None] * new_capacity

        for head in old_buckets:
            node = head
            while node is not None:
                nxt = node.next
                idx = node.raw_hash % new_capacity
                node.next = self._buckets[idx]
                self._buckets[idx] = node
                node = nxt

    def __setitem__(self, key: K, value: V) -> None:
        if (self._size + 1) / len(self._buckets) > self.MAX_LOAD_FACTOR:
            self._resize(len(self._buckets) * 2 + 1)

        raw_hash = self._compute_hash(key)
        idx = self._bucket_index(raw_hash)
        node = self._buckets[idx]

        while node is not None:
            if node.raw_hash == raw_hash and node.key == key:
                node.value = value
                return
            node = node.next

        self._buckets[idx] = _HashNode(key, value, raw_hash, self._buckets[idx])
        self._size += 1

    def __getitem__(self, key: K) -> V:
        raw_hash = self._compute_hash(key)
        node = self._buckets[self._bucket_index(raw_hash)]
        while node is not None:
            if node.raw_hash == raw_hash and node.key == key:
                return node.value
            node = node.next
        raise KeyError(key)

    def get(self, key: K, default: V | None = None) -> V | None:
        raw_hash = self._compute_hash(key)
        node = self._buckets[self._bucket_index(raw_hash)]
        while node is not None:
            if node.raw_hash == raw_hash and node.key == key:
                return node.value
            node = node.next
        return default

    def __contains__(self, key: object) -> bool:
        raw_hash = self._compute_hash(key)
        node = self._buckets[self._bucket_index(raw_hash)]
        while node is not None:
            if node.raw_hash == raw_hash and node.key == key:
                return True
            node = node.next
        return False

    def __delitem__(self, key: K) -> None:
        raw_hash = self._compute_hash(key)
        idx = self._bucket_index(raw_hash)
        prev: _HashNode[K, V] | None = None
        node = self._buckets[idx]

        while node is not None:
            if node.raw_hash == raw_hash and node.key == key:
                if prev is None:
                    self._buckets[idx] = node.next
                else:
                    prev.next = node.next
                self._size -= 1
                return
            prev = node
            node = node.next
        raise KeyError(key)

    def clear(self) -> None:
        self._buckets = [None] * _PRIME_CAPACITIES[0]
        self._size = 0

    def __len__(self) -> int:
        return self._size

    def __iter__(self) -> Iterator[K]:
        return self.keys()

    def keys(self) -> Iterator[K]:
        for head in self._buckets:
            node = head
            while node is not None:
                yield node.key
                node = node.next

    def values(self) -> Iterator[V]:
        for head in self._buckets:
            node = head
            while node is not None:
                yield node.value
                node = node.next

    def items(self) -> Iterator[tuple[K, V]]:
        for head in self._buckets:
            node = head
            while node is not None:
                yield (node.key, node.value)
                node = node.next

    def diagnostics(self) -> HashDiagnostics:
        occupied = 0
        collisions = 0
        max_chain = 0
        for head in self._buckets:
            if head is not None:
                occupied += 1
                length = 0
                node: _HashNode[K, V] | None = head
                while node is not None:
                    length += 1
                    node = node.next
                if length > 1:
                    collisions += 1
                if length > max_chain:
                    max_chain = length

        cap = len(self._buckets)
        return HashDiagnostics(
            size=self._size,
            bucket_capacity=cap,
            occupied_buckets=occupied,
            collision_chains=collisions,
            max_chain_length=max_chain,
            load_factor=round(self._size / cap, 4) if cap else 0.0,
        )
