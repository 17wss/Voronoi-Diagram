#include "hyperplane.hpp"

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <deque>
#include <limits>
#include <unordered_map>
#include <unordered_set>
#include <utility>

namespace vd {

namespace {

struct CutInfo {
    Pt hit_pt;
    int px;
    int py;
};

struct Hit {
    double t;
    Pt pt;
    bool is_left;
    int edge_idx;
    int other_site;
    int scan_idx;
};

inline void get_downward_bisector_dir(const Pt& px, const Pt& py, double& rx, double& ry) noexcept {
    double dx = py.x - px.x;
    double dy = py.y - px.y;
    rx = -dy;
    ry = dx;
    double norm = std::hypot(rx, ry);
    if (norm > EPS) {
        rx /= norm;
        ry /= norm;
    }
    if (ry < -EPS) {
        rx = -rx;
        ry = -ry;
    }
}

inline bool ray_segment_intersection(
    const Pt& origin, double rx, double ry,
    const Pt& p1, const Pt& p2,
    Pt& hit_pt, double& t_out
) noexcept {
    double sx = p2.x - p1.x;
    double sy = p2.y - p1.y;
    double denom = rx * sy - ry * sx;
    if (std::fabs(denom) < 1e-11) return false;
    double dx = p1.x - origin.x;
    double dy = p1.y - origin.y;
    double t = (dx * sy - dy * sx) / denom;
    double u = (dx * ry - dy * rx) / denom;
    double seg_len = std::hypot(sx, sy);
    double u_tol = (seg_len > 1.0) ? (1e-4 / seg_len) : 1e-4;
    // (rx, ry) is unit length, so t is a spatial distance; allow 1e-4 px of backward
    // drift (accumulated rounding of the traced vertex at highly cocircular vertices).
    if (t >= -1e-4 && u >= -u_tol && u <= 1.0 + u_tol) {
        t_out = (t > 0.0) ? t : 0.0;
        hit_pt = {origin.x + t_out * rx, origin.y + t_out * ry};
        return true;
    }
    return false;
}

inline void orient_edge_around_site(const Pt& site, const CellEdge& e, bool clockwise, Pt& u, Pt& v) noexcept {
    double cr = (e.p1.x - site.x) * (e.p2.y - site.y) - (e.p1.y - site.y) * (e.p2.x - site.x);
    if ((cr >= 0.0) == clockwise) {
        u = e.p1;
        v = e.p2;
    } else {
        u = e.p2;
        v = e.p1;
    }
}

void build_site_cyclic_order(
    const std::vector<Pt>& pts,
    const std::vector<CellEdge>& edges,
    int site_offset, int site_count,
    bool clockwise,
    double xmin, double ymin, double xmax, double ymax,
    std::vector<std::vector<int>>& ordered
) {
    std::vector<std::vector<int>> buckets(site_count);
    for (int ei = 0; ei < static_cast<int>(edges.size()); ++ei) {
        int sl = edges[ei].s_left - site_offset;
        int sr = edges[ei].s_right - site_offset;
        if (sl >= 0 && sl < site_count) buckets[sl].push_back(ei);
        if (sr >= 0 && sr < site_count) buckets[sr].push_back(ei);
    }

    ordered.assign(site_count, {});
    for (int local_s = 0; local_s < site_count; ++local_s) {
        const auto& elist = buckets[local_s];
        if (elist.size() <= 2) {
            ordered[local_s] = elist;
            continue;
        }
        const Pt& site = pts[site_offset + local_s];
        struct Info {
            int ei;
            Pt u, v;
            VKey uk, vk;
        };
        std::vector<Info> infos;
        infos.reserve(elist.size());
        std::unordered_map<VKey, int, VKeyHash> start_map;
        start_map.reserve(elist.size() * 2);
        std::unordered_set<VKey, VKeyHash> end_keys;
        end_keys.reserve(elist.size() * 2);

        for (int ei : elist) {
            Pt u, v;
            orient_edge_around_site(site, edges[ei], clockwise, u, v);
            VKey uk = vkey(u), vk = vkey(v);
            infos.push_back({ei, u, v, uk, vk});
            if (is_interior(u, xmin, ymin, xmax, ymax)) start_map[uk] = ei;
            if (is_interior(v, xmin, ymin, xmax, ymax)) end_keys.insert(vk);
        }

        std::unordered_set<int> visited;
        visited.reserve(elist.size() * 2);
        std::vector<int> chain;
        chain.reserve(elist.size());

        auto trace_from = [&](int start_ei, Pt cur_v, VKey cur_vk) {
            int cur_ei = start_ei;
            while (cur_ei >= 0 && visited.find(cur_ei) == visited.end()) {
                visited.insert(cur_ei);
                chain.push_back(cur_ei);
                if (!is_interior(cur_v, xmin, ymin, xmax, ymax)) break;
                auto it = start_map.find(cur_vk);
                if (it == start_map.end() || visited.find(it->second) != visited.end()) break;
                int nxt = it->second;
                Pt nu, nv;
                orient_edge_around_site(site, edges[nxt], clockwise, nu, nv);
                cur_ei = nxt;
                cur_v = nv;
                cur_vk = vkey(nv);
            }
        };

        for (const auto& info : infos) {
            if (end_keys.find(info.uk) == end_keys.end()) {
                trace_from(info.ei, info.v, info.vk);
            }
        }
        for (const auto& info : infos) {
            if (visited.find(info.ei) == visited.end()) {
                trace_from(info.ei, info.v, info.vk);
            }
        }
        ordered[local_s] = std::move(chain);
    }
}

std::vector<CellEdge> prune_side_edges(
    const std::vector<Pt>& pts,
    const std::vector<CellEdge>& edges,
    const std::vector<std::vector<CutInfo>>& edge_cuts,
    bool is_left_side,
    double xmin, double ymin, double xmax, double ymax
) {
    std::vector<CellEdge> kept;
    kept.reserve(edges.size());
    std::vector<int> uncut_indices;
    uncut_indices.reserve(edges.size());
    std::unordered_map<VKey, std::vector<int>, VKeyHash> uncut_adj;
    std::deque<VKey> discard_q;
    std::unordered_set<VKey, VKeyHash> visited_discard;
    std::unordered_map<VKey, std::vector<CutInfo>, VKeyHash> vertex_hit_pairs;

    auto on_keep_side = [&](const Pt& pt, const CutInfo& ci) noexcept -> bool {
        const Pt& px = pts[ci.px];
        const Pt& py = pts[ci.py];
        double val = (pt.x - ci.hit_pt.x) * (py.x - px.x) + (pt.y - ci.hit_pt.y) * (py.y - px.y);
        return is_left_side ? (val <= 1e-6) : (val >= -1e-6);
    };

    for (int idx = 0; idx < static_cast<int>(edges.size()); ++idx) {
        const auto& cuts = edge_cuts[idx];
        const CellEdge& edge = edges[idx];
        if (cuts.empty()) {
            uncut_indices.push_back(idx);
            if (is_interior(edge.p1, xmin, ymin, xmax, ymax)) uncut_adj[vkey(edge.p1)].push_back(idx);
            if (is_interior(edge.p2, xmin, ymin, xmax, ymax)) uncut_adj[vkey(edge.p2)].push_back(idx);
            continue;
        }

        double dx = edge.p2.x - edge.p1.x;
        double dy = edge.p2.y - edge.p1.y;
        double len2 = dx * dx + dy * dy;
        struct Item {
            Pt pt;
            bool has_cut;
            CutInfo ci;
            double proj;
        };
        std::vector<Item> items;
        items.reserve(cuts.size() + 2);
        items.push_back({edge.p1, false, {}, 0.0});
        for (const auto& c : cuts) {
            double pr = (c.hit_pt.x - edge.p1.x) * dx + (c.hit_pt.y - edge.p1.y) * dy;
            if (pr <= 0.0 || dist_pt(c.hit_pt, edge.p1) < 1e-3) {
                items.push_back({edge.p1, true, c, 0.0});
            } else if (pr >= len2 || dist_pt(c.hit_pt, edge.p2) < 1e-3) {
                items.push_back({edge.p2, true, c, len2});
            } else {
                items.push_back({c.hit_pt, true, c, pr});
            }
        }
        items.push_back({edge.p2, false, {}, len2});
        std::sort(items.begin(), items.end(), [](const Item& a, const Item& b) { return a.proj < b.proj; });

        std::vector<Item> dedup;
        dedup.reserve(items.size());
        for (const auto& it : items) {
            if (!dedup.empty() && dist_pt(it.pt, dedup.back().pt) < 1e-6) {
                if (it.has_cut && !dedup.back().has_cut) {
                    dedup.back() = it;
                }
                continue;
            }
            dedup.push_back(it);
        }

        for (const auto& c : cuts) {
            if (is_interior(edge.p1, xmin, ymin, xmax, ymax) && dist_pt(c.hit_pt, edge.p1) < 1e-3) {
                vertex_hit_pairs[vkey(edge.p1)].push_back(c);
            }
            if (is_interior(edge.p2, xmin, ymin, xmax, ymax) && dist_pt(c.hit_pt, edge.p2) < 1e-3) {
                vertex_hit_pairs[vkey(edge.p2)].push_back(c);
            }
        }

        for (size_t i = 0; i + 1 < dedup.size(); ++i) {
            const auto& u = dedup[i];
            const auto& v = dedup[i + 1];
            if (dist_pt(u.pt, v.pt) <= 1e-7) continue;
            if (!u.has_cut && !v.has_cut) continue;
            const CutInfo& ci = u.has_cut ? u.ci : v.ci;
            Pt mid = {0.5 * (u.pt.x + v.pt.x), 0.5 * (u.pt.y + v.pt.y)};
            if (on_keep_side(mid, ci)) {
                kept.push_back({u.pt, v.pt, edge.s_left, edge.s_right});
            } else {
                if (i == 0 && !u.has_cut && is_interior(u.pt, xmin, ymin, xmax, ymax)) {
                    VKey vk = vkey(u.pt);
                    if (visited_discard.insert(vk).second) discard_q.push_back(vk);
                }
                if (i == dedup.size() - 2 && !v.has_cut && is_interior(v.pt, xmin, ymin, xmax, ymax)) {
                    VKey vk = vkey(v.pt);
                    if (visited_discard.insert(vk).second) discard_q.push_back(vk);
                }
            }
        }
    }

    std::vector<uint8_t> discarded_uncut(edges.size(), 0);

    for (const auto& kv : vertex_hit_pairs) {
        auto it_adj = uncut_adj.find(kv.first);
        if (it_adj == uncut_adj.end()) continue;
        for (int eidx : it_adj->second) {
            if (discarded_uncut[eidx]) continue;
            const CellEdge& e = edges[eidx];
            bool p1_is_vk = (vkey(e.p1) == kv.first);
            const Pt& v_at = p1_is_vk ? e.p1 : e.p2;
            const Pt& v_other = p1_is_vk ? e.p2 : e.p1;
            double edx = v_other.x - v_at.x;
            double edy = v_other.y - v_at.y;
            double elen = std::hypot(edx, edy);
            Pt test_pt = v_at;
            if (elen > 1e-9) {
                double step = std::min(0.5 * elen, 1.0);
                test_pt = {v_at.x + edx * (step / elen), v_at.y + edy * (step / elen)};
            }
            double own_dist = dist_pt(test_pt, pts[e.s_left]);
            for (const auto& ci : kv.second) {
                const Pt& opp_site = is_left_side ? pts[ci.py] : pts[ci.px];
                if (dist_pt(test_pt, opp_site) < own_dist - 1e-6) {
                    discarded_uncut[eidx] = 1;
                    const Pt eps[2] = {e.p1, e.p2};
                    for (const Pt& ep : eps) {
                        if (is_interior(ep, xmin, ymin, xmax, ymax)) {
                            VKey ek = vkey(ep);
                            if (!(ek == kv.first) && visited_discard.insert(ek).second) {
                                discard_q.push_back(ek);
                            }
                        }
                    }
                    break;
                }
            }
        }
    }

    while (!discard_q.empty()) {
        VKey vk = discard_q.front();
        discard_q.pop_front();
        auto it_adj = uncut_adj.find(vk);
        if (it_adj == uncut_adj.end()) continue;
        for (int eidx : it_adj->second) {
            if (discarded_uncut[eidx]) continue;
            discarded_uncut[eidx] = 1;
            const CellEdge& e = edges[eidx];
            const Pt eps[2] = {e.p1, e.p2};
            for (const Pt& ep : eps) {
                if (is_interior(ep, xmin, ymin, xmax, ymax)) {
                    VKey ek = vkey(ep);
                    if (visited_discard.insert(ek).second) {
                        discard_q.push_back(ek);
                    }
                }
            }
        }
    }

    for (int eidx : uncut_indices) {
        if (!discarded_uncut[eidx]) kept.push_back(edges[eidx]);
    }
    return kept;
}

}  // namespace

std::vector<CellEdge> merge_with_hyperplane(
    const std::vector<Pt>& pts,
    int l_start, int mid, int r_end,
    const std::vector<CellEdge>& left_edges,
    const std::vector<CellEdge>& right_edges,
    const Tangents& tan,
    double xmin, double ymin, double xmax, double ymax
) {
    int nl_pts = mid - l_start;
    int nr_pts = r_end - mid;

    std::vector<std::vector<int>> left_site_edges;
    std::vector<std::vector<int>> right_site_edges;
    build_site_cyclic_order(pts, left_edges, l_start, nl_pts, true, xmin, ymin, xmax, ymax, left_site_edges);
    build_site_cyclic_order(pts, right_edges, mid, nr_pts, false, xmin, ymin, xmax, ymax, right_site_edges);

    std::vector<int> left_scan_idx(nl_pts, 0);
    std::vector<int> right_scan_idx(nr_pts, 0);

    int px = tan.pa;
    int py = tan.pb;

    double init_rx = 0.0, init_ry = 0.0;
    get_downward_bisector_dir(pts[tan.pa], pts[tan.pb], init_rx, init_ry);
    double init_mx = 0.5 * (pts[tan.pa].x + pts[tan.pb].x);
    double init_my = 0.5 * (pts[tan.pa].y + pts[tan.pb].y);
    Pt b1, b2, v_curr = {init_mx, init_my};
    if (clip_line_to_box(init_mx, init_my, init_rx, init_ry, xmin, ymin, xmax, ymax, b1, b2)) {
        double p1 = (b1.x - init_mx) * init_rx + (b1.y - init_my) * init_ry;
        double p2 = (b2.x - init_mx) * init_rx + (b2.y - init_my) * init_ry;
        v_curr = (p1 <= p2) ? b1 : b2;
    }

    std::vector<CellEdge> hp_cells;
    hp_cells.reserve(static_cast<size_t>(nl_pts + nr_pts) * 2);
    std::vector<std::vector<CutInfo>> left_cuts(left_edges.size());
    std::vector<std::vector<CutInfo>> right_cuts(right_edges.size());

    std::vector<std::pair<bool, int>> just_crossed;
    auto is_just_crossed = [&](bool is_left, int eidx) noexcept -> bool {
        for (const auto& jc : just_crossed) {
            if (jc.first == is_left && jc.second == eidx) return true;
        }
        return false;
    };

    auto find_best_hit = [&](
        int site_id, int offset_base, bool is_left,
        const std::vector<CellEdge>& edges,
        const std::vector<std::vector<int>>& site_map,
        std::vector<int>& scan_ptr,
        const Pt& origin, double rx, double ry,
        std::vector<Hit>& out_hits
    ) {
        int local_s = site_id - offset_base;
        const auto& elist = site_map[local_s];
        int ne = static_cast<int>(elist.size());
        if (ne == 0) return;
        int start_i = scan_ptr[local_s];
        double best_t = std::numeric_limits<double>::infinity();
        size_t base_out = out_hits.size();
        int best_idx = start_i;
        const Pt& s_pt = pts[site_id];

        for (int off = 0; off < ne; ++off) {
            int idx = (start_i + off) % ne;
            int eidx = elist[idx];
            if (is_just_crossed(is_left, eidx)) continue;
            const CellEdge& e = edges[eidx];
            int other_s = (e.s_left == site_id) ? e.s_right : e.s_left;
            const Pt& o_pt = pts[other_s];
            if ((o_pt.x - s_pt.x) * rx + (o_pt.y - s_pt.y) * ry <= 1e-9) continue;

            Pt hpt;
            double t_val = 0.0;
            if (ray_segment_intersection(origin, rx, ry, e.p1, e.p2, hpt, t_val)) {
                if (t_val < best_t - 1e-6) {
                    best_t = t_val;
                    out_hits.resize(base_out);
                    out_hits.push_back({t_val, hpt, is_left, eidx, other_s, idx});
                    best_idx = idx;
                } else if (std::fabs(t_val - best_t) <= 1e-6) {
                    out_hits.push_back({t_val, hpt, is_left, eidx, other_s, idx});
                }
            } else if (out_hits.size() > base_out && off > 2) {
                break;
            }
        }
        if (out_hits.size() > base_out) {
            scan_ptr[local_s] = best_idx;
        }
    };

    int max_steps = (nl_pts + nr_pts) * 4 + 10;
    std::vector<Hit> hits;
    hits.reserve(8);

    for (int step = 1; step <= max_steps; ++step) {
        double rx = 0.0, ry = 0.0;
        get_downward_bisector_dir(pts[px], pts[py], rx, ry);

        if (px == tan.pc && py == tan.pd && step > 1) {
            Pt a, b;
            if (clip_ray_to_box(v_curr.x, v_curr.y, rx, ry, xmin, ymin, xmax, ymax, a, b)) {
                hp_cells.push_back({a, b, px, py});
            }
            break;
        }

        hits.clear();
        find_best_hit(px, l_start, true, left_edges, left_site_edges, left_scan_idx, v_curr, rx, ry, hits);
        find_best_hit(py, mid, false, right_edges, right_site_edges, right_scan_idx, v_curr, rx, ry, hits);

        if (hits.empty()) {
            if (px != tan.pc || py != tan.pd) {
                px = tan.pc;
                py = tan.pd;
                just_crossed.clear();
                continue;
            } else {
                Pt a, b;
                if (clip_ray_to_box(v_curr.x, v_curr.y, rx, ry, xmin, ymin, xmax, ymax, a, b)) {
                    hp_cells.push_back({a, b, px, py});
                }
                break;
            }
        }

        std::sort(hits.begin(), hits.end(), [](const Hit& a, const Hit& b) { return a.t < b.t; });
        double best_t = hits[0].t;
        Pt best_hit_pt = hits[0].pt;

        if (dist_pt(v_curr, best_hit_pt) > 1e-7) {
            hp_cells.push_back({v_curr, best_hit_pt, px, py});
        }

        int cur_px = px, cur_py = py;
        just_crossed.clear();
        std::vector<int> cand_left;
        std::vector<int> cand_right;

        for (const auto& h : hits) {
            if (std::fabs(h.t - best_t) >= 1e-5) break;
            if (h.is_left) {
                left_cuts[h.edge_idx].push_back({h.pt, cur_px, cur_py});
                if (std::find(cand_left.begin(), cand_left.end(), h.other_site) == cand_left.end()) {
                    cand_left.push_back(h.other_site);
                }
            } else {
                right_cuts[h.edge_idx].push_back({h.pt, cur_px, cur_py});
                if (std::find(cand_right.begin(), cand_right.end(), h.other_site) == cand_right.end()) {
                    cand_right.push_back(h.other_site);
                }
            }
            just_crossed.push_back({h.is_left, h.edge_idx});
        }

        if (cand_left.empty()) cand_left.push_back(cur_px);
        if (cand_right.empty()) cand_right.push_back(cur_py);
        int new_px = cand_left.back();
        int new_py = cand_right.back();

        if (cand_left.size() > 1 || cand_right.size() > 1) {
            double best_margin = 1e300;
            for (int c_px : cand_left) {
                for (int c_py : cand_right) {
                    double crx = 0.0, cry = 0.0;
                    get_downward_bisector_dir(pts[c_px], pts[c_py], crx, cry);
                    double ref_dot = (pts[c_px].x - best_hit_pt.x) * crx + (pts[c_px].y - best_hit_pt.y) * cry;
                    double max_excess = -1e300;
                    for (int s : cand_left) {
                        double ex = ((pts[s].x - best_hit_pt.x) * crx + (pts[s].y - best_hit_pt.y) * cry) - ref_dot;
                        if (ex > max_excess) max_excess = ex;
                    }
                    for (int s : cand_right) {
                        double ex = ((pts[s].x - best_hit_pt.x) * crx + (pts[s].y - best_hit_pt.y) * cry) - ref_dot;
                        if (ex > max_excess) max_excess = ex;
                    }
                    if (max_excess < best_margin) {
                        best_margin = max_excess;
                        new_px = c_px;
                        new_py = c_py;
                    }
                }
            }
        }

        px = new_px;
        py = new_py;
        v_curr = best_hit_pt;
    }

    auto kept_l = prune_side_edges(pts, left_edges, left_cuts, true, xmin, ymin, xmax, ymax);
    auto kept_r = prune_side_edges(pts, right_edges, right_cuts, false, xmin, ymin, xmax, ymax);

    std::vector<CellEdge> merged;
    merged.reserve(hp_cells.size() + kept_l.size() + kept_r.size());
    merged.insert(merged.end(), hp_cells.begin(), hp_cells.end());
    merged.insert(merged.end(), kept_l.begin(), kept_l.end());
    merged.insert(merged.end(), kept_r.begin(), kept_r.end());
    return merged;
}

}  // namespace vd
