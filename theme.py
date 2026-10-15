import flet as ft

BG = "#0A0A0C"
SURFACE = "#101016"
CARD = "#14141D"
FIELD_BG = "#0C0C12"
NEON = "#00E5FF"
NEON_DIM = "#0097A7"
TEXT = "#E8FBFF"
MUTED = "#8DB0BA"
DANGER = "#FF5C7A"
OK = "#5CFFB0"
WARN = "#FFC857"
TRACK = "#1A1A22"
BORDER = ft.Colors.with_opacity(0.45, NEON)
BORDER_SOFT = ft.Colors.with_opacity(0.22, NEON)


def glow(opacity=0.28, blur=22):
    return ft.BoxShadow(
        blur_radius=blur,
        spread_radius=0,
        color=ft.Colors.with_opacity(opacity, NEON),
        offset=ft.Offset(0, 0),
    )
