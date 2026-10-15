import flet as ft

from views.theme import (
    BG, BORDER, BORDER_SOFT, CARD, DANGER, FIELD_BG, MUTED, NEON, NEON_DIM, TEXT, TRACK, glow,
)


def upd(ctrl):
    try:
        ctrl.update()
    except Exception:
        pass


def book_logo(size=64):
    h = size * 1.2
    spine = ft.Container(width=size * 0.14, height=h, bgcolor=NEON_DIM)
    cover = ft.Container(
        expand=True,
        alignment=ft.alignment.center,
        content=ft.Column(
            [
                ft.Text("Aa", size=size * 0.34, weight=ft.FontWeight.W_900, color=NEON),
                ft.Container(width=size * 0.42, height=2, bgcolor=NEON, border_radius=2),
                ft.Text("A+", size=size * 0.17, weight=ft.FontWeight.BOLD, color=NEON_DIM),
            ],
            spacing=size * 0.03,
            tight=True,
            alignment=ft.MainAxisAlignment.CENTER,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        ),
    )
    return ft.Container(
        width=size,
        height=h,
        bgcolor="#050507",
        border=ft.border.all(max(1.5, size / 36), NEON),
        border_radius=ft.border_radius.only(top_left=4, bottom_left=4, top_right=10, bottom_right=10),
        clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
        shadow=glow(0.4, size * 0.5),
        content=ft.Row([spine, cover], spacing=0),
    )


def card(content, padding=20, col=None, border_color=BORDER_SOFT):
    return ft.Container(
        content=content,
        padding=padding,
        bgcolor=CARD,
        border=ft.border.all(1, border_color),
        border_radius=18,
        col=col,
        shadow=glow(0.08, 18),
    )


def section_title(icon, text, subtitle=None):
    items = [
        ft.Row(
            [ft.Icon(icon, color=NEON, size=22), ft.Text(text, size=18, weight=ft.FontWeight.BOLD, color=TEXT)],
            spacing=10,
        )
    ]
    if subtitle:
        items.append(ft.Text(subtitle, size=12, color=MUTED))
    return ft.Column(items, spacing=2, tight=True)


def empty_state(icon, text):
    return ft.Container(
        padding=16,
        border_radius=12,
        border=ft.border.all(1, BORDER_SOFT),
        bgcolor=FIELD_BG,
        content=ft.Row(
            [ft.Icon(icon, color=MUTED, size=20), ft.Text(text, size=12, color=MUTED, expand=True)],
            spacing=10,
        ),
    )


def neon_button(text, icon=None, on_click=None, filled=True, danger=False, expand=False):
    main = DANGER if danger else NEON
    if filled:
        bg = {ft.ControlState.DISABLED: "#1D1D25", ft.ControlState.DEFAULT: main}
        fg = {ft.ControlState.DISABLED: "#7A7A88", ft.ControlState.DEFAULT: BG}
        side = None
    else:
        bg = {ft.ControlState.DISABLED: "transparent", ft.ControlState.DEFAULT: "transparent"}
        fg = {ft.ControlState.DISABLED: "#7A7A88", ft.ControlState.DEFAULT: main}
        side = {
            ft.ControlState.DISABLED: ft.BorderSide(1, "#2A2A33"),
            ft.ControlState.DEFAULT: ft.BorderSide(1, main),
        }
    return ft.ElevatedButton(
        text=text,
        icon=icon,
        on_click=on_click,
        expand=expand,
        style=ft.ButtonStyle(
            bgcolor=bg,
            color=fg,
            side=side,
            elevation=0,
            shape=ft.RoundedRectangleBorder(radius=12),
            padding=ft.padding.symmetric(horizontal=18, vertical=14),
        ),
    )


def field(label, **kw):
    return ft.TextField(
        label=label,
        border_color=BORDER_SOFT,
        focused_border_color=NEON,
        color=TEXT,
        cursor_color=NEON,
        bgcolor=FIELD_BG,
        border_radius=12,
        text_size=14,
        label_style=ft.TextStyle(color=MUTED),
        hint_style=ft.TextStyle(color="#5B7B84"),
        **kw,
    )


def dropdown(label, options, value=None, on_change=None, **kw):
    return ft.Dropdown(
        label=label,
        options=[ft.dropdown.Option(o) for o in options],
        value=value,
        on_change=on_change,
        border_color=BORDER_SOFT,
        focused_border_color=NEON,
        color=TEXT,
        bgcolor=FIELD_BG,
        border_radius=12,
        text_size=14,
        label_style=ft.TextStyle(color=MUTED),
        **kw,
    )


def make_chip(label, icon, on_click):
    txt = ft.Text(label, size=13, weight=ft.FontWeight.W_600, color=NEON)
    ic = ft.Icon(icon, size=16, color=NEON) if icon else None
    box = ft.Container(
        content=ft.Row([c for c in (ic, txt) if c is not None], spacing=6, tight=True),
        padding=ft.padding.symmetric(horizontal=14, vertical=9),
        border_radius=20,
        border=ft.border.all(1, BORDER),
        on_click=on_click,
        ink=True,
    )
    box.data = (txt, ic)
    return box


def set_chip(box, active):
    txt, ic = box.data
    box.bgcolor = NEON if active else ft.Colors.TRANSPARENT
    txt.color = BG if active else NEON
    if ic is not None:
        ic.color = BG if active else NEON


def bar_row(label, value, max_value, right_text, color=NEON, highlight=False):
    frac = 0 if max_value <= 0 else min(1.0, value / max_value)
    return ft.Row(
        [
            ft.Text(label, size=12, width=92, color=TEXT if highlight else MUTED,
                    weight=ft.FontWeight.BOLD if highlight else ft.FontWeight.NORMAL),
            ft.Container(
                expand=True,
                content=ft.ProgressBar(value=frac, color=color, bgcolor=TRACK, bar_height=10, border_radius=6),
            ),
            ft.Text(right_text, size=12, width=74, color=TEXT, text_align=ft.TextAlign.RIGHT),
        ],
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
        spacing=10,
    )
