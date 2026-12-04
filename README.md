# Voronoi Diagram (Divide & Conquer)

An interactive 2D **Voronoi Diagram** desktop application built with Python (`Tkinter`) implementing a strict **$O(n \log n)$ Divide & Conquer** algorithm, complete with step-by-step visualization and **Largest Empty Circle (LEC)** facility-placement analysis.

---

## 1. What Does This Program Do?

- **Interactive Voronoi Diagram Construction**: Click directly on the canvas or load multi-dataset text files to compute the exact Voronoi Diagram for arbitrary $N$ points.
- **Divide & Conquer Step-by-Step Demo**: Visually steps through each recursive subproblem—Divide, Base Case ($N \le 3$), Conquer, Common Tangents & Convex Hull, Hyperplane (HP) Tracing, and Final Merge—with step counter `Step (n / total)`.
- **Largest Empty Circle (LEC) Application**: Toggleable overlay that computes the mathematically exact Largest Empty Circle constrained inside the Convex Hull (useful for 5G coverage-hole detection, new facility/store placement, and obnoxious facility location).
- **File I/O & Lexical Order**: Reads standard, `#`-commented, and multi-dataset input files; exports points and clipped edges in strict lexical order (`P x y` and `E x1 y1 x2 y2`) and supports re-importing exported output files for verification.

### Project Structure & File Reference

```text
vonori/
├── main.py                 # Tkinter GUI, Step-by-Step demo & LEC visualization
├── cpp/
│   ├── geometry.hpp        # Shared Pt/CellEdge/VKey types & Liang-Barsky clipping
│   ├── convex_hull.hpp/.cpp# Andrew's Monotone Chain & O(n) common tangents
│   ├── hyperplane.hpp/.cpp # O(n) cyclic edge chaining, HP tracing & BFS pruning
│   └── voronoi.hpp/.cpp    # Base cases, D&C recursion & extern "C" DLL exports
├── lib/
│   ├── __init__.py         # Package exports
│   ├── cpp_backend.py      # ctypes loader for voronoi_core.dll (supports PyInstaller)
│   ├── voronoi_core.dll    # 64-bit static-runtime C++ shared library
│   ├── voronoi.py          # Base cases (N <= 3), D&C recursion, clipping & LEC
│   ├── convex_hull.py      # Andrew's Monotone Chain & O(n) common tangents
│   ├── hyperplane.py       # O(n) cyclic edge chaining, HP tracing & BFS pruning
│   └── file_io.py          # Multi-dataset input parser & lexical-order exporter
├── testdata/
│   ├── sample_input.in.txt # Multi-dataset sample input (8 cases: N=2..25, '#' comments)
│   └── sample_output.out.txt # Lexical-order P/E sample output (5 points, 7 edges)
├── tests/
│   ├── run_all.py          # Master test runner for all suites
│   ├── test_core.py        # Base cases, clipping & file I/O unit tests
│   ├── test_convex_hull.py # Monotone Chain, tangents, merge & ray-hull tests
│   ├── test_hyperplane.py  # Hyperplane construction & sample_input.in.txt tests
│   └── verify_with_js.py   # Cross-checks sample_input.in.txt & sample_output.out.txt against JS reference
├── dist/
│   ├── main.exe            # Standalone Windows executable (bundles voronoi_core.dll)
│   └── main.zip            # Compressed release archive of main.exe
└── README.md               # Project documentation
```

