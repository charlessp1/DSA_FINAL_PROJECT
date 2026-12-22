from __future__ import annotations

from search_engine.services.dsa.hash_table import CustomHashMap
from search_engine.services.dsa.heap import BinaryHeap


class TrieNode:
    __slots__ = ("children", "word", "frequency", "subtree_max_freq")

    def __init__(self) -> None:
        self.children: CustomHashMap[str, TrieNode] | None = None
        self.word: str | None = None
        self.frequency: int = 0
        self.subtree_max_freq: int = 0


class PrefixTrie:
    def __init__(self) -> None:
        self._root = TrieNode()
        self._word_count = 0
        self._node_count = 1

    @property
    def word_count(self) -> int:
        return self._word_count

    @property
    def node_count(self) -> int:
        return self._node_count

    def __len__(self) -> int:
        return self._word_count

    def __contains__(self, word: str) -> bool:
        return self.exact_frequency(word) > 0

    def insert(self, word: str, count: int = 1) -> None:
        if not word or count <= 0:
            return
        normalized = word.lower()
        node = self._root
        path: list[TrieNode] = [node]

        for ch in normalized:
            if node.children is None:
                node.children = CustomHashMap(initial_capacity=5)
            nxt = node.children.get(ch)
            if nxt is None:
                nxt = TrieNode()
                node.children[ch] = nxt
                self._node_count += 1
            node = nxt
            path.append(node)

        if node.word is None:
            node.word = normalized
            self._word_count += 1
        node.frequency += count

        term_freq = node.frequency
        for ancestor in path:
            if term_freq > ancestor.subtree_max_freq:
                ancestor.subtree_max_freq = term_freq

    def exact_frequency(self, word: str) -> int:
        if not word:
            return 0
        node = self._find_node(word.lower())
        if node is None or node.word is None:
            return 0
        return node.frequency

    def has_prefix(self, prefix: str) -> bool:
        if not prefix:
            return self._word_count > 0
        return self._find_node(prefix.lower()) is not None

    def _find_node(self, prefix: str) -> TrieNode | None:
        node = self._root
        for ch in prefix:
            if node.children is None:
                return None
            nxt = node.children.get(ch)
            if nxt is None:
                return None
            node = nxt
        return node

    def suggest(self, prefix: str, limit: int = 8) -> list[tuple[str, int]]:
        if limit <= 0:
            return []
        normalized = prefix.strip().lower()
        if not normalized:
            return []

        start_node = self._find_node(normalized)
        if start_node is None:
            return []

        # Best-first search prioritized by subtree_max_freq using a min-heap on
        # (-subtree_max_freq, seq), keeping only the best `limit` words in a
        # bounded max-heap keyed by (-frequency, word).
        seq = 0
        frontier: BinaryHeap[tuple[int, TrieNode]] = BinaryHeap(
            items=[(seq, start_node)],
            key=lambda pair: (-pair[1].subtree_max_freq, pair[0]),
        )
        top_k: BinaryHeap[tuple[str, int]] = BinaryHeap(
            key=lambda item: (-item[1], item[0]),
            max_heap=True,
        )

        while frontier:
            _, curr = frontier.pop()
            if len(top_k) == limit and curr.subtree_max_freq < -top_k.peek_key()[0]:
                break

            if curr.word is not None:
                candidate = (curr.word, curr.frequency)
                if len(top_k) < limit:
                    top_k.push(candidate)
                elif (-curr.frequency, curr.word) < top_k.peek_key():
                    top_k.replace_root(candidate)

            if curr.children is not None:
                worst_freq = -top_k.peek_key()[0] if len(top_k) == limit else -1
                for _, child in curr.children.items():
                    if len(top_k) < limit or child.subtree_max_freq >= worst_freq:
                        seq += 1
                        frontier.push((seq, child))

        ordered: list[tuple[str, int]] = []
        while top_k:
            ordered.append(top_k.pop())
        ordered.reverse()
        return ordered
