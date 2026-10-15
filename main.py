import logging

import flet as ft

from app import LivroAzulApp, create_services
from config import PORT


def run():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    services = create_services()

    def target(page: ft.Page):
        LivroAzulApp(page, services).start()

    ft.app(target=target, view=ft.AppView.WEB_BROWSER, port=PORT)


if __name__ == "__main__":
    run()
