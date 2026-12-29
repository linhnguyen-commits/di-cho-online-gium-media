# Tự đăng video kênh Đi Chợ Online Giùm

- `lich.json`: các bài chờ đăng. Thêm bằng `python tu-dang/them.py <n> <giờ +07:00> [fb,yt]`, rồi commit và push lên nhánh `claude/project-thread-kw3kl1`.
- `da-dang.json`: sổ bài đã gửi, máy tự ghi. Trước khi push nhớ `git pull` để lấy sổ mới.
- `python tu-dang/dang.py thu`: xem trước, không gọi mạng.
- GitHub chạy mỗi 30 phút từ 19:07 tới 21:37 giờ Việt Nam. Bài trễ quá 6 tiếng thì bỏ. Tối đa 6 bài mỗi mạng trong 24 giờ.
- Bài `dang-gui` hoặc `loi` không tự gửi lại, vì có thể đã lên rồi. Xem trên trang trước, chưa lên thì xóa dòng đó trong sổ để gửi lại.
- Mã truy cập chỉ nằm trong Settings > Secrets and variables > Actions của kho: `FB_PAGE_TOKEN`, `YT_CLIENT_ID`, `YT_CLIENT_SECRET`, `YT_REFRESH_TOKEN`. Không ghi vào file nào.
- Chỉ chạy với đúng trang và kênh trong `cau-hinh.json`; mã của trang khác là dừng.
