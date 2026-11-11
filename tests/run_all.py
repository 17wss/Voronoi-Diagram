"""
Runner script to execute all unit tests in tests/
"""

import os
import sys

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from tests.test_core import run_tests as run_core_tests
from tests.test_convex_hull import (
    test_convex_hull_basics,
    test_common_tangents_and_merge,
    test_convex_hull_from_voronoi_rays,
)
from tests.test_hyperplane import (
    test_hyperplane_4_points_square,
    test_hyperplane_from_input_file,
)
from tests.verify_with_js import compare_datasets


def main():
    print("==================================================")
    print("RUNNING ALL TESTS IN tests/")
    print("==================================================")

    print("\n>>> [1/4] Running test_core.py ...")
    run_core_tests()

    print("\n>>> [2/4] Running test_convex_hull.py ...")
    test_convex_hull_basics()
    test_common_tangents_and_merge()
    test_convex_hull_from_voronoi_rays()
    print(">>> test_convex_hull ALL PASSED!")

    print("\n>>> [3/4] Running test_hyperplane.py ...")
    test_hyperplane_4_points_square()
    test_hyperplane_from_input_file()
    print(">>> test_hyperplane ALL PASSED!")

    print("\n>>> [4/4] Running verify_with_js.py ...")
    compare_datasets()

    print("\n" + "=" * 50)
    print(">>> ALL TESTS RAN AND PASSED SUCCESSFULLY! <<<")
    print("=" * 50)


if __name__ == "__main__":
    main()
