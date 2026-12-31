# Sunflowers 3D · ASCII / Glyph Bouquet

Bó hoa hướng dương 3D bằng lưới ký tự ngữ nghĩa (`sunflower`, `seed`, `leaf`, `stem`, `paper`, `bow`, `eucalyptus`, `button`) — chạy hoàn toàn bằng 1 file tĩnh [index.html](index.html), không cần cài đặt hay backend.

## Tính năng chính (`index.html`)

- **Bó hoa 14 bông 3D nở động**: tự mọc cành, xoắn 144 hạt/bông theo góc vàng, bung cánh, gói giấy kraft, thắt nơ satin, 2 con ong và mặt trời tự chạy vòng cung qua lại không dừng.
- **Gửi bông kèm lời chúc (Zero backend)**: bấm **🎁 Gửi bông** để tạo URL kèm lời chúc — khi người nhận mở link, hoa nở xong sẽ hiện thiệp lời chúc gõ chữ mờ sang trọng.
  ```text
  index.html?to=Mốc+Chan&msg=Chúc+em+luôn+rực+rỡ+như+hướng+dương&from=Huy+Iu+Của+Mốc&theme=golden
  ```
- **Quay clip TikTok / Reels trực tiếp**: chuyển tỷ lệ `Tràn viền` / `9:16` / `1:1` và bấm **● Quay 15s** để trình duyệt tự ghi và tải về file `.mp4` 60 fps (tự fallback `.webm` trên trình duyệt cũ), kèm luôn thiệp lời chúc nếu có.
- **3 tông màu**: `Nắng vàng` (hướng dương cổ điển), `Hoàng hôn` (cam hồng ấm áp), `Ánh trăng` (trăng bạc lãng mạn).
- **Tương tác trực tiếp**: kéo chuột xoay góc 3D, chạm/click để thả hạt phấn sáng, bật `☀ Mouse` (`M`) để mặt trời và cả 14 bông hoa quay theo con trỏ chuột.

## Phím tắt

- `Space`: Tạm dừng / Tiếp tục
- `R`: Xem lại cảnh hoa nở từ đầu
- `M`: Bật / tắt chế độ mặt trời theo chuột
- `F`: Toàn màn hình
- `Esc`: Dừng quay sớm / Đóng hộp thoại

## Deploy miễn phí lên GitHub Pages

1. Đẩy repo lên GitHub.
2. Vào **Settings → Pages → Source: Deploy from a branch (`main` / root)**.
3. Mở link GitHub Pages và bấm **🎁 Tặng link** để chia sẻ.

## Các phiên bản khác trong repo

- [index.html](index.html): Bản web đầy đủ để chia sẻ link tặng & quay clip.
- [sunflowers_clean.html](sunflowers_clean.html): Bản tối giản chỉ có bó hoa + điều khiển nhẹ.
- [sunflowers.html](sunflowers.html): Bản bố cục dọc 9:16 kèm HUD thông số và khung code `sunflowers.py` tự cuộn giống clip gốc.
- [sunflowers.py](sunflowers.py) / [sunflowers_terminal.py](sunflowers_terminal.py): Bản chạy trực tiếp trong terminal (chỉ dùng thư viện chuẩn Python 3):
  ```powershell
  python sunflowers.py --mode ascii --width 100 --height 32 --fps 30
  ```

## Nguồn cảm hứng

- Lấy cảm hứng từ tác phẩm bó hoa hướng dương ASCII/glyph của **@ascthitics**.

