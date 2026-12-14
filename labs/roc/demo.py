"""ROC AUC and recall under a false positive budget, no tied scores."""
from fractions import Fraction


def ranked_labels(*blocks):
    """Each (label, count) block comes after all higher-scoring examples."""
    return [label for label, count in blocks for _ in range(count)]


models = {
    "A": ranked_labels((0, 10), (1, 20), (0, 40), (1, 80), (0, 950)),
    "B": ranked_labels((0, 10), (1, 50), (0, 190), (1, 50), (0, 800)),
}


def evaluate(labels, max_fpr):
    """Accumulate correct positive-negative pairs while sweeping thresholds."""
    pos = sum(labels)
    neg = len(labels) - pos
    if not pos or not neg or not 0 <= max_fpr <= 1:
        raise ValueError("Need both classes and an FPR in [0, 1]")
    budget = int(max_fpr * neg)
    tp = fp = pairs = best_tp = 0
    for label in labels:
        if label == 1:
            tp += 1
        else:
            pairs += tp
            fp += 1
        if fp <= budget:
            best_tp = tp
    return Fraction(pairs, pos * neg), Fraction(best_tp, pos)


if __name__ == "__main__":
    print("model    AUC     recall@1%    recall@5%")
    for name, ranking in models.items():
        auc, tight = evaluate(ranking, Fraction(1, 100))
        _, loose = evaluate(ranking, Fraction(5, 100))
        print(f"{name:>3}     {float(auc):.3f}      {float(tight):>4.0%}         {float(loose):>4.0%}")
