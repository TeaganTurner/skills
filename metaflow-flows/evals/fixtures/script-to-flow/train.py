"""Toy training script: fit y = slope * x + intercept with least squares."""
import random


def load_data(n=200, seed=0):
    rng = random.Random(seed)
    xs = [rng.uniform(0, 10) for _ in range(n)]
    ys = [2.0 * x + 1.0 + rng.gauss(0, 0.5) for x in xs]
    return xs, ys


def clean(xs, ys):
    pairs = [(x, y) for x, y in zip(xs, ys) if abs(y - (2 * x + 1)) < 3]
    return [p[0] for p in pairs], [p[1] for p in pairs]


def fit(xs, ys):
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    slope = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sum((x - mx) ** 2 for x in xs)
    return slope, my - slope * mx


if __name__ == "__main__":
    xs, ys = load_data()
    xs, ys = clean(xs, ys)
    slope, intercept = fit(xs, ys)
    print(f"slope={slope:.3f} intercept={intercept:.3f}")
