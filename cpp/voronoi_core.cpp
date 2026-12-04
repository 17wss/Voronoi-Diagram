#include <algorithm>
#include <cmath>
#include <cstdint>
#include <deque>
#include <limits>
#include <unordered_map>
#include <unordered_set>
#include <utility>
#include <vector>

namespace {

constexpr double EPS = 1e-7;
constexpr double BMIN = -5e8;
constexpr double BMAX = 5e8;

struct Pt {
    double x;
    double y;
};

struct EdgeOut {
    double x1, y1, x2, y2;
};

struct CellEdge {
    Pt p1;
    Pt p2;
    int s_left;
    int s_right;
};

struct VKey {
    int64_t x;
    int64_t y;
    bool operator==(const VKey& o) const noexcept { return x == o.x && y == o.y; }
};

struct VKeyHash {
    size_t operator()(const VKey& k) const noexcept {
        uint64_t h1 = static_cast<uint64_t>(k.x) * 0x9e3779b97f4a7c15ULL;
        uint64_t h2 = static_cast<uint64_t>(k.y) * 0xbf58476d1ce4e5b9ULL;
        return static_cast<size_t>(h1 ^ (h2 + 0x9e3779b97f4a7c15ULL + (h1 << 6) + (h1 >> 2)));
    }
};

inline VKey vkey(const Pt& p) noexcept {
    return {static_cast<int64_t>(std::llround(p.x * 1000.0)),
            static_cast<int64_t>(std::llround(p.y * 1000.0))};
}

inline double dist_pt(const Pt& a, const Pt& b) noexcept {
    return std::hypot(a.x - b.x, a.y - b.y);
}

inline double cross_pt(const Pt& o, const Pt& a, const Pt& b) noexcept {
    return (a.x - o.x) * (b.y - o.y) - (a.y - o.y) * (b.x - o.x);
}

inline bool is_interior(const Pt& p, double xmin, double ymin, double xmax, double ymax) noexcept {
    return (p.x > xmin + 1.0 && p.x < xmax - 1.0 && p.y > ymin + 1.0 && p.y < ymax - 1.0);
}

bool clip_line_to_box(
    double px, double py, double dx, double dy,
    double xmin, double ymin, double xmax, double ymax,
    Pt& out1, Pt& out2
) noexcept {
    double t_min = -1e12;
    double t_max = 1e12;

    const double p_arr[4] = {-dx, dx, -dy, dy};
    const double q_arr[4] = {px - xmin, xmax - px, py - ymin, ymax - py};

    for (int i = 0; i < 4; ++i) {
        double p = p_arr[i];
        double q = q_arr[i];
        if (std::fabs(p) < EPS) {
            if (q < 0.0) return false;
        } else {
            double t = q / p;
            if (p < 0.0) {
                if (t > t_min) t_min = t;
            } else {
                if (t < t_max) t_max = t;
            }
        }
    }
    if (t_min > t_max + EPS) return false;

    out1 = {px + t_min * dx, py + t_min * dy};
    out2 = {px + t_max * dx, py + t_max * dy};
    return true;
}

bool clip_ray_to_box(
    double ox, double oy, double dx, double dy,
    double xmin, double ymin, double xmax, double ymax,
    Pt& out1, Pt& out2
) noexcept {
    double t_min = 0.0;
    double t_max = 1e12;

    const double p_arr[4] = {-dx, dx, -dy, dy};
    const double q_arr[4] = {ox - xmin, xmax - ox, oy - ymin, ymax - oy};

    for (int i = 0; i < 4; ++i) {
        double p = p_arr[i];
        double q = q_arr[i];
        if (std::fabs(p) < EPS) {
            if (q < 0.0) return false;
        } else {
            double t = q / p;
            if (p < 0.0) {
                if (t > t_min) t_min = t;
            } else {
                if (t < t_max) t_max = t;
            }
        }
    }
    if (t_min > t_max + EPS) return false;

    out1 = {ox + t_min * dx, oy + t_min * dy};
    out2 = {ox + t_max * dx, oy + t_max * dy};
    return true;
}

bool clip_edge_to_box(
    const Pt& a, const Pt& b,
    double xmin, double ymin, double xmax, double ymax,
    EdgeOut& out
) noexcept {
    double dx = b.x - a.x;
    double dy = b.y - a.y;
    double t0 = 0.0, t1 = 1.0;

    const double p_arr[4] = {-dx, dx, -dy, dy};
    const double q_arr[4] = {a.x - xmin, xmax - a.x, a.y - ymin, ymax - a.y};

    for (int i = 0; i < 4; ++i) {
        double p = p_arr[i];
        double q = q_arr[i];
        if (std::fabs(p) < 1e-12) {
            if (q < -1e-9) return false;
        } else {
            double t = q / p;
            if (p < 0.0) {
                if (t > t0) t0 = t;
            } else {
                if (t < t1) t1 = t;
            }
        }
    }
    if (t0 > t1 + 1e-9) return false;
    t0 = std::max(0.0, std::min(1.0, t0));
    t1 = std::max(0.0, std::min(1.0, t1));

    double nx1 = a.x + t0 * dx;
    double ny1 = a.y + t0 * dy;
    double nx2 = a.x + t1 * dx;
    double ny2 = a.y + t1 * dy;
    if ((nx2 - nx1) * (nx2 - nx1) + (ny2 - ny1) * (ny2 - ny1) < 0.25) return false;

    if (nx1 > nx2 + 1e-9 || (std::fabs(nx1 - nx2) <= 1e-9 && ny1 > ny2)) {
        std::swap(nx1, nx2);
        std::swap(ny1, ny2);
    }
    out = {nx1, ny1, nx2, ny2};
    return true;
}

bool compute_circumcenter(const Pt& p1, const Pt& p2, const Pt& p3, Pt& cc) noexcept {
    double d = 2.0 * (p1.x * (p2.y - p3.y) + p2.x * (p3.y - p1.y) + p3.x * (p1.y - p2.y));
    if (std::fabs(d) < 1e-9) return false;
    double p1s = p1.x * p1.x + p1.y * p1.y;
    double p2s = p2.x * p2.x + p2.y * p2.y;
    double p3s = p3.x * p3.x + p3.y * p3.y;
    cc.x = (p1s * (p2.y - p3.y) + p2s * (p3.y - p1.y) + p3s * (p1.y - p2.y)) / d;
    cc.y = (p1s * (p3.x - p2.x) + p2s * (p1.x - p3.x) + p3s * (p2.x - p1.x)) / d;
    return true;
}

std::vector<CellEdge> base_case_cell_edges(
    const std::vector<Pt>& pts, int l_idx, int r_idx,
    double xmin, double ymin, double xmax, double ymax
) {
    int n = r_idx - l_idx;
    std::vector<CellEdge> res;
    if (n <= 1) return res;

    if (n == 2) {
        int i1 = l_idx, i2 = l_idx + 1;
        const Pt& p1 = pts[i1];
        const Pt& p2 = pts[i2];
        double mx = 0.5 * (p1.x + p2.x);
        double my = 0.5 * (p1.y + p2.y);
        double dx = p2.x - p1.x;
        double dy = p2.y - p1.y;
        Pt a, b;
        if (clip_line_to_box(mx, my, -dy, dx, xmin, ymin, xmax, ymax, a, b)) {
            if (dist_pt(a, b) > EPS) {
                res.push_back({a, b, i1, i2});
            }
        }
        return res;
    }

    int i1 = l_idx, i2 = l_idx + 1, i3 = l_idx + 2;
    const Pt& p1 = pts[i1];
    const Pt& p2 = pts[i2];
    const Pt& p3 = pts[i3];
    double cr = cross_pt(p1, p2, p3);
    if (std::fabs(cr) < 1e-5) {
        double dx = p2.x - p1.x;
        double dy = p2.y - p1.y;
        if (std::fabs(dx) < EPS && std::fabs(dy) < EPS) {
            dx = p3.x - p1.x;
            dy = p3.y - p1.y;
        }
        int ids[3] = {i1, i2, i3};
        auto proj = [&](int id) {
            return (pts[id].x - p1.x) * dx + (pts[id].y - p1.y) * dy;
        };
        std::sort(ids, ids + 3, [&](int a, int b) { return proj(a) < proj(b); });
        for (int k = 0; k < 2; ++k) {
            const Pt& pa = pts[ids[k]];
            const Pt& pb = pts[ids[k + 1]];
            double mx = 0.5 * (pa.x + pb.x);
            double my = 0.5 * (pa.y + pb.y);
            Pt a, b;
            if (clip_line_to_box(mx, my, -(pb.y - pa.y), pb.x - pa.x, xmin, ymin, xmax, ymax, a, b)) {
                if (dist_pt(a, b) > EPS) {
                    res.push_back({a, b, ids[k], ids[k + 1]});
                }
            }
        }
        return res;
    }

    Pt cc;
    if (!compute_circumcenter(p1, p2, p3, cc)) return res;

    const int pairs[3][3] = {{i1, i2, i3}, {i2, i3, i1}, {i3, i1, i2}};
    for (int k = 0; k < 3; ++k) {
        int ia = pairs[k][0], ib = pairs[k][1], iopp = pairs[k][2];
        const Pt& pa = pts[ia];
        const Pt& pb = pts[ib];
        const Pt& popp = pts[iopp];
        double mx = 0.5 * (pa.x + pb.x);
        double my = 0.5 * (pa.y + pb.y);
        double rx = -(pb.y - pa.y);
        double ry = (pb.x - pa.x);
        if (rx * (mx - popp.x) + ry * (my - popp.y) < 0.0) {
            rx = -rx;
            ry = -ry;
        }
        Pt a, b;
        if (clip_ray_to_box(cc.x, cc.y, rx, ry, xmin, ymin, xmax, ymax, a, b)) {
            if (dist_pt(a, b) > EPS) {
                res.push_back({a, b, ia, ib});
            }
        }
    }
    return res;
}

std::vector<int> compute_convex_hull_sorted(const std::vector<Pt>& pts, int l_idx, int r_idx) {
    int n = r_idx - l_idx;
    std::vector<int> hull;
    if (n <= 2) {
        for (int i = l_idx; i < r_idx; ++i) hull.push_back(i);
        return hull;
    }

    std::vector<int> lower;
    lower.reserve(n);
    for (int i = l_idx; i < r_idx; ++i) {
        while (lower.size() >= 2 &&
               cross_pt(pts[lower[lower.size() - 2]], pts[lower.back()], pts[i]) <= EPS) {
            lower.pop_back();
        }
        lower.push_back(i);
    }

    std::vector<int> upper;
    upper.reserve(n);
    for (int i = r_idx - 1; i >= l_idx; --i) {
        while (upper.size() >= 2 &&
               cross_pt(pts[upper[upper.size() - 2]], pts[upper.back()], pts[i]) <= EPS) {
            upper.pop_back();
        }
        upper.push_back(i);
    }

    hull.reserve(lower.size() + upper.size());
    for (size_t i = 0; i + 1 < lower.size(); ++i) hull.push_back(lower[i]);
    for (size_t i = 0; i + 1 < upper.size(); ++i) hull.push_back(upper[i]);
    return hull;
}

struct Tangents {
    int pa, pb;
    int pc, pd;
};

Tangents find_common_tangents(
    const std::vector<Pt>& pts,
    const std::vector<int>& hull_l,
    const std::vector<int>& hull_r
) {
    int nl = static_cast<int>(hull_l.size());
    int nr = static_cast<int>(hull_r.size());
    if (nl == 1 && nr == 1) {
        return {hull_l[0], hull_r[0], hull_l[0], hull_r[0]};
    }

    int idx_l = 0;
    for (int i = 1; i < nl; ++i) {
        const Pt& a = pts[hull_l[i]];
        const Pt& b = pts[hull_l[idx_l]];
        if (a.x > b.x || (a.x == b.x && a.y > b.y)) idx_l = i;
    }
    int idx_r = 0;
    for (int i = 1; i < nr; ++i) {
        const Pt& a = pts[hull_r[i]];
        const Pt& b = pts[hull_r[idx_r]];
        if (a.x < b.x || (a.x == b.x && a.y < b.y)) idx_r = i;
    }

    // Lower tangent (screen bottom, Pc-Pd)
    int up_l = idx_l, up_r = idx_r;
    bool done = false;
    while (!done) {
        done = true;
        while (true) {
            int next_l = (up_l + 1) % nl;
            if (cross_pt(pts[hull_l[up_l]], pts[hull_r[up_r]], pts[hull_l[next_l]]) > EPS) {
                up_l = next_l;
                done = false;
            } else {
                break;
            }
        }
        while (true) {
            int prev_r = (up_r - 1 + nr) % nr;
            if (cross_pt(pts[hull_l[up_l]], pts[hull_r[up_r]], pts[hull_r[prev_r]]) > EPS) {
                up_r = prev_r;
                done = false;
            } else {
                break;
            }
        }
    }

    // Upper tangent (screen top, Pa-Pb)
    int down_l = idx_l, down_r = idx_r;
    done = false;
    while (!done) {
        done = true;
        while (true) {
            int prev_l = (down_l - 1 + nl) % nl;
            if (cross_pt(pts[hull_l[down_l]], pts[hull_r[down_r]], pts[hull_l[prev_l]]) < -EPS) {
                down_l = prev_l;
                done = false;
            } else {
                break;
            }
        }
        while (true) {
            int next_r = (down_r + 1) % nr;
            if (cross_pt(pts[hull_l[down_l]], pts[hull_r[down_r]], pts[hull_r[next_r]]) < -EPS) {
                down_r = next_r;
                done = false;
            } else {
                break;
            }
        }
    }

    return {hull_l[down_l], hull_r[down_r], hull_l[up_l], hull_r[up_r]};
}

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
    if (t >= -1e-6 && u >= -1e-6 && u <= 1.0 + 1e-6) {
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

struct CutInfo {
    Pt hit_pt;
    int px;
    int py;
};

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
            items.push_back({c.hit_pt, true, c, pr});
        }
        items.push_back({edge.p2, false, {}, dx * dx + dy * dy});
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
            Pt mid = {0.5 * (e.p1.x + e.p2.x), 0.5 * (e.p1.y + e.p2.y)};
            for (const auto& ci : kv.second) {
                if (!on_keep_side(mid, ci)) {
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

struct Hit {
    double t;
    Pt pt;
    bool is_left;
    int edge_idx;
    int other_site;
    int scan_idx;
};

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

    // Store (is_left, edge_idx) of just crossed edges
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
        int new_px = px, new_py = py;
        just_crossed.clear();

        for (const auto& h : hits) {
            if (std::fabs(h.t - best_t) >= 1e-5) break;
            if (h.is_left) {
                left_cuts[h.edge_idx].push_back({h.pt, cur_px, cur_py});
                new_px = h.other_site;
            } else {
                right_cuts[h.edge_idx].push_back({h.pt, cur_px, cur_py});
                new_py = h.other_site;
            }
            just_crossed.push_back({h.is_left, h.edge_idx});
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

std::pair<std::vector<CellEdge>, std::vector<int>> voronoi_dc_recursive(
    const std::vector<Pt>& pts, int l_idx, int r_idx
) {
    int n = r_idx - l_idx;
    if (n <= 3) {
        return {
            base_case_cell_edges(pts, l_idx, r_idx, BMIN, BMIN, BMAX, BMAX),
            compute_convex_hull_sorted(pts, l_idx, r_idx)
        };
    }

    int mid = l_idx + n / 2;
    auto [left_cells, hull_l] = voronoi_dc_recursive(pts, l_idx, mid);
    auto [right_cells, hull_r] = voronoi_dc_recursive(pts, mid, r_idx);

    Tangents tan = find_common_tangents(pts, hull_l, hull_r);
    std::vector<int> merged_hull = compute_convex_hull_sorted(pts, l_idx, r_idx);
    std::vector<CellEdge> merged_cells = merge_with_hyperplane(
        pts, l_idx, mid, r_idx, left_cells, right_cells, tan, BMIN, BMIN, BMAX, BMAX
    );
    return {std::move(merged_cells), std::move(merged_hull)};
}

}  // namespace

extern "C" {

__declspec(dllexport) int compute_voronoi_c(
    const double* in_xy, int n_pts,
    double xmin, double ymin, double xmax, double ymax,
    double** out_edges, int* out_count
) {
    if (!out_edges || !out_count) return -1;
    *out_edges = nullptr;
    *out_count = 0;
    if (!in_xy || n_pts <= 1) return 0;

    std::vector<Pt> unique_pts;
    unique_pts.reserve(n_pts);
    std::unordered_set<VKey, VKeyHash> seen;
    seen.reserve(static_cast<size_t>(n_pts) * 2);
    for (int i = 0; i < n_pts; ++i) {
        double x = in_xy[2 * i];
        double y = in_xy[2 * i + 1];
        VKey k = {static_cast<int64_t>(std::llround(x * 1e6)),
                  static_cast<int64_t>(std::llround(y * 1e6))};
        if (seen.insert(k).second) {
            unique_pts.push_back({x, y});
        }
    }

    if (unique_pts.size() <= 1) return 0;

    std::sort(unique_pts.begin(), unique_pts.end(), [](const Pt& a, const Pt& b) {
        if (a.x != b.x) return a.x < b.x;
        return a.y < b.y;
    });

    auto [raw_cells, _hull] = voronoi_dc_recursive(unique_pts, 0, static_cast<int>(unique_pts.size()));

    std::vector<EdgeOut> clipped;
    clipped.reserve(raw_cells.size());
    bool no_clip = (xmin <= BMIN + 1.0 && ymin <= BMIN + 1.0 && xmax >= BMAX - 1.0 && ymax >= BMAX - 1.0);
    for (const auto& ce : raw_cells) {
        if (no_clip) {
            double x1 = ce.p1.x, y1 = ce.p1.y, x2 = ce.p2.x, y2 = ce.p2.y;
            if (x1 > x2 + 1e-9 || (std::fabs(x1 - x2) <= 1e-9 && y1 > y2)) {
                std::swap(x1, x2);
                std::swap(y1, y2);
            }
            clipped.push_back({x1, y1, x2, y2});
        } else {
            EdgeOut e;
            if (clip_edge_to_box(ce.p1, ce.p2, xmin, ymin, xmax, ymax, e)) {
                clipped.push_back(e);
            }
        }
    }

    std::sort(clipped.begin(), clipped.end(), [](const EdgeOut& a, const EdgeOut& b) {
        if (std::fabs(a.x1 - b.x1) > 1e-9) return a.x1 < b.x1;
        if (std::fabs(a.y1 - b.y1) > 1e-9) return a.y1 < b.y1;
        if (std::fabs(a.x2 - b.x2) > 1e-9) return a.x2 < b.x2;
        return a.y2 < b.y2;
    });

    int m = static_cast<int>(clipped.size());
    if (m == 0) return 0;

    double* buf = new double[static_cast<size_t>(m) * 4];
    for (int i = 0; i < m; ++i) {
        buf[4 * i + 0] = clipped[i].x1;
        buf[4 * i + 1] = clipped[i].y1;
        buf[4 * i + 2] = clipped[i].x2;
        buf[4 * i + 3] = clipped[i].y2;
    }
    *out_edges = buf;
    *out_count = m;
    return 0;
}

__declspec(dllexport) void free_voronoi_buffer(double* buf) {
    delete[] buf;
}

}  // extern "C"
