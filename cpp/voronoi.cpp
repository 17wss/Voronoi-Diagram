#include "voronoi.hpp"

#include <algorithm>
#include <cmath>
#include <unordered_set>
#include "convex_hull.hpp"
#include "hyperplane.hpp"

namespace vd {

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

}  // namespace vd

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

    std::vector<vd::Pt> unique_pts;
    unique_pts.reserve(n_pts);
    std::unordered_set<vd::VKey, vd::VKeyHash> seen;
    seen.reserve(static_cast<size_t>(n_pts) * 2);
    for (int i = 0; i < n_pts; ++i) {
        double x = in_xy[2 * i];
        double y = in_xy[2 * i + 1];
        vd::VKey k = {static_cast<int64_t>(std::llround(x * 1e6)),
                      static_cast<int64_t>(std::llround(y * 1e6))};
        if (seen.insert(k).second) {
            unique_pts.push_back({x, y});
        }
    }

    if (unique_pts.size() <= 1) return 0;

    std::sort(unique_pts.begin(), unique_pts.end(), [](const vd::Pt& a, const vd::Pt& b) {
        if (a.x != b.x) return a.x < b.x;
        return a.y < b.y;
    });

    auto [raw_cells, _hull] = vd::voronoi_dc_recursive(unique_pts, 0, static_cast<int>(unique_pts.size()));

    std::vector<vd::EdgeOut> clipped;
    clipped.reserve(raw_cells.size());
    bool no_clip = (xmin <= vd::BMIN + 1.0 && ymin <= vd::BMIN + 1.0 &&
                    xmax >= vd::BMAX - 1.0 && ymax >= vd::BMAX - 1.0);
    for (const auto& ce : raw_cells) {
        if (no_clip) {
            double x1 = ce.p1.x, y1 = ce.p1.y, x2 = ce.p2.x, y2 = ce.p2.y;
            if (x1 > x2 + 1e-9 || (std::fabs(x1 - x2) <= 1e-9 && y1 > y2)) {
                std::swap(x1, x2);
                std::swap(y1, y2);
            }
            clipped.push_back({x1, y1, x2, y2});
        } else {
            vd::EdgeOut e;
            if (vd::clip_edge_to_box(ce.p1, ce.p2, xmin, ymin, xmax, ymax, e)) {
                clipped.push_back(e);
            }
        }
    }

    std::sort(clipped.begin(), clipped.end(), [](const vd::EdgeOut& a, const vd::EdgeOut& b) {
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
