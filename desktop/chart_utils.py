"""
Vẽ biểu đồ thống kê điểm bằng matplotlib (phần việc TV4).

Các hàm vẽ nhận vào một đối tượng Axes nên dùng chung được cho:
- Màn hình Thống kê (nhúng vào Tkinter bằng FigureCanvasTkAgg).
- File PDF báo cáo (vẽ ra ảnh PNG rồi chèn vào PDF).

Chỉ dùng matplotlib.figure.Figure, không dùng pyplot, để không phụ thuộc cửa sổ
đồ họa và không bị rò bộ nhớ khi vẽ lại nhiều lần.
"""

from io import BytesIO

import matplotlib

matplotlib.use("Agg")  # backend mặc định khi xuất ảnh; Tkinter tự dùng FigureCanvasTkAgg
from matplotlib import font_manager
from matplotlib.figure import Figure

# Màu dùng chung
COLOR_BAR = "#257DE0"        # cột phổ điểm
COLOR_PASS = "#0AAC23"       # đạt
COLOR_FAIL = "#DC3C3D"       # không đạt
COLOR_NONE = "#C2C2C2"       # chưa có điểm
COLOR_TEXT = "#26364A"
COLOR_MUTED = "#666666"
COLOR_GRID = "#E7E7E7"
COLOR_AXIS = "#C2C2C2"

LETTER_ORDER = ["A", "B", "C", "D", "F"]
RANGE_ORDER = ["0.0 - 3.9", "4.0 - 5.4", "5.5 - 6.9", "7.0 - 8.4", "8.5 - 10.0"]


def _setup_font():
    """Chọn font có đủ dấu tiếng Việt: Segoe UI (Windows), nếu không có thì DejaVu Sans (luôn đi kèm matplotlib)."""
    installed = {f.name for f in font_manager.fontManager.ttflist}
    family = [name for name in ("Segoe UI", "Arial", "DejaVu Sans") if name in installed]
    matplotlib.rcParams["font.family"] = "sans-serif"
    matplotlib.rcParams["font.sans-serif"] = family or ["DejaVu Sans"]
    matplotlib.rcParams["axes.unicode_minus"] = False


_setup_font()


def _style_axes(ax, title):
    ax.set_title(title, fontsize=11, fontweight="bold", color=COLOR_TEXT, loc="left", pad=10)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(COLOR_AXIS)
    ax.tick_params(colors=COLOR_MUTED, labelsize=9)
    ax.set_axisbelow(True)


def _empty_message(ax, text="Chưa có dữ liệu điểm để thống kê"):
    ax.text(0.5, 0.5, text, ha="center", va="center", fontsize=10, color=COLOR_MUTED, transform=ax.transAxes)
    ax.set_xticks([])
    ax.set_yticks([])


def _fix_bar_thickness(ax, count, min_slots=4):
    """Khi chỉ có 1-3 lớp, giữ thanh ngang mảnh và nằm giữa thay vì kéo dày hết khung."""
    pad = max(0.0, (min_slots - count) / 2.0)
    ax.set_ylim(-0.5 - pad, count - 0.5 + pad)


def draw_grade_distribution(ax, stats, mode="chu"):
    """
    Biểu đồ cột phổ điểm.
    mode = "chu": theo điểm chữ A, B, C, D, F
    mode = "he10": theo khoảng điểm hệ 10
    """
    if mode == "he10":
        data = stats.get("pho_diem_he_10") or {}
        labels = RANGE_ORDER
        title = "Phổ điểm tổng kết (hệ 10)"
        xlabel = "Khoảng điểm"
    else:
        data = stats.get("pho_diem_chu") or stats.get("pho_diem") or {}
        labels = LETTER_ORDER
        title = "Phổ điểm chữ"
        xlabel = "Điểm chữ"

    values = [int(data.get(label, 0) or 0) for label in labels]
    _style_axes(ax, title)

    if sum(values) == 0:
        _empty_message(ax)
        return

    bars = ax.bar(labels, values, color=COLOR_BAR, width=0.55, zorder=2)
    total = sum(values)
    for bar, value in zip(bars, values):
        if value:
            pct = value * 100.0 / total
            ax.annotate(
                f"{value} ({pct:.0f}%)",
                (bar.get_x() + bar.get_width() / 2, bar.get_height()),
                xytext=(0, 3),
                textcoords="offset points",
                ha="center",
                va="bottom",
                fontsize=8.5,
                color=COLOR_TEXT,
            )

    ax.set_xlabel(xlabel, fontsize=9, color=COLOR_MUTED)
    ax.set_ylabel("Số sinh viên", fontsize=9, color=COLOR_MUTED)
    ax.yaxis.grid(True, color=COLOR_GRID, linewidth=0.8)
    ax.yaxis.get_major_locator().set_params(integer=True)
    ax.set_ylim(0, max(values) * 1.22 + 0.5)


