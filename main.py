
import flet as ft


def main(page: ft.Page):
    page.title = "Miraheze Page Creator"
    page.theme_mode = ft.ThemeMode.SYSTEM
    page.padding = 20
    page.scroll = ft.ScrollMode.AUTO

    page.appbar = ft.AppBar(
        title=ft.Text("Miraheze Page Creator"),
        center_title=False,
    )

    name_field = ft.TextField(
        label="Character name",
        hint_text="Enter a name",
    )

    age_field = ft.TextField(
        label="Age",
        hint_text="Enter age",
        keyboard_type=ft.KeyboardType.NUMBER,
    )

    gender_field = ft.TextField(
        label="Gender",
        hint_text="Enter gender",
    )

    description_field = ft.TextField(
        label="Description",
        multiline=True,
        min_lines=3,
        max_lines=6,
    )

    def generate_preview(e):
        preview.value = (
            "{{Infobox\n"
            f"| name = {name_field.value or ''}\n"
            f"| age = {age_field.value or ''}\n"
            f"| gender = {gender_field.value or ''}\n"
            "}}\n\n"
            "==Description==\n"
            f"{description_field.value or ''}"
        )
        page.update()

    preview = ft.TextField(
        label="Generated wiki markup",
        multiline=True,
        read_only=True,
        min_lines=8,
        max_lines=15,
    )

    page.add(
        ft.Column(
            controls=[
                ft.Text(
                    "Create a new wiki page",
                    size=24,
                    weight=ft.FontWeight.BOLD,
                ),
                ft.Text(
                    "First prototype – no wiki connection yet.",
                    color=ft.Colors.GREY,
                ),
                name_field,
                age_field,
                gender_field,
                description_field,
                ft.Button(
                    "Generate preview",
                    icon=ft.Icons.PREVIEW,
                    on_click=generate_preview,
                ),
                ft.Divider(),
                ft.Text(
                    "Page preview",
                    size=20,
                    weight=ft.FontWeight.BOLD,
                ),
                preview,
            ],
            spacing=15,
        )
    )


if __name__ == "__main__":
    ft.run(main)
