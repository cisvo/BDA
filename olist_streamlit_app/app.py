# -*- coding: utf-8 -*-
"""
Olist E-Commerce - ứng dụng Streamlit (Bước 7 của đồ án Phân tích dữ liệu lớn).

App chỉ ĐỌC các file CSV trong thư mục dashboard_data (do Bước 5 của notebook xuất ra),
không chạy lại Spark. Cách chạy:  streamlit run app.py

Thư mục dữ liệu được tìm theo thứ tự:
  1. biến môi trường DASHBOARD_DATA_DIR
  2. ./dashboard_data cạnh file app.py
  3. ./dashboard_data ở thư mục đang đứng
  4. /content/drive/MyDrive/olist_bigdata/dashboard_data (Google Colab + Drive)
"""
import os
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

st.set_page_config(page_title="Olist - Phân tích dữ liệu lớn", page_icon="📦", layout="wide")

# ---------------------------------------------------------------- màu và kiểu biểu đồ
XANH, CAM, XAM = "#257de0", "#f47230", "#b8b8b8"
CHU, CHU_PHU, LUOI = "#191919", "#666666", "#e6e6e6"
THANG_XANH = [[0, "#cce3fd"], [0.5, "#338ced"], [1, "#0e3d7e"]]   # một tông xanh, nhạt -> đậm

_dem = {"n": 0}


def dinh_dang(fig, cao=380, tieu_de=None):
    fig.update_layout(
        template="plotly_white", height=cao, margin=dict(l=10, r=10, t=50 if tieu_de else 20, b=10),
        font=dict(family="Arial, sans-serif", size=13, color=CHU),
        title=dict(text=tieu_de, font=dict(size=15), x=0) if tieu_de else None,
        separators=",.",                                   # dấu phẩy thập phân, dấu chấm hàng nghìn
        hoverlabel=dict(font_size=13), legend=dict(orientation="h", y=-0.15, title_text=""),
    )
    fig.update_xaxes(showgrid=False, linecolor=LUOI, tickfont=dict(color=CHU_PHU))
    fig.update_yaxes(gridcolor=LUOI, zeroline=False, tickfont=dict(color=CHU_PHU))
    return fig


def ve(fig):
    _dem["n"] += 1
    st.plotly_chart(fig, width="stretch", key=f"bd{_dem['n']}")


def bang_so(df, nhan="Xem bảng số của biểu đồ"):
    with st.expander(nhan):
        st.dataframe(df, width="stretch", hide_index=True)


def so(x, n=0):
    return f"{x:,.{n}f}".replace(",", "§").replace(".", ",").replace("§", ".")


def tien(x):
    return "R$ " + so(x)


def trieu(x):
    return "R$ " + so(x / 1e6, 2) + " triệu"


def ngan(v):
    return so(v / 1e6, 2) + "M" if v >= 1e6 else so(v / 1e3) + "k"


def truc_thang(fig, **kw):
    # trục tháng hiện dạng 03/2018 thay vì chữ tiếng Anh
    fig.update_xaxes(tickformat="%m/%Y", hoverformat="%m/%Y", dtick="M2", tickangle=0, **kw)
    return fig


def hop_nhan_xet(dong):
    with st.container(border=True):
        st.markdown("**Nhận xét**")
        for d in dong:
            st.markdown("- " + d)


# ---------------------------------------------------------------- đọc dữ liệu
def tim_thu_muc():
    ung_vien = [os.environ.get("DASHBOARD_DATA_DIR")]
    ung_vien += [Path(__file__).resolve().parent / "dashboard_data", Path.cwd() / "dashboard_data",
                 Path("/content/drive/MyDrive/olist_bigdata/dashboard_data")]
    for p in ung_vien:
        if p and (Path(p) / "fact_orders.csv").is_file():
            return str(p)
    return None


@st.cache_data(show_spinner="Đang đọc dữ liệu...")
def doc(thu_muc):
    d = Path(thu_muc)

    def r(ten):
        return pd.read_csv(d / ten, encoding="utf-8-sig")   # file có BOM nên dùng utf-8-sig

    D = {
        "o": r("fact_orders.csv"), "it": r("fact_order_items.csv"),
        "bang": r("q1_theo_bang.csv"), "q2_nhom": r("q2_diem_theo_nhom_tre.csv"),
        "q2_hc": r("q2_chenh_lech_hieu_chinh.csv"),
        "q3_kn": r("q3_quay_lai_khac_ngay.csv"), "q3_dd": r("q3_quay_lai_theo_dac_diem_don_dau.csv"),
        "cohort": r("q3_cohort_retention.csv"),
        "q4": r("q4_bang_diem_nguoi_ban.csv"), "q4_tt": r("q4_tom_tat_nhom_nguoi_ban.csv"),
        "auc": r("ml_auc_test.csv"), "kpi": r("kpi_tong_quan.csv"), "mota": r("mo_ta_du_lieu.csv"),
    }
    o = D["o"]
    hop_le = o[o["order_seq"].notna()]                      # đơn hợp lệ (có thứ tự mua của khách)
    n_khach = hop_le["customer_unique_id"].nunique()
    khach_2_lan = o.loc[o["is_repeat_customer"] == 1, "customer_unique_id"].nunique()
    khach_khac_ngay = hop_le.loc[hop_le["days_since_prev"] > 0, "customer_unique_id"].nunique()
    D["khach"] = dict(n=n_khach, hai_lan=khach_2_lan, khac_ngay=khach_khac_ngay)
    return D


