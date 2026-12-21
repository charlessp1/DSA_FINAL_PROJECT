from __future__ import annotations

from typing import Any, Callable, Generic, Iterable, TypeVar

T = TypeVar("T")


class BinaryHeap(Generic[T]):
    def __init__(
        self,
        items: Iterable[T] | None = None,
        key: Callable[[T], Any] | None = None,
        max_heap: bool = False,
    ) -> None:
        self._key: Callable[[T], Any] = key if key is not None else (lambda x: x)
        self._max_heap = max_heap
        self._data: list[T] = []
        self._keys: list[Any] = []

        if items is not None:
            for item in items:
                self._data.append(item)
                self._keys.append(self._key(item))
            if len(self._data) > 1:
                self._heapify()

    def _higher_priority(self, idx_a: int, idx_b: int) -> bool:
        if self._max_heap:
            return bool(self._keys[idx_a] > self._keys[idx_b])
        return bool(self._keys[idx_a] < self._keys[idx_b])

    def _swap(self, i: int, j: int) -> None:
        self._data[i], self._data[j] = self._data[j], self._data[i]
        self._keys[i], self._keys[j] = self._keys[j], self._keys[i]

    def _sift_up(self, index: int) -> None:
        curr = index
        while curr > 0:
            parent = (curr - 1) >> 1
            if self._higher_priority(curr, parent):
                self._swap(curr, parent)
                curr = parent
            else:
                break

    def _sift_down(self, index: int) -> None:
        n = len(self._data)
        curr = index
        while True:
            left = (curr << 1) + 1
            right = left + 1
            best = curr

            if left < n and self._higher_priority(left, best):
                best = left
            if right < n and self._higher_priority(right, best):
                best = right

            if best == curr:
                break
            self._swap(curr, best)
            curr = best

    def _heapify(self) -> None:
        last_internal = (len(self._data) >> 1) - 1
        for idx in range(last_internal, -1, -1):
            self._sift_down(idx)

    def push(self, item: T) -> None:
        self._data.append(item)
        self._keys.append(self._key(item))
        self._sift_up(len(self._data) - 1)

    def pop(self) -> T:
        if not self._data:
            raise IndexError("Cannot pop from an empty BinaryHeap.")
        top = self._data[0]
        last_item = self._data.pop()
        last_key = self._keys.pop()
        if self._data:
            self._data[0] = last_item
            self._keys[0] = last_key
            self._sift_down(0)
        return top

    def peek(self) -> T:
        if not self._data:
            raise IndexError("Cannot peek an empty BinaryHeap.")
        return self._data[0]

    def peek_key(self) -> Any:
        if not self._keys:
            raise IndexError("Cannot peek key of an empty BinaryHeap.")
        return self._keys[0]

    def replace_root(self, item: T) -> T:
        if not self._data:
            raise IndexError("Cannot replace root of an empty BinaryHeap.")
        evicted = self._data[0]
        self._data[0] = item
        self._keys[0] = self._key(item)
        self._sift_down(0)
        return evicted

    def __len__(self) -> int:
        return len(self._data)

    def __bool__(self) -> bool:
        return bool(self._data)

    @classmethod
    def top_k_smallest(
        cls,
        items: Iterable[T],
        k: int,
        key: Callable[[T], Any] | None = None,
    ) -> list[T]:
        if k <= 0:
            return []
        proj: Callable[[T], Any] = key if key is not None else (lambda x: x)
        heap = cls(key=proj, max_heap=True)

        for item in items:
            if len(heap) < k:
                heap.push(item)
            else:
                item_key = proj(item)
                if item_key < heap.peek_key():
                    heap.replace_root(item)

        ordered: list[T] = []
        while heap:
            ordered.append(heap.pop())
        ordered.reverse()
        return ordered
