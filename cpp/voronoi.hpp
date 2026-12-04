#pragma once

#include <utility>
#include <vector>
#include "geometry.hpp"

namespace vd {

std::vector<CellEdge> base_case_cell_edges(
    const std::vector<Pt>& pts, int l_idx, int r_idx,
    double xmin, double ymin, double xmax, double ymax
);

std::pair<std::vector<CellEdge>, std::vector<int>> voronoi_dc_recursive(
    const std::vector<Pt>& pts, int l_idx, int r_idx
);

}  // namespace vd