thu_muc = tim_thu_muc()
if thu_muc is None:
    st.error("Không tìm thấy thư mục dashboard_data (cần có file fact_orders.csv bên trong).")
    st.markdown("Đặt thư mục `dashboard_data` cạnh file `app.py`, hoặc đặt biến môi trường "
                "`DASHBOARD_DATA_DIR` trỏ tới thư mục đó. Thư mục này do Bước 5 của notebook tạo ra.")
    st.stop()

D = doc(thu_muc)
O, IT = D["o"], D["it"]
THANG = sorted(O["purchase_month"].unique())

# ---------------------------------------------------------------- thanh bên
st.sidebar.title("📦 Olist")
st.sidebar.caption("Phân tích dữ liệu lớn trong đầu tư và kinh doanh")
DS_TRANG = ["1. Tổng quan", "2. Giao hàng và review", "3. Khách quay lại", "4. Người bán", "5. Mô hình và dữ liệu"]
try:   # mở thẳng một trang bằng đường dẫn, ví dụ http://localhost:8501/?trang=3
    trang_mac_dinh = min(max(int(st.query_params.get("trang", 1)), 1), len(DS_TRANG)) - 1
except ValueError:
    trang_mac_dinh = 0
TRANG = st.sidebar.radio("Trang", DS_TRANG, index=trang_mac_dinh, label_visibility="collapsed")

m1, m2, bang_chon = THANG[0], THANG[-1], None
if TRANG in ("1. Tổng quan", "2. Giao hàng và review"):
    st.sidebar.markdown("---")
    st.sidebar.markdown("**Bộ lọc**")
    m1, m2 = st.sidebar.select_slider("Khoảng tháng đặt hàng", options=THANG, value=(THANG[0], THANG[-1]))
    tat_ca_bang = sorted(O["customer_state"].dropna().unique())
    bang_chon = st.sidebar.multiselect("Bang của khách hàng", tat_ca_bang, default=tat_ca_bang)
    if not bang_chon:
        st.warning("Chưa chọn bang nào. Hãy chọn ít nhất một bang ở thanh bên trái.")
        st.stop()
else:
    st.sidebar.caption("Trang này dùng bảng kết quả đã tính sẵn ở Bước 4, nên không đổi theo bộ lọc.")
st.sidebar.markdown("---")
st.sidebar.caption("Dữ liệu: Olist Brazilian E-Commerce, đơn đặt từ 2017-01 đến 2018-08. "
                   "Doanh thu tính theo giá hàng (price) của đơn đã giao, chưa gồm phí vận chuyển.")


def loc_du_lieu():
    of = O[(O["purchase_month"] >= m1) & (O["purchase_month"] <= m2) & O["customer_state"].isin(bang_chon)]
    itf = IT[(IT["purchase_month"] >= m1) & (IT["purchase_month"] <= m2) & IT["customer_state"].isin(bang_chon)]
    return of, itf


