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

    t_min = -1e12
    t_max = 1e12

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
    t_max = 1e12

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
    seen = set()
    unique_pts = []
    for p in points:
        key = (round(p.x, 6), round(p.y, 6))
        if key not in seen:
            seen.add(key)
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


def base_case_cell_edges(points, xmin=0.0, ymin=0.0, xmax=600.0, ymax=600.0):
    from .hyperplane import VoronoiCellEdge

    n = len(points)
    if n <= 1:
        return []
    if n == 2:
        p1, p2 = points[0], points[1]
        e = compute_bisector_edge(p1, p2, xmin, ymin, xmax, ymax)
        if e:
            return [VoronoiCellEdge(Point(e.x1, e.y1), Point(e.x2, e.y2), p1, p2)]
        return []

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
        res = []
        e1 = compute_bisector_edge(sorted_pts[0], sorted_pts[1], xmin, ymin, xmax, ymax)
        if e1:
            res.append(VoronoiCellEdge(Point(e1.x1, e1.y1), Point(e1.x2, e1.y2), sorted_pts[0], sorted_pts[1]))
        e2 = compute_bisector_edge(sorted_pts[1], sorted_pts[2], xmin, ymin, xmax, ymax)
        if e2:
            res.append(VoronoiCellEdge(Point(e2.x1, e2.y1), Point(e2.x2, e2.y2), sorted_pts[1], sorted_pts[2]))
        return res

    cc = compute_circumcenter(p1, p2, p3)
    if cc is None:
        return []

    res = []
    pairs = [(p1, p2, p3), (p2, p3, p1), (p3, p1, p2)]
    for pa, pb, popp in pairs:
        mx = (pa.x + pb.x) / 2.0
        my = (pa.y + pb.y) / 2.0
        dx = pb.x - pa.x
        dy = pb.y - pa.y
        rx = -dy
        ry = dx
        if rx * (mx - popp.x) + ry * (my - popp.y) < 0:
            rx = -rx
            ry = -ry
        ray_res = clip_ray_to_box(cc.x, cc.y, rx, ry, xmin, ymin, xmax, ymax)
        if ray_res:
            p_start, p_end = ray_res
            res.append(VoronoiCellEdge(Point(p_start[0], p_start[1]), Point(p_end[0], p_end[1]), pa, pb))
    return res


def clip_edge_to_box(edge: Edge, xmin=0.0, ymin=0.0, xmax=600.0, ymax=600.0):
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


def merge_voronoi_diagrams(
    sl_points,
    sr_points,
    left_edges,
    right_edges,
    xmin=0.0, ymin=0.0, xmax=600.0, ymax=600.0
):
    from .convex_hull import compute_convex_hull
    from .hyperplane import construct_hyperplane, VoronoiCellEdge

    hull_left = compute_convex_hull(sl_points)
    hull_right = compute_convex_hull(sr_points)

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
    bmin=-5e8,
    bmax=5e8
):
    from .convex_hull import compute_convex_hull, find_common_tangents
    from .hyperplane import construct_hyperplane

    n = len(sorted_pts)
    if n <= 3:
        cell_edges = base_case_cell_edges(sorted_pts, bmin, bmin, bmax, bmax)
        hull = compute_convex_hull(sorted_pts, already_sorted=True)
        return cell_edges, hull

    mid = n // 2
    sl = sorted_pts[:mid]
    sr = sorted_pts[mid:]

    left_cells, hull_left = _compute_voronoi_dc_recursive(sl, bmin, bmax)
    right_cells, hull_right = _compute_voronoi_dc_recursive(sr, bmin, bmax)

    tangents = find_common_tangents(hull_left, hull_right)
    merged_hull = compute_convex_hull(sorted_pts, already_sorted=True)

    _, kept_left, kept_right, hp_cells = construct_hyperplane(
        sl, sr,
        left_cells, right_cells,
        hull_left, hull_right,
        bmin, bmin, bmax, bmax,
        tangents=tangents,
        return_hp_cell_edges=True
    )

    return hp_cells + kept_left + kept_right, merged_hull


def compute_voronoi_divide_conquer(
    points,
    xmin=0.0, ymin=0.0, xmax=600.0, ymax=600.0,
    use_cpp=True
):
    if use_cpp:
        from .cpp_backend import compute_voronoi_cpp
        cpp_res = compute_voronoi_cpp(points, xmin, ymin, xmax, ymax)
        if cpp_res is not None:
            return cpp_res

    seen = set()
    unique_pts = []
    for p in points:
        key = (round(p.x, 6), round(p.y, 6))
        if key not in seen:
            seen.add(key)
            unique_pts.append(p)

    n = len(unique_pts)
    if n <= 3:
        return base_case(unique_pts, xmin, ymin, xmax, ymax)

    sorted_pts = sorted(unique_pts, key=lambda p: (p.x, p.y))

    BMIN, BMAX = -5e8, 5e8
    raw_cells, _ = _compute_voronoi_dc_recursive(sorted_pts, BMIN, BMAX)
    raw_edges = [ce.to_edge() for ce in raw_cells]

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


def compute_largest_empty_circle(points):
    from .convex_hull import cross_product

    seen = set()
    unique_pts = []
    for p in points:
        key = (round(p.x, 6), round(p.y, 6))
        if key not in seen:
            seen.add(key)
            unique_pts.append(p)

    if len(unique_pts) < 3:
        return None

    sorted_pts = sorted(unique_pts, key=lambda p: (p.x, p.y))
    BMIN, BMAX = -5e8, 5e8
    raw_cells, hull = _compute_voronoi_dc_recursive(sorted_pts, BMIN, BMAX)

    if len(hull) < 3:
        return None

    h_len = len(hull)

    def _in_hull(pt: Point) -> bool:
        for i in range(h_len):
            if cross_product(hull[i], hull[(i + 1) % h_len], pt) < -1e-5:
                return False
        return True

    def _seg_intersect(a1: Point, a2: Point, b1: Point, b2: Point):
        d1x, d1y = a2.x - a1.x, a2.y - a1.y
        d2x, d2y = b2.x - b1.x, b2.y - b1.y
        denom = d1x * d2y - d1y * d2x
        if abs(denom) < 1e-11:
            return None
        rx, ry = b1.x - a1.x, b1.y - a1.y
        t = (rx * d2y - ry * d2x) / denom
        u = (rx * d1y - ry * d1x) / denom
        if -1e-6 <= t <= 1.0 + 1e-6 and -1e-6 <= u <= 1.0 + 1e-6:
            return Point(a1.x + t * d1x, a1.y + t * d1y)
        return None

    cand_seen = set()
    candidates = []

    def _add_candidate(pt: Point):
        k = (round(pt.x, 3), round(pt.y, 3))
        if k not in cand_seen:
            cand_seen.add(k)
            candidates.append(pt)

    for ce in raw_cells:
        for ep in (ce.p1, ce.p2):
            if BMIN + 1.0 < ep.x < BMAX - 1.0 and BMIN + 1.0 < ep.y < BMAX - 1.0:
                if _in_hull(ep):
                    _add_candidate(ep)
        for i in range(h_len):
            inter = _seg_intersect(ce.p1, ce.p2, hull[i], hull[(i + 1) % h_len])
            if inter is not None:
                _add_candidate(inter)

    if not candidates:
        return None

    best_center = None
    best_radius = -1.0
    for c in candidates:
        r_sq = min((c.x - p.x) ** 2 + (c.y - p.y) ** 2 for p in unique_pts)
        r = math.sqrt(r_sq)
        if r > best_radius:
            best_radius = r
            best_center = c

    return best_center, best_radius, hull
