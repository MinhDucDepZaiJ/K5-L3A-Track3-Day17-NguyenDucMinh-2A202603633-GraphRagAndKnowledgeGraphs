# Báo cáo Lab Day 17 — Agent Knowledge Base

**Họ tên:** Nguyễn Đức Minh · **MSSV:** 2A202603633  
**Provider CP3:** OpenAI · **Strong/Fast:** `gpt-4o-mini` · **Retrieval CP2:** BM25

## 0. Đọc repo

Các hệ thống chạy cùng bộ câu hỏi. Các hệ thống dùng context chia sẻ trình tạo câu trả lời. Benchmark ghi usage theo từng lượt chạy để so sánh. Metadata `prev/next` và `links` mô tả quan hệ giữa các trang, phục vụ mở rộng retrieval và dựng graph. `symbols` cung cấp tên API được nhắc đến. Giả thuyết cần kiểm tra ở CP7 là flat RAG dễ bỏ sót một phía khi câu hỏi cần đối chiếu nhiều trang.

## 1. Khám phá corpus

| Section | Trang | Section | Trang |
|---|---:|---|---:|
| about | 5 | installing | 10 |
| basics | 8 | integrations | 6 |
| best-practices | 7 | site | 1 |
| examples | 13 | timeline-js | 24 |
| features | 12 | timeline-react | 21 |
| graph-nexus | 3 | Tổng | 110 |

Ngắn nhất: `examples-teammessages` (105 ký tự). Dài nhất: `graph-nexus-timeline-js-api` (41.246 ký tự). Có 16 cặp gần trùng giữa các section theo Jaccard trên cụm 5 từ, ngưỡng 0,5. API Timeline JS và React là một ví dụ. Symbol phổ biến: `Chart.load` (12 trang), `Chart.layout` (10), `Chart.foreground` (8). Đoạn gần trùng có thể chiếm nhiều vị trí trong top-k, trong khi câu hỏi đối chiếu như q11 cần bằng chứng từ nhiều trang.

## 2. Chunking, BM25 và Flat RAG

| Câu | Fixed có trang gold trong top-6 | Heading có trang gold trong top-6 |
|---|---|---|
| q01 | Có | Có |
| q02 | Có | Có |
| q03 | Có | Có |
| q04 | Có | Có |
| q05 | Có | Có |
| Tổng | 5/5 | 5/5 |

Tiêu chí là có ít nhất một trang gold. Kết quả q04 không cho biết đã lấy đủ các trang gold hay chưa. Breadcrumb mang tên trang và heading vào từng chunk. Tokenizer tách tên API dạng camelCase và tên có dấu chấm, cho phép BM25 so khớp cả tên đầy đủ và từng thành phần. Kiểm thử CP2 trên máy học viên: 4 passed.

## 3. Agentic loop

| Câu | Nguồn trace | Bước | Chuỗi hành động | Context tokens |
|---|---|---:|---|---:|
| q10 | OpenAI | 1 | answer | 523 |
| q10 | Offline, judge giả | 2 | follow_links → answer | — |
| q24 | OpenAI | 3 | search → search → search lặp | 1109 |

q10 dừng ngay khi judge đánh dấu đủ bằng chứng. Trong kiểm thử offline, agent thêm `graph-nexus-features-3d-view#links`. q24 bổ sung lần lượt 1 và 3 chunk, sau đó dừng vì truy vấn lặp và trả lời tài liệu không đề cập giá license. Ở q11, judge dừng quá sớm và chỉ thấy nguồn nói PDF export dùng PDFKit.

Số lượt gọi logic của Agentic RAG ở q10 và q24 lần lượt là 2 và 4, so với 1 lượt tạo câu trả lời cho mỗi câu ở Flat RAG. Trong benchmark, Agentic dùng trung bình 2,2 lượt gọi, 1.829/92 token vào/ra mỗi câu. Flat dùng 1 lượt, 1.005/65 token. Theo giá cấu hình cho hai tier, chi phí tương ứng là 0,0022624 và 0,0026552 USD/câu.

## 4. Compiled wiki