# ================================================================= TRANG 1
def trang_tong_quan():
    st.title("Tổng quan kinh doanh")
    of, itf = loc_du_lieu()
    giao = itf[itf["is_delivered"] == 1]
    don_giao = of[of["is_delivered"] == 1]
    rev = giao["price"].sum()
    n_don = len(don_giao)
    xet_tre = don_giao[don_giao["is_late"].notna()]
    ty_le_tre = xet_tre["is_late"].mean() * 100 if len(xet_tre) else np.nan
    diem = don_giao["review_score"].mean()
    k = D["khach"]

    c = st.columns(6)
    c[0].metric("Doanh thu hàng hóa", trieu(rev), help="Tổng price của đơn đã giao, không gồm phí vận chuyển")
    c[1].metric("Đơn đã giao", so(n_don))
    c[2].metric("Giá trị đơn TB", tien(rev / n_don) if n_don else "-", help="Doanh thu chia số đơn đã giao")
    c[3].metric("Tỷ lệ giao trễ", f"{so(ty_le_tre, 2)}%", help="Ngày giao thực tế sau ngày dự kiến, so theo ngày")
    c[4].metric("Điểm review TB", so(diem, 2) if pd.notna(diem) else "-", help="Review mới nhất của mỗi đơn")
    c[5].metric("Khách quay lại khác ngày", f"{so(k['khac_ngay'] / k['n'] * 100, 2)}%",
                help="Khách có đơn mua ở một ngày sau ngày đơn đầu, trên toàn giai đoạn (không đổi theo bộ lọc). "
                     "Không tính các đơn đặt thêm ngay trong cùng ngày với đơn đầu.")

    theo_thang = (giao.groupby("purchase_month")["price"].sum()
                  .reindex([t for t in THANG if m1 <= t <= m2], fill_value=0))
    fig = go.Figure(go.Scatter(x=pd.to_datetime(theo_thang.index), y=theo_thang.values, mode="lines+markers",
                               line=dict(color=XANH, width=2), marker=dict(size=8, color=XANH, line=dict(color="white", width=2)),
                               hovertemplate="%{x|%m/%Y}<br>R$ %{y:,.0f}<extra></extra>"))
    dinh = theo_thang.idxmax()
    fig.add_annotation(x=pd.to_datetime(dinh), y=theo_thang.max(), text=f"Cao nhất: {dinh}", showarrow=True, arrowhead=0,
                       ax=0, ay=-30, font=dict(color=CHU, size=12))
    ve(truc_thang(dinh_dang(fig.update_yaxes(title_text="R$"), 340, "Doanh thu theo tháng")))
    bang_so(theo_thang.rename("doanh_thu").reset_index())

    ca, cb = st.columns(2)
    with ca:
        dm = giao.assign(category=giao["category"].fillna("(không rõ)")).groupby("category")["price"].sum().sort_values(ascending=False)
        top = st.slider("Số danh mục hiển thị", 5, 20, 10)
        t = dm.head(top)[::-1]
        fig = go.Figure(go.Bar(x=t.values, y=t.index, orientation="h", marker_color=XANH,
                               text=[ngan(v) for v in t.values], textposition="outside", cliponaxis=False,
                               hovertemplate="%{y}<br>R$ %{x:,.0f}<extra></extra>"))
        fig.update_layout(bargap=0.4)
        ve(dinh_dang(fig, 420, f"Top {top} danh mục theo doanh thu"))
        bang_so(dm.rename("doanh_thu").reset_index())
    with cb:
        ds = giao.groupby("customer_state")["price"].sum().rename("doanh_thu").reset_index()
        ds = ds.merge(D["bang"][["customer_state", "lat", "lng"]], on="customer_state", how="left")
        # vẽ theo kinh độ và vĩ độ trên trục thường, không cần tải bản đồ nền từ mạng
        ds["bk"] = np.sqrt(ds["doanh_thu"]) / np.sqrt(ds["doanh_thu"].max()) * 42 + 4
        nhan = ds["customer_state"].where(ds["doanh_thu"] >= ds["doanh_thu"].quantile(0.75), "")
        fig = go.Figure(go.Scatter(
            x=ds["lng"], y=ds["lat"], mode="markers+text", text=nhan, textposition="middle center",
            textfont=dict(size=10, color=CHU),
            marker=dict(size=ds["bk"], color=XANH, opacity=0.55, line=dict(color="white", width=1)),
            customdata=np.stack([ds["customer_state"], ds["doanh_thu"]], axis=-1),
            hovertemplate="%{customdata[0]}<br>R$ %{customdata[1]:,.0f}<extra></extra>"))
        fig.update_xaxes(visible=False, showgrid=False)
        fig.update_yaxes(visible=False, showgrid=False, scaleanchor="x", scaleratio=1)
        ve(dinh_dang(fig, 420, "Doanh thu theo bang (kích thước bong bóng)"))
        bang_so(ds[["customer_state", "doanh_thu"]].sort_values("doanh_thu", ascending=False))

    top3 = ds.sort_values("doanh_thu", ascending=False).head(3)
    so_80 = int((dm.cumsum() / dm.sum() < 0.8).sum() + 1)
    hop_nhan_xet([
        f"Tháng có doanh thu cao nhất trong khoảng đang chọn là **{dinh}** ({tien(theo_thang.max())}).",
        f"3 bang đứng đầu ({', '.join(top3['customer_state'])}) chiếm **{so(top3['doanh_thu'].sum() / rev * 100, 1)}%** doanh thu: "
        "doanh thu tập trung mạnh vào vài bang.",
        f"**{so_80}** trong {len(dm)} danh mục tạo ra 80% doanh thu, nên đuôi danh mục còn lại đóng góp rất ít.",
    ])


