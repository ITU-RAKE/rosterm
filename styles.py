from PyQt6.QtWidgets import QApplication
from qt_material import apply_stylesheet

def get_custom_stylesheet():
    """Generate custom QSS for Dark Mode."""
    
    # --- DARK THEME PALETTE (Original) ---
    colors = {
        'bg_main': '#0f172a',
        'bg_panel': 'rgba(30, 41, 59, 0.8)',
        'bg_panel_header': '#020617', # Slate 950 - Darker header
        'bg_term': 'rgba(30, 41, 59, 0.6)',
        'text_main': 'rgba(203, 213, 225, 0.8)',
        'text_dim': '#64748b',
        'border': 'rgba(100, 116, 139, 0.2)',
        'accent': '#06b6d4',
        'btn_bg': 'rgba(51, 65, 85, 0.6)',
        'btn_hover': 'rgba(6, 182, 212, 0.15)',
        'btn_text': '#cbd5e1',
        'splitter': 'rgba(100, 116, 139, 0.15)',
        'splitter_hover': 'rgba(6, 182, 212, 0.4)',
    }

    return f"""
    /* --- Main Window & Container --- */
    QMainWindow {{
        background-color: transparent;
        border-radius: 16px;
    }}
    
    QWidget#central_widget {{
        background-color: transparent;
        border-radius: 16px;
    }}

    QWidget#terminal_widget {{
        background-color: transparent;
        border: none;
    }}
    
    /* --- Custom Title Bar Container --- */
    QWidget#custom_title_bar {{
        background-color: {colors['bg_panel_header']};
        border-bottom: 1px solid {colors['border']};
        min-height: 40px;
        max-height: 40px;
        border-top-left-radius: 16px;
        border-top-right-radius: 16px;
    }}
    
    /* --- macOS Style Buttons Common --- */
    QPushButton#macos_btn_close, 
    QPushButton#macos_btn_minimize, 
    QPushButton#macos_btn_maximize {{
        border: none;
        border-radius: 6px;
        min-width: 12px;
        max-width: 12px;
        min-height: 12px;
        max-height: 12px;
        margin: 0px 4px;
        padding: 0px;
    }}
    
    /* Kırmızı (Close) */
    QPushButton#macos_btn_close {{
        background-color: #ff5f57;
    }}
    QPushButton#macos_btn_close:hover {{
        background-color: #ff3b30;
    }}
    
    /* Sarı (Minimize) */
    QPushButton#macos_btn_minimize {{
        background-color: #febc2e;
    }}
    QPushButton#macos_btn_minimize:hover {{
        background-color: #ffb000;
    }}
    
    /* Yeşil (Maximize) */
    QPushButton#macos_btn_maximize {{
        background-color: #28c840;
    }}
    QPushButton#macos_btn_maximize:hover {{
        background-color: #20a034;
    }}
    
    /* --- Title Text --- */
    QLabel#title_text {{
        color: {colors['text_main']};
        font-family: 'Segoe UI', 'Inter', sans-serif;
        font-size: 12px;
        font-weight: 600;
        letter-spacing: 1px;
        padding-left: 10px;
    }}
    
    /* Tool Panel (Sidebar) */
    QWidget#tool_panel {{
        background-color: {colors['bg_panel']};
        border-right: 1px solid {colors['border']};
        border-bottom-left-radius: 16px;
    }}
    
    /* Tool Panel Header */
    QLabel#panel_title {{
        color: {colors['accent']};
        font-size: 11px;
        font-weight: bold;
        letter-spacing: 2px;
        padding: 4px 0px; /* Reduced padding to move it up */
    }}
    
    /* --- Settings & Dialog Styles --- */
    QDialog#settings_dialog {{
        background: transparent;
        border: none;
    }}
    
    QLabel {{
        color: {colors['text_main']};
        font-family: 'Segoe UI', 'Inter', sans-serif;
    }}
    
    /* Input Fields */
    QComboBox, QFontComboBox, QSpinBox, QLineEdit {{
        background-color: {colors['bg_term']};
        color: {colors['text_main']};
        border: 1px solid {colors.get('btn_border', colors['border'])};
        border-radius: 8px; /* Force rounding on all corners */
        padding: 6px 12px;
        min-height: 24px;
        font-family: 'Fira Code', 'Monospace';
        selection-background-color: {colors['accent']};
    }}
    
    /* Remove qt-material underline specific override */
    QComboBox:editable, QFontComboBox:editable {{
        border-bottom: 1px solid {colors.get('btn_border', colors['border'])};
    }}

    QComboBox:hover, QFontComboBox:hover, QSpinBox:hover, QLineEdit:hover {{
        border: 1px solid {colors['accent']};
    }}
    
    QComboBox::drop-down {{
        border: none;
        width: 24px;
    }}

    /* Dropdown list styling - Cleaned up to remove grayishness and artifacts */
    QComboBox, QFontComboBox {{
        combobox-popup: 0;
    }}

    QComboBox QFrame, QFontComboBox QFrame {{
        background: transparent;
        border: none;
    }}

    QComboBox QAbstractItemView, QFontComboBox QAbstractItemView, QListView {{
        background-color: {colors['bg_main']};
        border: 1px solid {colors['border']};
        border-radius: 8px;
        selection-background-color: {colors['accent']};
        selection-color: white;
        outline: none;
    }}

    /* Individual items in the list */
    QComboBox QAbstractItemView::item {{
        min-height: 38px;
        padding-left: 10px;
        color: {colors['text_main']};
        background: transparent;
        border-radius: 6px;
        margin: 2px 5px;
        image: none; /* Hide the 'T' font icons */
    }}

    QComboBox QAbstractItemView::item:selected, QListView::item:selected {{
        background-color: #06b6d4; /* Pure Cyan */
        color: #ffffff;
        border-radius: 4px;
    }}

    QComboBox QAbstractItemView::item:hover, QListView::item:hover {{
        background-color: rgba(6, 182, 212, 0.15); /* Translucent Cyan */
        color: #06b6d4; /* Cyan text */
        border-radius: 4px;
    }}

    /* ScrollBar - Modern and slim */
    QScrollBar:vertical {{
        border: none;
        background: transparent;
        width: 8px;
        margin: 0px;
    }}

    QScrollBar::handle:vertical {{
        background-color: transparent;
        min-height: 30px;
        border-radius: 4px;
    }}

    QScrollBar::handle:vertical:hover {{
        background-color: {colors['accent']};
    }}

    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
        height: 0px;
        background-color: transparent;
    }}

    QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{
        background: transparent;
    }}
    
    /* Buttons in Dialogs */
    QDialog QPushButton {{
        background-color: {colors['accent']};
        color: #ffffff;
        border: none;
        border-radius: 8px;
        padding: 8px 16px;
        font-weight: bold;
        min-height: 32px;
    }}
    
    QDialog QPushButton:hover {{
        background-color: {colors.get('splitter_hover', colors['accent'])}; /* Slightly different hover */
        border: 1px solid rgba(255,255,255,0.2);
    }}
    
    QDialog QPushButton#btn_cancel {{
        background-color: transparent;
        color: {colors['text_main']};
        border: 1px solid {colors['border']};
    }}

    
    /* Tool Panel Buttons (Full Width) */
    QPushButton {{
        background-color: transparent;
        color: {colors['btn_text']};
        border: none;
        border-bottom: 1px solid {colors['bg_panel_header']}; /* Top bar color separator */
        border-radius: 0px;
        padding: 0px 16px 0px 24px;
        text-align: left;
        font-size: 11px;
        font-weight: 500;
        min-height: 48px;
    }}
    
    QPushButton:hover {{
        background-color: {colors['btn_hover']};
        color: {colors['accent']};
        border: 1px solid {colors['accent']};
    }}
    
    QPushButton:pressed {{
        background-color: {colors.get('btn_hover', colors['accent'])};
    }}
    
    QPushButton#settings_btn {{
        background-color: transparent;
        border: none;
        min-height: 36px;
        border-bottom-left-radius: 16px;
    }}
    
    QPushButton#settings_btn:hover {{
        background-color: {colors['border']};
    }}
    
    /* Splitter Handles */
    QSplitter::handle {{
        background-color: {colors['splitter']};
        margin: 0px;
    }}
    
    QSplitter::handle:horizontal {{
        width: 2px; /* Thicker horizontal separator */
    }}
    
    QSplitter::handle:vertical {{
        height: 2px; /* Thicker vertical separator */
    }}
    
    QSplitter::handle:hover {{
        background-color: {colors['splitter_hover']};
    }}
    
    QSplitter::handle:pressed {{
        background-color: {colors['splitter_hover']};
    }}
    
    /* Container Transparency - AGGRESSIVE */
    QTabWidget::pane {{
        border: none;
        background: transparent;
        background-color: transparent;
    }}
    QTabWidget QStackedWidget {{
        background: transparent;
        background-color: transparent;
    }}

    QSplitter {{
        background: transparent;
        background-color: transparent;
        border: none;
    }}

    /* Remove background from handle but keep the separator color/size defined above if needed */
    QSplitter::handle {{
        background: transparent;
    }}
    
    /* Separator Line */
    QFrame#sidebar_separator {{
        background-color: {colors['bg_panel_header']};
        max-height: 1px;
        border: none;
    }}

    QFrame[frameShape="4"] {{
        background-color: {colors['border']};
        max-height: 1px;
    }}
    """

def apply_modern_theme(app: QApplication):
    """Apply modern glassmorphism theme (Dark Only)."""
    
    # 1. Base qt-material theme
    apply_stylesheet(app, theme='dark_teal.xml')
    
    # 2. Custom QSS overrides
    app.setStyleSheet(app.styleSheet() + get_custom_stylesheet())
