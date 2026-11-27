import math

EPSILON = 1e-7

class Point:
    def __init__(self, x: float, y: float):
        self.x = float(x)
        self.y = float(y)

    def to_tuple(self):
        return (self.x, self.y)

    def __repr__(self):
        return f"Point({self.x:.2f}, {self.y:.2f})"

    def __eq__(self, other):
        if not isinstance(other, Point):
            return False
        return abs(self.x - other.x) < EPSILON and abs(self.y - other.y) < EPSILON

    def __hash__(self):
        return hash((round(self.x, 6), round(self.y, 6)))

    def __lt__(self, other):
        if abs(self.x - other.x) > EPSILON:
            return self.x < other.x
        return self.y < other.y

    def dist_sq(self, other):
        return (self.x - other.x) ** 2 + (self.y - other.y) ** 2

    def dist(self, other):
        return math.hypot(self.x - other.x, self.y - other.y)


class Edge:
    def __init__(self, x1: float, y1: float, x2: float, y2: float):
        p1 = (float(x1), float(y1))
        p2 = (float(x2), float(y2))

        if p1[0] < p2[0] - EPSILON:
            self.x1, self.y1 = p1
            self.x2, self.y2 = p2
        elif abs(p1[0] - p2[0]) <= EPSILON:
            if p1[1] <= p2[1]:
                self.x1, self.y1 = p1
                self.x2, self.y2 = p2
            else:
                self.x1, self.y1 = p2
                self.x2, self.y2 = p1
        else:
            self.x1, self.y1 = p2
            self.x2, self.y2 = p1

    def to_tuple(self):
        return (self.x1, self.y1, self.x2, self.y2)

    def to_int_tuple(self):
        return (round(self.x1), round(self.y1), round(self.x2), round(self.y2))

    def length(self):
        return math.hypot(self.x2 - self.x1, self.y2 - self.y1)

    def __repr__(self):
        return f"Edge({self.x1:.2f}, {self.y1:.2f} -> {self.x2:.2f}, {self.y2:.2f})"

    def __eq__(self, other):
        if not isinstance(other, Edge):
            return False
        return (abs(self.x1 - other.x1) < EPSILON and
                abs(self.y1 - other.y1) < EPSILON and
                abs(self.x2 - other.x2) < EPSILON and
                abs(self.y2 - other.y2) < EPSILON)

    def __lt__(self, other):
        t1 = (round(self.x1, 4), round(self.y1, 4), round(self.x2, 4), round(self.y2, 4))
        t2 = (round(other.x1, 4), round(other.y1, 4), round(other.x2, 4), round(other.y2, 4))
        return t1 < t2


def clip_line_to_box(px: float, py: float, dx: float, dy: float,
                     xmin=0.0, ymin=0.0, xmax=600.0, ymax=600.0):
    norm = math.hypot(dx, dy)
    if norm < EPSILON:
        return []
    dx /= norm
    dy /= norm

    t_min = -1e9
    t_max = 1e9

    checks = [
        (-dx, px - xmin),
        (dx, xmax - px),
        (-dy, py - ymin),
        (dy, ymax - py)
    ]

    for p, q in checks:
        if abs(p) < 1e-12:
            if q < 0:
                return []
        elif p < 0:
            t = q / p
            if t > t_min:
                t_min = t
        else:
            t = q / p
            if t < t_max:
                t_max = t

    if t_min > t_max:
        return []

    p1 = (px + t_min * dx, py + t_min * dy)
    p2 = (px + t_max * dx, py + t_max * dy)
    return [p1, p2]


def clip_ray_to_box(px: float, py: float, dx: float, dy: float,
                    xmin=0.0, ymin=0.0, xmax=600.0, ymax=600.0):
    norm = math.hypot(dx, dy)
    if norm < EPSILON:
        return None
    dx /= norm
    dy /= norm

    t_min = 0.0
    t_max = 1e9

    checks = [
        (-dx, px - xmin),
        (dx, xmax - px),
        (-dy, py - ymin),
        (dy, ymax - py)
    ]

    for p, q in checks:
        if abs(p) < 1e-12:
            if q < 0:
                return None
        elif p < 0:
            t = q / p
            if t > t_min:
                t_min = t
        else:
            t = q / p
            if t < t_max:
                t_max = t

    if t_min > t_max:
        return None

    inside = (xmin - EPSILON <= px <= xmax + EPSILON) and (ymin - EPSILON <= py <= ymax + EPSILON)
    if inside:
        p1 = (px, py)
        p2 = (px + t_max * dx, py + t_max * dy)
    else:
        p1 = (px + t_min * dx, py + t_min * dy)
        p2 = (px + t_max * dx, py + t_max * dy)

    if math.hypot(p1[0] - p2[0], p1[1] - p2[1]) < EPSILON:
        return None
    return (p1, p2)


