from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class TokenSpan:
    term: str
    position: int
    start_char: int
    end_char: int


class AlphaNumericTokenizer:
    def tokenize_with_spans(self, text: str) -> list[TokenSpan]:
        spans: list[TokenSpan] = []
        buf: list[str] = []
        token_start = 0
        position = 0

        for idx, ch in enumerate(text):
            if ch.isalnum():
                if not buf:
                    token_start = idx
                buf.append(ch.lower())
            elif buf:
                spans.append(
                    TokenSpan(
                        term="".join(buf),
                        position=position,
                        start_char=token_start,
                        end_char=idx,
                    )
                )
                buf.clear()
                position += 1

        if buf:
            spans.append(
                TokenSpan(
                    term="".join(buf),
                    position=position,
                    start_char=token_start,
                    end_char=len(text),
                )
            )

        return spans

    def tokenize(self, text: str) -> list[str]:
        tokens: list[str] = []
        buf: list[str] = []

        for ch in text:
            if ch.isalnum():
                buf.append(ch.lower())
            elif buf:
                tokens.append("".join(buf))
                buf.clear()

        if buf:
            tokens.append("".join(buf))

        return tokens
