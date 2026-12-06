import math
from collections import deque
from typing import List, Tuple, Optional, Dict, Set
from .voronoi import Point, Edge, clip_ray_to_box, clip_line_to_box
from .convex_hull import find_common_tangents

EPSILON = 1e-7


class VoronoiCellEdge:
    def __init__(self, p1: Point, p2: Point, site_left: Point, site_right: Point):
        self.p1 = p1
        self.p2 = p2
        self.site_left = site_left
        self.site_right = site_right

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
    mx = (px.x + py.x) / 2.0
    my = (px.y + py.y) / 2.0
    dx = py.x - px.x
    dy = py.y - px.y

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
    rx, ry = ray_dir
    sx = seg_p2.x - seg_p1.x
    sy = seg_p2.y - seg_p1.y

    denom = rx * sy - ry * sx
    if abs(denom) < 1e-11:
        return None

    dx = seg_p1.x - ray_origin.x
    dy = seg_p1.y - ray_origin.y

    t = (dx * sy - dy * sx) / denom
    u = (dx * ry - dy * rx) / denom

    seg_len = math.hypot(sx, sy)
    u_tol = 1e-4 / seg_len if seg_len > 1.0 else 1e-4
    # ray_dir is unit length, so t is a spatial distance; allow 1e-4 px of backward
    # drift (accumulated rounding of the traced vertex at highly cocircular vertices).
    if t >= -1e-4 and -u_tol <= u <= 1.0 + u_tol:
        t_clamped = max(0.0, t)
        ix = ray_origin.x + t_clamped * rx
        iy = ray_origin.y + t_clamped * ry
        return Point(ix, iy), t_clamped

    return None


def _vkey(p: Point) -> Tuple[int, int]:
    return (round(p.x * 1000), round(p.y * 1000))


def _is_interior(p: Point, xmin: float, ymin: float, xmax: float, ymax: float) -> bool:
    return (xmin + 1.0 < p.x < xmax - 1.0) and (ymin + 1.0 < p.y < ymax - 1.0)


def _orient_edge_cw_around_site(site: Point, edge: VoronoiCellEdge) -> Tuple[Point, Point]:
    cross = (edge.p1.x - site.x) * (edge.p2.y - site.y) - (edge.p1.y - site.y) * (edge.p2.x - site.x)
    if cross >= 0:
        return edge.p1, edge.p2
    return edge.p2, edge.p1


def _build_site_cyclic_order(
    edges: List[VoronoiCellEdge],
    clockwise: bool,
    xmin: float, ymin: float, xmax: float, ymax: float
) -> Dict[Point, List[VoronoiCellEdge]]:
    site_edges: Dict[Point, List[VoronoiCellEdge]] = {}
    for e in edges:
        site_edges.setdefault(e.site_left, []).append(e)
        site_edges.setdefault(e.site_right, []).append(e)

    ordered: Dict[Point, List[VoronoiCellEdge]] = {}
    for site, elist in site_edges.items():
        if len(elist) <= 2:
            ordered[site] = elist
            continue

        start_map: Dict[Tuple[int, int], VoronoiCellEdge] = {}
        end_keys: Set[Tuple[int, int]] = set()
        oriented_info = []
        for e in elist:
            u, v = _orient_edge_cw_around_site(site, e)
            if not clockwise:
                u, v = v, u
            uk = _vkey(u)
            vk = _vkey(v)
            oriented_info.append((e, u, v, uk, vk))
            if _is_interior(u, xmin, ymin, xmax, ymax):
                start_map[uk] = e
            if _is_interior(v, xmin, ymin, xmax, ymax):
                end_keys.add(vk)

        starts = [info for info in oriented_info if info[3] not in end_keys]
        visited: Set[int] = set()
        chain: List[VoronoiCellEdge] = []

        for seed_list in (starts, oriented_info):
            for e, u, v, uk, vk in seed_list:
                if id(e) in visited:
                    continue
                cur_e = e
                cur_v = v
                cur_vk = vk
                while cur_e is not None and id(cur_e) not in visited:
                    visited.add(id(cur_e))
                    chain.append(cur_e)
                    if not _is_interior(cur_v, xmin, ymin, xmax, ymax):
                        break
                    nxt = start_map.get(cur_vk)
                    if nxt is None or id(nxt) in visited:
                        break
                    nu, nv = _orient_edge_cw_around_site(site, nxt)
                    if not clockwise:
                        nu, nv = nv, nu
                    cur_e = nxt
                    cur_v = nv
                    cur_vk = _vkey(nv)

        ordered[site] = chain

    return ordered


