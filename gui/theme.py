from __future__ import annotations


DARK_QSS = """
QWidget {
    color: #F5F5F5;
    font-family: "Segoe UI";
    font-size: 13px;
}
QWidget#appRoot {
    background: #090909;
}
QWidget#panel {
    background: #151515;
    border: 1px solid #292929;
    border-radius: 10px;
}
QPushButton {
    background: #1D1D1D;
    border: 1px solid #353535;
    border-radius: 7px;
    padding: 8px 12px;
}
QPushButton:hover { border-color: #E50914; }
QPushButton:pressed { background: #2A0A0A; }
QLineEdit, QTextEdit, QPlainTextEdit, QComboBox, QSpinBox, QDoubleSpinBox {
    background: #101010;
    border: 1px solid #303030;
    border-radius: 7px;
    padding: 7px;
}
QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus {
    border-color: #E50914;
}
QListWidget, QTableWidget {
    background: #101010;
    border: 1px solid #303030;
    border-radius: 8px;
}
QProgressBar {
    background: #202020;
    border: none;
    border-radius: 4px;
    text-align: center;
}
QProgressBar::chunk {
    background: #E50914;
    border-radius: 4px;
}
"""