def compute_bisector_edge(p1: Point, p2: Point, xmin=0.0, ymin=0.0, xmax=600.0, ymax=600.0):
    mx = (p1.x + p2.x) / 2.0
    my = (p1.y + p2.y) / 2.0
    dx = p2.x - p1.x
    dy = p2.y - p1.y
    dir_x = -dy
    dir_y = dx

    pts = clip_line_to_box(mx, my, dir_x, dir_y, xmin, ymin, xmax, ymax)
    if len(pts) == 2:
        return Edge(pts[0][0], pts[0][1], pts[1][0], pts[1][1])
    return None


def compute_circumcenter(p1: Point, p2: Point, p3: Point):
    d = 2 * (p1.x * (p2.y - p3.y) + p2.x * (p3.y - p1.y) + p3.x * (p1.y - p2.y))
    if abs(d) < EPSILON:
        return None

    p1_sq = p1.x ** 2 + p1.y ** 2
    p2_sq = p2.x ** 2 + p2.y ** 2
    p3_sq = p3.x ** 2 + p3.y ** 2

    ox = (p1_sq * (p2.y - p3.y) + p2_sq * (p3.y - p1.y) + p3_sq * (p1.y - p2.y)) / d
    oy = (p1_sq * (p3.x - p2.x) + p2_sq * (p1.x - p3.x) + p3_sq * (p2.x - p1.x)) / d

    return Point(ox, oy)


def compute_voronoi_3_points(points, xmin=0.0, ymin=0.0, xmax=600.0, ymax=600.0):
    p1, p2, p3 = points[0], points[1], points[2]

    cross = (p2.x - p1.x) * (p3.y - p1.y) - (p2.y - p1.y) * (p3.x - p1.x)
    if abs(cross) < 1e-5:
        dx = p2.x - p1.x
        dy = p2.y - p1.y
        if abs(dx) < EPSILON and abs(dy) < EPSILON:
            dx = p3.x - p1.x
            dy = p3.y - p1.y

        def proj(p):
            return (p.x - p1.x) * dx + (p.y - p1.y) * dy

        sorted_pts = sorted([p1, p2, p3], key=proj)
        edges = []
        e1 = compute_bisector_edge(sorted_pts[0], sorted_pts[1], xmin, ymin, xmax, ymax)
        e2 = compute_bisector_edge(sorted_pts[1], sorted_pts[2], xmin, ymin, xmax, ymax)
        if e1:
            edges.append(e1)
        if e2:
            edges.append(e2)
        return edges

    cc = compute_circumcenter(p1, p2, p3)
    if cc is None:
        return []

    edges = []
    pairs = [
        (p1, p2, p3),
        (p2, p3, p1),
        (p3, p1, p2)
    ]

    for pa, pb, popp in pairs:
        mx = (pa.x + pb.x) / 2.0
        my = (pa.y + pb.y) / 2.0

        dx = pb.x - pa.x
        dy = pb.y - pa.y
        rx = -dy
        ry = dx

        v_test_x = mx - popp.x
        v_test_y = my - popp.y
        if rx * v_test_x + ry * v_test_y < 0:
            rx = -rx
            ry = -ry

        ray_res = clip_ray_to_box(cc.x, cc.y, rx, ry, xmin, ymin, xmax, ymax)
        if ray_res:
            p_start, p_end = ray_res
            edges.append(Edge(p_start[0], p_start[1], p_end[0], p_end[1]))

    return edges


def compute_voronoi_upto_3(points, xmin=0.0, ymin=0.0, xmax=600.0, ymax=600.0):
    unique_pts = []
    for p in points:
        if not any(p == u for u in unique_pts):
            unique_pts.append(p)

    n = len(unique_pts)
    edges = []
    if n <= 1:
        edges = []
    elif n == 2:
        e = compute_bisector_edge(unique_pts[0], unique_pts[1], xmin, ymin, xmax, ymax)
        if e:
            edges.append(e)
    elif n == 3:
        edges = compute_voronoi_3_points(unique_pts, xmin, ymin, xmax, ymax)
    else:
        pass

    edges.sort()
    return edges

base_case = compute_voronoi_upto_3


# ---------------------------------------------------------
def clip_edge_to_box(edge: Edge, xmin=0.0, ymin=0.0, xmax=600.0, ymax=600.0):
    """Clips an Edge line segment to the bounding box [xmin, ymin, xmax, ymax] using Liang-Barsky."""
    dx = edge.x2 - edge.x1
    dy = edge.y2 - edge.y1
    p = [-dx, dx, -dy, dy]
    q = [edge.x1 - xmin, xmax - edge.x1, edge.y1 - ymin, ymax - edge.y1]
    u1, u2 = 0.0, 1.0
    for pi, qi in zip(p, q):
        if abs(pi) < 1e-12:
            if qi < 0:
                return None
        elif pi < 0:
            r = qi / pi
            if r > u2:
                return None
            if r > u1:
                u1 = r
        else:
            r = qi / pi
            if r < u1:
                return None
            if r < u2:
                u2 = r
    if u1 > u2:
        return None
    nx1 = edge.x1 + u1 * dx
    ny1 = edge.y1 + u1 * dy
    nx2 = edge.x1 + u2 * dx
    ny2 = edge.y1 + u2 * dy
    if (nx1 - nx2) ** 2 + (ny1 - ny2) ** 2 < 0.25:
        return None
    return Edge(nx1, ny1, nx2, ny2)

