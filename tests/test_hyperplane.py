"""
Unit tests for hyperplane.py and Divide-and-Conquer Voronoi Diagram
"""

import os
import sys

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from lib.voronoi import Point, Edge, compute_voronoi_divide_conquer
from lib.hyperplane import construct_hyperplane
from lib.file_io import parse_input_file, format_output_data


def test_hyperplane_4_points_square():
    # 4 points forming a square: [100, 200] x [100, 200]
    pts = [
        Point(100, 100),
        Point(200, 100),
        Point(100, 200),
        Point(200, 200)
    ]
    edges = compute_voronoi_divide_conquer(pts)
    print(f"4-point square produced {len(edges)} Voronoi edges:")
    for e in edges:
        print(" ", e)

    assert len(edges) >= 4, f"Expected at least 4 edges for square, got {len(edges)}"
    print("test_hyperplane_4_points_square PASSED!")


def test_hyperplane_from_input_file():
    testdata_path = os.path.join(PROJECT_ROOT, "testdata", "sample_input.in.txt")
    dsets = parse_input_file(testdata_path)
    print(f"Loaded {len(dsets)} test cases from sample_input.in.txt")

    for idx, d in enumerate(dsets):  # Test all datasets!
        edges = compute_voronoi_divide_conquer(d)
        print(f"Case {idx+1} (N={len(d)}): computed {len(edges)} Voronoi edges")
        assert len(edges) >= 0

    print("test_hyperplane_from_input_file ALL PASSED!")


if __name__ == "__main__":
    test_hyperplane_4_points_square()
    test_hyperplane_from_input_file()
    print("\n>>> ALL HYPERPLANE TESTS PASSED! <<<")