def _prune_side_edges(
    edges: List[VoronoiCellEdge],
    edge_cuts: Dict[int, List[Tuple[Point, Point, Point]]],
    is_left_side: bool,
    xmin: float, ymin: float, xmax: float, ymax: float
) -> List[VoronoiCellEdge]:
    kept: List[VoronoiCellEdge] = []
    uncut_indices: List[int] = []
    uncut_adj: Dict[Tuple[int, int], List[int]] = {}
    discard_vertex_queue = deque()
    visited_discard_vertices: Set[Tuple[int, int]] = set()
    vertex_hit_pairs: Dict[Tuple[int, int], List[Tuple[Point, Point, Point]]] = {}

    def _on_keep_side(pt: Point, hit_pt: Point, px: Point, py: Point) -> bool:
        val = (pt.x - hit_pt.x) * (py.x - px.x) + (pt.y - hit_pt.y) * (py.y - px.y)
        return (val <= 1e-6) if is_left_side else (val >= -1e-6)

    for idx, edge in enumerate(edges):
        cuts = edge_cuts.get(id(edge))
        if not cuts:
            uncut_indices.append(idx)
            if _is_interior(edge.p1, xmin, ymin, xmax, ymax):
                uncut_adj.setdefault(_vkey(edge.p1), []).append(idx)
            if _is_interior(edge.p2, xmin, ymin, xmax, ymax):
                uncut_adj.setdefault(_vkey(edge.p2), []).append(idx)
            continue

        dx = edge.p2.x - edge.p1.x
        dy = edge.p2.y - edge.p1.y
        len2 = dx * dx + dy * dy
        items = [(edge.p1, None, 0.0)]
        for c in cuts:
            pr = (c[0].x - edge.p1.x) * dx + (c[0].y - edge.p1.y) * dy
            if pr <= 0.0 or c[0].dist(edge.p1) < 1e-3:
                items.append((edge.p1, c, 0.0))
            elif pr >= len2 or c[0].dist(edge.p2) < 1e-3:
                items.append((edge.p2, c, len2))
            else:
                items.append((c[0], c, pr))
        items.append((edge.p2, None, len2))
        items.sort(key=lambda it: it[2])

        dedup = []
        for pt, cinfo, _ in items:
            if dedup and pt.dist(dedup[-1][0]) < 1e-6:
                if cinfo is not None and dedup[-1][1] is None:
                    dedup[-1] = (pt, cinfo)
                continue
            dedup.append((pt, cinfo))

        for hit_pt, px, py in cuts:
            if _is_interior(edge.p1, xmin, ymin, xmax, ymax) and hit_pt.dist(edge.p1) < 1e-3:
                vertex_hit_pairs.setdefault(_vkey(edge.p1), []).append((hit_pt, px, py))
            if _is_interior(edge.p2, xmin, ymin, xmax, ymax) and hit_pt.dist(edge.p2) < 1e-3:
                vertex_hit_pairs.setdefault(_vkey(edge.p2), []).append((hit_pt, px, py))

        for i in range(len(dedup) - 1):
            u, cu = dedup[i]
            v, cv = dedup[i + 1]
            if u.dist(v) <= 1e-7:
                continue
            cinfo = cu if cu is not None else cv
            if cinfo is None:
                continue
            hit_pt, px, py = cinfo
            mid = Point((u.x + v.x) / 2.0, (u.y + v.y) / 2.0)
            if _on_keep_side(mid, hit_pt, px, py):
                kept.append(VoronoiCellEdge(u, v, edge.site_left, edge.site_right))
            else:
                if i == 0 and cu is None and _is_interior(u, xmin, ymin, xmax, ymax):
                    vk = _vkey(u)
                    if vk not in visited_discard_vertices:
                        visited_discard_vertices.add(vk)
                        discard_vertex_queue.append(vk)
                if i == len(dedup) - 2 and cv is None and _is_interior(v, xmin, ymin, xmax, ymax):
                    vk = _vkey(v)
                    if vk not in visited_discard_vertices:
                        visited_discard_vertices.add(vk)
                        discard_vertex_queue.append(vk)

    discarded_uncut: Set[int] = set()

    for vk, hit_list in vertex_hit_pairs.items():
        for eidx in uncut_adj.get(vk, []):
            if eidx in discarded_uncut:
                continue
            e = edges[eidx]
            if _vkey(e.p1) == vk:
                v_at, v_other = e.p1, e.p2
            else:
                v_at, v_other = e.p2, e.p1
            edx = v_other.x - v_at.x
            edy = v_other.y - v_at.y
            elen = math.hypot(edx, edy)
            if elen > 1e-9:
                step = min(0.5 * elen, 1.0)
                test_pt = Point(v_at.x + edx * (step / elen), v_at.y + edy * (step / elen))
            else:
                test_pt = v_at
            own_dist = test_pt.dist(e.site_left)
            for hit_pt, px, py in hit_list:
                opp_site = py if is_left_side else px
                if test_pt.dist(opp_site) < own_dist - 1e-6:
                    discarded_uncut.add(eidx)
                    for ep in (e.p1, e.p2):
                        if _is_interior(ep, xmin, ymin, xmax, ymax):
                            ek = _vkey(ep)
                            if ek != vk and ek not in visited_discard_vertices:
                                visited_discard_vertices.add(ek)
                                discard_vertex_queue.append(ek)
                    break

    while discard_vertex_queue:
        vk = discard_vertex_queue.popleft()
        for eidx in uncut_adj.get(vk, []):
            if eidx in discarded_uncut:
                continue
            discarded_uncut.add(eidx)
            e = edges[eidx]
            for ep in (e.p1, e.p2):
                if _is_interior(ep, xmin, ymin, xmax, ymax):
                    ek = _vkey(ep)
                    if ek not in visited_discard_vertices:
                        visited_discard_vertices.add(ek)
                        discard_vertex_queue.append(ek)

    for eidx in uncut_indices:
        if eidx not in discarded_uncut:
            kept.append(edges[eidx])

    return kept


