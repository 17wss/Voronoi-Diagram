"""
Comparison script between our Python Voronoi implementation and the JS Reference implementation.
"""

import os
import sys
import json
import subprocess
from typing import List, Tuple

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from lib.voronoi import Point, Edge, compute_voronoi_divide_conquer
from lib.file_io import parse_input_file, parse_output_file


def run_js_voronoi(points: List[Point]) -> Tuple[List[Tuple[int, int, int, int]], int]:
    """Runs the reference JavaScript implementation on the given points."""
    js_path = os.path.join(os.path.dirname(__file__), "reference_voronoi.js")
    input_data = [[p.x, p.y] for p in points]
    proc = subprocess.run(
        ["node", js_path],
        input=json.dumps(input_data),
        text=True,
        capture_output=True,
        check=True
    )
    result = json.loads(proc.stdout)
    edges = [tuple(e) for e in result["edges"]]
    triangles_count = result["triangles"]
    return edges, triangles_count


def compare_datasets():
    print("=" * 80)
    print("VERIFYING PYTHON VORONOI IMPLEMENTATION AGAINST JAVASCRIPT REFERENCE")
    print("=" * 80)

    # 1. Test Sample Output File
    print("\n--- [Test 1] Sample output file (sample_output.out.txt) ---")
    out1_path = os.path.join(PROJECT_ROOT, "testdata", "sample_output.out.txt")
    out_pts, out_edges = parse_output_file(out1_path)
    print(f"Points ({len(out_pts)}):", [(p.x, p.y) for p in out_pts])
    print(f"Saved sample_output.out.txt Edges ({len(out_edges)}):")
    for e in out_edges:
        print(f"  E {round(e.x1)} {round(e.y1)} {round(e.x2)} {round(e.y2)}")

    py_edges = compute_voronoi_divide_conquer(out_pts)
    print(f"Python Output Edges ({len(py_edges)}):")
    for e in py_edges:
        print(f"  E {round(e.x1)} {round(e.y1)} {round(e.x2)} {round(e.y2)}")

    js_edges, js_triangles = run_js_voronoi(out_pts)
    print(f"JavaScript Output Edges ({len(js_edges)}):")
    for e in js_edges:
        print(f"  E {e[0]} {e[1]} {e[2]} {e[3]}")

    # 2. Test 4-Point Square
    print("\n--- [Test 2] 4-Point Square [100, 200] x [100, 200] ---")
    square_pts = [Point(100, 100), Point(200, 100), Point(100, 200), Point(200, 200)]
    py_square = compute_voronoi_divide_conquer(square_pts)
    js_square, _ = run_js_voronoi(square_pts)
    print(f"Python Square Edges ({len(py_square)}):")
    for e in py_square:
        print(f"  E {round(e.x1)} {round(e.y1)} {round(e.x2)} {round(e.y2)}")
    print(f"JS Square Edges ({len(js_square)}):")
    for e in js_square:
        print(f"  E {e[0]} {e[1]} {e[2]} {e[3]}")

    # 3. Test Cases from sample_input.in.txt
    print("\n--- [Test 3] Test Cases from sample_input.in.txt ---")
    in_path = os.path.join(PROJECT_ROOT, "testdata", "sample_input.in.txt")
    dsets = parse_input_file(in_path)
    print(f"Total test cases in file: {len(dsets)}")

    perfect_matches = 0
    close_matches = 0

    for idx, pts in enumerate(dsets):  # Test ALL 20 cases
        py_e = compute_voronoi_divide_conquer(pts)
        js_e, _ = run_js_voronoi(pts)

        py_edge_tuples = []
        for e in py_e:
            x1, y1, x2, y2 = round(e.x1), round(e.y1), round(e.x2), round(e.y2)
            if (x1 > x2) or (x1 == x2 and y1 > y2):
                x1, y1, x2, y2 = x2, y2, x1, y1
            py_edge_tuples.append((x1, y1, x2, y2))
        py_edge_tuples.sort()

        # Check edge count
        diff_count = abs(len(py_edge_tuples) - len(js_e))
        status = "MATCH" if diff_count == 0 else f"DIFF ({len(py_edge_tuples)} vs {len(js_e)})"
        print(f"  Case {idx+1:>2} (N={len(pts):>2}): Python={len(py_edge_tuples):>2} edges | JS={len(js_e):>2} edges -> {status}")

        if diff_count == 0:
            perfect_matches += 1
        elif diff_count <= 2:
            close_matches += 1

    print("\n" + "=" * 80)
    print(f"Summary: {perfect_matches} / {len(dsets)} cases have identical edge counts, {close_matches} within +/- 2 edges.")
    print("=" * 80)


if __name__ == "__main__":
    compare_datasets()
