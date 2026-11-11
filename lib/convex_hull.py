"""
Convex Hull Algorithms for Divide-and-Conquer Voronoi Diagram
Based on:
  - Andrew's Monotone Chain Algorithm (O(n log n) or O(n) pre-sorted)
  - Common Tangents of two linearly separated Convex Hulls (O(n))
  - Convex Hull extraction from Voronoi Diagram infinite rays (Slide 4-37, 4-38)
"""

from typing import List, Tuple, Optional
from .voronoi import Point, Edge

EPSILON = 1e-7


def cross_product(o: Point, a: Point, b: Point) -> float:
    """
    2D cross product of OA and OB vectors: (a - o) x (b - o).
    Returns:
      > 0: Counter-Clockwise (CCW) / Left Turn
      < 0: Clockwise (CW) / Right Turn
      = 0: Collinear
    """
    return (a.x - o.x) * (b.y - o.y) - (a.y - o.y) * (b.x - o.x)


def compute_convex_hull(points: List[Point]) -> List[Point]:
    """
    Computes the Convex Hull of a set of 2D points using Andrew's Monotone Chain algorithm.
    Returns the hull vertices in Counter-Clockwise (CCW) order.
    Time Complexity: O(n log n), or O(n) if points are already sorted.
    """
    unique_points = []
    for p in points:
        if not any(p == u for u in unique_points):
            unique_points.append(p)

    n = len(unique_points)
    if n <= 2:
        return sorted(unique_points)

    # Sort lexicographically (x ascending, then y ascending)
    sorted_pts = sorted(unique_points, key=lambda p: (p.x, p.y))

    # Build lower hull
    lower = []
    for p in sorted_pts:
        while len(lower) >= 2 and cross_product(lower[-2], lower[-1], p) <= EPSILON:
            lower.pop()
        lower.append(p)

    # Build upper hull
    upper = []
    for p in reversed(sorted_pts):
        while len(upper) >= 2 and cross_product(upper[-2], upper[-1], p) <= EPSILON:
            upper.pop()
        upper.append(p)

    # Concatenate lower and upper hulls (last point of each list is the first of the other)
    # Result is in Counter-Clockwise (CCW) order.
    return lower[:-1] + upper[:-1]


def find_common_tangents(
    hull_left: List[Point],
    hull_right: List[Point]
) -> Tuple[Tuple[Point, Point], Tuple[Point, Point]]:
    """
    Finds the Upper Common Tangent (Pa, Pb) and Lower Common Tangent (Pc, Pd)
    between two linearly separated convex hulls Hull(S_L) and Hull(S_R).
    (Corresponds directly to Step 2 in Slide 4-32).

    Assumes:
      - hull_left and hull_right are sorted in Counter-Clockwise (CCW) order.
      - All points in hull_left lie to the left of (or on) a vertical line separating them from hull_right.

    Returns:
      ((Pa, Pb), (Pc, Pd)) where:
        - Pa, Pc belong to hull_left
        - Pb, Pd belong to hull_right
        - Pa-Pb is the Upper Common Tangent (lies above Pc-Pd)
        - Pc-Pd is the Lower Common Tangent
    Time Complexity: O(|H_L| + |H_R|)
    """
    n_l = len(hull_left)
    n_r = len(hull_right)

    if n_l == 1 and n_r == 1:
        return (hull_left[0], hull_right[0]), (hull_left[0], hull_right[0])

    # Find rightmost point of hull_left
    idx_l = max(range(n_l), key=lambda i: (hull_left[i].x, hull_left[i].y))
    # Find leftmost point of hull_right
    idx_r = min(range(n_r), key=lambda i: (hull_right[i].x, hull_right[i].y))

    # --- 1. Find Upper Common Tangent (Pa, Pb) ---
    # Moving up on Left Hull (CCW) is (up_l + 1)
    # Moving up on Right Hull (CW) is (up_r - 1)
    up_l, up_r = idx_l, idx_r
    done = False
    while not done:
        done = True

        # Check if left hull vertex can move up
        while True:
            next_l = (up_l + 1) % n_l
            # If next_l is above candidate line Pa -> Pb (cross > 0), advance up_l
            if cross_product(hull_left[up_l], hull_right[up_r], hull_left[next_l]) > EPSILON:
                up_l = next_l
                done = False
            else:
                break

        # Check if right hull vertex can move up
        while True:
            prev_r = (up_r - 1 + n_r) % n_r
            # If prev_r is above candidate line Pa -> Pb (cross > 0), advance up_r
            if cross_product(hull_left[up_l], hull_right[up_r], hull_right[prev_r]) > EPSILON:
                up_r = prev_r
                done = False
            else:
                break

    upper_tangent = (hull_left[up_l], hull_right[up_r])

    # --- 2. Find Lower Common Tangent (Pc, Pd) ---
    # Moving down on Left Hull (CW) is (down_l - 1)
    # Moving down on Right Hull (CCW) is (down_r + 1)
    down_l, down_r = idx_l, idx_r
    done = False
    while not done:
        done = True

        # Check if left hull vertex can move down
        while True:
            prev_l = (down_l - 1 + n_l) % n_l
            # If prev_l is below candidate line Pc -> Pd (cross < 0), advance down_l
            if cross_product(hull_left[down_l], hull_right[down_r], hull_left[prev_l]) < -EPSILON:
                down_l = prev_l
                done = False
            else:
                break

        # Check if right hull vertex can move down
        while True:
            next_r = (down_r + 1) % n_r
            # If next_r is below candidate line Pc -> Pd (cross < 0), advance down_r
            if cross_product(hull_left[down_l], hull_right[down_r], hull_right[next_r]) < -EPSILON:
                down_r = next_r
                done = False
            else:
                break

    lower_tangent = (hull_left[down_l], hull_right[down_r])

    # 確保在螢幕座標系中 (y 軸向下為正，(0,0) 在左上角)：
    # upper_tangent 位於上方 (y 較小)，lower_tangent 位於下方 (y 較大)
    avg_y_upper = (upper_tangent[0].y + upper_tangent[1].y) / 2.0
    avg_y_lower = (lower_tangent[0].y + lower_tangent[1].y) / 2.0
    if avg_y_upper > avg_y_lower:
        upper_tangent, lower_tangent = lower_tangent, upper_tangent

    return upper_tangent, lower_tangent


