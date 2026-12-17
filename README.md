# momoBOOK 開放式改機指南與設定檔（Windows 實戰版）

本倉庫整理在 **Windows 11** 環境下將 **momoBOOK（RK3566 / Android 11 A/B）** 無損改機為開放式電子紙閱讀器的完整流程、設定檔與還原手冊。

> [!WARNING]
> **重要安全提醒**：
> 1. **切勿直接刷入他人分享的 `boot_b.img`**，不同批次出廠韌體日期可能不同（例如 `20251205` vs `20260604`），務必從自己機器備份原廠 `boot_b.img` 並在實機修補。
> 2. 改機與刷寫分割區具有風險，請務必做好雙重 SHA-256 校驗與原廠備份。本倉庫不包含任何原廠韌體、商業 App 或 Google 套件檔案。

---

## 參考資料與資訊來源（References & Credits）

本指南與設定主要參照並實作自以下社群與開源專案：

1. **momoBOOK 開放式改機系列技術文章（kywk.me）**
   - [01 硬體架構與封鎖機制分析](https://kywk.github.io/moco/utilities/android/momobook/01-%E7%A1%AC%E9%AB%94%E6%9E%B6%E6%A7%8B%E8%88%87%E5%B0%81%E9%8E%96%E6%A9%9F%E5%88%B6%E5%88%86%E6%9E%90/)
   - [02 突破 Loader 限制與擷取 boot.img](https://kywk.github.io/moco/utilities/android/momobook/02-%E7%AA%81%E7%A0%B4-loader-%E9%99%90%E5%88%B6%E8%88%87%E6%93%B7%E5%8F%96-boot.img/)
   - [03 植入 Magisk v31.1 與解開系統封鎖](https://kywk.github.io/moco/utilities/android/momobook/03-%E6%A4%8D%E5%85%A5-magisk-v31.1-%E8%88%87%E8%A7%A3%E9%96%8B%E7%B3%BB%E7%B5%B1%E5%B0%81%E9%8E%96/)
   - [04 效能優化與開放生態：ZRAM、WebView 與精簡 GApps](https://kywk.github.io/moco/utilities/android/momobook/04-%E6%95%88%E8%83%BD%E5%84%AA%E5%8C%96%E8%88%87%E9%96%8B%E6%94%BE%E7%94%9F%E6%85%8B%EF%BC%9Azram%E3%80%81webview-%E8%88%87%E7%B2%BE%E7%B0%A1-gapps/)
   - [05 打造電子紙專屬桌面：客製化 NoLauncher 與常用工具](https://kywk.github.io/moco/utilities/android/momobook/05-%E6%89%93%E9%80%A0%E9%9B%BB%E5%AD%90%E7%B4%99%E5%B0%88%E5%B1%AC%E6%A1%8C%E9%9D%A2%EF%BC%9A%E5%AE%A2%E8%A3%BD%E5%8C%96-nolauncher-%E8%88%87%E5%B8%B8%E7%94%A8%E5%B7%A5%E5%85%B7/)
2. **閱讀桌面專案（molauncher）**
   - [victorsue0891/molauncher](https://github.com/victorsue0891/molauncher)（[SETUP.md](https://github.com/victorsue0891/molauncher/blob/main/docs/SETUP.md)），基於 [huthief/NoLauncher](https://github.com/huthief/NoLauncher) / [Saranomy/NoLauncher](https://github.com/Saranomy/NoLauncher)
3. **上游開源工具與套件**
   - [topjohnwu/Magisk](https://github.com/topjohnwu/Magisk)（v31.1）
   - [hiifong/rkdevtool](https://github.com/hiifong/rkdevtool)（跨平台 `rkdevtool-cli`）
   - [rockchip-linux/rkbin](https://github.com/rockchip-linux/rkbin)（RK3566 `ddr` 與 `usbplug` 元件）
   - [uazo/cromite](https://github.com/uazo/cromite)（`arm64_SystemWebView.apk`）
   - [MindTheGapps 11.0.0 arm64](https://archive.org/details/mind-the-gapps-11.0.0-arm-64-20230922-081122)
   - 電子紙工具與閱讀器：[Material Files](https://github.com/zhanghai/MaterialFiles)、[EinkBro](https://github.com/plateaukao/einkbro)、[KOReader](https://github.com/koreader/koreader)、[Mihon](https://github.com/mihonapp/mihon)

---

## 本倉庫檔案結構

```text
.
├── README.md                              # 本完整指南
├── scripts/
│   └── build_unrestricted_loader.py       # 製作 RAM-only 無讀取限制 RK3566 Loader 腳本
├── magisk/
│   └── bootstrap.rc                       # 注入 boot ramdisk overlay.d/ 打破雞生蛋限制
└── momobook_open/                         # Magisk 模組骨架（ZRAM / WebView / GApps / LMK）
    ├── module.prop
    ├── system.prop
    ├── service.sh
    └── system/
        ├── priv-app/StressTest/.replace
        └── product/app/webview/.replace
```

---

## 改機完整步驟（Windows 版）

### 步驟 1：開啟工程模式 ADB
1. 在閱讀器進入 **設定 → 系統重置**（會清除本機原有資料與書籍）。
2. 重開機進入開機導覽第一頁歡迎畫面時，**不要按「開始」**。
3. 依序點擊螢幕四個角落兩圈：**右上 → 左下 → 右下 → 右上 → 左下 → 右下**，即可進入工程模式並開啟 USB 偵錯。
4. 連接電腦執行 `adb devices -l` 確認顯示 `model:momoBOOK`。

### 步驟 2：準備 Windows 工具與製作 RAM-only Loader
1. 安裝 Android Platform Tools（`adb`）、Python 3、以及：
   - Rockchip 驅動：`DriverAssitant_v5.14`（以系統管理員執行 `DriverInstall.exe` → 安裝驅動）
   - 跨平台刷機 CLI：[hiifong/rkdevtool](https://github.com/hiifong/rkdevtool/releases)（Windows 版 `rkdevtool-cli.exe`）
2. 從 `rockchip-linux/rkbin` 下載 `bin/rk35/rk3566_ddr_1056MHz_v1.26.bin` 與 `bin/rk35/rk356x_usbplug_v1.17.bin`，執行本倉庫腳本產生無讀取限制 Loader：
   ```powershell
   python scripts/build_unrestricted_loader.py --ddr rk3566_ddr_1056MHz_v1.26.bin --usbplug rk356x_usbplug_v1.17.bin --out rk356x_loader_unrestricted.bin
   ```

### 步驟 3：透過外接 USB Hub 進入 Maskrom 備份原廠分區
> [!IMPORTANT]
> Intel USB 3.1 xHCI 與 Apple Silicon USB-C 直連 RK3566 BootROM Maskrom 常會失敗（Windows 報 Code 10 / `Device Descriptor Request Failed`）。**務必透過外接 USB Hub 連接閱讀器。**

```powershell
adb reboot loader
# 等待約 5 秒後查詢裝置 ID
rkdevtool-cli.exe ld --json
# 假設 ID 為 windows:PCIROOT(0)#PCI(1400)#USBROOT(0):1.3
$dev = "windows:PCIROOT(0)#PCI(1400)#USBROOT(0):1.3"

rkdevtool-cli.exe --device $dev mr --json
Start-Sleep -Seconds 3
rkdevtool-cli.exe --device $dev db rk356x_loader_unrestricted.bin --json
Start-Sleep -Seconds 2

# 備份關鍵分區並做雙重讀取驗證（以 boot_b 為例）
rkdevtool-cli.exe --device $dev rl --start 0x44000 --count 196608 backups/boot_b.img --json
rkdevtool-cli.exe --device $dev rl --start 0x44000 --count 196608 backups/boot_b_verify.img --json
Get-FileHash backups/boot_b.img, backups/boot_b_verify.img -Algorithm SHA256

# 建議一併備份：boot_a (0x14000, 196608)、vbmeta_b (0x13800, 2048)、vbmeta_a (0x13000, 2048)、dtbo_b (0x11000, 8192)、misc (0x0D000, 8192)
rkdevtool-cli.exe --device $dev rd --json
```

### 步驟 4：實機修補 `boot_b.img` 植入 Magisk v31.1 與 `bootstrap.rc`
1. 從 `Magisk-v31.1.apk` 解壓 `assets/boot_patch.sh`、`assets/util_functions.sh` 與 `lib/arm64-v8a/lib{magiskboot,magiskinit,magisk,init-ld,busybox}.so`（去掉 `lib` 與 `.so`），連同本倉庫 `magisk/bootstrap.rc` 與 `backups/boot_b.img` 推到 `/data/local/tmp/magisk_patch/`。
2. 在實機修補並注入 `overlay.d/bootstrap.rc`：
   ```sh
   cd /data/local/tmp/magisk_patch
   chmod 755 boot_patch.sh util_functions.sh magiskboot magiskinit magisk init-ld busybox
   BOOTMODE=true KEEPVERITY=true KEEPFORCEENCRYPT=false PATCHVBMETAFLAG=true sh ./boot_patch.sh ./boot_b.img
   ./magiskboot unpack ./new-boot.img
   ./magiskboot cpio ramdisk.cpio "add 0644 overlay.d/bootstrap.rc bootstrap.rc"
   ./magiskboot repack ./new-boot.img ./boot_b_step2.img
   ```
3. 將 `boot_b_step2.img` 拉回電腦，進入 Maskrom 寫入 `0x44000` 並回讀核對 SHA-256 一致後重開機：
   ```powershell
   rkdevtool-cli.exe --device $dev wl boot_b_step2.img --address 0x44000 --no-reboot --json
   rkdevtool-cli.exe --device $dev rl --start 0x44000 --count 196608 verify_boot_b_step2.img --json
   Get-FileHash boot_b_step2.img, verify_boot_b_step2.img -Algorithm SHA256
   rkdevtool-cli.exe --device $dev rd --json
   ```
4. 開機後安裝 `Magisk-v31.1.apk`，並將上述 Magisk 二進位檔複製一份至 `/data/adb/magisk/`（`chown 0:0`、`chmod 755`），避免 `Magisk environment incomplete`。

### 步驟 5：掛載 `momobook_open` 優化模組（ZRAM / WebView 153 / 精簡 GApps）
1. 下載 Cromite `arm64_SystemWebView.apk` 放入 `momobook_open/system/product/app/webview/webview.apk`。
2. 從 `MindTheGapps-11.0.0-arm64-20230922_081122.zip` 抽出以下 9 個檔案放入 `momobook_open/system/` 對應路徑：
   - `product/priv-app/Phonesky/Phonesky.apk`
   - `product/priv-app/PrebuiltGmsCore/PrebuiltGmsCore.apk`
   - `system_ext/priv-app/GoogleServicesFramework/GoogleServicesFramework.apk`
   - `system_ext/priv-app/GoogleFeedback/GoogleFeedback.apk`
   - `product/etc/permissions/privapp-permissions-google-p.xml`
   - `system_ext/etc/permissions/privapp-permissions-google-se.xml`
   - `product/etc/sysconfig/google.xml`、`google_build.xml`、`google-hiddenapi-package-whitelist.xml`
3. 推送到 `/data/adb/modules/momobook_open` 並設定權限與 SELinux 標籤：
   ```powershell
   adb push momobook_open /data/local/tmp/momobook_open
   adb shell "/debug_ramdisk/su -c 'mkdir -p /data/adb/modules && rm -rf /data/adb/modules/momobook_open && mv /data/local/tmp/momobook_open /data/adb/modules/momobook_open && chown -R 0:0 /data/adb/modules/momobook_open && find /data/adb/modules/momobook_open -type d -exec chmod 755 {} + && find /data/adb/modules/momobook_open -type f -exec chmod 644 {} + && chmod 755 /data/adb/modules/momobook_open/service.sh && chcon -R u:object_r:system_file:s0 /data/adb/modules/momobook_open'"
   ```
4. 停用原廠 OTA 與無用背景服務：
   ```powershell
   adb shell 'for p in com.abupdate.fota_demo_iot android.rockchip.update.service com.mgs.agingtest com.mgs.factorytest com.DeviceTest com.android.traceur com.android.dreams.basic com.android.dreams.phototable com.android.wallpaper.livepicker com.android.dynsystem com.moan.floatball; do pm disable-user --user 0 "$p"; done'
   adb reboot
   ```

### 步驟 6：安裝 `molauncher` 與常用電子紙工具
1. 依 `victorsue0891/molauncher` 說明以 JDK 17 + Android SDK Platform 34 編譯並安裝：
   ```powershell
   .\gradlew.bat --no-daemon :app:testDebugUnitTest :app:assembleDebug
   adb install -r app\build\outputs\apk\debug\app-debug.apk
   adb shell cmd package set-home-activity local.momobook.dashboard/com.saranomy.nolauncher.DashboardActivity
   adb shell "/debug_ramdisk/su -c 'cmd package compile -m speed -f local.momobook.dashboard'"
   ```
2. 依需求安裝開源閱讀與工具 App：Material Files、EinkBro（`arm64-v8a`）、KOReader、Mihon；並於 Play 商店登入後**關閉「自動更新應用程式」**。

---

## 回復原廠狀態指引

- **僅停用優化模組（保留 Root）**：在 Magisk App 停用/移除 `momobook_open` 後重開機。
- **恢復原廠桌面與停用的服務**：
  ```powershell
  adb shell cmd package set-home-activity com.moan.momoeinkreader/.HomeActivity
  adb shell 'for p in com.moan.floatball com.abupdate.fota_demo_iot android.rockchip.update.service com.mgs.agingtest com.mgs.factorytest com.DeviceTest com.android.traceur com.android.dreams.basic com.android.dreams.phototable com.android.wallpaper.livepicker com.android.dynsystem; do pm enable "$p"; done'
  ```
- **完全還原原廠 `boot_b`（Unroot）**：進入 Maskrom 載入 `rk356x_loader_unrestricted.bin`，將備份的原廠 `boot_b.img` 寫回 `0x44000` 並雙重驗證 SHA-256 後重開機，再於系統內執行 **設定 → 系統重置**。
