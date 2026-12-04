"""
Unit tests for convex_hull.py
"""

import os
import sys
from typing import List, Tuple, Optional

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from lib.voronoi import Point
from lib.convex_hull import (
    compute_convex_hull,
    find_common_tangents,
    cross_product,
    EPSILON,
)


def test_convex_hull_basics():
    # 1. Square with an interior point
    pts = [
        Point(0, 0), Point(4, 0), Point(4, 4), Point(0, 4),
        Point(2, 2)  # Interior point
    ]
    hull = compute_convex_hull(pts)
    assert len(hull) == 4, f"Expected 4 hull vertices, got {len(hull)}"
    hull_tuples = [(p.x, p.y) for p in hull]
    assert (2, 2) not in hull_tuples, "Interior point should not be in hull"
    print("Test Square with interior point passed!")

    # 2. Triangle
    tri = [Point(100, 100), Point(300, 100), Point(200, 300)]
    hull_tri = compute_convex_hull(tri)
    assert len(hull_tri) == 3
    print("Test Triangle passed!")

    # 3. Collinear points
    collinear = [Point(0, 0), Point(1, 1), Point(2, 2), Point(3, 3)]
    hull_col = compute_convex_hull(collinear)
    assert len(hull_col) == 2
    assert hull_col[0] == Point(0, 0) and hull_col[1] == Point(3, 3)
    print("Test Collinear passed!")


def merge_convex_hulls(
    hull_left: List[Point],
    hull_right: List[Point],
    tangents: Optional[Tuple[Tuple[Point, Point], Tuple[Point, Point]]] = None
) -> List[Point]:
    """
    利用上下外公切線於 O(n) 合併兩個線性分離凸包（保留於測試檔對照驗證用）。
    """
    n_l = len(hull_left)
    n_r = len(hull_right)

    if n_l == 0:
        return list(hull_right)
    if n_r == 0:
        return list(hull_left)

    if tangents is None:
        (pa, pb), (pc, pd) = find_common_tangents(hull_left, hull_right)
    else:
        (pa, pb), (pc, pd) = tangents

    if n_l <= 2 and n_r <= 2:
        all_h = hull_left + hull_right
        p0 = all_h[0]
        p_far = max(all_h, key=lambda p: (p.x - p0.x) ** 2 + (p.y - p0.y) ** 2)
        if all(abs(cross_product(p0, p_far, p)) <= EPSILON for p in all_h):
            return [min(all_h), max(all_h)] if min(all_h) != max(all_h) else [min(all_h)]

    idx_a = hull_left.index(pa)
    idx_b = hull_right.index(pb)
    idx_c = hull_left.index(pc)
    idx_d = hull_right.index(pd)

    merged = []
    cur = idx_c
    while True:
        merged.append(hull_left[cur])
        if cur == idx_a:
            break
        cur = (cur + 1) % n_l

    cur = idx_b
    while True:
        merged.append(hull_right[cur])
        if cur == idx_d:
            break
        cur = (cur + 1) % n_r

    if len(merged) >= 3:
        cleaned = []
        for p in merged:
            if cleaned and p == cleaned[-1]:
                continue
            while len(cleaned) >= 2 and cross_product(cleaned[-2], cleaned[-1], p) <= EPSILON:
                cleaned.pop()
            cleaned.append(p)
        changed = True
        while changed and len(cleaned) >= 3:
            changed = False
            if cross_product(cleaned[-2], cleaned[-1], cleaned[0]) <= EPSILON:
                cleaned.pop()
                changed = True
            elif cross_product(cleaned[-1], cleaned[0], cleaned[1]) <= EPSILON:
                cleaned.pop(0)
                changed = True
        merged = cleaned

    return merged