# ================================================================= TRANG 2
def trang_giao_hang():
    st.title("Giao hàng trễ và điểm review")
    of, _ = loc_du_lieu()
    d = of[(of["is_delivered"] == 1) & of["review_score"].notna() & (of["nhom_tre"] != "Không có dữ liệu giao hàng")]
    if d.empty:
        st.warning("Không có đơn nào phù hợp với bộ lọc.")
        return
    g = (d.groupby("nhom_tre").agg(so_don=("order_id", "size"), diem_tb=("review_score", "mean"),
                                   ty_le_1_2=("review_score", lambda s: (s <= 2).mean() * 100)).reset_index())
    g["nhan"] = g["nhom_tre"].str[3:]

    ca, cb = st.columns(2)
    with ca:
        fig = go.Figure(go.Bar(x=g["nhan"], y=g["diem_tb"], marker_color=XANH, text=[so(v, 2) for v in g["diem_tb"]],
                               textposition="outside", cliponaxis=False,
                               hovertemplate="%{x}<br>Điểm TB %{y:.2f}<extra></extra>"))
        fig.update_layout(bargap=0.5)
        fig.update_yaxes(range=[0, 5.2])
        ve(dinh_dang(fig, 360, "Điểm review trung bình theo mức trễ"))
    with cb:
        fig = go.Figure(go.Bar(x=g["nhan"], y=g["ty_le_1_2"], marker_color=XANH, text=[so(v, 1) + "%" for v in g["ty_le_1_2"]],
                               textposition="outside", cliponaxis=False,
                               hovertemplate="%{x}<br>%{y:.1f}% đơn bị 1-2 sao<extra></extra>"))
        fig.update_layout(bargap=0.5)
        fig.update_yaxes(range=[0, 100])
        ve(dinh_dang(fig, 360, "Tỷ lệ đơn bị 1-2 sao theo mức trễ (%)"))
    bang_so(g[["nhom_tre", "so_don", "diem_tb", "ty_le_1_2"]])

    # hai biểu đồ xếp dọc, mỗi cái một trục y riêng, không chồng hai thang đo lên một biểu đồ
    xet = of[of["is_delivered"] == 1]
    th = (xet.groupby("purchase_month").agg(so_don=("order_id", "size"), ty_le_tre=("is_late", lambda s: s.mean() * 100),
                                             diem_tb=("review_score", "mean")).reset_index())
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.1,
                        subplot_titles=("Tỷ lệ đơn giao trễ (%)", "Điểm review trung bình"))
    fig.add_trace(go.Scatter(x=pd.to_datetime(th["purchase_month"]), y=th["ty_le_tre"], mode="lines+markers", line=dict(color=CAM, width=2),
                             marker=dict(size=8, line=dict(color="white", width=2)),
                             hovertemplate="%{x|%m/%Y}<br>%{y:.1f}% giao trễ<extra></extra>"), row=1, col=1)
    fig.add_trace(go.Scatter(x=pd.to_datetime(th["purchase_month"]), y=th["diem_tb"], mode="lines+markers", line=dict(color=XANH, width=2),
                             marker=dict(size=8, line=dict(color="white", width=2)),
                             hovertemplate="%{x|%m/%Y}<br>Điểm %{y:.2f}<extra></extra>"), row=2, col=1)
    fig.update_layout(showlegend=False)
    ve(truc_thang(dinh_dang(fig, 520, "Theo tháng đặt hàng")))
    bang_so(th)
    thang_tre = th.sort_values("ty_le_tre", ascending=False).iloc[0]

    st.markdown("#### Theo bang")
    toi_thieu = st.slider("Chỉ hiện bang có ít nhất bao nhiêu đơn đã giao", 50, 1000, 300, step=50)
    b = (xet.groupby("customer_state").agg(so_don=("order_id", "size"), ty_le_tre=("is_late", lambda s: s.mean() * 100),
                                            diem_tb=("review_score", "mean")).reset_index())
    b = b[b["so_don"] >= toi_thieu]
    rho = np.nan
    if len(b) >= 4:
        rho = b["ty_le_tre"].rank().corr(b["diem_tb"].rank())
        fig = go.Figure(go.Scatter(x=b["ty_le_tre"], y=b["diem_tb"], mode="markers+text", text=b["customer_state"],
                                   textposition="top center", textfont=dict(size=11, color=CHU_PHU),
                                   marker=dict(size=np.sqrt(b["so_don"]) / 4 + 6, color=XANH, opacity=0.7,
                                               line=dict(color="white", width=2)),
                                   customdata=b["so_don"],
                                   hovertemplate="%{text}<br>trễ %{x:.1f}%<br>điểm %{y:.2f}<br>%{customdata:,} đơn<extra></extra>"))
        fig.update_xaxes(title_text="Tỷ lệ giao trễ (%)")
        fig.update_yaxes(title_text="Điểm review TB")
        ve(dinh_dang(fig, 400, "Mỗi chấm là một bang (kích thước theo số đơn)"))
        bang_so(b)
    else:
        st.info("Số bang đủ điều kiện quá ít để vẽ. Hãy giảm ngưỡng số đơn hoặc chọn thêm bang.")

    hc = D["q2_hc"]
    st.markdown("#### Chênh lệch điểm giữa đơn trễ và đơn đúng hạn (toàn giai đoạn)")
    st.dataframe(hc.rename(columns={"cach_tinh": "Cách tính", "chenh_diem": "Chênh lệch điểm",
                                    "ty_le_don_tre_duoc_giu_%": "% đơn trễ được giữ lại"}),
                 width="stretch", hide_index=True)

    on_time, tre = g.iloc[0], g[g["nhom_tre"].str.contains("4-7|8-14|trên 14")]
    dong = [
        f"Đơn đúng hạn có điểm trung bình **{so(on_time['diem_tb'], 2)}**; nhóm trễ từ 4 ngày trở lên chỉ còn khoảng "
        f"**{so((tre['diem_tb'] * tre['so_don']).sum() / tre['so_don'].sum(), 2)}** và hơn 2/3 số đơn bị 1-2 sao.",
        f"Tháng có tỷ lệ trễ cao nhất là **{thang_tre['purchase_month']}** ({so(thang_tre['ty_le_tre'], 1)}%), "
        f"điểm review của tháng đó là {so(thang_tre['diem_tb'], 2)}.",
        f"Trên toàn giai đoạn, chênh lệch điểm thô là **{so(hc.iloc[0]['chenh_diem'], 2)}** và gần như không đổi khi so sánh trong cùng bang "
        f"({so(hc.iloc[1]['chenh_diem'], 2)}) hay cùng danh mục ({so(hc.iloc[2]['chenh_diem'], 2)}). "
        "Vậy khác biệt giữa các bang hay danh mục không giải thích được khoảng cách này.",
    ]
    if pd.notna(rho):
        dong.append(f"Giữa các bang, tỷ lệ trễ và điểm review có tương quan hạng Spearman **{so(rho, 2)}** (giữa các bang đang hiển thị, không phải từng đơn).")
    dong.append("**Lưu ý:** đây là mối quan hệ quan sát được, chưa chứng minh trễ giao hàng là nguyên nhân làm điểm thấp. "
                "Đơn trễ có thể còn khác ở loại hàng, người bán hay khoảng cách mà ta chưa kiểm soát hết.")
    hop_nhan_xet(dong)


