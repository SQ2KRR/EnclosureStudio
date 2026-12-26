"""Jedno miejsce importu Qt: FreeCAD podstawia pod nazwę PySide właściwą wersję (PySide2 lub PySide6)."""

from PySide import QtCore, QtGui, QtSvg, QtWidgets

Qt = QtCore.Qt
Signal = QtCore.Signal

__all__ = ["Qt", "QtCore", "QtGui", "QtSvg", "QtWidgets", "Signal"]