def draw_result_by_section(ax, stats, max_sections=10):
    """
    Biểu đồ thanh ngang: số sinh viên Đạt / Không đạt / Chưa có điểm của từng lớp học phần.
    Dùng được cả khi chỉ có 1 lớp học phần.
    """
    _style_axes(ax, "Kết quả theo lớp học phần")
    sections = list(stats.get("theo_lop_hoc_phan") or [])
    if not sections or sum(int(s.get("tong_sinh_vien", 0) or 0) for s in sections) == 0:
        _empty_message(ax)
        return

    sections = sections[:max_sections]
    sections.reverse()  # lớp đầu danh sách nằm trên cùng
    names = [s.get("ma_hp", "") for s in sections]
    passed = [int(s.get("so_qua_mon", 0) or 0) for s in sections]
    failed = [int(s.get("so_truot_mon", 0) or 0) for s in sections]
    none = [int(s.get("so_chua_co_diem", 0) or 0) for s in sections]

    height = 0.55
    ax.barh(names, passed, height=height, color=COLOR_PASS, label="Đạt", zorder=2,
            edgecolor="white", linewidth=1.5)
    ax.barh(names, failed, height=height, left=passed, color=COLOR_FAIL, label="Không đạt", zorder=2,
            edgecolor="white", linewidth=1.5)
    left_none = [p + f for p, f in zip(passed, failed)]
    ax.barh(names, none, height=height, left=left_none, color=COLOR_NONE, label="Chưa có điểm", zorder=2,
            edgecolor="white", linewidth=1.5)

    # Ghi tỷ lệ đạt ở cuối mỗi thanh
    totals = [p + f + n for p, f, n in zip(passed, failed, none)]
    for y, (p, f, total) in enumerate(zip(passed, failed, totals)):
        graded = p + f
        text = f"{p * 100.0 / graded:.0f}% đạt" if graded else "chưa có điểm"
        ax.annotate(text, (total, y), xytext=(4, 0), textcoords="offset points",
                    va="center", fontsize=8.5, color=COLOR_TEXT)

    ax.set_xlabel("Số sinh viên", fontsize=9, color=COLOR_MUTED)
    ax.xaxis.grid(True, color=COLOR_GRID, linewidth=0.8)
    ax.xaxis.get_major_locator().set_params(integer=True)
    ax.set_xlim(0, max(totals) * 1.3 + 0.5)
    _fix_bar_thickness(ax, len(names))
    ax.legend(loc="lower right", fontsize=8, frameon=False, ncol=3, bbox_to_anchor=(1.0, 1.0),
              handlelength=1.2, columnspacing=1.0, borderaxespad=0.2)


def draw_section_average(ax, stats, max_sections=12):
    """Biểu đồ thanh ngang điểm trung bình của từng lớp học phần (thang 10, vạch đỏ là ngưỡng qua môn 4.0)."""
    _style_axes(ax, "Điểm trung bình theo lớp học phần")
    sections = [s for s in (stats.get("theo_lop_hoc_phan") or []) if int(s.get("so_da_co_diem", 0) or 0) > 0]
    if not sections:
        _empty_message(ax)
        return
    sections = sections[:max_sections]
    sections.reverse()
    names = [s.get("ma_hp", "") for s in sections]
    avgs = [float(s.get("diem_trung_binh", 0) or 0) for s in sections]
    ax.barh(names, avgs, height=0.55, color=COLOR_BAR, zorder=2)
    for y, value in enumerate(avgs):
        ax.annotate(f"{value:.2f}", (value, y), xytext=(4, 0), textcoords="offset points",
                    va="center", fontsize=8.5, color=COLOR_TEXT)
    ax.axvline(4.0, color=COLOR_FAIL, linewidth=1, linestyle="--", zorder=3)
    ax.text(4.05, 1.0, "ngưỡng qua môn 4.0", transform=ax.get_xaxis_transform(),
            fontsize=7.5, color=COLOR_FAIL, va="bottom")
    ax.set_xlim(0, 10.8)
    _fix_bar_thickness(ax, len(names))
    ax.set_xlabel("Điểm trung bình (hệ 10)", fontsize=9, color=COLOR_MUTED)
    ax.xaxis.grid(True, color=COLOR_GRID, linewidth=0.8)


def new_figure(width_inch=6.0, height_inch=3.4, dpi=100):
    fig = Figure(figsize=(width_inch, height_inch), dpi=dpi, facecolor="white")
    return fig


def render_chart_png(draw_func, stats, width_inch=6.0, height_inch=3.4, dpi=200, **kwargs):
    """Vẽ một biểu đồ ra ảnh PNG (bytes) để chèn vào PDF hoặc lưu file."""
    fig = new_figure(width_inch, height_inch, dpi=dpi)
    ax = fig.add_subplot(111)
    draw_func(ax, stats, **kwargs)
    fig.tight_layout()
    buffer = BytesIO()
    fig.savefig(buffer, format="png", dpi=dpi, facecolor="white")
    buffer.seek(0)
    return buffer.getvalue()
