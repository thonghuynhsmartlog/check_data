"""
DataChecker Pro — Streamlit App
Chức năng chính: checkdata2 (so sánh MV vs RAW)
Chức năng phụ  : Update Data (nhập / upload dữ liệu mới rồi re-check)
"""

from __future__ import annotations

from io import BytesIO, StringIO

import pandas as pd
import streamlit as st

from checkdata import checkdata2

# ─────────────────────────── page config ─────────────────────────────────────
st.set_page_config(
    page_title="DataChecker Pro",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ─────────────────────────── custom CSS ──────────────────────────────────────
st.markdown(
    """
    <style>
    /* tab bar */
    .stTabs [data-baseweb="tab-list"] { gap: 8px; }
    .stTabs [data-baseweb="tab"] {
        height: 48px;
        padding: 0 28px;
        font-size: 15px;
        font-weight: 600;
        border-radius: 8px 8px 0 0;
    }
    /* metric cards */
    [data-testid="metric-container"] {
        background: #f8f9fa;
        border-radius: 10px;
        padding: 16px 20px;
        border: 1px solid #e9ecef;
    }
    /* file uploader hint */
    .upload-hint {
        font-size: 12px;
        color: #6c757d;
        margin-top: -8px;
        margin-bottom: 8px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# ─────────────────────────── helpers ─────────────────────────────────────────

def load_file(uploaded_file) -> pd.DataFrame | None:
    name = uploaded_file.name.lower()
    try:
        if name.endswith(".csv"):
            return pd.read_csv(uploaded_file)
        elif name.endswith((".xlsx", ".xls")):
            return pd.read_excel(uploaded_file)
        else:
            st.error(f"Định dạng không được hỗ trợ: {uploaded_file.name}")
    except Exception as exc:
        st.error(f"Lỗi đọc file: {exc}")
    return None


def parse_text(text: str, label: str) -> pd.DataFrame | None:
    text = text.strip()
    if not text:
        return None
    try:
        return pd.read_csv(StringIO(text))
    except Exception as exc:
        st.error(f"Lỗi parse dữ liệu {label}: {exc}")
        return None


def to_excel_bytes(df: pd.DataFrame) -> bytes:
    buf = BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        df.to_excel(writer, index=False)
    return buf.getvalue()


def style_merge(df: pd.DataFrame) -> "pd.io.formats.style.Styler":
    def _color(val):
        if val == "mv":
            return "background-color:#fff3cd; color:#856404; font-weight:600"
        if val == "raw":
            return "background-color:#d1e7dd; color:#155724; font-weight:600"
        return ""

    return df.style.map(_color, subset=["_merge"])


def show_preview(df: pd.DataFrame, label: str, n: int = 8):
    with st.expander(f"Preview {label} — {len(df):,} dòng × {len(df.columns)} cột"):
        st.dataframe(df.head(n), use_container_width=True, hide_index=True)


def show_metrics(result: pd.DataFrame):
    total = len(result)
    mv_n  = int((result["_merge"] == "mv").sum())
    raw_n = int((result["_merge"] == "raw").sum())
    c1, c2, c3 = st.columns(3)
    c1.metric("🔢 Tổng sai lệch", f"{total:,}")
    c2.metric("🟡 Chỉ trong MV (df1)", f"{mv_n:,}")
    c3.metric("🟢 Chỉ trong RAW (df2)", f"{raw_n:,}")
    return total


def show_result_table(result: pd.DataFrame, download_name: str):
    """Hiển thị bảng kết quả + bộ lọc + nút download."""
    fl, dl = st.columns([3, 1])
    with fl:
        src = st.radio(
            "Lọc theo nguồn:",
            ["Tất cả", "mv", "raw"],
            horizontal=True,
            key=f"filter_{download_name}",
        )
    filtered = result if src == "Tất cả" else result[result["_merge"] == src]
    st.dataframe(style_merge(filtered), use_container_width=True, height=420, hide_index=True)
    with dl:
        st.download_button(
            label="⬇️ Tải Excel",
            data=to_excel_bytes(filtered),
            file_name=download_name,
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True,
        )


# ─────────────────────────── header ──────────────────────────────────────────
st.title("🔍 DataChecker Pro")
st.caption("So sánh và đồng bộ dữ liệu giữa hai nguồn **MV** (df1) và **RAW** (df2)")
st.divider()

# ─────────────────────────── tabs ────────────────────────────────────────────
tab_check, tab_update = st.tabs(["📊  Check Data", "🔄  Update Data"])


# ══════════════════════════════════════════════════════════════════════════════
#  TAB 1 — CHECK DATA
# ══════════════════════════════════════════════════════════════════════════════
with tab_check:
    st.subheader("So sánh dữ liệu MV vs RAW")

    left_col, right_col = st.columns(2)

    with left_col:
        st.markdown("##### 📂 df1 — MV")
        st.markdown('<p class="upload-hint">CSV hoặc Excel (.xlsx / .xls)</p>', unsafe_allow_html=True)
        mv_file = st.file_uploader(
            "MV", type=["csv", "xlsx", "xls"],
            key="mv_check", label_visibility="collapsed",
        )
        df1_check: pd.DataFrame | None = None
        if mv_file:
            df1_check = load_file(mv_file)
            if df1_check is not None:
                st.success(f"✅ {mv_file.name} — {len(df1_check):,} dòng")
                show_preview(df1_check, "MV")

    with right_col:
        st.markdown("##### 📂 df2 — RAW")
        st.markdown('<p class="upload-hint">CSV hoặc Excel (.xlsx / .xls)</p>', unsafe_allow_html=True)
        raw_file = st.file_uploader(
            "RAW", type=["csv", "xlsx", "xls"],
            key="raw_check", label_visibility="collapsed",
        )
        df2_check: pd.DataFrame | None = None
        if raw_file:
            df2_check = load_file(raw_file)
            if df2_check is not None:
                st.success(f"✅ {raw_file.name} — {len(df2_check):,} dòng")
                show_preview(df2_check, "RAW")

    st.divider()

    btn_col, _ = st.columns([2, 5])
    with btn_col:
        run_check = st.button(
            "▶  Chạy Check Data", type="primary",
            use_container_width=True, disabled=(df1_check is None or df2_check is None),
        )

    if run_check:
        with st.spinner("Đang so sánh dữ liệu…"):
            result_check = checkdata2(df1_check, df2_check)

        st.markdown("### 📈 Kết quả")
        total = show_metrics(result_check)

        if total == 0:
            st.success("🎉 Dữ liệu hoàn toàn khớp — không có sai lệch!")
        else:
            st.markdown("#### Chi tiết sai lệch")
            show_result_table(result_check, "check_result.xlsx")


# ══════════════════════════════════════════════════════════════════════════════
#  TAB 2 — UPDATE DATA
# ══════════════════════════════════════════════════════════════════════════════
with tab_update:
    st.subheader("Cập nhật dữ liệu")
    st.info(
        "Tải file hoặc dán dữ liệu CSV vào hai ô bên dưới.  \n"
        "Mặc định: **df1 = mv** | **df2 = raw**",
        icon="💡",
    )

    upd_left, upd_right = st.columns(2)

    # ── ô trái: mv (df1) ──────────────────────────────────────────────────
    with upd_left:
        st.markdown("##### mv &nbsp; *(df1)*")

        mv_upd_file = st.file_uploader(
            "mv", type=["csv", "xlsx", "xls"],
            key="mv_upd_file", label_visibility="collapsed",
        )
        mv_upd_text = st.text_area(
            "mv_text",
            placeholder="mv",          # dòng ẩn (placeholder)
            height=180,
            key="mv_upd_text",
            label_visibility="collapsed",
            help="Dán nội dung CSV vào đây (tuỳ chọn, ưu tiên thấp hơn file upload)",
        )

    # ── ô phải: raw (df2) ─────────────────────────────────────────────────
    with upd_right:
        st.markdown("##### raw &nbsp; *(df2)*")

        raw_upd_file = st.file_uploader(
            "raw", type=["csv", "xlsx", "xls"],
            key="raw_upd_file", label_visibility="collapsed",
        )
        raw_upd_text = st.text_area(
            "raw_text",
            placeholder="raw",          # dòng ẩn (placeholder)
            height=180,
            key="raw_upd_text",
            label_visibility="collapsed",
            help="Dán nội dung CSV vào đây (tuỳ chọn, ưu tiên thấp hơn file upload)",
        )

    st.divider()

    # Resolve inputs: file upload takes priority over text paste
    def resolve(file_up, text_in, label):
        if file_up is not None:
            return load_file(file_up)
        return parse_text(text_in, label)

    upd_btn_col, _ = st.columns([2, 5])
    with upd_btn_col:
        has_mv  = mv_upd_file  is not None or bool(mv_upd_text.strip())
        has_raw = raw_upd_file is not None or bool(raw_upd_text.strip())
        run_update = st.button(
            "🔄  Cập nhật & So sánh", type="primary",
            use_container_width=True, disabled=(not has_mv or not has_raw),
        )

    if run_update:
        df1_upd = resolve(mv_upd_file,  mv_upd_text,  "mv")
        df2_upd = resolve(raw_upd_file, raw_upd_text, "raw")

        if df1_upd is None or df2_upd is None:
            st.warning("⚠️ Không thể đọc dữ liệu — kiểm tra lại file hoặc nội dung CSV.")
        else:
            # Summary trước khi check
            st.markdown("#### Dữ liệu đầu vào")
            s1, s2 = st.columns(2)
            s1.info(f"**MV (df1):** {len(df1_upd):,} dòng × {len(df1_upd.columns)} cột")
            s2.info(f"**RAW (df2):** {len(df2_upd):,} dòng × {len(df2_upd.columns)} cột")

            with st.spinner("Đang xử lý…"):
                result_upd = checkdata2(df1_upd, df2_upd)

            st.markdown("### 📊 Kết quả sau cập nhật")
            total_upd = show_metrics(result_upd)

            if total_upd == 0:
                st.success("✅ Dữ liệu đã đồng bộ hoàn toàn — không còn sai lệch!")
            else:
                st.markdown("#### Chi tiết sai lệch")
                show_result_table(result_upd, "update_diff.xlsx")

                # Tuỳ chọn tải dataset đã gộp (union không trùng)
                st.markdown("#### Tải dữ liệu gộp")
                g1, g2, _ = st.columns([2, 2, 3])
                combined = pd.concat([df1_upd, df2_upd]).drop_duplicates().reset_index(drop=True)
                with g1:
                    st.download_button(
                        "⬇️ Tải data gộp (Excel)",
                        data=to_excel_bytes(combined),
                        file_name="merged_data.xlsx",
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        use_container_width=True,
                    )
                with g2:
                    st.download_button(
                        "⬇️ Tải data gộp (CSV)",
                        data=combined.to_csv(index=False).encode(),
                        file_name="merged_data.csv",
                        mime="text/csv",
                        use_container_width=True,
                    )
