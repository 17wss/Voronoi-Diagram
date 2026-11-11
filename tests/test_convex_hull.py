"""
Unit tests for convex_hull.py
"""

import os
import sys

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from lib.voronoi import Point
from lib.convex_hull import (
    compute_convex_hull,
    find_common_tangents,
    merge_convex_hulls,
    cross_product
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


def test_convex_hull_from_voronoi_rays():
    from lib.convex_hull import VoronoiRay, convex_hull_from_voronoi_rays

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