def merge_convex_hulls(hull_left: List[Point], hull_right: List[Point]) -> List[Point]:
    """
    Merges two linearly separated convex hulls into a single combined convex hull
    in O(|H_L| + |H_R|) time using Upper and Lower Common Tangents.
    """
    n_l = len(hull_left)
    n_r = len(hull_right)

    if n_l == 0:
        return list(hull_right)
    if n_r == 0:
        return list(hull_left)

    (pa, pb), (pc, pd) = find_common_tangents(hull_left, hull_right)

    idx_a = hull_left.index(pa)
    idx_b = hull_right.index(pb)
    idx_c = hull_left.index(pc)
    idx_d = hull_right.index(pd)

    # Walk CCW around the merged perimeter:
    # 1. From pc to pa along the outer (left) boundary of hull_left (clockwise: cur - 1)
    # 2. Cross over upper tangent: pa -> pb
    # 3. From pb to pd along the outer (right) boundary of hull_right (clockwise: cur - 1)
    # 4. Cross over lower tangent: pd -> pc
    merged = []

    # Left hull outer segment: from pc to pa
    cur = idx_c
    while True:
        merged.append(hull_left[cur])
        if cur == idx_a:
            break
        cur = (cur + 1) % n_l

    # Right hull outer segment: from pb to pd
    cur = idx_b
    while True:
        merged.append(hull_right[cur])
        if cur == idx_d:
            break
        cur = (cur + 1) % n_r

    return merged


# =============================================================================
# Construct Convex Hull from Voronoi Diagram (Slide 4-37 & Slide 4-38)
# =============================================================================

class VoronoiRay:
    """
    Represents an infinite Voronoi ray shooting outward to infinity.
    Attributes:
      - origin: The starting Voronoi vertex (e.g. circumcenter)
      - direction: Unit direction vector (dx, dy) pointing to infinity
      - left_site: Generator point Pi lying to the left of the directed ray
      - right_site: Generator point Pj lying to the right of the directed ray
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
    Constructs the Convex Hull from Voronoi Diagram infinite rays in O(n) time.
    Direct implementation of Slide 4-38:
      Step 1: Find an infinite ray by examining all Voronoi edges.
      Step 2: Let Pi be the point to the left of the infinite ray. Pi is a convex hull vertex.
              Examine the Voronoi polygon of Pi to find the next infinite ray.
      Step 3: Repeat Step 2 until we return to the starting ray.
    """
    if not rays:
        return []

    # Map each generator site to all infinite rays bordering its Voronoi polygon
    site_to_rays = {}
    for r in rays:
        site_to_rays.setdefault(r.left_site, []).append(r)
        site_to_rays.setdefault(r.right_site, []).append(r)

    # Step 1: Pick any starting infinite ray
    start_ray = rays[0]
    curr_ray = start_ray

    hull_vertices = []
    visited_rays = set()

    # Step 2 & 3: Circulate around the perimeter from ray to ray
    while True:
        # Step 2: Let Pi be the point to the left of the infinite ray
        pi = curr_ray.left_site
        hull_vertices.append(pi)
        visited_rays.add(curr_ray)

        # Examine the Voronoi polygon of Pi to find the next infinite ray.
        # Moving CCW around the diagram perimeter, the next ray bordering Pi
        # is the ray that has Pi on its RIGHT side (separating Pi from the next hull vertex).
        candidate_rays = site_to_rays.get(pi, [])
        next_ray = None
        for r in candidate_rays:
            if r is not curr_ray and r.right_site == pi:
                next_ray = r
                break

        if next_ray is None or next_ray in visited_rays:
            break

        curr_ray = next_ray

        # Step 3: Repeat until we return to the starting ray
        if curr_ray == start_ray:
            break

    return hull_vertices
