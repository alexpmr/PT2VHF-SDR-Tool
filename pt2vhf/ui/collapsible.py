"""Blocos (QGroupBox) do painel lateral que podem ser encolhidos e expandidos.

O conteúdo do grupo é movido para um corpo interno; encolher apenas oculta esse corpo, então a
visibilidade própria de cada controle (níveis de interface, linhas ocultas) é preservada. O título
continua sendo o do QGroupBox, para a tradução e os níveis de interface seguirem funcionando.
Clique no título ou na seta à direita para alternar; o estado fica salvo na configuração.
"""
from __future__ import annotations

from PySide6.QtCore import QEvent, QObject, Qt
from PySide6.QtWidgets import QGroupBox, QToolButton, QVBoxLayout, QWidget

CFG_KEY = "collapsed_panels"
TOOLTIP_COLLAPSE = "Encolher este bloco (clique no título ou na seta)"
TOOLTIP_EXPAND = "Expandir este bloco (clique no título ou na seta)"


class _Collapser(QObject):
    def __init__(self, group: QGroupBox, key: str, cfg=None):
        super().__init__(group)
        self.group, self.key, self.cfg = group, key, cfg
        self.body = QWidget(group)
        self.body.setObjectName("collapsibleBody")
        inner = group.layout()
        if inner is not None:
            self.body.setLayout(inner)            # leva o layout e os controles para o corpo
        outer = QVBoxLayout(group)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        outer.addWidget(self.body)
        self.button = QToolButton(group)
        self.button.setObjectName("collapseButton")
        self.button.setAutoRaise(True)
        self.button.setFocusPolicy(Qt.NoFocus)
        self.button.setFixedSize(20, 18)
        self.button.clicked.connect(self.toggle)
        group.installEventFilter(self)
        collapsed = bool(cfg is not None and key in (cfg.get(CFG_KEY) or []))
        self.set_collapsed(collapsed, save=False)

    def is_collapsed(self) -> bool:
        return self.body.isHidden()

    def toggle(self):
        self.set_collapsed(not self.is_collapsed())

    def set_collapsed(self, collapsed: bool, save: bool = True):
        self.body.setVisible(not collapsed)
        self.button.setText("▸" if collapsed else "▾")
        self.button.setToolTip(TOOLTIP_EXPAND if collapsed else TOOLTIP_COLLAPSE)
        self.group.setProperty("collapsed", collapsed)
        self._place()
        if save and self.cfg is not None:
            keys = [k for k in (self.cfg.get(CFG_KEY) or []) if k != self.key]
            if collapsed:
                keys.append(self.key)
            self.cfg[CFG_KEY] = keys
            try:
                self.cfg.save()
            except Exception:
                pass

    def _title_height(self) -> int:
        return max(18, self.group.fontMetrics().height() + 6)

    def _place(self):
        self.button.move(max(0, self.group.width() - self.button.width() - 6), 0)
        self.button.raise_()

    def eventFilter(self, obj, ev):
        if obj is self.group:
            if ev.type() in (QEvent.Resize, QEvent.Show):
                self._place()
            elif (ev.type() == QEvent.MouseButtonRelease and ev.button() == Qt.LeftButton
                  and ev.position().y() <= self._title_height()):
                self.toggle()
                return True
        return False


def make_collapsible(group: QGroupBox, cfg=None, key: str | None = None) -> _Collapser:
    """Torna ``group`` encolhível; ``key`` (padrão: título original em PT-BR) identifica o estado salvo."""
    existing = getattr(group, "_collapser", None)
    if existing is not None:
        return existing
    key = key or group.property("_original_group_title") or group.title()
    group.setProperty("collapsible_key", key)
    group._collapser = _Collapser(group, key, cfg)
    return group._collapser


def make_children_collapsible(root: QWidget, cfg=None) -> list[_Collapser]:
    """Aplica :func:`make_collapsible` a todos os blocos diretos/aninhados de ``root``."""
    return [make_collapsible(g, cfg) for g in root.findChildren(QGroupBox)]