# ================================================================= TRANG 3
def trang_quay_lai():
    st.title("Khách hàng quay lại")
    k, kn, dd = D["khach"], D["q3_kn"], D["q3_dd"]
    nhom = "Điểm review đơn đầu"
    n90 = kn.loc[kn["bien"] == nhom, "so_khach"].sum()
    a_khac = kn.loc[kn["bien"] == nhom, "so_quay_lai"].sum()
    a_gom = dd.loc[dd["bien"] == nhom, "so_quay_lai"].sum()

    c = st.columns(3)
    c[0].metric("Khách quay lại khác ngày", f"{so(k['khac_ngay'] / k['n'] * 100, 2)}%",
                help=f"{so(k['khac_ngay'])} trên {so(k['n'])} khách có đơn hợp lệ, toàn giai đoạn")
    c[1].metric("Khách mua từ 2 đơn trở lên", f"{so(k['hai_lan'] / k['n'] * 100, 2)}%",
                help="Có tính cả đơn đặt thêm ngay trong cùng ngày với đơn đầu")
    c[2].metric("Quay lại trong 90 ngày (khác ngày)", f"{so(a_khac / n90 * 100, 2)}%",
                help=f"{so(a_khac)} trên {so(n90)} khách đủ 90 ngày quan sát. Gồm cả đơn cùng ngày thì là {so(a_gom / n90 * 100, 2)}%.")

    st.caption(f"Nếu tính cả đơn đặt thêm trong cùng ngày thì tỷ lệ quay lại 90 ngày là {so(a_gom / n90 * 100, 2)}%, "
               f"nhưng **{so((1 - a_khac / a_gom) * 100, 1)}%** số khách đó mua lần hai ngay trong ngày đầu, "
               "giống một giỏ hàng bị tách đơn hơn là khách quay lại. Vì vậy app dùng cách tính khác ngày.")

    cach = st.radio("Cách tính", ["Chỉ tính đơn ở ngày sau (khuyến nghị)", "Gồm cả đơn trong cùng ngày"], horizontal=True)
    bang_nguon = kn if cach.startswith("Chỉ") else dd
    bien = st.selectbox("Nhóm khách theo", list(bang_nguon["bien"].unique()))
    s = bang_nguon[bang_nguon["bien"] == bien].sort_values("ty_le_%")
    chung = s["so_quay_lai"].sum() / s["so_khach"].sum() * 100
    fig = go.Figure(go.Scatter(
        x=s["ty_le_%"], y=s["gia_tri"], mode="markers+text", text=[so(v, 2) + "%" for v in s["ty_le_%"]], textposition="top center",
        marker=dict(size=11, color=XANH, line=dict(color="white", width=2)),
        error_x=dict(type="data", array=s["sai_so_95_%"], color=XANH, thickness=2, width=6), customdata=s["so_khach"],
        hovertemplate="%{y}<br>%{x:.2f}% (±%{error_x.array:.2f})<br>%{customdata:,} khách<extra></extra>"))
    fig.add_vline(x=chung, line_dash="dash", line_color=CHU_PHU, annotation_text=f"Chung {so(chung, 2)}%",
                  annotation_position="top", annotation_font=dict(color=CHU_PHU, size=11))
    fig.update_xaxes(title_text="Tỷ lệ quay lại trong 90 ngày (%), vạch ngang là khoảng sai số 95%", rangemode="tozero")
    ve(dinh_dang(fig, 120 + 70 * len(s), "Tỷ lệ quay lại theo nhóm"))
    bang_so(s)

    co = D["cohort"].pivot(index="cohort_month", columns="thang_thu_k", values="ty_le_con_hoat_dong_%")
    co = co.drop(columns=[0], errors="ignore")
    fig = go.Figure(go.Heatmap(z=co.values, x=[f"+{c}" for c in co.columns], y=co.index, colorscale=THANG_XANH, zmin=0,
                               xgap=2, ygap=2, colorbar=dict(title="%", thickness=12),
                               hovertemplate="Cohort %{y}<br>Tháng %{x}<br>%{z:.2f}% khách còn mua<extra></extra>"))
    fig.update_yaxes(autorange="reversed", title_text="Tháng mua đầu", type="category", dtick=1)
    fig.update_xaxes(title_text="Số tháng kể từ tháng mua đầu", side="top", type="category")
    ve(dinh_dang(fig, 540, "Cohort: % khách của mỗi tháng còn mua ở các tháng sau").update_layout(margin=dict(l=10, r=10, t=105, b=10)))
    bang_so(D["cohort"])

    r = kn[kn["bien"] == nhom].set_index("gia_tri")
    hi, thap = r.loc["4-5 sao"], r.loc["1-2 sao"]
    tach = (hi["ty_le_%"] - hi["sai_so_95_%"]) > (thap["ty_le_%"] + thap["sai_so_95_%"])
    m1_val = co[1].dropna().mean() if 1 in co.columns else np.nan
    sau_val = co[[c for c in co.columns if c >= 2]].stack().mean()
    hop_nhan_xet([
        f"Khách thật sự quay lại ở ngày sau là rất ít: **{so(k['khac_ngay'] / k['n'] * 100, 2)}%** trên toàn giai đoạn "
        f"và **{so(a_khac / n90 * 100, 2)}%** trong 90 ngày. Với sàn này, mua lặp lại không phải nguồn doanh thu chính.",
        f"Khách có đơn đầu 4-5 sao quay lại {so(hi['ty_le_%'], 2)}%, nhóm 1-2 sao {so(thap['ty_le_%'], 2)}%. "
        + ("Hai khoảng sai số không chồng nhau nên khác biệt có vẻ thật, nhưng độ lớn nhỏ." if tach else
           "Hai khoảng sai số chồng nhau nên chưa đủ chắc để nói có khác biệt."),
        f"Ở bảng cohort, tháng thứ +1 chỉ còn trung bình khoảng **{so(m1_val, 2)}%** khách còn mua, rồi giảm về quanh **{so(sau_val, 2)}%** ở các tháng từ +2 trở đi. "
        "Các cohort ở xa (tháng +15 trở đi) chỉ có vài tháng mua đầu nên số liệu dao động nhiều.",
        "**Lưu ý:** chỉ xét khách có đủ 90 ngày quan sát để các khách mua gần cuối giai đoạn không kéo tỷ lệ xuống. "
        "Quan hệ giữa điểm review và việc quay lại cũng chưa chắc là nhân quả.",
    ])


