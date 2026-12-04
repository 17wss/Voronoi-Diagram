import os
import sys

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from lib.voronoi import Point, Edge, compute_voronoi_upto_3
from lib.file_io import parse_input_file, format_output_data, parse_output_file, write_output_file

def run_tests():
    print("=== Testing file_io ===")
    testdata_path = os.path.join(PROJECT_ROOT, "testdata", "sample_input.in.txt")
    if os.path.exists(testdata_path):
        comment_data = parse_input_file(testdata_path)
        print(f"Parsed sample_input.in.txt: {len(comment_data)} datasets")
        assert len(comment_data) > 0, "Expected datasets from sample_input.in.txt"

    print("=== Testing Voronoi Computation ===")
    edges_1 = compute_voronoi_upto_3([Point(300, 300)])
    assert len(edges_1) == 0, f"Expected 0 edges for N=1, got {len(edges_1)}"
    print("N=1 OK")

    edges_2 = compute_voronoi_upto_3([Point(200, 300), Point(400, 300)])
    assert len(edges_2) == 1, f"Expected 1 edge for N=2, got {len(edges_2)}"
    e = edges_2[0]
    print(f"N=2 Edge: {e}")
    assert abs(e.x1 - 300) < 1e-4 and abs(e.x2 - 300) < 1e-4
    assert abs(e.y1 - 0) < 1e-4 and abs(e.y2 - 600) < 1e-4
    print("N=2 OK")

    edges_collinear = compute_voronoi_upto_3([Point(100, 200), Point(250, 200), Point(400, 200)])
    assert len(edges_collinear) == 2, f"Expected 2 edges for collinear, got {len(edges_collinear)}"
    print(f"Collinear Edges: {edges_collinear}")
    print("Collinear OK")

    edges_tri = compute_voronoi_upto_3([Point(150, 150), Point(450, 150), Point(300, 450)])
    assert len(edges_tri) == 3, f"Expected 3 edges for triangle, got {len(edges_tri)}"
    print(f"Triangle Edges: {edges_tri}")
    print("Triangle OK")

    sample_pts = [Point(400, 200), Point(100, 300), Point(100, 100)]
    sample_edges = [
        Edge(200, 500, 100, 200),
        Edge(100, 100, 300, 300),
        Edge(100, 100, 200, 200)
    ]
    txt = format_output_data(sample_pts, sample_edges)
    print("=== Formatted Output Sample ===")
    print(txt)

    edge_lines = [l.split() for l in txt.split("\n") if l.startswith("E ")]
    parsed_e = [(int(parts[1]), int(parts[2]), int(parts[3]), int(parts[4])) for parts in edge_lines]
    for x1, y1, x2, y2 in parsed_e:
        assert (x1 < x2) or (x1 == x2 and y1 <= y2), f"Rule 5.1 failed on ({x1}, {y1}, {x2}, {y2})"

    assert parsed_e == sorted(parsed_e), f"Rule 5.2 failed! Got: {parsed_e}"
    print("Rule 5.1 and 5.2 Assertions Passed!")

    sample_out_path = os.path.join(PROJECT_ROOT, "testdata", "sample_output.out.txt")
    if os.path.exists(sample_out_path):
        out_pts, out_edges = parse_output_file(sample_out_path)
        print(f"Parsed sample_output.out.txt: {len(out_pts)} points, {len(out_edges)} edges")
        assert len(out_pts) > 0
        assert len(out_edges) > 0
        print("sample_output.out.txt OK")

    print("\n>>> ALL TESTS PASSED SUCCESSFULLY! <<<")

if __name__ == "__main__":
    run_tests()