OpenAI build đủ 110 trang thành 22 chủ đề, phát hiện 16 trang gần trùng và ghi 11 dòng cảnh báo trong `data/wiki/_lint.md`.

> CONFLICT: PDF export requires no additional dependencies [graph-nexus-features-pdf-export] vs PDF export requires additional dependencies as per Nexus documentation [graph-nexus-installing-using-graph-nexus-with-plain-javascript].

Trang PDF Export nói trình ghi PDF đã được tích hợp và người dùng không cần cài thêm. Trang Plain JavaScript nói Nexus bao gồm các dependency bổ sung cho PDF export. Wiki nhận ra khác biệt trong cách diễn đạt, nhưng đã diễn giải “includes” thành “requires”. Tài liệu có thể đang nói về thư viện đi kèm và yêu cầu cài đặt riêng. Cần kiểm tra từng cảnh báo trước khi tính số mâu thuẫn thật. Ví dụ, cả hai hướng dẫn Rollup và Webpack đều nói cần Node.js.

Lượt build đầy đủ ghi 122 lượt gọi logic, 187.841 token vào, 29.436 token ra và 488,5 giây LLM cộng dồn. Lượt này tái sử dụng ghi chú 10 trang từ smoke test. Giá trị 0,2433 USD lấy từ cấu hình giá của lab và chỉ phản ánh lượt build đầy đủ đã báo cáo.


## 5. Knowledge graph

Build đủ 110 trang tạo 1.205 node và 4.793 cạnh. Node gồm Page 110, Section 11, Symbol 266, Object 11, Value 206, Option 162, Feature 141, Method 91, Library 76, Component 73, Event 46 và Mode 12.

| Lớp | Cạnh | Ví dụ số lượng theo quan hệ |
|---|---:|---|
| Deterministic | 1.242 | MENTIONS 434, LINKS_TO 347, MEMBER_OF 256, IN_SECTION 110, NEXT 95 |
| LLM | 1.045 | CONFIGURED_BY 405, REQUIRES 178, DEFAULT_IS 151, PART_OF 144 |
| Derived | 2.506 | MENTIONED_IN 1.384, RELATED 1.122 |

Trong 1.067 triple ứng viên, giữ 1.045, loại 3 vì ontology (0,28%) và 19 vì evidence (1,78%). Ba triple hữu ích:

- `map mode — REQUIRES → Leaflet.js` xác định bước nạp thư viện trước khi hiện bản đồ.
- `map mode — DEFAULT_IS → OpenStreetMap` áp dụng khi URL template chưa được chỉ định.
- `3D view — CONFIGURED_BY → view3d` chỉ đúng option, evidence còn yêu cầu chạy force layout.

Triple `map mode — INCOMPATIBLE_WITH → third party Leaflet plugins` lọt qua vì evidence khớp từ và quan hệ thuộc ontology. Trang gốc chỉ nói các plugin đó chưa được kiểm thử, nên kết luận không tương thích thiếu căn cứ. Index graph ghi 110 lượt logic, 138.211 token vào, 61.976 token ra và 0,8962 USD theo giá cấu hình, kể cả usage được tái hiện từ cache.

## 6. GraphRAG

Ở q11, Flat top-6 và context GraphRAG đều có ba trang gold: PDF Export, Security và Third-party Libraries. GraphRAG còn đưa Upgrading và những trang ngoài chủ đề trực tiếp như Timeline API vào context.

| q11 | Có hub cutoff | Bỏ hub cutoff |
|---|---:|---:|
| Node | 345 | 636 |
| Cạnh | 742 | 2.061 |
| Trang nguồn | 13 | 14 |
| Context tokens | 2.194 | 2.203 |

Cutoff giảm 45,8% node và 64,0% cạnh. Cả hai lượt đều kết luận cần import PDFKit và chỉ trích Security. Việc có đủ nguồn trong context chưa giúp hệ thống trình bày khác biệt với trang PDF Export.

## 7. Benchmark

150 lượt (6 hệ thống × 25 câu), 0 lỗi. Judge và generator cùng dùng gpt-4o-mini. Bảng dùng số làm tròn từ benchmark.

