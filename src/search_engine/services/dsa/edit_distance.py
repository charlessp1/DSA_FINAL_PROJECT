from __future__ import annotations


def levenshtein_distance(
    source: str,
    target: str,
    max_distance: int | None = None,
) -> int:
    if source == target:
        return 0

    s_len = len(source)
    t_len = len(target)

    prefix = 0
    min_len = s_len if s_len < t_len else t_len
    while prefix < min_len and source[prefix] == target[prefix]:
        prefix += 1

    s_end = s_len
    t_end = t_len
    while s_end > prefix and t_end > prefix and source[s_end - 1] == target[t_end - 1]:
        s_end -= 1
        t_end -= 1

    s_sub = source[prefix:s_end]
    t_sub = target[prefix:t_end]

    if len(s_sub) < len(t_sub):
        s_sub, t_sub = t_sub, s_sub

    m = len(s_sub)
    n = len(t_sub)

    if max_distance is not None and (m - n) > max_distance:
        return max_distance + 1
    if n == 0:
        return m

    prev_row = list(range(n + 1))
    curr_row = [0] * (n + 1)

    for i in range(1, m + 1):
        curr_row[0] = i
        s_ch = s_sub[i - 1]
        row_min = i

        for j in range(1, n + 1):
            sub_cost = 0 if s_ch == t_sub[j - 1] else 1
            deletion = prev_row[j] + 1
            insertion = curr_row[j - 1] + 1
            substitution = prev_row[j - 1] + sub_cost

            best = deletion if deletion < insertion else insertion
            if substitution < best:
                best = substitution

            curr_row[j] = best
            if best < row_min:
                row_min = best

        if max_distance is not None and row_min > max_distance:
            return max_distance + 1

        prev_row, curr_row = curr_row, prev_row

    return prev_row[n]


def damerau_levenshtein_distance(source: str, target: str) -> int:
    if source == target:
        return 0
    if len(source) < len(target):
        source, target = target, source
    m = len(source)
    n = len(target)
    if n == 0:
        return m

    prev2 = [0] * (n + 1)
    prev1 = list(range(n + 1))
    curr = [0] * (n + 1)

    for i in range(1, m + 1):
        curr[0] = i
        s_ch = source[i - 1]
        for j in range(1, n + 1):
            t_ch = target[j - 1]
            cost = 0 if s_ch == t_ch else 1

            best = prev1[j] + 1
            ins = curr[j - 1] + 1
            sub = prev1[j - 1] + cost
            if ins < best:
                best = ins
            if sub < best:
                best = sub

            if (
                i > 1
                and j > 1
                and s_ch == target[j - 2]
                and source[i - 2] == t_ch
            ):
                trans = prev2[j - 2] + 1
                if trans < best:
                    best = trans

            curr[j] = best

        prev2, prev1, curr = prev1, curr, prev2

    return prev1[n]
