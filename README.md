# ROSTerm

## 📋 Proje Özeti

**ROSTerm**, ROS2 geliştiricileri için özel olarak tasarlanmış modern bir terminal uygulamasıdır. PyQt6 tabanlı bu uygulama, terminal emülasyonu, bölünebilir pencere yönetimi ve ROS2 komutlarına hızlı erişim araçları sunar.

### 🎯 Ana Amaç
Robotik geliştiricilerin sıklıkla kullandığı terminal komutlarına (colcon build, ros2 launch, vb.) tek tıkla erişim sağlamak ve birden fazla terminali aynı pencerede yönetebilmek.

### 🏗️ Mimari Felsefesi
- **Sadelik Öncelikli**: ~450 satır kod ile minimal ama işlevsel uygulama
- **Sıfırdan Yazılmış**: PTY (pseudo-terminal) ve VT100 emülasyonu tamamen custom
- **Temiz Kod**: Her özellik test edilmiş ve çalışıyor durumda
- **Gelişmeye Açık**: Katmanlı mimari ile yeni özellik eklemek kolay

---

## 🏛️ Mimari ve Yapısal Bilgiler

### Proje Dosya Yapısı

```
project_ws/
├── main.py                    # Ana giriş noktası ve pencere yönetimi
├── styles.py                  # Qt tema ve CSS stilleri
├── widgets/                   # UI bileşenleri
│   ├── __init__.py
│   ├── terminal_widget.py     # Terminal emülatörü (PTY + pyte)
│   ├── tool_panel.py          # ROS2 araç paneli (sol taraf)
│   └── title_bar.py           # Özel pencere başlığı (frameless window)
├── CHANGELOG.md               # Geliştirme geçmişi
└── README.md                  # Bu dosya
```

---

## 🔧 Temel Bileşenler ve İşleyiş

### 1. **main.py** - Ana Pencere Yöneticisi

**Sorumluluklar:**
- Uygulama penceresini oluşturma (frameless, özelleştirilebilir)
- Terminal bölme/kapama/odaklama mantığı
- Klavye kısayolları yönetimi (split, zoom, fullscreen, paste)
- ROS2 araç paneli ile terminal arası iletişim

**Anahtar Fonksiyonlar:**
- `_split_terminal(orientation)`: Terminal bölme (yatay/dikey)
  - Aynı yönde split ise yan yana ekler (50-50)
  - Farklı yönde ise yeni QSplitter oluşturur (nested splitting)
  
- `_get_all_terminals()`: Recursive olarak tüm terminalleri bulan yardımcı
- `_next_terminal()` / `_prev_terminal()`: Ctrl+Tab ile terminal döngüsü
- `_send_to_terminal(text)`: ROS2 butonlarından aktif terminale komut gönderme

**Bölme Mantığı:**
- `QSplitter` widget'ları nested (iç içe) olarak kullanılır
- Her split işlemi ya mevcut splitter'a widget ekler ya da yeni splitter yaratır
- Ekran her zaman 50-50 oranında bölünür (Terminator tarzı)

---

### 2. **widgets/terminal_widget.py** - Terminal Emülatörü

**En Kritik Bileşen!** Tüm terminal mantığı burada.

**Teknolojiler:**
- **PTY (Pseudo-Terminal)**: `pty.fork()` ile gerçek bash process yaratma
- **pyte**: VT100/ANSI escape kodlarını parse eden Python kütüphanesi
- **PyQt6 QPainter**: Her frame'i custom rendering ile çizme

**İşleyiş Döngüsü:**
```
1. PTY Fork → Bash process başlatılır (child process)
2. QSocketNotifier → PTY'den gelen output'u asenkron dinler
3. pyte.Stream → VT100 kodlarını parse eder
4. pyte.Screen → Ekran buffer'ını günceller (satır/sütun grid)
5. paintEvent() → Buffer'ı PyQt6 ile render eder
6. keyPressEvent() → Kullanıcı girişini PTY'ye yazar
```

**Önemli Detaylar:**
- **Resize Handling**: Terminal boyutu değişince PTY'ye `TIOCSWINSZ` ioctl gönderilir
- **Cursor Blink**: Timer ile 500ms'de bir cursor yanıp söner
- **Tab Key Fix**: `focusNextPrevChild()` override edilerek Tab tuşu Qt navigation'dan korunur
- **ANSI Colors**: pyte'dan gelen fg/bg color kodları QColor'a map edilir

