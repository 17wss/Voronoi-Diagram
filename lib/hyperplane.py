"""
Hyperplane (HP) Construction Module
Based on:
  - Slide 4-30 Step 4, Slide 4-31 ~ Slide 4-33:
    Construct dividing piece-wise linear hyperplane HP
"""

import math
from typing import List, Tuple, Optional, Dict
from .voronoi import Point, Edge, clip_ray_to_box, clip_line_to_box
from .convex_hull import find_common_tangents

EPSILON = 1e-7


class VoronoiCellEdge:
    """
    Represents an edge in a Voronoi diagram along with the two generator sites
    whose perpendicular bisector defines this edge.
    """
    def __init__(self, p1: Point, p2: Point, site_left: Point, site_right: Point):
        self.p1 = p1  # Segment start
        self.p2 = p2  # Segment end
        self.site_left = site_left    # Site on one side of bisector
        self.site_right = site_right  # Site on the other side

    def to_edge(self) -> Edge:
        return Edge(self.p1.x, self.p1.y, self.p2.x, self.p2.y)

    def __repr__(self):
        return f"VEdge(({self.p1.x:.1f},{self.p1.y:.1f})->({self.p2.x:.1f},{self.p2.y:.1f}), sites=[{self.site_left},{self.site_right}])"


def get_downward_bisector_ray(
    px: Point,
    py: Point,
    start_pt: Optional[Point] = None,
    target_pt: Optional[Point] = None,
    xmin=0.0, ymin=0.0, xmax=600.0, ymax=600.0
) -> Tuple[Point, Tuple[float, float]]:
    """
    Computes the downward direction vector (dx, dy) for the perpendicular bisector of px and py.
    In the coordinate system where y is downward (or Cartesian where y is upward),
    the ray always points toward decreasing y (or the direction leading from upper to lower tangent).
    """
    mx = (px.x + py.x) / 2.0
    my = (px.y + py.y) / 2.0
    dx = py.x - px.x
    dy = py.y - px.y

    # Perpendicular direction (-dy, dx) keeps px (in S_L) on the right of the directed ray
    # and py (in S_R) on the left of the directed ray.
    # Since S_L and S_R are partitioned by lexicographical (x, y) order:
    #   - If px.x < py.x (dx > 0), ry = dx / norm > 0 (points downward).
    #   - If px.x == py.x (dx == 0, dy > 0), rx = -dy / norm = -1.0, ry = 0.0 (points leftward).
    rx = -dy
    ry = dx
    norm = math.hypot(rx, ry)
    if norm > EPSILON:
        rx /= norm
        ry /= norm

    if ry < -EPSILON:
        rx = -rx
        ry = -ry

    origin = start_pt if start_pt is not None else Point(mx, my)
    return origin, (rx, ry)


def ray_segment_intersection(
    ray_origin: Point,
    ray_dir: Tuple[float, float],
    seg_p1: Point,
    seg_p2: Point
) -> Optional[Tuple[Point, float]]:
    """
    Finds the intersection point of a ray: P(t) = ray_origin + t * ray_dir (t > EPSILON)
    with a line segment [seg_p1, seg_p2].
    Returns (intersection_point, t) if it intersects, or None.
    """
    rx, ry = ray_dir
    sx = seg_p2.x - seg_p1.x
    sy = seg_p2.y - seg_p1.y

    denom = rx * sy - ry * sx
    if abs(denom) < 1e-9:
        return None  # Parallel

    dx = seg_p1.x - ray_origin.x
    dy = seg_p1.y - ray_origin.y

    t = (dx * sy - dy * sx) / denom
    u = (dx * ry - dy * rx) / denom

    if t > 1e-5 and -1e-5 <= u <= 1.0 + 1e-5:
        ix = ray_origin.x + t * rx
        iy = ray_origin.y + t * ry
        return Point(ix, iy), t

    return None