| Hệ thống | Điểm TB | Recall | Giây | Lượt LLM | Token vào/ra | USD/câu | Lỗi |
|---|---:|---:|---:|---:|---:|---:|---:|
| Closed Book | 30% | 0% | 2,13 | 1,0 | 52/75 | 0,0009 | 0 |
| Flat | 84% | 93% | 1,81 | 1,0 | 1.005/65 | 0,0027 | 0 |
| Agentic | 90% | 92% | 4,06 | 2,2 | 1.829/92 | 0,0023 | 0 |
| Wiki | 82% | 85% | 1,61 | 1,0 | 935/31 | 0,0022 | 0 |
| Graph | 86% | 87% | 1,81 | 1,0 | 2.430/61 | 0,0055 | 0 |
| Hybrid | 82% | 98% | 1,86 | 1,0 | 2.524/69 | 0,0057 | 0 |

Wiki dẫn nhóm single-hop (96%). Agentic, Wiki và Graph cùng đạt 100% ở aggregation. Agentic, Graph và Hybrid cùng đạt 100% ở cross-component, trong đó q14 được 1,0 so với 0,5 của Flat. Flat và Agentic đồng hạng multi-hop (100%). Mọi hệ thống đạt 0,5 ở câu conflict duy nhất (q11). Mọi hệ thống dùng retrieval đạt 100% trên hai câu unanswerable. Hybrid có recall cao nhất nhưng kém Flat về điểm trung bình. Ở q11, Flat, Graph và Hybrid đều có recall 100% và điểm 0,5.

**Hòa vốn với Flat.** Dựa trên trung bình từ JSONL, Wiki tiết kiệm 0,0026552 − 0,0021832 = 0,000472 USD/câu. Với chi phí index được ghi là 0,2433 USD, cần 516 câu (làm tròn lên). Graph tốn 0,0054692 USD/câu và có chi phí index 0,8962 USD, nên không hòa vốn so với Flat theo giá cấu hình này. Các mức giá strong 2/10 và fast 0,1/0,5 USD mỗi triệu token là giá cấu hình lab, không đại diện cho hóa đơn OpenAI. Chi phí query không gồm judge. Độ trễ benchmark có tái hiện thời gian từ cache.

| Đối chiếu tay | Judge | Tay | Lý do |
|---|---:|---:|---|
| q01 Flat | 1 | 1 | Nêu đúng GraphNexus.webGLSupport(). |
| q07 Hybrid | 0 | 0,5 | Nêu đúng Betweenness và PageRank, thêm Closeness và bỏ sót eigencentrality. |
| q11 Graph | 0,5 | 0,5 | Chỉ trình bày phía PDFKit, bỏ qua nguồn nói trình ghi tích hợp. |
| q14 Agentic | 1 | 0,5 | Nêu thay đổi giống nhau, thiếu chi tiết trang React trỏ tới hướng dẫn JS để xem toàn bộ danh sách. |
| q24 Agentic | 1 | 1 | Từ chối đúng vì tài liệu không có giá license. |

Đồng ý 3/5 theo chấm tay. Mẫu chọn có chủ đích, bao gồm câu đúng, câu nhiều ý, câu mâu thuẫn và câu thiếu dữ liệu. q14 cho thấy judge có thể cho đủ điểm khi câu trả lời hợp lý nhưng bỏ sót một ý tham chiếu. Quy mô 25 câu, một lượt chạy và cùng model cho judge lẫn generator giới hạn khả năng suy rộng.

## 8. Khuyến nghị

Với bộ tài liệu SDK tương tự, dùng Flat làm mặc định vì đạt 84% ở 1,81 giây và đáp ứng tốt nhóm multi-hop của mẫu này. Ưu tiên Agentic cho câu cần đối chiếu nhiều thành phần nếu chấp nhận thêm độ trễ. Trước khi dùng cho câu hỏi về phiên bản hoặc dependency, yêu cầu câu trả lời trích và trình bày các nguồn bất đồng. Kết quả q11 cho thấy cả sáu cấu hình còn thiếu ở bước này.
