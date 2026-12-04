import os
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from typing import List, Optional

from lib import (
    Point,
    Edge,
    compute_voronoi_upto_3,
    base_case_cell_edges,
    compute_voronoi_divide_conquer,
    compute_largest_empty_circle,
    compute_convex_hull,
    find_common_tangents,
    construct_hyperplane,
    VoronoiCellEdge,
    clip_edge_to_box,
    clip_ray_to_box,
    clip_line_to_box,
    parse_input_file,
    write_output_file,
    parse_output_file,
    format_output_data,
)

VIEW_XMIN = -250
VIEW_YMIN = -50
VIEW_XMAX = 600
VIEW_YMAX = 650

CANVAS_WIDTH = VIEW_XMAX - VIEW_XMIN   # 850
CANVAS_HEIGHT = VIEW_YMAX - VIEW_YMIN  # 700

class VoronoiApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Voronoi Diagram")
        self.root.geometry("1260x800")
        self.root.minsize(1160, 740)

        self.points: List[Point] = []
        self.edges: List[Edge] = []
        self.circumcenter: Optional[Point] = None
        self.lec_result = None

        self.datasets: List[List[Point]] = []
        self.current_dataset_idx: int = -1

        self.is_step_mode: bool = False
        self.step_list: List[dict] = []
        self.current_step_idx: int = 0

        self._setup_style()
        self._build_ui()
        self.redraw()

    def _setup_style(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TButton", font=("Segoe UI", 9), padding=4)
        style.configure("Accent.TButton", font=("Segoe UI", 9, "bold"), foreground="#003366")
        style.configure("TLabel", font=("Segoe UI", 9))
        style.configure("Header.TLabel", font=("Segoe UI", 11, "bold"), foreground="#003366")

    def _build_ui(self):
        main_frame = ttk.Frame(self.root, padding=10)
        main_frame.pack(fill=tk.BOTH, expand=True)

        left_frame = ttk.Frame(main_frame)
        left_frame.pack(side=tk.LEFT, fill=tk.BOTH, padx=(0, 10))

        canvas_header = ttk.Frame(left_frame)
        canvas_header.pack(fill=tk.X, pady=(0, 4))
        self.coord_label = ttk.Label(
            canvas_header,
            text=f"滑鼠座標: (0, 0) | 可視範圍 X:[{VIEW_XMIN}, {VIEW_XMAX}], Y:[{VIEW_YMIN}, {VIEW_YMAX}]",
            font=("Segoe UI", 9, "italic")
        )
        self.coord_label.pack(side=tk.LEFT)

        canvas_border = tk.Frame(left_frame, bg="#333333", bd=1)
        canvas_border.pack(side=tk.TOP)

        self.canvas = tk.Canvas(
            canvas_border,
            width=CANVAS_WIDTH,
            height=CANVAS_HEIGHT,
            bg="#FFFFFF",
            highlightthickness=0,
            cursor="crosshair"
        )
        self.canvas.pack()

        self.canvas.bind("<Button-1>", self.on_canvas_click)
        self.canvas.bind("<Motion>", self.on_canvas_motion)

        right_frame = ttk.Frame(main_frame)
        right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)

        info_group = ttk.LabelFrame(right_frame, text=" 目前狀態與點資訊 ", padding=8)
        info_group.pack(fill=tk.X, pady=(0, 8))

        self.status_var = tk.StringVar(value="點數: 0 (請在畫布上點擊或載入檔案)")
        ttk.Label(info_group, textvariable=self.status_var, style="Header.TLabel").pack(anchor=tk.W)

        pts_frame = ttk.Frame(info_group)
        pts_frame.pack(fill=tk.X, pady=(4, 0))

        self.pts_listbox = tk.Listbox(pts_frame, height=4, font=("Consolas", 9), selectmode=tk.SINGLE)
        self.pts_listbox.pack(side=tk.LEFT, fill=tk.X, expand=True)
        pts_scroll = ttk.Scrollbar(pts_frame, orient=tk.VERTICAL, command=self.pts_listbox.yview)
        pts_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.pts_listbox.config(yscrollcommand=pts_scroll.set)

        action_group = ttk.LabelFrame(right_frame, text=" 畫布操作", padding=8)
        action_group.pack(fill=tk.X, pady=(0, 8))

        btn_row = ttk.Frame(action_group)
        btn_row.pack(fill=tk.X, pady=2)
        ttk.Button(btn_row, text="計算 Voronoi", command=self.compute_and_draw, style="Accent.TButton").pack(side=tk.LEFT, fill=tk.X, expand=True, padx=2)
        ttk.Button(btn_row, text="清空畫布", command=self.clear_canvas).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=2)

        self.show_lec_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(
            action_group,
            text="顯示最大空圓 (Largest Empty Circle)",
            variable=self.show_lec_var,
            command=self.toggle_largest_empty_circle
        ).pack(anchor=tk.W, pady=(4, 0))

        step_group = ttk.LabelFrame(right_frame, text=" 逐步分治演示 (Divide & Conquer) ", padding=8)
        step_group.pack(fill=tk.X, pady=(0, 8))

        step_btn_row = ttk.Frame(step_group)
        step_btn_row.pack(fill=tk.X, pady=2)

        self.step_start_btn = ttk.Button(step_btn_row, text="開始演示", command=self.start_step_by_step)
        self.step_start_btn.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=2)

        self.step_prev_btn = ttk.Button(step_btn_row, text="◀ 上一步", command=self.prev_step, state=tk.DISABLED)
        self.step_prev_btn.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=2)

        self.step_next_btn = ttk.Button(step_btn_row, text="下一步 ▶", command=self.next_step, style="Accent.TButton", state=tk.DISABLED)
        self.step_next_btn.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=2)

        self.step_reset_btn = ttk.Button(step_btn_row, text="重設", command=self.reset_step, state=tk.DISABLED)
        self.step_reset_btn.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=2)

        self.step_status_label = ttk.Label(step_group, text="步驟：尚未開始 (請點擊「開始演示」)", font=("Segoe UI", 9, "bold"), foreground="#003366")
        self.step_status_label.pack(anchor=tk.W, pady=(4, 2))

        file_group = ttk.LabelFrame(right_frame, text=" 檔案讀寫 ", padding=8)
        file_group.pack(fill=tk.X, pady=(0, 8))

        ttk.Button(file_group, text="讀取文字檔案", command=self.load_file).pack(fill=tk.X, pady=2)

        dataset_nav = ttk.Frame(file_group)
        dataset_nav.pack(fill=tk.X, pady=2)
        self.prev_btn = ttk.Button(dataset_nav, text="◀ 上一筆", command=self.prev_dataset, state=tk.DISABLED)
        self.prev_btn.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=2)
        self.dataset_label = ttk.Label(dataset_nav, text="測資: 無", anchor=tk.CENTER)
        self.dataset_label.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=2)
        self.next_btn = ttk.Button(dataset_nav, text="下一筆 ▶", command=self.next_dataset, state=tk.DISABLED)
        self.next_btn.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=2)

        ttk.Button(file_group, text="匯出輸出文字檔", command=self.save_output_file).pack(fill=tk.X, pady=2)

    def to_canvas(self, x: float, y: float) -> tuple[float, float]:
        return x - VIEW_XMIN, y - VIEW_YMIN

    def to_world(self, cx: float, cy: float) -> tuple[float, float]:
        return cx + VIEW_XMIN, cy + VIEW_YMIN

    def _draw_world_line(self, x1: float, y1: float, x2: float, y2: float, **kwargs):
        cx1, cy1 = self.to_canvas(x1, y1)
        cx2, cy2 = self.to_canvas(x2, y2)
        self.canvas.create_line(cx1, cy1, cx2, cy2, **kwargs)

    def _draw_polygon_hull(self, hull_pts: List[Point], color: str, width: float = 2.0, dash=(5, 3), label: str = None, tags: str = "convex_hull"):
        if not hull_pts:
            return
        n_h = len(hull_pts)
        if n_h >= 2:
            for i in range(n_h):
                p1 = hull_pts[i]
                p2 = hull_pts[(i + 1) % n_h]
                self._draw_world_line(p1.x, p1.y, p2.x, p2.y, fill=color, width=width, dash=dash, tags=tags)
        if label:
            cx_avg = sum(p.x for p in hull_pts) / n_h
            cy_min = min(p.y for p in hull_pts)
            tx, ty = self.to_canvas(cx_avg, cy_min)
            self.canvas.create_text(tx, max(38, ty - 14), text=label, fill=color, font=("Segoe UI", 8, "bold"), tags=tags)

    def on_canvas_motion(self, event):
        wx, wy = self.to_world(event.x, event.y)
        self.coord_label.config(text=f"滑鼠座標: ({round(wx)}, {round(wy)}) | 可視範圍 X:[{VIEW_XMIN}, {VIEW_XMAX}], Y:[{VIEW_YMIN}, {VIEW_YMAX}]")

    def on_canvas_click(self, event):
        x, y = self.to_world(float(event.x), float(event.y))
        new_pt = Point(x, y)
        if any(new_pt == p for p in self.points):
            return

        self.points.append(new_pt)
        self.edges.clear()
        self.lec_result = None
        if self.is_step_mode:
            self.reset_step()
        self.redraw()

    def clear_canvas(self):
        self.points.clear()
        self.edges.clear()
        self.circumcenter = None
        self.lec_result = None
        self.datasets.clear()
        self.current_dataset_idx = -1
        self.reset_step()
        self._update_dataset_nav()
        self.redraw()

    def compute_and_draw(self):
        if not self.points:
            messagebox.showinfo("提示", "目前畫布上沒有點，請點擊畫布或載入測資。")
            return
        if self.is_step_mode:
            self.reset_step()
        self.edges = compute_voronoi_divide_conquer(self.points, VIEW_XMIN, VIEW_YMIN, VIEW_XMAX, VIEW_YMAX)
        self.lec_result = compute_largest_empty_circle(self.points) if self.show_lec_var.get() else None
        self.redraw()

    def toggle_largest_empty_circle(self):
        if self.is_step_mode:
            self.reset_step()
        if self.show_lec_var.get():
            if len(self.points) >= 3:
                if not self.edges:
                    self.edges = compute_voronoi_divide_conquer(self.points, VIEW_XMIN, VIEW_YMIN, VIEW_XMAX, VIEW_YMAX)
                self.lec_result = compute_largest_empty_circle(self.points)
            else:
                self.lec_result = None
        else:
            self.lec_result = None
        self.redraw()

    def _build_subcase_tree_text(self, pts: List[Point], active_id: str) -> str:
        lines = ["【分治法遞迴子問題樹 (Subcase Tree)】"]

        def _rec(sub_pts: List[Point], node_id: str, prefix: str, is_last: bool, role: str):
            k = len(sub_pts)
            connector = "└─ " if is_last else "├─ "
            if node_id == "root":
                head = "● "
            else:
                head = prefix + connector

            pts_str = ", ".join(f"({round(p.x)},{round(p.y)})" for p in sub_pts[:4])
            if k > 4:
                pts_str += ", ..."
            base_tag = " [Base Case]" if k <= 3 else f" ➔ 分割為 Voronoi({k // 2}) + Voronoi({k - k // 2})"
            active_marker = "  ◀【★ 當前步驟所在子問題】" if node_id == active_id else ""
            lines.append(f"{head}{role}: Voronoi({k}){base_tag} [{pts_str}]{active_marker}")

            if k > 3:
                mid = k // 2
                next_prefix = "" if node_id == "root" else prefix + ("   " if is_last else "│  ")
                _rec(sub_pts[:mid], node_id + "_L", next_prefix, False, "左子問題")
                _rec(sub_pts[mid:], node_id + "_R", next_prefix, True, "右子問題")

        _rec(pts, "root", "", True, "總問題")
        return "\n".join(lines)

    def prepare_steps(self):
        unique_pts = []
        for p in self.points:
            if not any(p == u for u in unique_pts):
                unique_pts.append(p)

        n = len(unique_pts)
        if n < 2:
            return None

        sorted_pts = sorted(unique_pts, key=lambda p: (p.x, p.y))
        BMIN, BMAX = -5e8, 5e8
        raw_steps = []

        init_tree = self._build_subcase_tree_text(sorted_pts, "init")
        raw_steps.append({
            "subcase_tag": f"Voronoi({n})",
            "short_title": f"初始點群 Voronoi({n})",
            "prompt": (
                f"【初始狀態：總問題 Voronoi({n})】共 {n} 個點。\n"
                f"點擊「下一步 ▶」將依序展開分治法各子問題 (Subcases) 的遞迴求解與合併流程。\n\n"
                f"{init_tree}"
            ),
            "type": "initial",
            "pts": sorted_pts,
            "all_pts": sorted_pts
        })

        def _build_dc(sub_pts: List[Point], node_id: str, role_name: str):
            k = len(sub_pts)
            subcase_str = f"Voronoi({k})"
            tree_txt = self._build_subcase_tree_text(sorted_pts, node_id)

            if k <= 3:
                cells_raw = base_case_cell_edges(sub_pts, BMIN, BMIN, BMAX, BMAX)
                edges_clipped = [
                    ce for e in [c.to_edge() for c in cells_raw]
                    if (ce := clip_edge_to_box(e, VIEW_XMIN, VIEW_YMIN, VIEW_XMAX, VIEW_YMAX))
                ]
                sub_hull = compute_convex_hull(sub_pts)
                pts_desc = ", ".join(f"({round(p.x)}, {round(p.y)})" for p in sub_pts)
                hull_desc = " -> ".join(f"({round(p.x)},{round(p.y)})" for p in sub_hull)
                raw_steps.append({
                    "subcase_tag": f"{role_name}: {subcase_str} (Base Case)",
                    "short_title": f"{role_name} {subcase_str} — Base Case 直接求解",
                    "prompt": (
                        f"【子問題求解：{role_name} — {subcase_str} (Base Case, 點數={k})】\n"
                        f"• 包含點：{pts_desc}\n"
                        f"• 子問題凸包 Hull({subcase_str}) ({len(sub_hull)} 頂點)：{hull_desc}\n"
                        f"• 點數 <= 3，直接以幾何外心/中垂線求得 {subcase_str}，共生成 {len(edges_clipped)} 條 Voronoi 邊。\n\n"
                        f"{tree_txt}"
                    ),
                    "type": "base_case",
                    "sub_pts": sub_pts,
                    "all_pts": sorted_pts,
                    "edges": edges_clipped,
                    "hull": sub_hull,
                    "role_name": role_name,
                    "subcase_str": subcase_str,
                    "is_left": node_id.endswith("_L")
                })
                return cells_raw, sub_hull

            mid = k // 2
            sl = sub_pts[:mid]
            sr = sub_pts[mid:]
            kl, kr = len(sl), len(sr)
            split_x = (sub_pts[mid - 1].x + sub_pts[mid].x) / 2.0

            sl_desc = ", ".join(f"({round(p.x)},{round(p.y)})" for p in sl)
            sr_desc = ", ".join(f"({round(p.x)},{round(p.y)})" for p in sr)
            raw_steps.append({
                "subcase_tag": f"{subcase_str} ➔ Voronoi({kl}) + Voronoi({kr})",
                "short_title": f"{role_name} {subcase_str}：分割為 Voronoi({kl}) 與 Voronoi({kr})",
                "prompt": (
                    f"【步驟 Divide：{role_name} {subcase_str} ➔ 分割為左 Voronoi({kl}) 與右 Voronoi({kr})】\n"
                    f"將 {subcase_str} 的 {k} 個點依 X 座標排序，由 X = {round(split_x, 1)} 切開：\n"
                    f"• 左子問題 Voronoi({kl}) ({kl} 點)：{sl_desc}\n"
                    f"• 右子問題 Voronoi({kr}) ({kr} 點)：{sr_desc}\n\n"
                    f"{tree_txt}"
                ),
                "type": "divide",
                "sl": sl,
                "sr": sr,
                "all_pts": sorted_pts,
                "split_x": split_x,
                "subcase_str": subcase_str,
                "kl": kl,
                "kr": kr
            })

            cell_edges_l, hull_l = _build_dc(sl, node_id + "_L", f"左子問題")
            cell_edges_r, hull_r = _build_dc(sr, node_id + "_R", f"右子問題")

            left_edges = [
                ce for e in [c.to_edge() for c in cell_edges_l]
                if (ce := clip_edge_to_box(e, VIEW_XMIN, VIEW_YMIN, VIEW_XMAX, VIEW_YMAX))
            ]
            right_edges = [
                ce for e in [c.to_edge() for c in cell_edges_r]
                if (ce := clip_edge_to_box(e, VIEW_XMIN, VIEW_YMIN, VIEW_XMAX, VIEW_YMAX))
            ]

            tangents = find_common_tangents(hull_l, hull_r)
            upper_tan, lower_tan = tangents
            merged_hull = compute_convex_hull(sub_pts, already_sorted=True)

            hl_desc = " -> ".join(f"({round(p.x)},{round(p.y)})" for p in hull_l)
            hr_desc = " -> ".join(f"({round(p.x)},{round(p.y)})" for p in hull_r)
            mh_desc = " -> ".join(f"({round(p.x)},{round(p.y)})" for p in merged_hull)

            raw_steps.append({
                "subcase_tag": f"{subcase_str} [Conquer: Voronoi({kl}) + Voronoi({kr})]",
                "short_title": f"{role_name} {subcase_str}：左右子圖與 (a) 合併前左右 Convex Hull",
                "prompt": (
                    f"【步驟 Conquer：{role_name} {subcase_str} 準備合併 Voronoi({kl}) 與 Voronoi({kr})】\n"
                    f"• 亮藍色邊：左子圖 Voronoi({kl}) (共 {len(left_edges)} 條邊)\n"
                    f"• 亮紫色邊：右子圖 Voronoi({kr}) (共 {len(right_edges)} 條邊)\n"
                    f"• (a) 合併前左凸包 Hull(SL) (青藍虛線, {len(hull_l)} 頂點)：{hl_desc}\n"
                    f"• (a) 合併前右凸包 Hull(SR) (粉紫虛線, {len(hull_r)} 頂點)：{hr_desc}\n\n"
                    f"{tree_txt}"
                ),
                "type": "conquer",
                "sl": sl,
                "sr": sr,
                "all_pts": sorted_pts,
                "left_edges": left_edges,
                "right_edges": right_edges,
                "hull_l": hull_l,
                "hull_r": hull_r,
                "subcase_str": subcase_str,
                "kl": kl,
                "kr": kr
            })

            raw_steps.append({
                "subcase_tag": f"{subcase_str} [Tangents & Hull Merge: Voronoi({kl}) & Voronoi({kr})]",
                "short_title": f"{role_name} {subcase_str}：(a) 左右凸包公切線 ➔ (b) 合併後凸包",
                "prompt": (
                    f"【步驟 Tangents：{role_name} {subcase_str} 凸包合併 (a) 左右 Hull ➔ (b) 合併後 Hull】\n"
                    f"• (a) 合併前左凸包 Hull(SL) (青藍虛線)：{hl_desc}\n"
                    f"• (a) 合併前右凸包 Hull(SR) (粉紫虛線)：{hr_desc}\n"
                    f"• 上公切線 PaPb (橘色粗虛線)：({round(upper_tan[0].x)}, {round(upper_tan[0].y)}) -> ({round(upper_tan[1].x)}, {round(upper_tan[1].y)})\n"
                    f"• 下公切線 PcPd (橘色粗虛線)：({round(lower_tan[0].x)}, {round(lower_tan[0].y)}) -> ({round(lower_tan[1].x)}, {round(lower_tan[1].y)})\n"
                    f"• (b) 合併後凸包 Hull({subcase_str}) (綠色粗虛線, {len(merged_hull)} 頂點)：{mh_desc}\n\n"
                    f"{tree_txt}"
                ),
                "type": "tangents",
                "sl": sl,
                "sr": sr,
                "all_pts": sorted_pts,
                "hull_l": hull_l,
                "hull_r": hull_r,
                "merged_hull": merged_hull,
                "upper_tan": upper_tan,
                "lower_tan": lower_tan,
                "left_edges": left_edges,
                "right_edges": right_edges,
                "subcase_str": subcase_str,
                "kl": kl,
                "kr": kr
            })

            hp_edges_raw, kept_l_raw, kept_r_raw, hp_history, hp_cells_raw = construct_hyperplane(
                sl, sr, cell_edges_l, cell_edges_r, hull_l, hull_r, BMIN, BMIN, BMAX, BMAX,
                return_history=True, tangents=tangents, return_hp_cell_edges=True
            )

            hp_edges = [
                ce for e in hp_edges_raw
                if (ce := clip_edge_to_box(e, VIEW_XMIN, VIEW_YMIN, VIEW_XMAX, VIEW_YMAX))
            ]
            kept_l = [
                ce for e in [x.to_edge() for x in kept_l_raw]
                if (ce := clip_edge_to_box(e, VIEW_XMIN, VIEW_YMIN, VIEW_XMAX, VIEW_YMAX))
            ]
            kept_r = [
                ce for e in [x.to_edge() for x in kept_r_raw]
                if (ce := clip_edge_to_box(e, VIEW_XMIN, VIEW_YMIN, VIEW_XMAX, VIEW_YMAX))
            ]

            merged_cells_raw = list(hp_cells_raw) + list(kept_l_raw) + list(kept_r_raw)
            final_edges = list(hp_edges) + list(kept_l) + list(kept_r)
            final_edges.sort()

            hp_log_lines = []
            hp_log_lines.append(f"【步驟 Hyperplane：{subcase_str} 合併 Voronoi({kl}) 與 Voronoi({kr}) 追蹤日誌】")
            hp_log_lines.append("=" * 46)
            hp_log_lines.append(f"● 上外公切線 PaPb: Pa({round(upper_tan[0].x)}, {round(upper_tan[0].y)}) -> Pb({round(upper_tan[1].x)}, {round(upper_tan[1].y)})")
            hp_log_lines.append(f"● 下外公切線 PcPd: Pc({round(lower_tan[0].x)}, {round(lower_tan[0].y)}) -> Pd({round(lower_tan[1].x)}, {round(lower_tan[1].y)})")
            hp_log_lines.append("-" * 46)

            turn_idx = 0
            collision_points = []
            for event in hp_history:
                etype = event.get("type")
                if etype == "start":
                    rx, ry = event["dir"]
                    init_mx = (upper_tan[0].x + upper_tan[1].x) / 2.0
                    init_my = (upper_tan[0].y + upper_tan[1].y) / 2.0
                    cbox = clip_line_to_box(init_mx, init_my, rx, ry, VIEW_XMIN, VIEW_YMIN, VIEW_XMAX, VIEW_YMAX)
                    entry_x, entry_y = (cbox[0][0], cbox[0][1]) if cbox else (event["entry_pt"].x, event["entry_pt"].y)
                    hp_log_lines.append(f"▶ [起點] 從畫布邊界 ({round(entry_x, 1)}, {round(entry_y, 1)}) 出發：")
                    hp_log_lines.append(f"   沿 PaPb 垂直平分線射入，方向向量 ({rx:.2f}, {ry:.2f})")
                elif etype == "hit":
                    turn_idx += 1
                    hit_pt = event["hit_pt"]
                    side_label = f"左子圖 Voronoi({kl})" if event["side"] == "LEFT" else f"右子圖 Voronoi({kr})"
                    edge_sites = event["edge_sites"]
                    s1_desc = f"({round(edge_sites[0].x)}, {round(edge_sites[0].y)})"
                    s2_desc = f"({round(edge_sites[1].x)}, {round(edge_sites[1].y)})"
                    old_desc = f"({round(event['old_site'].x)}, {round(event['old_site'].y)})"
                    new_desc = f"({round(event['new_site'].x)}, {round(event['new_site'].y)})"
                    next_p1, next_p2 = event["next_pair"]
                    pair_desc = f"({round(next_p1.x)}, {round(next_p1.y)}) 與 ({round(next_p2.x)}, {round(next_p2.y)})"

                    is_bs_l1_l2 = False
                    if len(sl) == 2 and any(edge_sites[0] == s for s in sl) and any(edge_sites[1] == s for s in sl):
                        is_bs_l1_l2 = True

                    collision_points.append((turn_idx, hit_pt, event["side"], is_bs_l1_l2))
                    bs_tag = " 【★ 碰撞 L1 與 L2 的中垂平分線！】" if is_bs_l1_l2 else ""
                    outside_note = " (位於 X < 0 左側擴展可視區)" if hit_pt.x < 0 else ""

                    hp_log_lines.append(f"⚡ [轉折 {turn_idx}] 碰撞到 {side_label} 的 Voronoi 邊{bs_tag}：")
                    hp_log_lines.append(f"   • 碰撞外心點：({round(hit_pt.x, 1)}, {round(hit_pt.y, 1)}){outside_note}")
                    hp_log_lines.append(f"   • 被切之邊：介於點 {s1_desc} 與 {s2_desc} 之間{' (L1-L2 中垂線)' if is_bs_l1_l2 else ''}")
                    hp_log_lines.append(f"   • 支撐點更新：從 {old_desc} 切換為 {new_desc}")
                    hp_log_lines.append(f"   • 新追蹤支撐點對：{pair_desc}")
                elif etype == "transition":
                    from_p1, from_p2 = event["from_pair"]
                    to_p1, to_p2 = event["to_pair"]
                    hp_log_lines.append(f"↷ [轉折] 未遇邊界直接切換至下切線：")
                    hp_log_lines.append(f"   • 點對由 ({round(from_p1.x)},{round(from_p1.y)})-({round(from_p2.x)},{round(from_p2.y)}) 切換為 ({round(to_p1.x)},{round(to_p1.y)})-({round(to_p2.x)},{round(to_p2.y)})")
                elif etype == "end":
                    orig = event["ray_origin"]
                    rx, ry = event["dir"]
                    cray = clip_ray_to_box(orig.x, orig.y, rx, ry, VIEW_XMIN, VIEW_YMIN, VIEW_XMAX, VIEW_YMAX)
                    exit_x, exit_y = (cray[1][0], cray[1][1]) if cray else (event["exit_pt"].x, event["exit_pt"].y)
                    hp_log_lines.append(f"■ [終點] 到達下公切線 PcPd，射出至邊界：")
                    hp_log_lines.append(f"   • 射線起點：({round(orig.x, 1)}, {round(orig.y, 1)})")
                    hp_log_lines.append(f"   • 沿 PcPd 垂直平分線前進，方向向量 ({rx:.2f}, {ry:.2f})")
                    hp_log_lines.append(f"   • 畫布邊界出口座標：({round(exit_x, 1)}, {round(exit_y, 1)})")

            hp_log_lines.append("=" * 46)
            hp_log_lines.append(f"【總結】{subcase_str} 的 HP 折線共 {len(hp_edges)} 條邊，經歷 {turn_idx} 次碰撞轉折。")
            hp_log_lines.append("")
            hp_log_lines.append(tree_txt)
            hp_prompt = "\n".join(hp_log_lines)

            raw_steps.append({
                "subcase_tag": f"{subcase_str} [HP: Voronoi({kl}) + Voronoi({kr})]",
                "short_title": f"{role_name} {subcase_str}：構建分界超平面 HP",
                "prompt": hp_prompt,
                "type": "hyperplane",
                "sl": sl,
                "sr": sr,
                "all_pts": sorted_pts,
                "hull_l": hull_l,
                "hull_r": hull_r,
                "merged_hull": merged_hull,
                "hp_edges": hp_edges,
                "left_edges": left_edges,
                "right_edges": right_edges,
                "collision_points": collision_points,
                "hp_history": hp_history,
                "subcase_str": subcase_str,
                "kl": kl,
                "kr": kr
            })

            raw_steps.append({
                "subcase_tag": f"{subcase_str} [Merged: Voronoi({kl}) + Voronoi({kr})]",
                "short_title": f"{role_name} {subcase_str}：完成合併與 (b) 合併後 Convex Hull ({len(final_edges)} 邊)",
                "prompt": (
                    f"【步驟 Merge：{role_name} {subcase_str} 合併完成 (Voronoi({kl}) + Voronoi({kr}) ➔ {subcase_str})】\n"
                    f"• 刪除左子圖 Voronoi({kl}) 越過 HP 跑到右側的多餘邊 ({len(left_edges) - len(kept_l)} 條)\n"
                    f"• 刪除右子圖 Voronoi({kr}) 越過 HP 跑到左側的多餘邊 ({len(right_edges) - len(kept_r)} 條)\n"
                    f"• 保留邊與紅色 HP 縫合，完成 {subcase_str} (共 {len(final_edges)} 條邊)！\n"
                    f"• (b) 合併後凸包 Hull({subcase_str}) (綠色粗虛線, {len(merged_hull)} 頂點)：{mh_desc}\n\n"
                    f"{tree_txt}"
                ),
                "type": "final",
                "points": sub_pts,
                "all_pts": sorted_pts,
                "hull_l": hull_l,
                "hull_r": hull_r,
                "merged_hull": merged_hull,
                "final_edges": final_edges,
                "hp_edges": hp_edges,
                "subcase_str": subcase_str,
                "kl": kl,
                "kr": kr
            })

            return merged_cells_raw, merged_hull

        _build_dc(sorted_pts, "root", "總問題")

        total_steps = len(raw_steps) - 1
        for idx, st in enumerate(raw_steps):
            st["step_no"] = idx
            st["title"] = f"步數 ({idx} / {total_steps})"

        return raw_steps

    def start_step_by_step(self):
        if len(self.points) < 2:
            messagebox.showinfo("提示", "畫布上至少需要 2 個點才能演示分治法，請點擊畫布或載入測資。")
            return

        steps = self.prepare_steps()
        if not steps:
            messagebox.showwarning("警告", "無法建立分治步驟。")
            return

        self.step_list = steps
        self.current_step_idx = 0
        self.is_step_mode = True
        self.step_reset_btn.config(state=tk.NORMAL)
        self._update_step_ui()
        self.redraw()

    def next_step(self):
        if not self.is_step_mode or not self.step_list:
            return
        if self.current_step_idx < len(self.step_list) - 1:
            self.current_step_idx += 1
            self._update_step_ui()
            self.redraw()

    def prev_step(self):
        if not self.is_step_mode or not self.step_list:
            return
        if self.current_step_idx > 0:
            self.current_step_idx -= 1
            self._update_step_ui()
            self.redraw()

    def reset_step(self):
        self.is_step_mode = False
        self.step_list.clear()
        self.current_step_idx = 0
        if hasattr(self, 'step_prev_btn'):
            self.step_prev_btn.config(state=tk.DISABLED)
            self.step_next_btn.config(state=tk.DISABLED)
            self.step_reset_btn.config(state=tk.DISABLED)
            self.step_status_label.config(text="步驟：尚未開始 (請點擊「開始演示」)")
        self.redraw()

    def _update_step_ui(self):
        step = self.step_list[self.current_step_idx]
        self.step_status_label.config(text=step["title"])
        self.step_prev_btn.config(state=tk.NORMAL if self.current_step_idx > 0 else tk.DISABLED)
        self.step_next_btn.config(state=tk.NORMAL if self.current_step_idx < len(self.step_list) - 1 else tk.DISABLED)

    def _draw_site(self, p: Point, label: str, fill="#FF3333", outline="#880000"):
        r = 4.5
        cx, cy = self.to_canvas(p.x, p.y)
        self.canvas.create_oval(
            cx - r, cy - r, cx + r, cy + r,
            fill=fill, outline=outline, width=1.5, tags="site_point"
        )
        self.canvas.create_text(
            cx + 8, cy - 8,
            text=f"{label}({round(p.x)},{round(p.y)})",
            anchor=tk.W, fill="#222222", font=("Segoe UI", 8, "bold")
        )

    def _draw_inactive_sites(self, all_pts: List[Point], active_pts: List[Point]):
        for p in all_pts:
            if not any(p == ap for ap in active_pts):
                r = 3.5
                cx, cy = self.to_canvas(p.x, p.y)
                self.canvas.create_oval(
                    cx - r, cy - r, cx + r, cy + r,
                    fill="#D8D8D8", outline="#AAAAAA", width=1.0, tags="inactive_point"
                )
                self.canvas.create_text(
                    cx + 7, cy - 7,
                    text=f"({round(p.x)},{round(p.y)})",
                    anchor=tk.W, fill="#AAAAAA", font=("Segoe UI", 7)
                )

    def _draw_current_step(self):
        if not self.step_list or self.current_step_idx >= len(self.step_list):
            return

        step = self.step_list[self.current_step_idx]
        stype = step["type"]
        show_hull = True

        if stype == "initial":
            for i, p in enumerate(step["pts"]):
                self._draw_site(p, f"P{i+1}", fill="#444444", outline="#111111")

        elif stype == "base_case":
            sub_pts = step["sub_pts"]
            self._draw_inactive_sites(step.get("all_pts", []), sub_pts)
            is_left = step.get("is_left", True)
            edge_col = "#007BFF" if is_left else "#9B51E0"
            hull_col = "#17A2B8" if is_left else "#E83E8C"
            pt_fill = "#0055D4" if is_left else "#8E44AD"
            pt_out = "#002B66" if is_left else "#4A154B"
            prefix = "L" if is_left else "R"

            if show_hull and step.get("hull"):
                self._draw_polygon_hull(step["hull"], color=hull_col, width=1.8, dash=(4, 2))

            for e in step["edges"]:
                self._draw_world_line(e.x1, e.y1, e.x2, e.y2, fill=edge_col, width=2.2)
            for i, p in enumerate(sub_pts):
                self._draw_site(p, f"{prefix}{i+1}", fill=pt_fill, outline=pt_out)

        elif stype == "divide":
            active_pts = step["sl"] + step["sr"]
            self._draw_inactive_sites(step.get("all_pts", []), active_pts)

            sx = step["split_x"]
            csx, _ = self.to_canvas(sx, 0)
            self.canvas.create_line(csx, 0, csx, CANVAS_HEIGHT, fill="#666666", width=2, dash=(6, 4), tags="split_line")
            self.canvas.create_text(csx + 6, 44, text=f"分割線 X={round(sx, 1)}", fill="#333333", anchor=tk.W, font=("Segoe UI", 9, "bold"))

            for i, p in enumerate(step["sl"]):
                self._draw_site(p, f"L{i+1}", fill="#0055D4", outline="#002B66")
            for i, p in enumerate(step["sr"]):
                self._draw_site(p, f"R{i+1}", fill="#8E44AD", outline="#4A154B")

        elif stype == "conquer":
            active_pts = step["sl"] + step["sr"]
            self._draw_inactive_sites(step.get("all_pts", []), active_pts)

            if show_hull:
                self._draw_polygon_hull(step.get("hull_l", []), color="#17A2B8", width=2.0, dash=(5, 3))
                self._draw_polygon_hull(step.get("hull_r", []), color="#E83E8C", width=2.0, dash=(5, 3))

            for e in step["left_edges"]:
                self._draw_world_line(e.x1, e.y1, e.x2, e.y2, fill="#007BFF", width=2)
            for e in step["right_edges"]:
                self._draw_world_line(e.x1, e.y1, e.x2, e.y2, fill="#9B51E0", width=2)

            for i, p in enumerate(step["sl"]):
                self._draw_site(p, f"L{i+1}", fill="#0055D4", outline="#002B66")
            for i, p in enumerate(step["sr"]):
                self._draw_site(p, f"R{i+1}", fill="#8E44AD", outline="#4A154B")

        elif stype == "tangents":
            active_pts = step["sl"] + step["sr"]
            self._draw_inactive_sites(step.get("all_pts", []), active_pts)

            for e in step["left_edges"]:
                self._draw_world_line(e.x1, e.y1, e.x2, e.y2, fill="#D0E2FF", width=1.5)
            for e in step["right_edges"]:
                self._draw_world_line(e.x1, e.y1, e.x2, e.y2, fill="#EBD8FD", width=1.5)

            self._draw_polygon_hull(step.get("hull_l", []), color="#17A2B8", width=1.8, dash=(4, 2))
            self._draw_polygon_hull(step.get("hull_r", []), color="#E83E8C", width=1.8, dash=(4, 2))

            if show_hull and step.get("merged_hull"):
                self._draw_polygon_hull(step["merged_hull"], color="#28A745", width=2.5, dash=(8, 4))

            ut = step["upper_tan"]
            self._draw_world_line(ut[0].x, ut[0].y, ut[1].x, ut[1].y, fill="#FF8C00", width=3, dash=(6, 3))

            lt = step["lower_tan"]
            self._draw_world_line(lt[0].x, lt[0].y, lt[1].x, lt[1].y, fill="#FF8C00", width=3, dash=(6, 3))

            for i, p in enumerate(step["sl"]):
                self._draw_site(p, f"L{i+1}", fill="#0055D4", outline="#002B66")
            for i, p in enumerate(step["sr"]):
                self._draw_site(p, f"R{i+1}", fill="#8E44AD", outline="#4A154B")

        elif stype == "hyperplane":
            active_pts = step["sl"] + step["sr"]
            self._draw_inactive_sites(step.get("all_pts", []), active_pts)

            if show_hull:
                self._draw_polygon_hull(step.get("hull_l", []), color="#A8DDE6", width=1.2, dash=(3, 3))
                self._draw_polygon_hull(step.get("hull_r", []), color="#F3B0D1", width=1.2, dash=(3, 3))

            for e in step["left_edges"]:
                self._draw_world_line(e.x1, e.y1, e.x2, e.y2, fill="#D0E2FF", width=1.5)
            for e in step["right_edges"]:
                self._draw_world_line(e.x1, e.y1, e.x2, e.y2, fill="#EBD8FD", width=1.5)

            for e in step["hp_edges"]:
                self._draw_world_line(e.x1, e.y1, e.x2, e.y2, fill="#E74C3C", width=3.5)

            for item in step.get("collision_points", []):
                pt = item[1]
                is_bs_l1_l2 = item[3] if len(item) > 3 else False

                cpx, cpy = self.to_canvas(pt.x, pt.y)
                dx = max(12.0, min(float(CANVAS_WIDTH - 12), cpx))
                dy = max(12.0, min(float(CANVAS_HEIGHT - 12), cpy))

                fill_col = "#FF3366" if is_bs_l1_l2 else "#FFD700"
                outline_col = "#900C3F" if is_bs_l1_l2 else "#C0392B"

                self.canvas.create_oval(
                    dx - 5.5, dy - 5.5, dx + 5.5, dy + 5.5,
                    fill=fill_col, outline=outline_col, width=2.0
                )

            for i, p in enumerate(step["sl"]):
                self._draw_site(p, f"L{i+1}", fill="#0055D4", outline="#002B66")
            for i, p in enumerate(step["sr"]):
                self._draw_site(p, f"R{i+1}", fill="#8E44AD", outline="#4A154B")

        elif stype == "final":
            active_pts = step["points"]
            self._draw_inactive_sites(step.get("all_pts", []), active_pts)

            if show_hull:
                self._draw_polygon_hull(step.get("hull_l", []), color="#B2E2EA", width=1.2, dash=(3, 3))
                self._draw_polygon_hull(step.get("hull_r", []), color="#F5B8D5", width=1.2, dash=(3, 3))
                if step.get("merged_hull"):
                    self._draw_polygon_hull(step["merged_hull"], color="#28A745", width=2.5, dash=(6, 3))

            for e in step["final_edges"]:
                self._draw_world_line(e.x1, e.y1, e.x2, e.y2, fill="#0066CC", width=2)
            for e in step["hp_edges"]:
                self._draw_world_line(e.x1, e.y1, e.x2, e.y2, fill="#E74C3C", width=2.5)

            for i, p in enumerate(active_pts):
                self._draw_site(p, f"P{i+1}", fill="#FF3333", outline="#880000")

    def redraw(self):
        self.canvas.delete("all")
        self._draw_grid()

        if self.is_step_mode and self.step_list:
            self._draw_current_step()
            return

        for i, edge in enumerate(self.edges):
            self._draw_world_line(
                edge.x1, edge.y1, edge.x2, edge.y2,
                fill="#0066CC",
                width=2,
                tags="voronoi_edge"
            )

        if self.show_lec_var.get() and self.lec_result is not None:
            lec_center, lec_radius, lec_hull = self.lec_result
            self._draw_polygon_hull(lec_hull, color="#10B981", width=1.4, dash=(4, 3), tags="lec_hull")
            cx, cy = self.to_canvas(lec_center.x, lec_center.y)
            self.canvas.create_oval(
                cx - lec_radius, cy - lec_radius, cx + lec_radius, cy + lec_radius,
                outline="#10B981", width=2.5, dash=(6, 3), tags="lec_circle"
            )
            self.canvas.create_oval(
                cx - 4.5, cy - 4.5, cx + 4.5, cy + 4.5,
                fill="#10B981", outline="#065F46", width=1.5, tags="lec_center"
            )
            self.canvas.create_text(
                cx + 8, cy - 8,
                text=f"LEC ({round(lec_center.x, 1)}, {round(lec_center.y, 1)}) R={round(lec_radius, 1)}",
                anchor=tk.W, fill="#065F46", font=("Segoe UI", 8, "bold"), tags="lec_label"
            )

        for i, p in enumerate(self.points):
            self._draw_site(p, f"P{i+1}", fill="#FF3333", outline="#880000")

        pts_count = len(self.points)
        edge_count = len(self.edges)
        lec_info = ""
        if self.show_lec_var.get() and self.lec_result is not None:
            lec_c, lec_r, _ = self.lec_result
            lec_info = f" | 最大空圓 R={lec_r:.1f} @ ({lec_c.x:.1f}, {lec_c.y:.1f})"
        if self.datasets and len(self.datasets) > 1:
            self.status_var.set(f"第 {self.current_dataset_idx + 1} 組測資 (共 {len(self.datasets)} 組) | 點數: {pts_count} | 邊數: {edge_count}{lec_info}")
        else:
            self.status_var.set(f"點數: {pts_count} | Voronoi 邊數: {edge_count}{lec_info}")

        self.pts_listbox.delete(0, tk.END)
        for i, p in enumerate(sorted(self.points)):
            self.pts_listbox.insert(tk.END, f" P{i+1}: ({round(p.x)}, {round(p.y)})")

    def _draw_grid(self):
        start_x = (VIEW_XMIN // 100) * 100
        for wx in range(start_x, VIEW_XMAX + 1, 100):
            if wx <= VIEW_XMIN or wx >= VIEW_XMAX:
                continue
            cx, _ = self.to_canvas(wx, 0)
            line_col = "#D0D7DE" if wx in (0, 600) else "#F0F0F0"
            dash_pat = (4, 4) if wx in (0, 600) else (2, 4)
            self.canvas.create_line(cx, 0, cx, CANVAS_HEIGHT, fill=line_col, dash=dash_pat)
            self.canvas.create_text(cx, 10, text=str(wx), fill="#888888" if wx == 0 else "#AAAAAA", font=("Segoe UI", 7, "bold" if wx == 0 else "normal"))

        start_y = (VIEW_YMIN // 100) * 100
        for wy in range(start_y, VIEW_YMAX + 1, 100):
            if wy <= VIEW_YMIN or wy >= VIEW_YMAX:
                continue
            _, cy = self.to_canvas(0, wy)
            line_col = "#D0D7DE" if wy in (0, 600) else "#F0F0F0"
            dash_pat = (4, 4) if wy in (0, 600) else (2, 4)
            self.canvas.create_line(0, cy, CANVAS_WIDTH, cy, fill=line_col, dash=dash_pat)
            self.canvas.create_text(18, cy, text=str(wy), fill="#888888" if wy == 0 else "#AAAAAA", font=("Segoe UI", 7, "bold" if wy == 0 else "normal"))

        ox, oy = self.to_canvas(0, 0)
        bx, by = self.to_canvas(600, 600)
        self.canvas.create_rectangle(ox, oy, bx, by, outline="#CCCCCC", dash=(4, 4), width=1)
        self.canvas.create_oval(ox - 3, oy - 3, ox + 3, oy + 3, fill="#333333", outline="#333333")
        self.canvas.create_text(ox + 22, oy + 12, text="(0,0)", fill="#666666", font=("Segoe UI", 8, "italic"))

    def load_file(self):
        path = filedialog.askopenfilename(
            title="選擇文字檔案",
            filetypes=[("Text / Data Files", "*.in *.txt *.out"), ("All Files", "*.*")]
        )
        if not path:
            return

        is_output_file = False
        try:
            with open(path, 'r', encoding='utf-8', errors='ignore') as f:
                for line in f:
                    s = line.strip().upper()
                    if s.startswith('E ') or s.startswith('E\t'):
                        is_output_file = True
                        break
        except Exception:
            pass

        if is_output_file:
            self.load_output_file_path(path)
        else:
            self.load_preset_file(path)

    def load_preset_file(self, path: str):
        if not os.path.exists(path):
            messagebox.showerror("錯誤", f"找不到檔案: {path}")
            return
        try:
            dsets = parse_input_file(path)
            if not dsets:
                messagebox.showwarning("警告", "檔案中未解析出任何有效的點資料。")
                return

            self.datasets = dsets
            self.current_dataset_idx = 0
            self._load_current_dataset()

            if len(dsets) > 1:
                messagebox.showinfo(
                    "讀取完成",
                    f"成功讀入 {len(dsets)} 組測試資料！\n\n"
                )
        except Exception as ex:
            messagebox.showerror("讀取失敗", f"讀取檔案發生錯誤:\n{ex}")

    def _load_current_dataset(self):
        if 0 <= self.current_dataset_idx < len(self.datasets):
            self.points = list(self.datasets[self.current_dataset_idx])
            self.edges.clear()
            self.lec_result = None
            if self.is_step_mode:
                self.reset_step()
            self._update_dataset_nav()
            self.redraw()

    def _update_dataset_nav(self):
        total = len(self.datasets)
        if total <= 1:
            self.prev_btn.config(state=tk.DISABLED)
            self.next_btn.config(state=tk.DISABLED)
            if total == 1:
                self.dataset_label.config(text="測資: 1 / 1")
            else:
                self.dataset_label.config(text="測資: 無")
        else:
            self.dataset_label.config(text=f"測資: {self.current_dataset_idx + 1} / {total}")
            self.prev_btn.config(state=tk.NORMAL if self.current_dataset_idx > 0 else tk.DISABLED)
            self.next_btn.config(state=tk.NORMAL if self.current_dataset_idx < total - 1 else tk.DISABLED)

    def prev_dataset(self):
        if self.current_dataset_idx > 0:
            self.current_dataset_idx -= 1
            self._load_current_dataset()

    def next_dataset(self):
        if self.current_dataset_idx < len(self.datasets) - 1:
            self.current_dataset_idx += 1
            self._load_current_dataset()

    def save_output_file(self):
        if not self.points:
            messagebox.showwarning("警告", "畫布上沒有點，無法匯出。")
            return

        if not self.edges:
            self.compute_and_draw()

        path = filedialog.asksaveasfilename(
            title="儲存輸出文字檔",
            defaultextension=".txt",
            filetypes=[("Text Files", "*.txt"), ("All Files", "*.*")]
        )
        if not path:
            return

        try:
            write_output_file(path, self.points, self.edges)
            preview = format_output_data(self.points, self.edges)
            messagebox.showinfo("匯出成功", f"成功儲存至:\n{path}\n\n【檔案內容預覽 (符合 Lexical Order)】:\n{preview[:300]}")
        except Exception as ex:
            messagebox.showerror("儲存失敗", f"寫入檔案發生錯誤:\n{ex}")

    def load_output_file_path(self, path: str):
        if not os.path.exists(path):
            messagebox.showerror("錯誤", f"找不到檔案: {path}")
            return
        try:
            pts, edges = parse_output_file(path)
            if not pts and not edges:
                messagebox.showwarning("警告", "檔案中未找到任何 'P x y' 或 'E x1 y1 x2 y2' 資料。")
                return

            self.clear_canvas()
            self.points = pts
            self.edges = edges
            self.redraw()
            messagebox.showinfo("載入成功", f"成功載入輸出檔:\n點數: {len(pts)}\n邊數: {len(edges)}\n已繪製於畫布上 (支援超出 [0,600] 座標)。")
        except Exception as ex:
            messagebox.showerror("載入失敗", f"讀取輸出檔發生錯誤:\n{ex}")


def main():
    root = tk.Tk()
    app = VoronoiApp(root)
    root.mainloop()

if __name__ == "__main__":
    main()