def construct_hyperplane(
    sl_points: List[Point],
    sr_points: List[Point],
    left_edges: List[VoronoiCellEdge],
    right_edges: List[VoronoiCellEdge],
    hull_left: List[Point],
    hull_right: List[Point],
    xmin=0.0, ymin=0.0, xmax=600.0, ymax=600.0,
    return_history: bool = False,
    tangents: Optional[Tuple[Tuple[Point, Point], Tuple[Point, Point]]] = None,
    return_hp_cell_edges: bool = False
) -> Tuple:
    if tangents is None:
        (pa, pb), (pc, pd) = find_common_tangents(hull_left, hull_right)
    else:
        (pa, pb), (pc, pd) = tangents
    target_pt = Point((pc.x + pd.x) / 2.0, (pc.y + pd.y) / 2.0)

    left_site_edges = _build_site_cyclic_order(left_edges, True, xmin, ymin, xmax, ymax)
    right_site_edges = _build_site_cyclic_order(right_edges, False, xmin, ymin, xmax, ymax)

    left_scan_idx: Dict[Point, int] = {}
    right_scan_idx: Dict[Point, int] = {}

    px = pa
    py = pb

    hp_edges: List[Edge] = []
    hp_cell_edges: List[VoronoiCellEdge] = []
    hp_history: List[Dict] = []

    _, (init_rx, init_ry) = get_downward_bisector_ray(pa, pb, None, target_pt, xmin, ymin, xmax, ymax)
    init_mx = (pa.x + pb.x) / 2.0
    init_my = (pa.y + pb.y) / 2.0
    box_pts = clip_line_to_box(init_mx, init_my, init_rx, init_ry, xmin, ymin, xmax, ymax)

    if box_pts:
        def proj(pt):
            return (pt[0] - init_mx) * init_rx + (pt[1] - init_my) * init_ry
        sorted_box = sorted(box_pts, key=proj)
        v_curr = Point(sorted_box[0][0], sorted_box[0][1])
    else:
        v_curr = Point(init_mx, init_my)

    hp_history.append({
        "type": "start",
        "pa": pa,
        "pb": pb,
        "entry_pt": v_curr,
        "dir": (init_rx, init_ry)
    })

    edge_cuts: Dict[int, List[Tuple[Point, Point, Point]]] = {}
    just_crossed: Set[int] = set()

    max_steps = (len(sl_points) + len(sr_points)) * 4 + 10
    step_count = 0

    def _find_best_hit_for_site(
        site: Point,
        side_label: str,
        site_map: Dict[Point, List[VoronoiCellEdge]],
        scan_ptr: Dict[Point, int],
        ray_origin: Point,
        ray_dir: Tuple[float, float]
    ):
        elist = site_map.get(site)
        if not elist:
            return []
        rx, ry = ray_dir
        n_e = len(elist)
        start_i = scan_ptr.get(site, 0)
        best_t = float('inf')
        best_hits = []
        best_idx = start_i

        for offset in range(n_e):
            idx = (start_i + offset) % n_e
            edge = elist[idx]
            if id(edge) in just_crossed:
                continue
            other_site = edge.site_right if edge.site_left == site else edge.site_left
            if (other_site.x - site.x) * rx + (other_site.y - site.y) * ry <= 1e-9:
                continue
            res = ray_segment_intersection(ray_origin, ray_dir, edge.p1, edge.p2)
            if res is not None:
                hit_pt, t_val = res
                if t_val < best_t - 1e-6:
                    best_t = t_val
                    best_hits = [(t_val, hit_pt, side_label, edge, other_site, idx)]
                    best_idx = idx
                elif abs(t_val - best_t) <= 1e-6:
                    best_hits.append((t_val, hit_pt, side_label, edge, other_site, idx))
            elif best_hits and offset > 2:
                break

        if best_hits:
            scan_ptr[site] = best_idx
        return best_hits

    while step_count < max_steps:
        step_count += 1

        ray_origin, (rx, ry) = get_downward_bisector_ray(px, py, v_curr, target_pt, xmin, ymin, xmax, ymax)

        if px == pc and py == pd and step_count > 1:
            clipped = clip_ray_to_box(ray_origin.x, ray_origin.y, rx, ry, xmin, ymin, xmax, ymax)
            if clipped:
                p_start, p_end = clipped
                hp_edges.append(Edge(p_start[0], p_start[1], p_end[0], p_end[1]))
                hp_cell_edges.append(VoronoiCellEdge(Point(p_start[0], p_start[1]), Point(p_end[0], p_end[1]), px, py))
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

        hits_l = _find_best_hit_for_site(px, 'LEFT', left_site_edges, left_scan_idx, ray_origin, (rx, ry))
        hits_r = _find_best_hit_for_site(py, 'RIGHT', right_site_edges, right_scan_idx, ray_origin, (rx, ry))
        hits = hits_l + hits_r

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
                just_crossed.clear()
                continue
            else:
                clipped = clip_ray_to_box(ray_origin.x, ray_origin.y, rx, ry, xmin, ymin, xmax, ymax)
                if clipped:
                    p_start, p_end = clipped
                    hp_edges.append(Edge(p_start[0], p_start[1], p_end[0], p_end[1]))
                    hp_cell_edges.append(VoronoiCellEdge(Point(p_start[0], p_start[1]), Point(p_end[0], p_end[1]), px, py))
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

        hits.sort(key=lambda item: item[0])
        best_t = hits[0][0]
        simultaneous = [h for h in hits if abs(h[0] - best_t) < 1e-5]
        best_hit_pt = hits[0][1]

        if ray_origin.dist(best_hit_pt) > 1e-7:
            hp_edges.append(Edge(ray_origin.x, ray_origin.y, best_hit_pt.x, best_hit_pt.y))
            hp_cell_edges.append(VoronoiCellEdge(ray_origin, best_hit_pt, px, py))

        cur_px, cur_py = px, py
        next_just_crossed: Set[int] = set()
        cand_left: List[Point] = []
        cand_right: List[Point] = []

        for _, hit_pt, side, edge, other_site, _ in simultaneous:
            edge_cuts.setdefault(id(edge), []).append((hit_pt, cur_px, cur_py))
            next_just_crossed.add(id(edge))
            hp_history.append({
                "type": "hit",
                "step_no": step_count,
                "hit_pt": hit_pt,
                "side": side,
                "edge": edge,
                "edge_sites": (edge.site_left, edge.site_right),
                "old_site": cur_px if side == 'LEFT' else cur_py,
                "new_site": other_site,
                "current_pair": (cur_px, cur_py),
                "next_pair": (other_site if side == 'LEFT' else cur_px, other_site if side == 'RIGHT' else cur_py)
            })
            if side == 'LEFT':
                if other_site not in cand_left:
                    cand_left.append(other_site)
            else:
                if other_site not in cand_right:
                    cand_right.append(other_site)

        left_opts = cand_left if cand_left else [cur_px]
        right_opts = cand_right if cand_right else [cur_py]
        new_px, new_py = left_opts[-1], right_opts[-1]
        if len(left_opts) > 1 or len(right_opts) > 1:
            all_cands = left_opts + right_opts
            best_pair = None
            best_margin = float('inf')
            for c_px in left_opts:
                for c_py in right_opts:
                    _, (crx, cry) = get_downward_bisector_ray(c_px, c_py, best_hit_pt, target_pt, xmin, ymin, xmax, ymax)
                    ref_dot = (c_px.x - best_hit_pt.x) * crx + (c_px.y - best_hit_pt.y) * cry
                    max_excess = max(
                        ((s.x - best_hit_pt.x) * crx + (s.y - best_hit_pt.y) * cry) - ref_dot
                        for s in all_cands
                    )
                    if max_excess < best_margin:
                        best_margin = max_excess
                        best_pair = (c_px, c_py)
            if best_pair is not None:
                new_px, new_py = best_pair

        px, py = new_px, new_py
        just_crossed = next_just_crossed
        v_curr = best_hit_pt

    kept_left = _prune_side_edges(left_edges, edge_cuts, True, xmin, ymin, xmax, ymax)
    kept_right = _prune_side_edges(right_edges, edge_cuts, False, xmin, ymin, xmax, ymax)

    if return_hp_cell_edges:
        if return_history:
            return hp_edges, kept_left, kept_right, hp_history, hp_cell_edges
        return hp_edges, kept_left, kept_right, hp_cell_edges

    if return_history:
        return hp_edges, kept_left, kept_right, hp_history
    return hp_edges, kept_left, kept_right
