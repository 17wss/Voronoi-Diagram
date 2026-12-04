#pragma once

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <utility>

namespace vd {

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

inline bool clip_line_to_box(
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

inline bool clip_ray_to_box(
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

inline bool clip_edge_to_box(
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

inline bool compute_circumcenter(const Pt& p1, const Pt& p2, const Pt& p3, Pt& cc) noexcept {
    double d = 2.0 * (p1.x * (p2.y - p3.y) + p2.x * (p3.y - p1.y) + p3.x * (p1.y - p2.y));
    if (std::fabs(d) < 1e-9) return false;
    double p1s = p1.x * p1.x + p1.y * p1.y;
    double p2s = p2.x * p2.x + p2.y * p2.y;
    double p3s = p3.x * p3.x + p3.y * p3.y;
    cc.x = (p1s * (p2.y - p3.y) + p2s * (p3.y - p1.y) + p3s * (p1.y - p2.y)) / d;
    cc.y = (p1s * (p3.x - p2.x) + p2s * (p1.x - p3.x) + p3s * (p2.x - p1.x)) / d;
    return true;
}

}  // namespace vd
