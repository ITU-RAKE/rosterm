# Changelog

## [2026-02-11] - Phase 4: Usability & Safety

### Added
- **Copy Shortcut**: `Ctrl+Shift+C` ile terminal içeriğini kopyalama kısayolu.
- **Interrupt Shortcut**: `Ctrl+C` → SIGINT. Ayarlanabilir.
- **Suspend Shortcut**: `Ctrl+Z` → SIGTSTP. Ayarlanabilir.
- **Shortcut Conflict Rejection**: Çakışan her iki shortcut kırmızı çerçeve alır + tooltip uyarısı gösterilir.
- **Clear Button**: close_red.svg ikonlu, transparan arkaplan, kısayol temizleme butonu.

### Removed
- **Background Image**: Tüm bg_image özelliği kaldırıldı (settings_dialog, main.py, DEFAULT_CONFIG).

## [2026-02-10] - Phase 3: Visual Enhancements

### Added
- **Opacity Slider**: Appearance bölümüne %30-100 arası pencere opaklığı kontrolü eklendi.
- **Background Image**: Appearance bölümüne arkaplan resmi seçici eklendi (Browse + Clear butonları).
- **Background Rendering**: TerminalWidget.paintEvent içinde scaled background image + semi-transparent overlay.
- **Startup Persistence**: Opacity ve bg_image ayarları config.json'dan yükleniyor.

### Changed
- `MainWindow.DEFAULT_CONFIG`: `opacity`, `bg_image`, `cursor_blink` alanları eklendi.
- `MainWindow.apply_settings`: Opacity ve bg_image uygulama mantığı eklendi.

