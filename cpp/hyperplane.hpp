#pragma once

#include <vector>
#include "convex_hull.hpp"
#include "geometry.hpp"

namespace vd {

std::vector<CellEdge> merge_with_hyperplane(
    const std::vector<Pt>& pts,
    int l_start, int mid, int r_end,
    const std::vector<CellEdge>& left_edges,
    const std::vector<CellEdge>& right_edges,
    const Tangents& tan,
    double xmin, double ymin, double xmax, double ymax
);

}  // namespace vd