def construct_hyperplane(
    sl_points: List[Point],
    sr_points: List[Point],
    left_edges: List[VoronoiCellEdge],
    right_edges: List[VoronoiCellEdge],
    hull_left: List[Point],
    hull_right: List[Point],
    xmin=0.0, ymin=0.0, xmax=600.0, ymax=600.0,
    return_history: bool = False
) -> Tuple:
    """
    Implements Step 2, 3, 4, 5 of Slides 4-32 & 4-33:
    1. Finds upper common tangent (Pa, Pb) and lower common tangent (Pc, Pd).
    2. Initializes support segment SG = (Pa, Pb), HP = [].
    3. Traces downward along the perpendicular bisectors.
    4. Finds first intersection with edges of VD(S_L) or VD(S_R), truncates the hit edge,
       updates SG, and repeats until SG == (Pc, Pd).
    5. Returns:
       - hp_edges: The piece-wise linear hyperplane segments
       - kept_left_edges: Trimmed edges of VD(S_L) staying on the left of HP
       - kept_right_edges: Trimmed edges of VD(S_R) staying on the right of HP
    """
    (pa, pb), (pc, pd) = find_common_tangents(hull_left, hull_right)
    target_pt = Point((pc.x + pd.x) / 2.0, (pc.y + pd.y) / 2.0)

    # Index edges by participating sites
    left_site_edges: Dict[Point, List[VoronoiCellEdge]] = {}
    for e in left_edges:
        left_site_edges.setdefault(e.site_left, []).append(e)
        left_site_edges.setdefault(e.site_right, []).append(e)

    right_site_edges: Dict[Point, List[VoronoiCellEdge]] = {}
    for e in right_edges:
        right_site_edges.setdefault(e.site_left, []).append(e)
        right_site_edges.setdefault(e.site_right, []).append(e)

    # Active support sites
    px = pa
    py = pb

    hp_edges: List[Edge] = []
    hp_history: List[Dict] = []

    # Find the starting entry point on the bounding box for the upper common tangent bisector
    _, (init_rx, init_ry) = get_downward_bisector_ray(pa, pb, None, target_pt, xmin, ymin, xmax, ymax)
    init_mx = (pa.x + pb.x) / 2.0
    init_my = (pa.y + pb.y) / 2.0
    box_pts = clip_line_to_box(init_mx, init_my, init_rx, init_ry, xmin, ymin, xmax, ymax)

    if box_pts:
        # Sort box_pts along the ray direction (rx, ry)
        def proj(pt):
            return (pt[0] - init_mx) * init_rx + (pt[1] - init_my) * init_ry
        sorted_box = sorted(box_pts, key=proj)
        v_curr = Point(sorted_box[0][0], sorted_box[0][1])  # Top-most entry point
    else:
        v_curr = Point(init_mx, init_my)

    hp_history.append({
        "type": "start",
        "pa": pa,
        "pb": pb,
        "entry_pt": v_curr,
        "dir": (init_rx, init_ry)
    })

    # Track all cut points on each Voronoi edge
    edge_cuts: Dict[int, List[Point]] = {}

    max_steps = (len(sl_points) + len(sr_points)) * 4 + 10
    step_count = 0

    while step_count < max_steps:
        step_count += 1

        # Current ray direction
        ray_origin, (rx, ry) = get_downward_bisector_ray(px, py, v_curr, target_pt, xmin, ymin, xmax, ymax)

        # Check if we have reached the lower common tangent (Pc, Pd)
        if px == pc and py == pd and step_count > 1:
            clipped = clip_ray_to_box(ray_origin.x, ray_origin.y, rx, ry, xmin, ymin, xmax, ymax)
            if clipped:
                p_start, p_end = clipped
                hp_edges.append(Edge(p_start[0], p_start[1], p_end[0], p_end[1]))
                hp_history.append({
                    "type": "end",
                    "step_no": step_count,
                    "pc": pc,
                    "pd": pd,
                    "ray_origin": Point(p_start[0], p_start[1]),
                    "exit_pt": Point(p_end[0], p_end[1]),
                    "dir": (rx, ry)
                })
            break

        # Candidate intersections
        hits = []

        # Check candidate edges in Left Voronoi Diagram around px
        for edge in left_site_edges.get(px, []):
            res = ray_segment_intersection(ray_origin, (rx, ry), edge.p1, edge.p2)
            if res and res[1] > 0.5:
                other_site = edge.site_right if edge.site_left == px else edge.site_left
                hits.append((res[1], res[0], 'LEFT', edge, other_site))

        # Check candidate edges in Right Voronoi Diagram around py
        for edge in right_site_edges.get(py, []):
            res = ray_segment_intersection(ray_origin, (rx, ry), edge.p1, edge.p2)
            if res and res[1] > 0.5:
                other_site = edge.site_right if edge.site_left == py else edge.site_left
                hits.append((res[1], res[0], 'RIGHT', edge, other_site))

        # If no intersection found before lower common tangent, transition to lower tangent
        if not hits:
            if px != pc or py != pd:
                hp_history.append({
                    "type": "transition",
                    "step_no": step_count,
                    "from_pair": (px, py),
                    "to_pair": (pc, pd),
                    "at_pt": v_curr
                })
                px, py = pc, pd
                continue
            else:
                clipped = clip_ray_to_box(ray_origin.x, ray_origin.y, rx, ry, xmin, ymin, xmax, ymax)
                if clipped:
                    p_start, p_end = clipped
                    hp_edges.append(Edge(p_start[0], p_start[1], p_end[0], p_end[1]))
                    hp_history.append({
                        "type": "end",
                        "step_no": step_count,
                        "pc": pc,
                        "pd": pd,
                        "ray_origin": Point(p_start[0], p_start[1]),
                        "exit_pt": Point(p_end[0], p_end[1]),
                        "dir": (rx, ry)
                    })
                break

        # Find the earliest hit (smallest t)
        hits.sort(key=lambda item: item[0])
        best_t = hits[0][0]
        simultaneous = [h for h in hits if abs(h[0] - best_t) < 1e-4]
        best_hit_pt = hits[0][1]

        # Add segment [ray_origin, best_hit_pt] to HP
        if ray_origin.dist(best_hit_pt) > 0.5:
            hp_edges.append(Edge(ray_origin.x, ray_origin.y, best_hit_pt.x, best_hit_pt.y))

        for _, hit_pt, side, edge, other_site in simultaneous:
            edge_cuts.setdefault(id(edge), []).append(hit_pt)
            hp_history.append({
                "type": "hit",
                "step_no": step_count,
                "hit_pt": hit_pt,
                "side": side,
                "edge": edge,
                "edge_sites": (edge.site_left, edge.site_right),
                "old_site": px if side == 'LEFT' else py,
                "new_site": other_site,
                "current_pair": (px, py),
                "next_pair": (other_site if side == 'LEFT' else px, other_site if side == 'RIGHT' else py)
            })
            if side == 'LEFT':
                px = other_site
            else:
                py = other_site

        v_curr = best_hit_pt

    # Step 5: Split edges by all cut points and keep only sub-segments lying on the correct side
    kept_left: List[VoronoiCellEdge] = []
    for edge in left_edges:
        cuts = edge_cuts.get(id(edge), [])
        pts_on_edge = [edge.p1] + cuts + [edge.p2]
        dx = edge.p2.x - edge.p1.x
        dy = edge.p2.y - edge.p1.y
        pts_on_edge.sort(key=lambda p: (p.x - edge.p1.x) * dx + (p.y - edge.p1.y) * dy)

        for i in range(len(pts_on_edge) - 1):
            u, v = pts_on_edge[i], pts_on_edge[i + 1]
            if u.dist(v) > 0.5:
                mid = Point((u.x + v.x) / 2.0, (u.y + v.y) / 2.0)
                dist_l = min(mid.dist(s) for s in sl_points)
                dist_r = min(mid.dist(s) for s in sr_points)
                # Keep sub-segment if it lies on the left of HP (closer to SL)
                if dist_l <= dist_r + 1e-4:
                    kept_left.append(VoronoiCellEdge(u, v, edge.site_left, edge.site_right))

    kept_right: List[VoronoiCellEdge] = []
    for edge in right_edges:
        cuts = edge_cuts.get(id(edge), [])
        pts_on_edge = [edge.p1] + cuts + [edge.p2]
        dx = edge.p2.x - edge.p1.x
        dy = edge.p2.y - edge.p1.y
        pts_on_edge.sort(key=lambda p: (p.x - edge.p1.x) * dx + (p.y - edge.p1.y) * dy)

        for i in range(len(pts_on_edge) - 1):
            u, v = pts_on_edge[i], pts_on_edge[i + 1]
            if u.dist(v) > 0.5:
                mid = Point((u.x + v.x) / 2.0, (u.y + v.y) / 2.0)
                dist_l = min(mid.dist(s) for s in sl_points)
                dist_r = min(mid.dist(s) for s in sr_points)
                # Keep sub-segment if it lies on the right of HP (closer to SR)
                if dist_r <= dist_l + 1e-4:
                    kept_right.append(VoronoiCellEdge(u, v, edge.site_left, edge.site_right))

    if return_history:
        return hp_edges, kept_left, kept_right, hp_history
    return hp_edges, kept_left, kept_right