# ================================================================= TRANG 4
def trang_nguoi_ban():
    st.title("Chất lượng người bán")
    q4, tt = D["q4"].copy(), D["q4_tt"]
    q4["ma"] = q4["seller_id"].str[:8]
    q4["nhom_ngan"] = q4["nhom"].str.split(" \\(").str[0]

    c1, c2 = st.columns([2, 1])
    nhom_chon = c1.multiselect("Nhóm người bán", sorted(q4["nhom"].unique()), default=sorted(q4["nhom"].unique()))
    bang_ban = c2.multiselect("Bang của người bán", sorted(q4["seller_state"].dropna().unique()), default=[])
    q = q4[q4["nhom"].isin(nhom_chon)]
    if bang_ban:
        q = q[q["seller_state"].isin(bang_ban)]
    if q.empty:
        st.warning("Không có người bán nào phù hợp với bộ lọc.")
        return

    cau_hinh = {  # nhóm ưu tiên xử lý màu cam, nhóm tốt màu xanh, hai nhóm nhỏ màu xám khác ký hiệu
        "Doanh thu lớn, chất lượng thấp (ưu tiên xử lý)": (CAM, "circle", 9),
        "Ngôi sao": (XANH, "circle", 9),
        "Quy mô nhỏ, chất lượng thấp (theo dõi)": (XAM, "x", 8),
        "Quy mô nhỏ, chất lượng tốt (tiềm năng)": (XAM, "circle-open", 8),
    }
    fig = go.Figure()
    for ten, (mau, kt, kc) in cau_hinh.items():
        s = q[q["nhom"] == ten]
        if s.empty:
            continue
        fig.add_trace(go.Scatter(
            x=s["doanh_thu"], y=s["diem_hieu_chinh"], mode="markers", name=ten,
            marker=dict(color=mau, symbol=kt, size=kc, opacity=0.8, line=dict(color="white", width=1)),
            customdata=np.stack([s["ma"], s["seller_state"], s["so_don"], s["ty_le_tre"] * 100], axis=-1),
            hovertemplate="Người bán %{customdata[0]} (%{customdata[1]})<br>Doanh thu R$ %{x:,.0f}<br>"
                          "Điểm hiệu chỉnh %{y:.2f}<br>%{customdata[2]} đơn, trễ %{customdata[3]:.1f}%<extra></extra>"))
    x_cat = float(q4["doanh_thu"].median())
    thap_ = q4.loc[q4["nhom"].str.contains("chất lượng thấp"), "diem_hieu_chinh"].max()
    tot_ = q4.loc[~q4["nhom"].str.contains("chất lượng thấp"), "diem_hieu_chinh"].min()
    y_cat = float((thap_ + tot_) / 2)
    fig.add_vline(x=x_cat, line_dash="dash", line_color=CHU_PHU)
    fig.add_hline(y=y_cat, line_dash="dash", line_color=CHU_PHU)
    fig.update_xaxes(type="log", title_text="Doanh thu của người bán (R$, thang log)",
                     tickvals=[300, 1000, 3000, 10000, 30000, 100000], ticktext=["300", "1k", "3k", "10k", "30k", "100k"], minor=dict(showgrid=False, ticks=""))
    fig.update_yaxes(title_text="Điểm review hiệu chỉnh")
    fig.update_layout(legend=dict(orientation="h", y=-0.25))
    ve(dinh_dang(fig, 520, "Doanh thu và chất lượng của người bán"))
    st.caption(f"Đường nét đứt: doanh thu trung vị (R$ {so(x_cat)}) và ngưỡng chất lượng (điểm {so(y_cat, 2)}, xấp xỉ điểm trung bình của sàn). "
               "Điểm hiệu chỉnh kéo điểm của người bán ít đơn về gần mức trung bình, để người bán có vài đơn không bị xếp hạng nhầm.")
    bang_so(q[["seller_id", "seller_state", "doanh_thu", "so_don", "diem_tb", "diem_hieu_chinh", "ty_le_tre", "nhom"]])

    ca, cb = st.columns([1, 1])
    with ca:
        t = tt.sort_values("ty_trong_doanh_thu_%")
        mau = [CAM if "ưu tiên" in n else XANH for n in t["nhom"]]
        fig = go.Figure(go.Bar(x=t["ty_trong_doanh_thu_%"], y=t["nhom"].str.split(" \\(").str[0], orientation="h", marker_color=mau,
                               text=[f"{so(v, 1)}% ({n} người)" for v, n in zip(t["ty_trong_doanh_thu_%"], t["so_nguoi_ban"])],
                               textposition="outside", cliponaxis=False,
                               hovertemplate="%{y}<br>%{x:.1f}% doanh thu của người bán được xếp hạng<extra></extra>"))
        fig.update_layout(bargap=0.4)
        fig.update_xaxes(range=[0, 80])
        ve(dinh_dang(fig, 330, "% doanh thu của người bán được xếp hạng, theo nhóm"))
        bang_so(tt)
    with cb:
        uu_tien = q4[q4["nhom"].str.contains("ưu tiên")].sort_values("doanh_thu", ascending=False)
        st.markdown("**Danh sách ưu tiên xử lý** (doanh thu lớn nhưng chất lượng thấp)")
        hien = uu_tien[["ma", "seller_state", "doanh_thu", "so_don", "diem_hieu_chinh", "ty_le_tre", "ty_le_1_2_sao"]].head(15).copy()
        hien["ty_le_tre"] = (hien["ty_le_tre"] * 100).round(1)
        hien["ty_le_1_2_sao"] = (hien["ty_le_1_2_sao"] * 100).round(1)
        hien.columns = ["Mã", "Bang", "Doanh thu", "Số đơn", "Điểm hiệu chỉnh", "% trễ", "% 1-2 sao"]
        st.dataframe(hien, width="stretch", hide_index=True, height=300)
        st.download_button("Tải toàn bộ danh sách (CSV)", uu_tien.drop(columns=["ma", "nhom_ngan"]).to_csv(index=False).encode("utf-8-sig"),
                           file_name="nguoi_ban_uu_tien_xu_ly.csv", mime="text/csv")

    p = tt[tt["nhom"].str.contains("ưu tiên")].iloc[0]
    s_ = tt[tt["nhom"] == "Ngôi sao"].iloc[0]
    hop_nhan_xet([
        f"Nhóm **ưu tiên xử lý** có {int(p['so_nguoi_ban'])} người bán nhưng chiếm **{so(p['ty_trong_doanh_thu_%'], 1)}%** doanh thu của các người bán được xếp hạng, "
        f"điểm trung bình {so(p['diem_tb'], 2)} và tỷ lệ trễ {so(p['ty_le_tre_tb'] * 100, 1)}%. Đây là nhóm đáng can thiệp trước.",
        f"Nhóm **Ngôi sao** ({int(s_['so_nguoi_ban'])} người) đóng góp {so(s_['ty_trong_doanh_thu_%'], 1)}% doanh thu (cùng cách tính) với điểm {so(s_['diem_tb'], 2)} "
        f"và trễ chỉ {so(s_['ty_le_tre_tb'] * 100, 1)}%.",
        "Cải thiện giao hàng của nhóm ưu tiên xử lý là hướng khả thi nhất vì ở trang 2 mức trễ đi kèm điểm review thấp rõ rệt. "
        "Tuy vậy, ta chưa chứng minh được việc giảm trễ sẽ nâng điểm lên bằng đó.",
        "**Giới hạn:** chỉ xếp hạng người bán có đủ số đơn chỉ bán một mình (ngưỡng đặt ở Bước 4), nên người bán rất nhỏ không có mặt ở đây.",
    ])