**Renk Şeması:**
- Pure black background (#000000)
- Bright green prompt (#00ff00) - Gnome-terminal tarzı
- Standart ANSI 8-color palette

---

### 3. **widgets/tool_panel.py** - ROS2 Araç Paneli

**220px sabit genişlikte yan panel:**

**Butonlar:**
1. **Build**: `colcon build`
2. **Source Setup**: `source install/setup.bash`
3. **Clean Build**: `rm -rf build install log`
4. **Launch**: `ros2 launch ` (devam eden komutu terminalde tamamlayacak)
5. **Run Node**: `ros2 run ` (devam eden komutu terminalde tamamlayacak)
6. **Settings**: Placeholder (şu an sadece mesaj gösteriyor)

**Özellikler:**
- FontAwesome ikonlar (qtawesome kütüphanesi)
- `NoFocus` policy → Tab ile hiç odaklanmaz
- Click event'leri main window üzerinden aktif terminale komut gönderir

---

### 4. **widgets/title_bar.py** - Özel Pencere Başlığı

**Frameless window için custom title bar:**

**Özellikler:**
- Sürükle-taşı: `mousePressEvent()` + `mouseMoveEvent()`
- Minimize/Maximize/Close butonları
- Çift tıklama ile maximize/restore
- Modern düz tasarım (flat design)

---

### 5. **styles.py** - Tema ve Görsel Tasarım

**qt-material + Custom QSS:**
- Base: `dark_teal.xml` teması
- Custom overrides:
  - Tool panel: #1e1e1e arka plan
  - Butonlar: Hover'da teal (#00bcd4) efekti
  - Splitter handle: Hover'da teal vurgu
  - Title bar: #252525 arka plan

---

## ⌨️ Klavye Kısayolları

| Kısayol | İşlev |
|---------|-------|
| `Ctrl+Shift+E` | Dikey split (yan yana) |
| `Ctrl+Shift+O` | Yatay split (alt alta) |
| `Ctrl+Shift+W` | Aktif terminali kapat |
| `Ctrl+Tab` | Sonraki terminale geç |
| `Ctrl+Shift+Tab` | Önceki terminale geç |
| `Ctrl+Shift+V` | Yapıştır |
| `Ctrl++` | Zoom in (font büyüt) |
| `Ctrl+-` | Zoom out (font küçült) |
| `F11` | Fullscreen toggle |
| `Tab` | Bash autocomplete (terminal içinde) |

---

## 🚀 Kurulum ve Çalıştırma

### Gereksinimler
- **Python 3.8+**
- **PyQt6**: GUI framework
- **pyte**: Terminal emülasyonu (VT100 parser)
- **qt-material**: Modern tema desteği
- **qtawesome**: FontAwesome icon setleri
- **libxcb-cursor0**: Qt6 için sistem bağımlılığı (Linux)

### Kurulum
```bash
# Python paketleri
pip install PyQt6 pyte qt-material qtawesome

# Sistem bağımlılığı (Ubuntu/Debian)
sudo apt install libxcb-cursor0
```

### Çalıştırma
```bash
cd /home/kury22/project_ws
python3 main.py
```

---

## 🎨 Tasarım Prensipleri

### Renk Paleti
- **Arka Plan**: Koyu gri tonları (#1a1a1a, #1e1e1e)
- **Vurgu**: Teal/Cyan (#00bcd4)
- **Terminal BG**: Pure black (#000000)
- **Terminal Text**: Light (#f8f8f2)
- **Prompt**: Bright green (#00ff00)

### UI/UX
- **Flat Design**: Gölgeler minimal, düz renkler
- **Hover Effects**: Butonlar hover'da teal oluyor
- **Focus Indicators**: Terminal cursor yeşil yanıp söner
- **Splitter Handle**: Hover'da teal vurgu ile sürükleme alanı belli oluyor

---

## 🧩 Teknik Detaylar ve Özel Çözümler

### 1. Tab Tuşu Sorunu Çözümü
**Problem**: Qt varsayılan olarak Tab'ı widget navigation için kullanır  
**Çözüm**:
```python
# terminal_widget.py içinde
def focusNextPrevChild(self, next):
    return False  # Qt'ye "Tab'ı ben hallederim"der
```

### 2. PTY Resize Synchronization
**Problem**: Terminal resize olunca bash'e haber verilmeli  
**Çözüm**:
```python
winsize = struct.pack("HHHH", rows, cols, 0, 0)
fcntl.ioctl(fd, termios.TIOCSWINSZ, winsize)
```

### 3. Async Output Reading
**Problem**: PTY output'u blocking okuma yaparsak UI donar  
**Çözüm**: `QSocketNotifier` ile event-driven okuma
```python
notifier = QSocketNotifier(fd, QSocketNotifier.Type.Read)
notifier.activated.connect(self._read_pty)
```

### 4. Nested Splitter Mantığı
**Problem**: Farklı yönde split yaparken mevcut terminal kaybolmasın  
**Çözüm**: 
- Mevcut terminali parent'dan çıkar
- Yeni bir splitter yarat (farklı orientation)
- Eski terminal + yeni terminal bu splitter'a ekle
- Bu splitter'ı eski parent'a geri koy

---

## 📊 Kod İstatistikleri

| Dosya | Satır Sayısı | Sorumluluk |
|-------|-------------|-----------|
| `main.py` | 323 | Pencere yönetimi, shortcuts, split logic |
| `terminal_widget.py` | 254 | PTY emülasyonu, rendering, input handling |
| `styles.py` | 115 | Tema ve CSS |
| `tool_panel.py` | 94 | ROS2 araç butonları |
| `title_bar.py` | 89 | Custom window controls |
| **TOPLAM** | **~875** | Minimal, okunaklı kod |

---

## 🔄 Geliştirme Geçmişi

### v1.0 - Temiz Başlangıç (2026-01-20)
- Sıfırdan yeniden yazıldı (önceki karmaşık versiyon atıldı)
- PTY + pyte ile stabil terminal emülasyonu
- Split, zoom, fullscreen gibi core özellikler

### v1.1 - Polish Update
- Tab tuşu tamamen düzeltildi (bash autocomplete çalışıyor)
- 50-50 split oranları (Terminator tarzı)
- Gnome-terminal renk şeması
- Auto-focus on split

### v1.2 - Terminal Cycling
- Ctrl+Tab / Ctrl+Shift+Tab ile terminal döngüsü
- Fokus yönetimi iyileştirildi

---

## 🚧 Eksik Özellikler (Gelecek İyileştirmeler)

### Bilinçli Olarak Eklenmemiş:
1. **Scrollbar**: Overlay sorunları vardı, daha sonra eklenecek
2. **Text Selection**: Karmaşık, copy-paste yeterli şimdilik
3. **History Management**: Essential değil, basitlik öncelikli
4. **Search**: İleride eklenebilir
5. **Custom Themes**: Şu an sabit dark theme

### Potansiyel Geliştirmeler:
- Configuration file (JSON/YAML) ile özelleştirilebilir butonlar
- Terminal profilleri (farklı bash komutları ile başlatma)
- ROS2 topic/node inspector entegrasyonu
- Workspace management (session kaydetme/yükleme)

---

## 🐛 Bilinen Sorunlar

### Halledilmiş:
- ✅ Tab tuşu navigation yerine bash'e gidiyor
- ✅ Split sonrası focus yeni terminalde
- ✅ Renk paleti gnome-terminal ile uyumlu

### Potansiyel:
- Terminal çok küçülünce (< 10 col) render bozulabilir (şu an minimum sınır var)
- Çok hızlı output gelirse UI lag yaşanabilir (4096 byte buffer)

---

## 🔍 Başka Bir AI'ya Devam İçin Önemli Noktalar

### Kod Okuma Sırası:
1. **main.py**: Genel akışı anla
2. **terminal_widget.py**: Core mantığı anla (PTY + rendering)
3. **tool_panel.py**: ROS2 buton lojiklerini gör
4. **styles.py**: Görsel tasarım
5. **title_bar.py**: Window control detayları

### Kritik Fonksiyonlar:
- `TerminalWidget._read_pty()`: Output handling
- `TerminalWidget.paintEvent()`: Rendering loop
- `MainWindow._split_terminal()`: Split logic
- `TerminalWidget.focusNextPrevChild()`: Tab fix

### Debug İpuçları:
- Terminal output gözükmüyorsa: `pyte.Stream.feed()` kontrol et
- Split çalışmıyorsa: `QSplitter` hierarchy'sini print et
- Renk yanlışsa: `ansi_colors` dict'ine bak
- PTY crash'liyorsa: `os.read(fd, 4096)` exception handling'e bak

### Bağımlılıklar:
- **pyte**: VT100 parsing, `screen.buffer` dict yapısını kullanıyor
- **PyQt6**: Event-driven UI, signal/slot pattern yaygın
- **qt-material**: Base theme sağlıyor, custom QSS ile override ediliyor

---

## 📞 Katkı ve Geliştirme

### Yeni Özellik Eklerken:
1. `CHANGELOG.md` güncelle
2. README.md'ye dokümantasyon ekle
3. Kodda docstring kullan
4. Basitliği korumaya çalış (< 1000 satır hedefi)

### Kod Stili:
- PEP 8 uyumlu Python
- Descriptive variable names (kısaltma kullanma)
- Comments İngilizce, user-facing text Türkçe olabilir
- Type hints kullanılmamış (isteğe bağlı eklenebilir)

---

## 📄 Lisans

Bu proje kişisel kullanım için geliştirilmiştir. ROS2 ve ilgili araçlar kendi lisanslarına tabidir.

---

## 🙏 Teşekkürler

- **pyte**: VT100 emülasyonu için
- **PyQt6**: Modern GUI framework
- **ROS2 Community**: İlham kaynağı
- **Terminator**: Split terminal fikri

---

**Son Güncelleme**: 2026-01-23  
**Versiyon**: 1.2  
**Geliştirici**: AI-assisted development
