import os
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from typing import List, Optional

from lib import (
    Point,
    Edge,
    compute_voronoi_upto_3,
    compute_voronoi_divide_conquer,
    compute_convex_hull,
    find_common_tangents,
    construct_hyperplane,
    VoronoiCellEdge,
    parse_input_file,
    write_output_file,
    parse_output_file,
    format_output_data,
)

CANVAS_WIDTH = 600
CANVAS_HEIGHT = 600

class VoronoiApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Voronoi Diagram")
        self.root.geometry("1020x760")
        self.root.minsize(960, 700)

        self.points: List[Point] = []
        self.edges: List[Edge] = []
        self.hull_points: List[Point] = []
        self.circumcenter: Optional[Point] = None

        self.datasets: List[List[Point]] = []
        self.current_dataset_idx: int = -1

        # 逐步分治演示 (Divide & Conquer Step-by-Step) 狀態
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
        self.coord_label = ttk.Label(canvas_header, text="滑鼠座標: (0, 0) | 原點 (0, 0) 位於左上角", font=("Segoe UI", 9, "italic"))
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
        ttk.Button(btn_row, text="計算凸包 (Hull)", command=self.compute_and_draw_hull).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=2)
        ttk.Button(btn_row, text="清空畫布", command=self.clear_canvas).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=2)

        # 逐步分治演示區域 (Divide & Conquer Step-by-Step)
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

        self.step_prompt_text = tk.Text(step_group, height=6, wrap=tk.WORD, font=("Segoe UI", 9), bg="#F8F9FA", relief=tk.SOLID, bd=1)
        self.step_prompt_text.pack(fill=tk.X, pady=(2, 0))
        self.step_prompt_text.insert(tk.END, "請點擊「開始演示」按鈕，將以不同顏色逐步展示分治法 (Divide & Conquer) 的分割、子圖求解、公切線尋找、超平面構建與最終合併流程。")
        self.step_prompt_text.config(state=tk.DISABLED)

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

    def on_canvas_motion(self, event):
        self.coord_label.config(text=f"滑鼠座標: ({event.x}, {event.y})")

    def on_canvas_click(self, event):
        x, y = float(event.x), float(event.y)
        new_pt = Point(x, y)
        if any(new_pt == p for p in self.points):
            return

        self.points.append(new_pt)
        self.hull_points.clear()
        if self.is_step_mode:
            self.reset_step()
        self.edges = compute_voronoi_divide_conquer(self.points, 0, 0, CANVAS_WIDTH, CANVAS_HEIGHT)
        self.redraw()

    def clear_canvas(self):
        self.points.clear()
        self.edges.clear()
        self.hull_points.clear()
        self.circumcenter = None
        self.datasets.clear()
        self.current_dataset_idx = -1
        self.reset_step()
        self._update_dataset_nav()
        self.redraw()

    def compute_and_draw_hull(self):
        if not self.points:
            messagebox.showinfo("提示", "目前畫布上沒有點，請點擊畫布或載入測資。")
            return
        if self.is_step_mode:
            self.reset_step()
        self.hull_points = compute_convex_hull(self.points)
        self.redraw()

    def compute_and_draw(self):
        if not self.points:
            messagebox.showinfo("提示", "目前畫布上沒有點，請點擊畫布或載入測資。")
            return
        if self.is_step_mode:
            self.reset_step()
        self.edges = compute_voronoi_divide_conquer(self.points, 0, 0, CANVAS_WIDTH, CANVAS_HEIGHT)
        self.redraw()

    def prepare_steps(self):
        """構建分治法逐步演示所需的各步驟資料與說明文字"""
        unique_pts = []
        for p in self.points:
            if not any(p == u for u in unique_pts):
                unique_pts.append(p)

        n = len(unique_pts)
        if n < 2:
            return None

        # 依 X 座標排序並切分為左右兩半
        sorted_pts = sorted(unique_pts, key=lambda p: (p.x, p.y))
        mid = n // 2
        sl = sorted_pts[:mid]
        sr = sorted_pts[mid:]
        split_x = (sorted_pts[mid - 1].x + sorted_pts[mid].x) / 2.0

        # 分別求解左子圖與右子圖
        left_edges = compute_voronoi_divide_conquer(sl, 0, 0, CANVAS_WIDTH, CANVAS_HEIGHT)
        right_edges = compute_voronoi_divide_conquer(sr, 0, 0, CANVAS_WIDTH, CANVAS_HEIGHT)

        # 構建凸包並求上、下公切線
        hull_l = compute_convex_hull(sl)
        hull_r = compute_convex_hull(sr)
        upper_tan, lower_tan = find_common_tangents(hull_l, hull_r)

        # 轉換為帶生成點資訊的 Cell Edge
        cell_edges_l = []
        for e in left_edges:
            m = Point((e.x1 + e.x2) / 2.0, (e.y1 + e.y2) / 2.0)
            sorted_s = sorted(sl, key=lambda s: m.dist(s))
            s1 = sorted_s[0]
            s2 = sorted_s[1] if len(sorted_s) > 1 else sorted_s[0]
            cell_edges_l.append(VoronoiCellEdge(Point(e.x1, e.y1), Point(e.x2, e.y2), s1, s2))

        cell_edges_r = []
        for e in right_edges:
            m = Point((e.x1 + e.x2) / 2.0, (e.y1 + e.y2) / 2.0)
            sorted_s = sorted(sr, key=lambda s: m.dist(s))
            s1 = sorted_s[0]
            s2 = sorted_s[1] if len(sorted_s) > 1 else sorted_s[0]
            cell_edges_r.append(VoronoiCellEdge(Point(e.x1, e.y1), Point(e.x2, e.y2), s1, s2))

        # 構建超平面
        hp_edges, kept_l, kept_r = construct_hyperplane(
            sl, sr, cell_edges_l, cell_edges_r, hull_l, hull_r, 0, 0, CANVAS_WIDTH, CANVAS_HEIGHT
        )

        final_edges = [e for e in hp_edges] + [ce.to_edge() for ce in kept_l] + [ce.to_edge() for ce in kept_r]
        final_edges.sort()

        steps = [
            {
                "step_no": 0,
                "title": "步驟 0 / 5：初始點群 (Initial Points)",
                "prompt": f"【初始狀態】共 {n} 個點。\n目前尚未進行分割。點擊「下一步 ▶」將開始分治法 (Divide and Conquer) 的執行步驟。",
                "type": "initial",
                "pts": sorted_pts
            },
            {
                "step_no": 1,
                "title": "步驟 1 / 5：點群分割 (Divide)",
                "prompt": f"【步驟 1：Divide】\n將所有點依 X 座標排序，由中位數垂直切開：\n• 左半群 SL：{len(sl)} 個點 (深藍色點)\n• 右半群 SR：{len(sr)} 個點 (深紫色點)\n灰色垂直虛線為 X = {round(split_x, 1)} 的分割線。",
                "type": "divide",
                "sl": sl,
                "sr": sr,
                "split_x": split_x
            },
            {
                "step_no": 2,
                "title": "步驟 2 / 5：各自求解 (Conquer)",
                "prompt": f"【步驟 2：Conquer】\n遞迴求解左右兩邊各自的 Voronoi 圖：\n• 亮藍色邊：左子圖 VD(SL) (共 {len(left_edges)} 條邊)\n• 亮紫色邊：右子圖 VD(SR) (共 {len(right_edges)} 條邊)\n此時左右邊界互不相干，彼此可能有穿插重疊。",
                "type": "conquer",
                "sl": sl,
                "sr": sr,
                "left_edges": left_edges,
                "right_edges": right_edges
            },
            {
                "step_no": 3,
                "title": "步驟 3 / 5：凸包與公切線 (Common Tangents)",
                "prompt": f"【步驟 3：尋找公切線】\n構建左右凸包，並找出縫合兩邊所需的兩條外公切線：\n• 上公切線 PaPb (橘色粗虛線)：({round(upper_tan[0].x)}, {round(upper_tan[0].y)}) -> ({round(upper_tan[1].x)}, {round(upper_tan[1].y)})\n• 下公切線 PcPd (橘色粗虛線)：({round(lower_tan[0].x)}, {round(lower_tan[0].y)}) -> ({round(lower_tan[1].x)}, {round(lower_tan[1].y)})\n此兩條切線決定了超平面的由上至下追蹤起點與終點！",
                "type": "tangents",
                "sl": sl,
                "sr": sr,
                "hull_l": hull_l,
                "hull_r": hull_r,
                "upper_tan": upper_tan,
                "lower_tan": lower_tan,
                "left_edges": left_edges,
                "right_edges": right_edges
            },
            {
                "step_no": 4,
                "title": "步驟 4 / 5：構建分界超平面 (Hyperplane HP)",
                "prompt": f"【步驟 4：構建分界超平面 HP】\n從上公切線 PaPb 的中垂射線出發，由上向下追蹤，沿途碰撞左右 Voronoi 邊並轉折，直到下公切線 PcPd：\n• 紅色粗實線：分界折線 HP (共 {len(hp_edges)} 條邊)\n此折線將平面完美一分為二：左側歸 SL，右側歸 SR！",
                "type": "hyperplane",
                "sl": sl,
                "sr": sr,
                "hp_edges": hp_edges,
                "left_edges": left_edges,
                "right_edges": right_edges
            },
            {
                "step_no": 5,
                "title": "步驟 5 / 5：裁切與最終合併 (Final Merge)",
                "prompt": f"【步驟 5：裁切與最終合併】\n• 刪除 VD(SL) 中越過 HP 跑到右側的多餘邊 ({len(left_edges) - len(kept_l)} 條)\n• 刪除 VD(SR) 中越過 HP 跑到左側的多餘邊 ({len(right_edges) - len(kept_r)} 條)\n• 保留的兩側邊與紅色 HP 縫合，生成最終 Voronoi 圖 (共 {len(final_edges)} 條邊)！",
                "type": "final",
                "points": sorted_pts,
                "final_edges": final_edges,
                "hp_edges": hp_edges
            }
        ]
        return steps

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
            self.step_prompt_text.config(state=tk.NORMAL)
            self.step_prompt_text.delete("1.0", tk.END)
            self.step_prompt_text.insert(tk.END, "請點擊「開始演示」按鈕，將以不同顏色逐步展示分治法 (Divide & Conquer) 的分割、子圖求解、公切線尋找、超平面構建與最終合併流程。")
            self.step_prompt_text.config(state=tk.DISABLED)
        self.redraw()

    def _update_step_ui(self):
        step = self.step_list[self.current_step_idx]
        self.step_status_label.config(text=step["title"])
        self.step_prev_btn.config(state=tk.NORMAL if self.current_step_idx > 0 else tk.DISABLED)
        self.step_next_btn.config(state=tk.NORMAL if self.current_step_idx < len(self.step_list) - 1 else tk.DISABLED)

        self.step_prompt_text.config(state=tk.NORMAL)
        self.step_prompt_text.delete("1.0", tk.END)
        self.step_prompt_text.insert(tk.END, step["prompt"])
        self.step_prompt_text.config(state=tk.DISABLED)

    def _draw_site(self, p: Point, label: str, fill="#FF3333", outline="#880000"):
        r = 4.5
        self.canvas.create_oval(
            p.x - r, p.y - r, p.x + r, p.y + r,
            fill=fill, outline=outline, width=1.5, tags="site_point"
        )
        self.canvas.create_text(
            p.x + 8, p.y - 8,
            text=f"{label}({round(p.x)},{round(p.y)})",
            anchor=tk.W, fill="#222222", font=("Segoe UI", 8, "bold")
        )

    def _draw_current_step(self):
        if not self.step_list or self.current_step_idx >= len(self.step_list):
            return

        step = self.step_list[self.current_step_idx]
        stype = step["type"]

        if stype == "initial":
            for i, p in enumerate(step["pts"]):
                self._draw_site(p, f"P{i+1}", fill="#444444", outline="#111111")
            self.canvas.create_text(20, 25, text=f"初始點群：共 {len(step['pts'])} 個點", fill="#333333", anchor=tk.W, font=("Segoe UI", 10, "bold"))

        elif stype == "divide":
            sx = step["split_x"]
            self.canvas.create_line(sx, 0, sx, CANVAS_HEIGHT, fill="#666666", width=2, dash=(6, 4), tags="split_line")
            self.canvas.create_text(sx + 6, 25, text=f"分割線 X={round(sx, 1)}", fill="#333333", anchor=tk.W, font=("Segoe UI", 9, "bold"))

            for i, p in enumerate(step["sl"]):
                self._draw_site(p, f"L{i+1}", fill="#0055D4", outline="#002B66")
            for i, p in enumerate(step["sr"]):
                self._draw_site(p, f"R{i+1}", fill="#8E44AD", outline="#4A154B")

            self.canvas.create_text(20, 25, text=f"● SL 左半群 ({len(step['sl'])} 點)", fill="#0055D4", anchor=tk.W, font=("Segoe UI", 9, "bold"))
            self.canvas.create_text(CANVAS_WIDTH - 140, 25, text=f"● SR 右半群 ({len(step['sr'])} 點)", fill="#8E44AD", anchor=tk.W, font=("Segoe UI", 9, "bold"))

        elif stype == "conquer":
            for e in step["left_edges"]:
                self.canvas.create_line(e.x1, e.y1, e.x2, e.y2, fill="#007BFF", width=2)
            for e in step["right_edges"]:
                self.canvas.create_line(e.x1, e.y1, e.x2, e.y2, fill="#9B51E0", width=2)

            for i, p in enumerate(step["sl"]):
                self._draw_site(p, f"L{i+1}", fill="#0055D4", outline="#002B66")
            for i, p in enumerate(step["sr"]):
                self._draw_site(p, f"R{i+1}", fill="#8E44AD", outline="#4A154B")

            self.canvas.create_text(20, 25, text=f"― VD(SL) 左子圖 ({len(step['left_edges'])} 邊)", fill="#007BFF", anchor=tk.W, font=("Segoe UI", 9, "bold"))
            self.canvas.create_text(CANVAS_WIDTH - 150, 25, text=f"― VD(SR) 右子圖 ({len(step['right_edges'])} 邊)", fill="#9B51E0", anchor=tk.W, font=("Segoe UI", 9, "bold"))

        elif stype == "tangents":
            for e in step["left_edges"]:
                self.canvas.create_line(e.x1, e.y1, e.x2, e.y2, fill="#D0E2FF", width=1.5)
            for e in step["right_edges"]:
                self.canvas.create_line(e.x1, e.y1, e.x2, e.y2, fill="#EBD8FD", width=1.5)

            hl = step["hull_l"]
            if len(hl) >= 2:
                for i in range(len(hl)):
                    p1, p2 = hl[i], hl[(i + 1) % len(hl)]
                    self.canvas.create_line(p1.x, p1.y, p2.x, p2.y, fill="#17A2B8", width=1.5, dash=(4, 2))

            hr = step["hull_r"]
            if len(hr) >= 2:
                for i in range(len(hr)):
                    p1, p2 = hr[i], hr[(i + 1) % len(hr)]
                    self.canvas.create_line(p1.x, p1.y, p2.x, p2.y, fill="#E83E8C", width=1.5, dash=(4, 2))

            ut = step["upper_tan"]
            self.canvas.create_line(ut[0].x, ut[0].y, ut[1].x, ut[1].y, fill="#FF8C00", width=3, dash=(6, 3))
            self.canvas.create_text((ut[0].x + ut[1].x) / 2, (ut[0].y + ut[1].y) / 2 - 12, text="上公切線 PaPb", fill="#D35400", font=("Segoe UI", 9, "bold"))

            lt = step["lower_tan"]
            self.canvas.create_line(lt[0].x, lt[0].y, lt[1].x, lt[1].y, fill="#FF8C00", width=3, dash=(6, 3))
            self.canvas.create_text((lt[0].x + lt[1].x) / 2, (lt[0].y + lt[1].y) / 2 + 12, text="下公切線 PcPd", fill="#D35400", font=("Segoe UI", 9, "bold"))

            for i, p in enumerate(step["sl"]):
                self._draw_site(p, f"L{i+1}", fill="#0055D4", outline="#002B66")
            for i, p in enumerate(step["sr"]):
                self._draw_site(p, f"R{i+1}", fill="#8E44AD", outline="#4A154B")

            self.canvas.create_text(20, 25, text="┄ 橘色虛線：上 / 下外公切線", fill="#D35400", anchor=tk.W, font=("Segoe UI", 9, "bold"))

        elif stype == "hyperplane":
            for e in step["left_edges"]:
                self.canvas.create_line(e.x1, e.y1, e.x2, e.y2, fill="#D0E2FF", width=1.5)
            for e in step["right_edges"]:
                self.canvas.create_line(e.x1, e.y1, e.x2, e.y2, fill="#EBD8FD", width=1.5)

            for e in step["hp_edges"]:
                self.canvas.create_line(e.x1, e.y1, e.x2, e.y2, fill="#E74C3C", width=3.5)

            for i, p in enumerate(step["sl"]):
                self._draw_site(p, f"L{i+1}", fill="#0055D4", outline="#002B66")
            for i, p in enumerate(step["sr"]):
                self._draw_site(p, f"R{i+1}", fill="#8E44AD", outline="#4A154B")

            self.canvas.create_text(20, 25, text=f"━ 紅色粗線：分界超平面 HP ({len(step['hp_edges'])} 邊)", fill="#E74C3C", anchor=tk.W, font=("Segoe UI", 10, "bold"))

        elif stype == "final":
            for e in step["final_edges"]:
                self.canvas.create_line(e.x1, e.y1, e.x2, e.y2, fill="#0066CC", width=2)
            for e in step["hp_edges"]:
                self.canvas.create_line(e.x1, e.y1, e.x2, e.y2, fill="#E74C3C", width=2.5)

            for i, p in enumerate(step["points"]):
                self._draw_site(p, f"P{i+1}", fill="#FF3333", outline="#880000")

            self.canvas.create_text(20, 25, text=f"✓ 合併完成 Voronoi Diagram ({len(step['final_edges'])} 邊)", fill="#0066CC", anchor=tk.W, font=("Segoe UI", 9, "bold"))

    def redraw(self):
        self.canvas.delete("all")
        self._draw_grid()

        if self.is_step_mode and self.step_list:
            self._draw_current_step()
            return

        for i, edge in enumerate(self.edges):
            self.canvas.create_line(
                edge.x1, edge.y1, edge.x2, edge.y2,
                fill="#0066CC",
                width=2,
                tags="voronoi_edge"
            )

        if len(self.hull_points) >= 2:
            n_h = len(self.hull_points)
            for i in range(n_h):
                p1 = self.hull_points[i]
                p2 = self.hull_points[(i + 1) % n_h]
                self.canvas.create_line(
                    p1.x, p1.y, p2.x, p2.y,
                    fill="#28A745",
                    width=2,
                    dash=(5, 3),
                    tags="convex_hull"
                )

        for i, p in enumerate(self.points):
            r = 4
            self.canvas.create_oval(
                p.x - r, p.y - r, p.x + r, p.y + r,
                fill="#FF3333",
                outline="#880000",
                width=1.5,
                tags="site_point"
            )
            self.canvas.create_text(
                p.x + 8, p.y - 8,
                text=f"P{i+1}({round(p.x)},{round(p.y)})",
                anchor=tk.W,
                fill="#222222",
                font=("Segoe UI", 8, "bold")
            )

        pts_count = len(self.points)
        edge_count = len(self.edges)
        hull_info = f" | 凸包頂點: {len(self.hull_points)}" if self.hull_points else ""
        if self.datasets and len(self.datasets) > 1:
            self.status_var.set(f"第 {self.current_dataset_idx + 1} 組測資 (共 {len(self.datasets)} 組) | 點數: {pts_count} | 邊數: {edge_count}{hull_info}")
        else:
            self.status_var.set(f"點數: {pts_count} | Voronoi 邊數: {edge_count}{hull_info}")

        self.pts_listbox.delete(0, tk.END)
        for i, p in enumerate(sorted(self.points)):
            self.pts_listbox.insert(tk.END, f" P{i+1}: ({round(p.x)}, {round(p.y)})")

    def _draw_grid(self):
        for x in range(100, CANVAS_WIDTH, 100):
            self.canvas.create_line(x, 0, x, CANVAS_HEIGHT, fill="#F0F0F0", dash=(2, 4))
            self.canvas.create_text(x, 10, text=str(x), fill="#AAAAAA", font=("Segoe UI", 7))

        for y in range(100, CANVAS_HEIGHT, 100):
            self.canvas.create_line(0, y, CANVAS_WIDTH, y, fill="#F0F0F0", dash=(2, 4))
            self.canvas.create_text(15, y, text=str(y), fill="#AAAAAA", font=("Segoe UI", 7))

        self.canvas.create_oval(-3, -3, 3, 3, fill="#000000")
        self.canvas.create_text(25, 20, text="(0,0)", fill="#666666", font=("Segoe UI", 8, "italic"))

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
            self.hull_points.clear()
            self.compute_and_draw()
            self._update_dataset_nav()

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