# ================================================================= TRANG 5
def trang_mo_hinh():
    st.title("Mô hình dự đoán và dữ liệu")
    st.markdown("#### Dự đoán đơn có nguy cơ bị 1-2 sao")
    auc = D["auc"].copy()
    mau = [XAM, XAM, XANH]
    fig = go.Figure(go.Bar(x=auc["auc_test"], y=auc["mo_hinh"], orientation="h", marker_color=mau,
                           text=[so(v, 3) for v in auc["auc_test"]], textposition="outside", cliponaxis=False,
                           hovertemplate="%{y}<br>AUC %{x:.3f}<extra></extra>"))
    fig.update_layout(bargap=0.5)
    fig.update_yaxes(autorange="reversed")
    fig.update_xaxes(range=[0.5, 0.8], title_text="AUC trên tập kiểm tra (0,5 là đoán mò)")
    ve(dinh_dang(fig, 260, "So sánh AUC trên tập kiểm tra"))
    bang_so(auc)
    a = auc["auc_test"].tolist()
    hop_nhan_xet([
        f"Chỉ xếp hạng theo số ngày trễ cho AUC **{so(a[0], 3)}**. Mô hình logistic không dùng biến giao hàng đạt {so(a[1], 3)}, "
        f"còn mô hình đầy đủ đạt **{so(a[2], 3)}**.",
        "Tức là các biến giao hàng đóng góp phần lớn khả năng phân biệt, khớp với kết quả ở trang 2.",
        "Trong notebook Bước 4, nhóm 10% đơn có rủi ro cao nhất chứa khoảng 36,8% số đơn bị 1-2 sao. Mô hình có ích để xếp thứ tự ưu tiên, nhưng không đủ chính xác để tự quyết định từng đơn.",
        "Dữ liệu chia theo thời gian (huấn luyện đến hết 2017, kiểm định quý 1/2018, kiểm tra từ tháng 4/2018). Siêu tham số chọn trên tập kiểm định, tập kiểm tra chỉ chấm một lần.",
    ])

    st.markdown("#### Định nghĩa các chỉ số")
    kpi = D["kpi"].copy()
    kpi["gia_tri"] = kpi["gia_tri"].round(3)
    st.dataframe(kpi.rename(columns={"chi_so": "Chỉ số", "gia_tri": "Giá trị", "don_vi": "Đơn vị", "dinh_nghia": "Định nghĩa"}),
                 width="stretch", hide_index=True)
    st.caption("Hai dòng cuối (3,05% và 2,31%) có tính cả đơn đặt thêm trong cùng ngày. Dashboard và app dùng chỉ số khác ngày ở trang 3.")

    st.markdown("#### Các file dữ liệu của dashboard")
    st.dataframe(D["mota"].rename(columns={"ten_file": "File", "mo_ta": "Mô tả", "moi_dong_la": "Mỗi dòng là",
                                           "trang_dashboard": "Trang", "so_dong": "Số dòng", "so_cot": "Số cột"}),
                 width="stretch", hide_index=True)


{"1. Tổng quan": trang_tong_quan, "2. Giao hàng và review": trang_giao_hang, "3. Khách quay lại": trang_quay_lai,
 "4. Người bán": trang_nguoi_ban, "5. Mô hình và dữ liệu": trang_mo_hinh}[TRANG]()
