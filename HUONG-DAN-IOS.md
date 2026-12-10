# Mèo tiết kiệm / NekoSave cho iPhone (cài bằng SideStore)

## 1. Build file .ipa trên GitHub
1. Tạo repo mới trên GitHub (private cũng được), ví dụ `nekosave`.
2. Giải nén file zip, upload **toàn bộ nội dung** lên repo, giữ nguyên thư mục `src`, `.github`, các file `project.yml`, `build.sh`.
   - Thư mục `.github` là thư mục ẩn, trên Mac nhấn Cmd+Shift+. để thấy. Nếu kéo thả không lên được: vào tab **Actions > set up a workflow yourself**, dán nội dung file `build.yml.txt` rồi commit.
3. Vào tab **Actions > Build IPA > Run workflow**. Đợi vài phút.
4. Xong thì mở lần chạy đó, kéo xuống **Artifacts**, tải `NekoSave-ipa` (file zip, bên trong là `NekoSave.ipa`).
5. Nếu lỗi đỏ: mở bước **Build**, chụp 30 dòng cuối gửi tao. Nếu lỗi là `runs-on: xcode-27` không tồn tại, sửa dòng đó trong `.github/workflows/build.yml` thành `macos-latest`.

## 2. Cài bằng SideStore
Chuyển file `NekoSave.ipa` sang iPhone (AirDrop, Files), mở SideStore > My Apps > dấu **+** > chọn file. Nhớ để SideStore tự refresh nền như mày đã set.

## 3. Sync Google bằng Apps Script (không cần Google Cloud, không hết hạn 7 ngày)
Làm theo file `HUONG-DAN-APPS-SCRIPT.md`: dán `Code.gs` vào Apps Script, đổi TOKEN, Deploy. Rồi trong app: **Cài đặt > Google Sheet / Drive > Cấu hình**, dán URL `/exec` và TOKEN. Mày đã làm cho bản web thì dùng lại đúng URL và TOKEN cũ, không cần làm lại.
(Bản app này không còn dùng đăng nhập Google trực tiếp nữa, nên bỏ qua mọi bước tạo Client ID.)

## 4. Chuyển dữ liệu từ bản web
Trên bản web: **Cài đặt > Xuất file JSON**. Trên app iPhone: **Cài đặt > Nhập file JSON**. Rồi cấu hình Apps Script để backup.

## 5. Có gì khác bản web
- Tên app theo ngôn ngữ máy: tiếng Việt "Mèo tiết kiệm", còn lại "NekoSave" (chữ bên trong app vẫn tiếng Việt).
- Icon có đủ sáng, tối, phủ màu (tint), trong suốt (clear). Hai chế độ sau do iOS tự sinh từ lớp hình mèo.
- Vuốt ngang để đổi tab, chuyển tab và mở popup có hiệu ứng, có rung nhẹ khi đổi tab.
- Khoá app dùng Face ID / Touch ID thật của iPhone, màn hình đa nhiệm cũng bị che.
- Chọn người mượn từ danh bạ iPhone trực tiếp, không cần file .vcf.
- Giá vàng và coin app tự lấy, không cần Apps Script nữa. Giá vàng vẫn chỉ lấy tới khi thành công 1 lần mỗi ngày.
- Bản web cũ và `Code.gs` không dùng nữa.