def test_common_tangents_and_merge():
    # Left set S_L: Square at [0, 2] x [0, 4]
    left_pts = [Point(0, 0), Point(2, 0), Point(2, 4), Point(0, 4), Point(1, 2)]
    hull_left = compute_convex_hull(left_pts)

    # Right set S_R: Square at [5, 7] x [1, 5]
    right_pts = [Point(5, 1), Point(7, 1), Point(7, 5), Point(5, 5), Point(6, 3)]
    hull_right = compute_convex_hull(right_pts)

    (pa, pb), (pc, pd) = find_common_tangents(hull_left, hull_right)

    # Upper tangent should connect top-most points
    # Left top: (0, 4) or (2, 4); Right top: (7, 5) or (5, 5)
    print(f"Upper Tangent: {pa} -> {pb}")
    print(f"Lower Tangent: {pc} -> {pd}")

    # In screen coordinates (smaller y is top of screen, upper tangent):
    # Verify that all points lie on one side of each tangent line
    for p in hull_left + hull_right:
        cp_upper = cross_product(pa, pb, p)
        # All points are on or below the upper tangent in screen coordinates
        assert cp_upper >= -1e-6, f"Point {p} is above upper tangent line {pa}->{pb} (cross={cp_upper})"

    for p in hull_left + hull_right:
        cp_lower = cross_product(pc, pd, p)
        # All points are on or above the lower tangent in screen coordinates
        assert cp_lower <= 1e-6, f"Point {p} is below lower tangent line {pc}->{pd} (cross={cp_lower})"

    # Test merge
    merged_hull = merge_convex_hulls(hull_left, hull_right)
    direct_hull = compute_convex_hull(left_pts + right_pts)

    assert len(merged_hull) == len(direct_hull)
    # Check set of coordinates
    set_merged = {(round(p.x, 2), round(p.y, 2)) for p in merged_hull}
    set_direct = {(round(p.x, 2), round(p.y, 2)) for p in direct_hull}
    assert set_merged == set_direct, f"Mismatch: {set_merged} vs {set_direct}"
    print("Test Common Tangents and Merge passed successfully!")


class VoronoiRay:
    """
    表示一條由 Voronoi 頂點向外射至無窮遠的無窮射線（講義 Slide 4-37 & 4-38 理論驗證用）。
    """
    def __init__(self, origin: Point, direction: Tuple[float, float], left_site: Point, right_site: Point):
        self.origin = origin
        self.direction = direction
        self.left_site = left_site
        self.right_site = right_site

    def __repr__(self):
        return f"VoronoiRay(origin={self.origin}, dir={self.direction}, left={self.left_site}, right={self.right_site})"


def convex_hull_from_voronoi_rays(rays: List[VoronoiRay]) -> List[Point]:
    """
    由 Voronoi Diagram 的無窮射線於 O(n) 時間內建構凸包（講義 Slide 4-38）。
    """
    if not rays:
        return []

    site_to_rays = {}
    for r in rays:
        site_to_rays.setdefault(r.left_site, []).append(r)
        site_to_rays.setdefault(r.right_site, []).append(r)

    start_ray = rays[0]
    curr_ray = start_ray

    hull_vertices = []
    visited_rays = set()

    while True:
        pi = curr_ray.left_site
        hull_vertices.append(pi)
        visited_rays.add(curr_ray)

        candidate_rays = site_to_rays.get(pi, [])
        next_ray = None
        for r in candidate_rays:
            if r is not curr_ray and r.right_site == pi:
                next_ray = r
                break

        if next_ray is None or next_ray in visited_rays:
            break

        curr_ray = next_ray
        if curr_ray == start_ray:
            break

    return hull_vertices


def test_convex_hull_from_voronoi_rays():
    p1 = Point(150, 150)
    p2 = Point(450, 150)
    p3 = Point(300, 450)
    cc = Point(300, 250)

    # 3 Voronoi rays shooting outward from circumcenter cc:
    # Ray 1: shoots UP (0, -1), separates p1 (left) and p2 (right)
    # Ray 2: shoots DOWN-LEFT (-sqrt(3)/2, 1/2), separates p3 (left) and p1 (right)
    # Ray 3: shoots DOWN-RIGHT (sqrt(3)/2, 1/2), separates p2 (left) and p3 (right)
    r1 = VoronoiRay(cc, (0, -1), left_site=p1, right_site=p2)
    r2 = VoronoiRay(cc, (-0.866, 0.5), left_site=p3, right_site=p1)
    r3 = VoronoiRay(cc, (0.866, 0.5), left_site=p2, right_site=p3)

    rays = [r1, r2, r3]
    extracted_hull = convex_hull_from_voronoi_rays(rays)
    print("Extracted Convex Hull from Voronoi Rays:", extracted_hull)

    assert len(extracted_hull) == 3
    assert extracted_hull == [p1, p3, p2], f"Expected [p1, p3, p2], got {extracted_hull}"
    print("Test convex_hull_from_voronoi_rays passed successfully!")


if __name__ == "__main__":
    test_convex_hull_basics()
    test_common_tangents_and_merge()
    test_convex_hull_from_voronoi_rays()
    print("\n>>> ALL CONVEX HULL TESTS PASSED! <<<")
