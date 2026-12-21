from __future__ import annotations

from typing import Any, Callable, Iterable, TypeVar

T = TypeVar("T")


def merge_sort(
    items: Iterable[T],
    key: Callable[[T], Any] | None = None,
    reverse: bool = False,
) -> list[T]:
    arr = list(items)
    n = len(arr)
    if n <= 1:
        return arr

    proj: Callable[[T], Any] = key if key is not None else (lambda x: x)
    keys = [proj(item) for item in arr]

    aux_arr = list(arr)
    aux_keys = list(keys)

    width = 1
    while width < n:
        for left in range(0, n, width * 2):
            mid = min(left + width, n)
            right = min(left + width * 2, n)
            _merge_runs(arr, keys, aux_arr, aux_keys, left, mid, right, reverse)
        arr, aux_arr = aux_arr, arr
        keys, aux_keys = aux_keys, keys
        width *= 2

    return arr


def _merge_runs(
    src_arr: list[T],
    src_keys: list[Any],
    dst_arr: list[T],
    dst_keys: list[Any],
    left: int,
    mid: int,
    right: int,
    reverse: bool,
) -> None:
    i = left
    j = mid
    out = left

    while i < mid and j < right:
        take_left = (src_keys[i] >= src_keys[j]) if reverse else (src_keys[i] <= src_keys[j])
        if take_left:
            dst_arr[out] = src_arr[i]
            dst_keys[out] = src_keys[i]
            i += 1
        else:
            dst_arr[out] = src_arr[j]
            dst_keys[out] = src_keys[j]
            j += 1
        out += 1

    while i < mid:
        dst_arr[out] = src_arr[i]
        dst_keys[out] = src_keys[i]
        i += 1
        out += 1

    while j < right:
        dst_arr[out] = src_arr[j]
        dst_keys[out] = src_keys[j]
        j += 1
        out += 1
