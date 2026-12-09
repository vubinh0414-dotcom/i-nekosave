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

## 3. Tạo mã đăng nhập Google (làm 1 lần, khoảng 10 phút)
1. Vào https://console.cloud.google.com, tạo **project** mới tên `NekoSave`.
2. Menu **APIs & Services > Library**, tìm **Google Drive API**, bấm **Enable**.
3. **APIs & Services > OAuth consent screen** (hoặc **Google Auth Platform**): chọn **External**, điền tên app `NekoSave`, email của mày. Ở mục Data Access / Scopes thêm quyền `.../auth/drive.file`.
4. **Quan trọng:** bấm **Publish app** để chuyển từ *Testing* sang *In production*. Nếu để Testing, đăng nhập sẽ hết hạn sau 7 ngày. Quyền `drive.file` không cần Google duyệt; lúc đăng nhập sẽ có cảnh báo "Google hasn't verified this app", bấm **Advanced > Go to NekoSave** là qua.
5. **Credentials > Create credentials > OAuth client ID**, Application type chọn **iOS**, Bundle ID điền đúng: `com.nekosave.app`. Bấm Create.
6. Copy **Client ID** (đuôi `.apps.googleusercontent.com`).
7. Trong app: **Cài đặt > Google Drive > Đăng nhập Google**, dán Client ID, đăng nhập. App tạo thư mục `NekoSave` trên Drive, file `latest.json` là bản mới nhất, mỗi ngày thêm 1 file `backup-ngày.json`. App chỉ thấy file do chính nó tạo, không đọc được file khác của mày.

Bundle ID có thể bị SideStore đổi lúc cài (nó thêm hậu tố). Nếu Google báo lỗi `invalid_request`/`redirect_uri`, đó là lý do; nhắn tao, tao chỉnh cách đăng nhập.

## 4. Chuyển dữ liệu từ bản web
Trên bản web: **Cài đặt > Xuất file JSON**. Trên app iPhone: **Cài đặt > Nhập file JSON**. Rồi đăng nhập Google để backup.

## 5. Có gì khác bản web
- Tên app theo ngôn ngữ máy: tiếng Việt "Mèo tiết kiệm", còn lại "NekoSave" (chữ bên trong app vẫn tiếng Việt).
- Icon có đủ sáng, tối, phủ màu (tint), trong suốt (clear). Hai chế độ sau do iOS tự sinh từ lớp hình mèo.
- Vuốt ngang để đổi tab, chuyển tab và mở popup có hiệu ứng, có rung nhẹ khi đổi tab.
- Khoá app dùng Face ID / Touch ID thật của iPhone, màn hình đa nhiệm cũng bị che.
- Chọn người mượn từ danh bạ iPhone trực tiếp, không cần file .vcf.
- Giá vàng và coin app tự lấy, không cần Apps Script nữa. Giá vàng vẫn chỉ lấy tới khi thành công 1 lần mỗi ngày.
- Bản web cũ và `Code.gs` không dùng nữa.
