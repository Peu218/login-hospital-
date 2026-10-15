import threading
import time

import flet as ft

from views.components import book_logo, upd
from views.theme import BORDER, CARD, NEON, TEXT, glow


class MascotView:
    def __init__(self, on_tip=None):
        self._token = 0
        self.on_tip = on_tip or (lambda: None)
        self.text = ft.Text("", color=TEXT, size=13)
        self.bubble = ft.Container(
            content=self.text,
            visible=False,
            width=280,
            padding=12,
            bgcolor=CARD,
            border=ft.border.all(1, NEON),
            border_radius=ft.border_radius.only(top_left=16, top_right=16, bottom_left=16, bottom_right=4),
            shadow=glow(0.3, 20),
            tooltip="Toque para dispensar",
            on_click=lambda e: self.hide(),
        )
        self.avatar = ft.Container(
            content=book_logo(30),
            width=66,
            height=66,
            bgcolor="#050507",
            border=ft.border.all(2, NEON),
            border_radius=33,
            alignment=ft.alignment.center,
            shadow=glow(0.45, 24),
            scale=1.0,
            animate_scale=ft.Animation(250, ft.AnimationCurve.EASE_OUT),
            tooltip="Livrinho Guia — toque para uma dica",
            on_click=lambda e: self.on_tip(),
        )
        self.root = ft.Container(
            right=16,
            bottom=16,
            content=ft.Column(
                [self.bubble, self.avatar],
                horizontal_alignment=ft.CrossAxisAlignment.END,
                spacing=8,
                tight=True,
            ),
        )

    def hide(self):
        self.bubble.visible = False
        upd(self.root)

    def fit_width(self, page_width):
        self.bubble.width = max(180, min(290, (page_width or 400) - 110))
        upd(self.bubble)

    def say(self, message, seconds=9):
        self._token += 1
        mine = self._token
        self.text.value = message
        self.bubble.visible = True
        self.avatar.scale = 1.18
        upd(self.root)

        def later():
            time.sleep(0.35)
            self.avatar.scale = 1.0
            upd(self.avatar)
            time.sleep(seconds)
            if self._token == mine:
                self.bubble.visible = False
                upd(self.root)

        threading.Thread(target=later, daemon=True).start()
