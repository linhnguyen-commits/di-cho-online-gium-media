# Tự đăng video kênh Đi Chợ Online Giùm

- `lich.json`: các bài chờ đăng. Thêm bằng `python tu-dang/them.py <n> <giờ +07:00> [fb,yt]`, rồi commit và push lên nhánh `claude/project-thread-kw3kl1`.
- Mạng cần video khác: thêm `"video": "video/...-yt.mp4"` trong `mang.yt`.
- `da-dang.json`: sổ bài đã gửi, máy tự ghi. Trước khi push nhớ `git pull` để lấy sổ mới.
- `python tu-dang/dang.py thu`: xem trước, không gọi mạng.
- Mỗi tối khoảng 18:52 giờ Việt Nam Claude bật workflow với `canh=true`; máy canh tới 21:20 và đăng đúng giờ hẹn, nên hẹn bài trong 19:05–21:15. Lịch cron 19:07–21:37 chỉ là dự phòng, tối 30/12/2026 GitHub không chạy lượt nào. Bài trễ quá 6 tiếng thì bỏ. Tối đa 6 bài mỗi mạng trong 24 giờ.
- Bài `dang-gui` hoặc `loi` không tự gửi lại, vì có thể đã lên rồi. Xem trên trang trước, chưa lên thì xóa dòng đó trong sổ để gửi lại.
- Mã truy cập chỉ nằm trong Settings > Secrets and variables > Actions của kho: `FB_PAGE_TOKEN`, `YT_CLIENT_ID`, `YT_CLIENT_SECRET`, `YT_REFRESH_TOKEN`. Không ghi vào file nào.
- Chỉ chạy với đúng trang và kênh trong `cau-hinh.json`; mã của trang khác là dừng.
- `khong_link` trong `cau-hinh.json`: mạng chưa được Shopee Affiliate duyệt, máy tự bỏ link khi đăng; `lich.json` vẫn giữ link. Được duyệt thì xóa mạng đó khỏi danh sách.
