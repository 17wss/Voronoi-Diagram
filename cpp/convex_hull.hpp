#pragma once

#include <vector>
#include "geometry.hpp"

namespace vd {

struct Tangents {
    int pa, pb;
    int pc, pd;
};

std::vector<int> compute_convex_hull_sorted(const std::vector<Pt>& pts, int l_idx, int r_idx);

Tangents find_common_tangents(
    const std::vector<Pt>& pts,
    const std::vector<int>& hull_l,
    const std::vector<int>& hull_r
);

}  // namespace vd
