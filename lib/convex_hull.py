from typing import List, Tuple
from .voronoi import Point

EPSILON = 1e-7


def cross_product(o: Point, a: Point, b: Point) -> float:
    return (a.x - o.x) * (b.y - o.y) - (a.y - o.y) * (b.x - o.x)


def compute_convex_hull(points: List[Point], already_sorted: bool = False) -> List[Point]:
    if already_sorted:
        sorted_pts = points
        if len(sorted_pts) <= 2:
            return list(sorted_pts)
    else:
        seen = set()
        unique_points = []
        for p in points:
            key = (round(p.x, 6), round(p.y, 6))
            if key not in seen:
                seen.add(key)
                unique_points.append(p)

        n = len(unique_points)
        if n <= 2:
            return sorted(unique_points)

        sorted_pts = sorted(unique_points, key=lambda p: (p.x, p.y))

    lower = []
    for p in sorted_pts:
        while len(lower) >= 2 and cross_product(lower[-2], lower[-1], p) <= EPSILON:
            lower.pop()
        lower.append(p)

    upper = []
    for p in reversed(sorted_pts):
        while len(upper) >= 2 and cross_product(upper[-2], upper[-1], p) <= EPSILON:
            upper.pop()
        upper.append(p)

    return lower[:-1] + upper[:-1]


def find_common_tangents(
    hull_left: List[Point],
    hull_right: List[Point]
) -> Tuple[Tuple[Point, Point], Tuple[Point, Point]]:
    n_l = len(hull_left)
    n_r = len(hull_right)

    if n_l == 1 and n_r == 1:
        return (hull_left[0], hull_right[0]), (hull_left[0], hull_right[0])

    idx_l = max(range(n_l), key=lambda i: (hull_left[i].x, hull_left[i].y))
    idx_r = min(range(n_r), key=lambda i: (hull_right[i].x, hull_right[i].y))

    up_l, up_r = idx_l, idx_r
    done = False
    while not done:
        done = True

        while True:
            next_l = (up_l + 1) % n_l
            if cross_product(hull_left[up_l], hull_right[up_r], hull_left[next_l]) > EPSILON:
                up_l = next_l
                done = False
            else:
                break

        while True:
            prev_r = (up_r - 1 + n_r) % n_r
            if cross_product(hull_left[up_l], hull_right[up_r], hull_right[prev_r]) > EPSILON:
                up_r = prev_r
                done = False
            else:
                break

    lower_tangent = (hull_left[up_l], hull_right[up_r])

    down_l, down_r = idx_l, idx_r
    done = False
    while not done:
        done = True

        while True:
            prev_l = (down_l - 1 + n_l) % n_l
            if cross_product(hull_left[down_l], hull_right[down_r], hull_left[prev_l]) < -EPSILON:
                down_l = prev_l
                done = False
            else:
                break

        while True:
            next_r = (down_r + 1) % n_r
            if cross_product(hull_left[down_l], hull_right[down_r], hull_right[next_r]) < -EPSILON:
                down_r = next_r
                done = False
            else:
                break

    upper_tangent = (hull_left[down_l], hull_right[down_r])

    return upper_tangent, lower_tangent