# ---------------------------------------------------------

def merge_voronoi_diagrams(
    sl_points,
    sr_points,
    left_edges,
    right_edges,
    xmin=0.0, ymin=0.0, xmax=600.0, ymax=600.0
):
    """
    High-level merge of VD(S_L) and VD(S_R) using the Hyperplane (HP) algorithm.
    """
    from .convex_hull import compute_convex_hull
    from .hyperplane import construct_hyperplane, VoronoiCellEdge

    # Build convex hulls
    hull_left = compute_convex_hull(sl_points)
    hull_right = compute_convex_hull(sr_points)

    # Convert generic edges into VoronoiCellEdge with closest generator sites
    cell_edges_left = []
    for e in left_edges:
        mid = Point((e.x1 + e.x2) / 2.0, (e.y1 + e.y2) / 2.0)
        sorted_sites = sorted(sl_points, key=lambda s: mid.dist(s))
        s1 = sorted_sites[0]
        s2 = sorted_sites[1] if len(sorted_sites) > 1 else sorted_sites[0]
        cell_edges_left.append(VoronoiCellEdge(Point(e.x1, e.y1), Point(e.x2, e.y2), s1, s2))

    cell_edges_right = []
    for e in right_edges:
        mid = Point((e.x1 + e.x2) / 2.0, (e.y1 + e.y2) / 2.0)
        sorted_sites = sorted(sr_points, key=lambda s: mid.dist(s))
        s1 = sorted_sites[0]
        s2 = sorted_sites[1] if len(sorted_sites) > 1 else sorted_sites[0]
        cell_edges_right.append(VoronoiCellEdge(Point(e.x1, e.y1), Point(e.x2, e.y2), s1, s2))

    hp_edges, kept_left, kept_right = construct_hyperplane(
        sl_points, sr_points,
        cell_edges_left, cell_edges_right,
        hull_left, hull_right,
        xmin, ymin, xmax, ymax
    )

    result_edges = []
    for e in hp_edges:
        result_edges.append(e)
    for ce in kept_left:
        result_edges.append(ce.to_edge())
    for ce in kept_right:
        result_edges.append(ce.to_edge())

    return result_edges


def _compute_voronoi_dc_recursive(
    sorted_pts,
    bmin=-500000.0,
    bmax=500000.0
):
    n = len(sorted_pts)
    if n <= 3:
        return base_case(sorted_pts, bmin, bmin, bmax, bmax)

    mid = n // 2
    sl = sorted_pts[:mid]
    sr = sorted_pts[mid:]

    left_edges = _compute_voronoi_dc_recursive(sl, bmin, bmax)
    right_edges = _compute_voronoi_dc_recursive(sr, bmin, bmax)

    return merge_voronoi_diagrams(sl, sr, left_edges, right_edges, bmin, bmin, bmax, bmax)


def compute_voronoi_divide_conquer(
    points,
    xmin=0.0, ymin=0.0, xmax=600.0, ymax=600.0
):
    """
    Full Divide-and-Conquer Voronoi Diagram algorithm for any N points!
    - Base case: N <= 3 (calls analytic geometric solver base_case)
    - Recursive step: splits points at median x, solves VD(S_L) and VD(S_R) in an
      unbounded/large domain so out-of-bounds circumcenters are preserved during merge,
      then clips the final diagram to [xmin, ymin, xmax, ymax].
    """
    # Remove duplicates
    unique_pts = []
    for p in points:
        if not any(p == u for u in unique_pts):
            unique_pts.append(p)

    n = len(unique_pts)
    if n <= 3:
        return base_case(unique_pts, xmin, ymin, xmax, ymax)

    # Sort by x ascending, then y ascending
    sorted_pts = sorted(unique_pts, key=lambda p: (p.x, p.y))

    BMIN, BMAX = -500000.0, 500000.0
    raw_edges = _compute_voronoi_dc_recursive(sorted_pts, BMIN, BMAX)

    # If the caller itself requested the large BMIN..BMAX box, return raw_edges directly
    if xmin <= BMIN + 1.0 and ymin <= BMIN + 1.0 and xmax >= BMAX - 1.0 and ymax >= BMAX - 1.0:
        raw_edges.sort()
        return raw_edges

    clipped_edges = []
    for e in raw_edges:
        ce = clip_edge_to_box(e, xmin, ymin, xmax, ymax)
        if ce is not None:
            clipped_edges.append(ce)

    clipped_edges.sort()
    return clipped_edges

