#include "convex_hull.hpp"

namespace vd {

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

}  // namespace vd
