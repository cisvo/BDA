# Olist - ứng dụng Streamlit (Bước 7)

Ứng dụng web hiển thị kết quả phân tích Olist (Brazilian E-Commerce, 2017-01 đến 2018-08).
App chỉ đọc các file CSV trong `dashboard_data/` (do Bước 5 của notebook xuất ra), không chạy lại Spark.

## Cấu trúc
```
app.py                  mã nguồn ứng dụng (5 trang)
requirements.txt        thư viện cần cài
.streamlit/config.toml  giao diện sáng
dashboard_data/         các file CSV đầu vào (fact_orders, fact_order_items, q1_*, q2_*, q3_*, q4_*, ml_auc_test, kpi, mô tả)
```

## Chạy trên máy cá nhân
```
pip install -r requirements.txt
streamlit run app.py
```
Mở http://localhost:8501. App tìm dữ liệu theo thứ tự: biến môi trường `DASHBOARD_DATA_DIR`, rồi
`./dashboard_data` cạnh `app.py`, rồi `./dashboard_data` ở thư mục đang đứng.

## Chạy trên Google Colab
Dùng các cell ở mục "Bước 7" trong notebook chính (ghi `app.py`, cài thư viện, mở đường hầm localtunnel).

## Các trang
1. Tổng quan: 6 chỉ số chính, doanh thu theo tháng, top danh mục, doanh thu theo bang. Có bộ lọc tháng và bang.
2. Giao hàng và review: điểm review theo mức trễ, diễn biến theo tháng, so sánh giữa các bang. Có bộ lọc tháng và bang.
3. Khách quay lại: tỷ lệ quay lại theo nhóm (kèm sai số 95%), bảng cohort. Tách riêng đơn cùng ngày.
4. Người bán: phân nhóm theo doanh thu và chất lượng, danh sách ưu tiên xử lý (tải CSV được).
5. Mô hình và dữ liệu: AUC trên tập kiểm tra, định nghĩa chỉ số, mô tả các file.

Trang 1 và 2 tính lại trực tiếp từ `fact_orders.csv` và `fact_order_items.csv` nên đổi theo bộ lọc.
Trang 3 đến 5 dùng bảng kết quả đã tính sẵn ở Bước 4 nên không đổi theo bộ lọc.

## Triển khai lên Streamlit Community Cloud (tuỳ chọn)
Đưa thư mục này lên một repo GitHub, tạo app mới trên https://share.streamlit.io, chọn `app.py` làm file chính.
Lưu ý: dữ liệu trong `dashboard_data/` sẽ công khai theo repo.
