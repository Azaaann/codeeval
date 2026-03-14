def cohens_kappa(annotations_by_pr: dict[str, list[int]]) -> float | None:
    agree = 0
    total = 0
    count_0 = 0
    count_1 = 0

    for _, choices in annotations_by_pr.items():
        if len(choices) < 2:
            continue
        a, b = choices[0], choices[1]
        total += 1
        if a == b:
            agree += 1
        count_0 += (1 if a == 0 else 0) + (1 if b == 0 else 0)
        count_1 += (1 if a == 1 else 0) + (1 if b == 1 else 0)

    if total == 0:
        return None

    total_ratings = total * 2
    p0 = count_0 / total_ratings
    p1 = count_1 / total_ratings

    po = agree / total
    pe = p0 * p0 + p1 * p1

    if pe == 1.0:
        return 1.0

    return (po - pe) / (1 - pe)