### Fixed
- **Opacity**: `setWindowOpacity` plugin hatası giderildi. Alpha-channel tabanlı saydamlık uygulandı (`RoundedCentralWidget` ve `TerminalWidget` paintEvent'lerinde).
- **UI Layout**: VISUAL bölümü kaldırıldı, Opacity ve Background Image kontrolleri Appearance grid'ine taşındı.

## [2026-02-09] - Phase 1: Light Theme Removal

### Removed
- `styles.py`: Light theme palette ve `theme` parametresi silindi.
- `main.py`: `toggle_theme` metodu kaldırıldı.
- `SettingsDialog`: `theme` parametresi kaldırıldı, `_apply_dark_theme` ile değiştirildi.
- `TerminalWidget`: Light mode renkleri ve context menu light stili silindi.

## [2026-02-10] - Terminal Arkaplan Rengi Düzeltmesi

### Changed
- **Terminal Background**: Terminal widget arkaplan rengi mavi tondan (`#0f172a`) saf siyaha (`#000000`) değiştirildi.

---

## [Unreleased]

### Added
- **Theme System Infrastructure**: Re-implemented dual theme support (Light/Dark) with a centralized architecture in `styles.py`.
- **Theme Switching**: Restored `toggle_theme` functionality in `main.py` and `SettingsDialog`.
- **Styles**: Refined light theme colors for better readability and consistency with the dark theme.

### Changed
- **Planning**: Shifted project focus from "Removing Light Theme" to "Refactoring Theme System" to support multiple themes properly.
- **Workflow**: Adopted a strict phase-by-phase development approach with user approval checkpoints.


## [2026-02-09] - Optimization & Compact UI

### Optimized
- **Code Reduction**: Gereksiz `toggle_switch.py` dosyası kaldırılarak, switch mantığı doğrudan `settings_dialog.py` içine entegre edildi (~30 satır basit kod).
- **Settings UI**: "Size", "Cursor Style" ve "Blink" ayarları **tek bir satırda** birleştirildi.
  - Daha kompakt ve optimize bir ayarlar menüsü sağlandı.
  - Kod karmaşası azaltıldı.
- **Dependency Clean-up**: Gereksiz importlar ve stil tanımları temizlendi.

---

## [2026-02-09] - Tab Auto-Close Fix (Refined)

---

## [2026-02-09] - Tab Auto-Close Fix (Refined)

---

## [2026-02-09] - Terminal Splitting Logic Update

### Changed
- **Recursive Splitting**: Terminal splitting now strictly splits the selected/focused terminal in half (50/50), creating a nested structure. This prevents resizing other terminals in the layout.
- **Context Menu Split**: Splitting via right-click context menu now correctly targets the clicked terminal instead of the last focused one.
- **Smart Focus Restoration**: Closing a terminal now automatically restores focus to the previously active terminal, preventing focus loss.
- **Auto-New Terminal**: Closing the last terminal in the window now automatically spawns a fresh terminal, preventing an empty blue screen state.
- **Exit Command Support**: Typing `exit` in the terminal now properly closes the terminal pane.

## [2026-02-01] - Context Menu Eklendi ve İsim Değişikliği

### Changed - Proje İsmi
- **ROSTerm**: Projenin adı "ROS2 Terminator"dan "ROSTerm"e değiştirildi.
  - README.md, main.py, setup.py ve CHANGELOG.md dosyalarında güncellendi
  - Daha kısa ve modern bir isim

### Added - Terminal Context Menu (Sağ Tık Menüsü)
- **Modern Context Menu**: Terminal widget'a sağ tık menüsü eklendi
  - **Copy**: Seçili metni kopyalama (text selection gerekli)
  - **Paste**: Panodan yapıştırma
  - **Split Horizontally**: Yatay olarak terminal bölme
  - **Split Vertically**: Dikey olarak terminal bölme
  - **Open Tab**: Yeni tab açma
  - **Close**: Mevcut terminali kapatma

- **Terminator Tarzı Ultra Kompakt Menü (ROSTerm Temalı)**:
  - Font: **Sans-serif** (11px) - Uygulama geneli ile uyumlu
  - Padding: **Ultra Compact** (16px satır yüksekliği)
  - Renkler: **Slate** (#1e293b) zemin,, **Cyan** (#06b6d4) vurgu
  - Köşeler: **4px** (Uygulama geneli ile uyumlu yuvarlaklık)
  - **Terminator hızı ve kompaktlığı, ROSTerm estetiği ile birleşti!**

- **PyQt Signals**: Terminal widget'tan main window'a sinyal iletimi
  - `split_horizontal_requested`
  - `split_vertical_requested`
  - `new_tab_requested`
  - `close_requested`

- **Text Selection Copy**: `get_selected_text()` metodu ile multi-line text kopyalama

**Neden**: Kullanıcı terminal'de text selection ve copy/paste için sağ tık menüsü istedi. Ayrıca split, new tab ve close işlemlerini de menüden yapabilme özelliği eklendi. Menü tamamen tema uyumlu ve modern tasarıma sahip.

---

## [2026-02-01] - Proje Analizi ve Mimari İnceleme


### Yapılan İşlem
- **Proje Yapısının Detaylı Analizi**: ROSTerm projesinin tüm bileşenleri incelendi ve mimari yapısı anlaşıldı.

### İncelenen Dosyalar ve Bileşenler

#### Ana Dosyalar
1. **main.py (825 satır)**: 
   - Ana pencere yönetimi ve uygulama girişi
   - Terminal bölme/birleştirme mantığı (QSplitter ile nested splitting)
   - Klavye kısayolları ve event handling
   - Tab yönetimi (BrowserTabWidget entegrasyonu)
   - ROS2 panel entegrasyonu
   - Settings/Theme yönetimi
   - Resizable window logic

2. **styles.py (364 satır)**:
   - Qt Material tema entegrasyonu
   - Custom CSS/QSS stilleri
   - Dark/Light tema desteği
   - Modern glassmorphism tasarım

#### Widget Bileşenleri (/widgets)
1. **terminal_widget.py (500 satır)** - EN KRİTİK BİLEŞEN:
   - PTY (Pseudo-Terminal) entegrasyonu
   - pyte ile VT100/ANSI emülasyonu
   - Custom QPainter ile rendering
   - Scrollback history desteği
   - Text selection/copy-paste
   - Cursor blinking ve stilleri (Block/I-Beam/Underline)
   - Mouse/Keyboard event handling
   - Dark/Light tema desteği

2. **tool_panel.py (167 satır)**:
   - ROS2 komut butonları (Build, Source, Clean, Launch, Run)
   - Package Creator/Manager açma
   - Resizable sidebar (icon-only/text modları)
   - QtAwesome icon entegrasyonu
   - Grid icon gösterimi

3. **browser_tabs.py (252 satır)**:
   - Chrome-style tab yönetimi
   - '+' butonu ile yeni tab ekleme
   - Tab rename (double-click)
   - Custom close butonları
   - Tema desteği

4. **settings_dialog.py (388 satır)**:
   - Font ayarları (family, size)
   - Cursor style seçimi
   - Keyboard shortcuts özelleştirme
   - Frameless dialog tasarımı
   - Dark/Light tema

5. **package_creator_dialog.py (455 satır)**:
   - ROS2 package oluşturma UI
   - CMake/Python build type seçimi
   - Dependency yönetimi
   - Custom dependency ekleme
   - Modern frameless dialog

6. **package_manager.py (566 satır)**:
   - ROS2 package listesi görüntüleme
   - Package install/remove komutları
   - Async package loading (QThread worker)
   - Search/filter özelliği
   - Package card UI

7. **title_bar.py, circle_button.py, theme_switch.py, custom_checkbox.py**:
   - UI yardımcı bileşenleri
   - Custom window controls

#### Diğer Dosyalar
- **setup.py**: Python package kurulumu için setuptools config
- **rosterm.desktop**: Linux desktop entry
- **icon.png**: Uygulama ikonu

### Proje Mimarisi - Ana Özellikler

#### 1. Terminal Emülasyonu
- **PTY Fork**: `pty.fork()` ile gerçek bash process
- **Pyte Stream**: VT100/ANSI escape kodlarını parse eder
- **QtHistoryScreen**: 1000 satır history buffer
- **QPainter Rendering**: Her frame custom rendering
- **Async I/O**: QSocketNotifier ile non-blocking PTY okuma

#### 2. Split Terminal Mantığı
- **Nested QSplitter**: İç içe splitter'lar ile sınırsız bölme
- **Same Orientation**: Mevcut splitter'a yanal ekleme
- **Different Orientation**: Yeni splitter oluşturma
- **50-50 Split**: Terminator tarzı eşit bölme

#### 3. Tab Yönetimi
- **Browser-style tabs**: Chrome benzeri tab UI
- **Tab başına workspace**: Her tab bağımsız terminal tree
- **Rename support**: Double-click ile rename

#### 4. ROS2 Entegrasyonu
- **Quick Commands**: Build, Source, Clean, Launch, Run
- **Package Creator**: `ros2 pkg create` komutu oluşturma
- **Package Manager**: apt-get ile ROS paketleri

#### 5. Tema Sistemi
- **Dark/Light mode**: Tüm bileşenlerde tema desteği
- **Qt Material**: Base tema
- **Custom QSS**: Override'lar ile özelleştirme
- **Theme Switch**: Toggle butonu ile anında değişim

### Teknik Özellikler ve Çözümler

#### Tab Tuşu Problemi
```python
# focusNextPrevChild override ile Tab navigation engelleme
def focusNextPrevChild(self, next):
    return False  # Qt'ye "Tab'ı ben hallederim" der
```

#### PTY Resize Senkronizasyonu
```python
# Terminal boyutu değişince bash'e TIOCSWINSZ ioctl
winsize = struct.pack("HHHH", rows, cols, 0, 0)
fcntl.ioctl(fd, termios.TIOCSWINSZ, winsize)
```

#### Async Output Reading
```python
# QSocketNotifier ile event-driven PTY okuma
notifier = QSocketNotifier(fd, QSocketNotifier.Type.Read)
notifier.activated.connect(self._read_pty)
```

#### Nested Splitter Logic
- Farklı yönde split: Yeni splitter içinde eski + yeni terminal
- Aynı yönde split: Mevcut splitter'a ekleme
- Parent size'ları koruma için özel mantık

### Bağımlılıklar
- **PyQt6**: GUI framework (>= 6.4.0)
- **pyte**: VT100 terminal emülatörü
- **qt-material**: Material Design teması
- **qtawesome**: FontAwesome icon seti
- **libxcb-cursor0**: Qt6 sistem bağımlılığı (Linux)

### Proje İstatistikleri
- **Toplam Kod**: ~4000+ satır
- **Ana Dosyalar**: 4 dosya (~1600 satır)
- **Widget'lar**: 13 widget dosyası (~2400 satır)
- **Python**: 3.8+ uyumlu
- **Platform**: Linux (Ubuntu/Debian)

### Mimari Felsefe
1. **Sadelik Öncelikli**: Minimal ama fonksiyonel
2. **Katmanlı Yapı**: Widget bazlı modüler tasarım
3. **Temiz Kod**: Her bileşen tek sorumluluk
4. **Genişletilebilir**: Yeni özellik ekleme kolay
5. **Modern UI**: Material Design + Glassmorphism

### Sonuç
Proje PyQt6 tabanlı, sağlam bir terminal emülatörü temelinde kurulu. PTY entegrasyonu ile gerçek terminal işlevselliği, ROS2'ye özel hızlı erişim araçları ve modern bir UI sunar. Kod tabanı temiz, okunabilir ve bakımı kolay. Kullanıcı deneyimi için Tab yönetimi, tema sistemi ve özelleştirilebilir ayarlar eklenmiş.

---

## [Unreleased]

### Changed - Build Komutu Güncellemesi (2026-01-23)
- **colcon build**: `--symlink-install` parametresi kaldırıldı, artık yalın `colcon build` komutu kullanılıyor.

### Added - Kapsamlı README.md Güncellemesi (2026-01-23)
- **Detaylı Proje Dokümantasyonu**:
  - Proje özetini ve amaçlarını Türkçe olarak açıkladım
  - Mimari yapıyı ve dosya organizasyonunu detaylandırdım
  - Her bileşenin (main.py, terminal_widget.py, tool_panel.py, vb.) sorumluluklarını ve anahtar fonksiyonlarını açıkladım
  
- **Teknik Detaylar**:
  - PTY + pyte işleyiş döngüsünü adım adım açıkladım
  - Terminal split mantığını (nested QSplitter) detaylandırdım
  - Kritik sorunların çözümlerini (Tab tuşu, PTY resize, async I/O) dokümante ettim
  
- **AI Devam Desteği**:
  - Başka bir AI platformunda devam edebilmek için kod okuma sırası verdim
  - Debug ipuçları ve kritik fonksiyonları listeledim
  - Bağımlılıkları ve nasıl çalıştıklarını açıkladım
  
- **Geliştirici Rehberi**:
  - Kod istatistikleri ve yapısal bilgiler ekledim
  - Bilinçli olarak eklenmemiş özellikleri açıkladım
  - Potansiyel geliştirme önerileri listeledim
  - Kod stili ve katkı kurallarını belirledim

**Neden**: Kullanıcı projeyi başka bir yapay zeka platformunda devam ettirebilmek için detaylı, anlaşılır bir dokümantasyon istedi. README.md artık projenin tüm yapısal, teknik ve amaçsal bilgilerini içeriyor.

### Added - Tab Behavior Fix & Terminal Cycling (2026-01-20 - Late Evening)
- **Tab → Bash Autocomplete (FIXED!)**:
  - Tab key NOW WORKS like all terminal apps
  - First Tab: Try to autocomplete
  - Second Tab: Show all options (bash behavior)
  - Handled BEFORE any Qt processing with early `return`
  - `event.accept()` and immediate return prevents Qt navigation
  - **100% bash autocomplete working!**
  
- **Ctrl+Tab → Cycle Terminals**:
  - `Ctrl+Tab`: Focus next terminal (circular)
  - `Ctrl+Shift+Tab`: Focus previous terminal (circular)
  - Works with any number of terminals
  - Proper terminal ordering (left-to-right, top-to-bottom)
  - Clean separation: Tab for bash, Ctrl+Tab for navigation

### Added - Polish & Improvements (2026-01-20 - Evening)
- **Equal Split (50-50)**:
  - Terminals now split exactly in the middle (Terminator-style)
  - Both panels always equal size after split
  - Works for both horizontal and vertical splits
  
- **Tab Navigation COMPLETELY Fixed**:
  - Tab key ONLY works in terminal (autocomplete)
  - Set NoFocus on: Tool panel, Title bar, ALL buttons
  - Global Tab chain broken with `setTabOrder(None, None)`
  - Terminal uses `setTabOrder(self, self)` to loop Tab back
  - `event.accept()` in keyPressEvent prevents Qt navigation
  - **Result**: Tab NEVER leaves terminal widget!
  
- **Auto-Focus on Split**:
  - New terminal gets focus immediately after split
  - No need to click - just start typing
  - Uses `QTimer.singleShot` to ensure focus after layout updates
  
- **Gnome-Terminal Colors**:
  - Pure black background (#000000) - cleaner look
  - Bright green prompt (#00ff00) - just like gnome-terminal
  - All ANSI colors now properly rendered
  - Better contrast and readability

### Added - Fresh Start (2026-01-20)
- **Complete Rewrite from Scratch**:
  - Started fresh with clean, simple architecture
  - Removed all complex/buggy code
  - Focus on working features over feature count
  
- **Clean Terminal Widget** (200 lines):
  - PTY integration with proper fork/exec
  - pyte for VT100 emulation
  - Perfect resize handling
  - Focus-aware cursor blinking
  - Full keyboard support (arrows, Ctrl, Tab autocomplete)
  - No scrollbar (keeping it simple for now)
  - No visual artifacts or overlay issues
  
- **Simple Main Window** (250 lines):
  - Clean split logic (horizontal/vertical)
  - ROS2 tool panel integration
  - Essential shortcuts (split, close, paste, zoom, fullscreen)
  - Custom title bar (frameless window)
  
- **Core Features Working**:
  - ✅ Terminal emulation
  - ✅ Split terminals (Ctrl+Shift+O/E)
  - ✅ ROS2 quick commands (Build, Source, Clean, Launch, Run)
  - ✅ Keyboard shortcuts
  - ✅ Modern dark theme
  - ✅ Focus management
  - ✅ Resize handling
  - ✅ Zoom (Ctrl +/-)
  - ✅ Fullscreen (F11)
  - ✅ Paste (Ctrl+Shift+V)

### Removed
- Scrollbar (was causing overlay issues - will add properly later)
- Text selection (complex - will add later)
- History management (complex - not essential)

### Philosophy
- **Simplicity first**: 450 total lines vs 1000+ before
- **Working > Feature-rich**: Every feature actually works
- **Clean code**: Easy to understand and maintain
- **Room to grow**: Solid foundation for future features

## Previous Versions
See git history for previous complex implementations that were abandoned.