| File | Role |
| :--- | :--- |
| `main.py` | Interactive Tkinter desktop app: click-to-add sites, Voronoi rendering, D&C Step-by-Step mode, Largest Empty Circle (LEC) overlay, and dataset navigation. |
| `cpp/geometry.hpp` | Shared C++17 primitives (`Pt`, `CellEdge`, `EdgeOut`, `VKey`) and inline geometry/clipping helpers. |
| `cpp/convex_hull.hpp/.cpp` | C++17 Andrew's Monotone Chain (`compute_convex_hull_sorted`) and $O(n)$ `find_common_tangents`. |
| `cpp/hyperplane.hpp/.cpp` | C++17 $O(n)$ `build_site_cyclic_order`, `merge_with_hyperplane`, and BFS `prune_side_edges`. |
| `cpp/voronoi.hpp/.cpp` | C++17 base cases, D&C recursion, and `extern "C"` DLL exports (`compute_voronoi_c`, `free_voronoi_buffer`). |
| `lib/cpp_backend.py` | Zero-dependency `ctypes` wrapper that locates `voronoi_core.dll` (both locally and inside PyInstaller's `sys._MEIPASS`) and manages native buffer cleanup. |
| `lib/voronoi.py` | Pure-Python D&C Voronoi implementation (`compute_voronoi_divide_conquer`, automatically dispatching to C++ when available), $N \le 3$ base cases, Liang–Barsky clipping, and `compute_largest_empty_circle`. |
| `lib/convex_hull.py` | 2D cross product, Andrew's Monotone Chain (`compute_convex_hull`, $O(n)$ when `already_sorted=True`), and $O(n)$ two-pointer `find_common_tangents`. |
| `lib/hyperplane.py` | `VoronoiCellEdge`, $O(n)$ vertex-hash cyclic edge ordering (`_build_site_cyclic_order`), downward HP tracing (`construct_hyperplane`), and $O(n)$ dot-product + BFS edge pruning (`_prune_side_edges`). |
| `lib/file_io.py` | Parses single/multi-dataset and `#`-commented input files, exports `P`/`E` lexical-order output files, and reloads exported files for redrawing. |
| `testdata/sample_input.in.txt` | Multi-dataset sample input file (`#`-commented, 8 cases from 2 to 25 points, terminated with `0`). |
| `testdata/sample_output.out.txt` | Sample exported Voronoi output (`P x y` / `E x1 y1 x2 y2` in lexical order) for re-import verification. |
| `tests/*.py` | Automated regression suite covering core geometry, convex hull, hyperplane, and 8/8 cross-validation against the reference JavaScript implementation. |

---

## 2. Installation & Environment

### Requirements
- **OS**: Windows, macOS, or Linux
- **Python**: **Python 3.10+** (verified on Python 3.12.10)
- **Runtime Dependencies**: **None** — uses only the Python standard library (`tkinter`, `math`, `collections`, `typing`).
- **Optional Tools**:
  - `pyinstaller` — only needed if packaging a standalone Windows executable (`dist/main.exe`).
  - `node` (Node.js) — only needed if running the JS cross-verification test (`tests/verify_with_js.py`).

### Running the Application

```bash
# Windows (Python 3 launcher)
py -3 main.py

# macOS / Linux
python3 main.py
```

### Running Tests

```bash
py -3 tests/run_all.py
```

### Building the C++ Accelerator DLL (Optional, Windows 64-bit MSVC)

```cmd
call "C:\Program Files\Microsoft Visual Studio\18\Community\VC\Auxiliary\Build\vcvars64.bat"
cl /nologo /O2 /LD /MT /EHsc /std:c++17 /Fe:lib\voronoi_core.dll /Fo:cpp\ cpp\convex_hull.cpp cpp\hyperplane.cpp cpp\voronoi.cpp
```

> `/MT` statically links the C++ runtime so `lib/voronoi_core.dll` has no external Visual C++ Redistributable dependency.

### Packaging Standalone Executable (Optional)

```bash
py -3 -m pip install pyinstaller
py -3 -m PyInstaller --onefile --windowed --clean --add-binary "lib\voronoi_core.dll;lib" main.py
# Output: dist/main.exe (bundles lib/voronoi_core.dll inside)
```

---

## 3. Voronoi Diagram (`lib/voronoi.py`)

### Mathematical Definition
Given $n$ distinct sites $P = \{p_1, p_2, \dots, p_n\} \subset \mathbb{R}^2$ with Euclidean distance $d(x, p) = \|x - p\|_2$:
- **Voronoi Cell**: $\mathcal{V}(p_i) = \{ x \in \mathbb{R}^2 \mid d(x, p_i) \le d(x, p_j),\ \forall j \neq i \}$
- **Voronoi Edge**: $e_{ij} = \mathcal{V}(p_i) \cap \mathcal{V}(p_j)$ (segment/ray on the perpendicular bisector of $p_i, p_j$)
- **Voronoi Vertex**: $v_{ijk} = \mathcal{V}(p_i) \cap \mathcal{V}(p_j) \cap \mathcal{V}(p_k)$ (circumcenter of three sites with an empty circumcircle)

Every edge is represented internally as `VoronoiCellEdge(p1, p2, site_left, site_right)`, carrying the two defining sites for $O(1)$ neighbor lookup during merging.

### Base Cases ($N \le 3$, `base_case_cell_edges`)
- **$N \le 1$**: No Voronoi edges (`[]`).
- **$N = 2$**: Single perpendicular bisector of $(p_1, p_2)$ clipped to the bounding box via Liang–Barsky.
- **$N = 3$**:
  - **Collinear** (`|cross| < 1e-5`): Projects and sorts the 3 points along the line, producing 2 parallel perpendicular bisectors.
  - **Non-collinear**: Solves for the circumcenter $O$ and shoots 3 outward rays perpendicular to each triangle edge (oriented away from the opposite vertex via dot product).

### Divide & Conquer Flow (`_compute_voronoi_dc_recursive`)
1. **Deduplicate & Pre-sort**: Deduplicates sites in $O(n)$ and sorts once by $(x, y)$ in $O(n \log n)$.
2. **Divide**: Splits `sorted_pts` at `mid = n // 2` into $S_L$ and $S_R$.
3. **Conquer**: Recursively computes `(left_cells, hull_left)` and `(right_cells, hull_right)` inside a large virtual bounding box **`[-5e8, 5e8]`** so distant circumcenters and intersections outside the 600×600 viewport are never truncated mid-recursion.
4. **Merge**: Finds upper/lower common tangents, updates the Convex Hull, constructs the dividing Hyperplane (HP), and prunes redundant edges—returning `(hp_cells + kept_left + kept_right, merged_hull)`.
5. **Final Viewport Clip**: Clips all final edges to `[xmin, xmax] × [ymin, ymax]` and sorts them in lexical order.

### Largest Empty Circle (`compute_largest_empty_circle`)
Finds the largest circle containing no sites whose center lies inside or on $\text{Hull}(P)$ by testing all mathematically valid candidates:
1. Interior Voronoi vertices inside $\text{Hull}(P)$, and
2. Intersections between Voronoi edges and edges of $\text{Hull}(P)$ (handles obtuse triangles whose circumcenter falls outside the hull).

---

## 4. Convex Hull & Common Tangents (`lib/convex_hull.py`)

### Andrew's Monotone Chain (`compute_convex_hull`)
- Uses 2D cross product $\text{cross}(O, A, B) = (A_x - O_x)(B_y - O_y) - (A_y - O_y)(B_x - O_x)$ to enforce strict convexity (screen-CW / Cartesian-CCW).
- Scans left-to-right to build the `lower` chain and right-to-left to build the `upper` chain, popping the stack whenever `cross_product <= EPSILON` (automatically removing concave and interior collinear points).
- Concatenates `lower[:-1] + upper[:-1]`.
- When called with `already_sorted=True` inside D&C, skips sorting and runs in **strict $O(n)$**.

### Upper & Lower Common Tangents (`find_common_tangents`)
- Initializes a bridge between the rightmost vertex of $\text{Hull}(S_L)$ and the leftmost vertex of $\text{Hull}(S_R)$.
- **Upper Tangent $(P_a, P_b)$**: Alternately advances left (`prev_l`) and right (`next_r`) pointers while `cross(L, R, neighbor) < -EPSILON` until all points lie on or below the bridge (`cross >= 0`).
- **Lower Tangent $(P_c, P_d)$**: Symmetrically advances left (`next_l`) and right (`prev_r`) pointers while `cross(L, R, neighbor) > EPSILON` until all points lie on or above the bridge (`cross <= 0`).
- Each pointer moves monotonically around its hull without backtracking: **$O(|H_L| + |H_R|) = O(n)$**.

---

## 5. Hyperplane Construction & Edge Pruning (`lib/hyperplane.py`)

`construct_hyperplane` merges $\text{Vor}(S_L)$ and $\text{Vor}(S_R)$ in **strict $O(n)$** across four steps:

1. **Cyclic Edge Chaining (`_build_site_cyclic_order`) — $O(n)$**:
   - Avoids $O(d \log d)$ polar-angle sorting by orienting each site's edges (screen-CW for $S_L$, screen-CCW for $S_R$) and chaining adjacent edges through shared quantized interior Voronoi vertices (`start_map` / `end_keys`) in $O(1)$ per hop.
2. **Downward Bisector Tracing (`while` + `_find_best_hit_for_site`) — Amortized $O(n)$**:
   - Starts at $(p_x, p_y) = (P_a, P_b)$ and traces the downward perpendicular bisector ray from the top of the bounding box.
   - Scans only the active left cell (`px`) and right cell (`py`) using monotonic scan pointers (`left_scan_idx`, `right_scan_idx`) and an exact directional filter `(other_site - site) · ray_dir > 1e-9` (no blind-spot distance threshold) plus `just_crossed`.
   - Selects the earliest hit (`min t_val`), records `(hit_pt, px, py)` in `edge_cuts`, appends `[v_curr, best_hit_pt]` as a new `VoronoiCellEdge`, and switches `px` and/or `py` to `other_site` across the hit edge(s) (handling simultaneous cocircular hits).
   - Terminates when $(p_x, p_y) = (P_c, P_d)$ and clips the final ray to the bounding box.
3. **Redundant Edge Pruning (`_prune_side_edges`) — $O(n)$**:
   - **Cut edges**: Splits each cut edge at its sorted cut points into sub-segments `[u, v]` and tests the midpoint $m$ against the hit point $h$ via $O(1)$ dot product: $\text{val} = (m - h) \cdot (p_y - p_x)$. Keeps $\text{val} \le 0$ for $S_L$ ($\text{val} \ge 0$ for $S_R$). Interior endpoints of discarded halves are pushed into `discard_vertex_queue`.
   - **Uncut edges**: Builds an adjacency list `uncut_adj` over interior vertices and runs a single **$O(n)$ BFS flood-fill** from `discard_vertex_queue` (plus vertex-hit cases) to remove all connected uncut edges lying on the wrong side of HP.

---

## 6. Time & Space Complexity

By Euler's formula for planar graphs ($V - E + F = 2$), a Voronoi diagram of $n$ sites has $|V| \le 2n - 5 = O(n)$ vertices, $|E| \le 3n - 6 = O(n)$ edges, and $\sum_{s} \deg(s) = 2|E| = O(n)$.

| Component | Function | Time Complexity | Space Complexity |
| :--- | :--- | :---: | :---: |
| Deduplication & Pre-sort | `compute_voronoi_divide_conquer` | $O(n \log n)$ | $O(n)$ |
| Base Case ($n \le 3$) | `base_case_cell_edges` | $O(1)$ | $O(1)$ |
| Convex Hull (pre-sorted) | `compute_convex_hull(..., already_sorted=True)` | $O(n)$ | $O(n)$ |
| Common Tangents | `find_common_tangents` | $O(n)$ | $O(1)$ |
| Cyclic Edge Chaining | `_build_site_cyclic_order` | $O(n)$ | $O(n)$ |
| Hyperplane Tracing | `construct_hyperplane` (`while` loop) | Amortized $O(n)$ | $O(n)$ |
| Edge Pruning (Dot + BFS) | `_prune_side_edges` | $O(n)$ | $O(n)$ |
| **Single Merge Total** | **Hull + Tangents + HP + Pruning** | **$O(n)$** | **$O(n)$** |
| **Full Voronoi Diagram** | **Divide & Conquer** | **$O(n \log n)$** | **$O(n)$** |

### Recurrence Relation

```math
T(n) = \begin{cases}
O(1), & n \le 3 \\
2T\!\left(\dfrac{n}{2}\right) + O(n), & n > 3
\end{cases} \implies T(n) = O(n \log n)
```

---

## 7. C++ Acceleration & Benchmark Comparison (`cpp/`)

To eliminate Python interpreter and object-allocation overhead on large point sets, the entire D&C Voronoi compute core is mirrored in modular C++17 (`cpp/geometry.hpp`, `cpp/convex_hull.cpp`, `cpp/hyperplane.cpp`, `cpp/voronoi.cpp`) and loaded via Python's built-in `ctypes` (`lib/cpp_backend.py`). Python crosses the FFI boundary **only once per computation** (passing a flat `double[]` of site coordinates and receiving a flat `double[]` of clipped edges), with automatic fallback to pure Python if the DLL is absent.

### Pure Python vs. C++ DLL Benchmark
Verified on Windows x64 (Python 3.12.10, MSVC `/O2 /MT`) with exact edge-by-edge agreement against pure Python (max coordinate difference $\le 3.18 \times 10^{-6}$ px) and **8 / 8** match on `tests/verify_with_js.py`:

| $N$ (Sites) | Output Edges | Pure Python | C++ DLL (`ctypes`) | Speedup | Exact Match |
| ---: | ---: | ---: | ---: | :---: | :---: |
| 100 | 261 | 72.50 ms | 6.78 ms | **10.7×** | PASS |
| 300 | 833 | 243.36 ms | 18.64 ms | **13.1×** | PASS |
| 1,000 | 2,846 | 1107.43 ms | 73.98 ms | **15.0×** | PASS |
| 3,000 | 8,574 | 971.28 ms | 82.60 ms | **11.8×** | PASS |

---

## 8. File I/O & Lexical Order Specification (`lib/file_io.py`)

- **Input**: Supports standard integer coordinate files, `#`-commented files, and multi-dataset files (stops parsing when point count is `0` and ignores trailing notes).
- **Output Format**:
  - Points: `P x y` sorted by `(x, y)`.
  - Edges: `E x1 y1 x2 y2` with each edge normalized so `x1 < x2` (or `x1 == x2` and `y1 <= y2`), and all edges sorted lexically by `(x1, y1, x2, y2)`.
- **Re-import**: Exported output files can be loaded directly back into the GUI for inspection, including coordinates outside `[0, 600]`.
