
from __future__ import annotations

import json
import re
import uuid
from pathlib import Path
from typing import Any

import flet as ft


STORAGE_KEY = "com.glitchedglitch.miraheze_creator.data.v1"

VARIABLE_RE = re.compile(
    r"\{\{\{\s*([A-Za-z0-9_ -]+?)\s*"
    r"(?:\|\s*(text|textarea|image|number)\s*)?\}\}\}",
    re.I,
)


def default_data() -> dict[str, Any]:
    return {
        "wikis": [],
        "templates": [],
        "drafts": [],
    }


async def load_data(prefs: ft.SharedPreferences) -> dict[str, Any]:
    try:
        raw = await prefs.get(STORAGE_KEY)

        if raw:
            data = json.loads(raw)

            if isinstance(data, dict):
                data.setdefault("wikis", [])
                data.setdefault("templates", [])
                data.setdefault("drafts", [])
                return data

    except Exception as error:
        print(f"Storage loading error: {error}")

    return default_data()


async def save_data(
    prefs: ft.SharedPreferences,
    data: dict[str, Any],
) -> None:
    result = await prefs.set(
        STORAGE_KEY,
        json.dumps(data, ensure_ascii=False),
    )

    if not result:
        raise RuntimeError("SharedPreferences could not save the data.")


def variables_in(markup: str) -> list[tuple[str, str]]:
    found = []
    seen = set()

    for match in VARIABLE_RE.finditer(markup):
        name = match.group(1).strip()
        kind = (match.group(2) or "text").lower()

        if name.casefold() not in seen:
            found.append((name, kind))
            seen.add(name.casefold())

    return found


async def main(page: ft.Page) -> None:
    page.title = "Miraheze Wiki Creator"
    page.theme_mode = ft.ThemeMode.SYSTEM
    page.padding = 16
    page.scroll = ft.ScrollMode.AUTO

    prefs = ft.SharedPreferences()
    clipboard = ft.Clipboard()
    file_picker = ft.FilePicker()

    data = await load_data(prefs)

    active_wiki_id: str | None = None

    title_text = ft.Text(
        "Miraheze Wiki Creator",
        size=25,
        weight=ft.FontWeight.BOLD,
    )

    content = ft.Column(expand=True, spacing=14)


    async def persist() -> None:
        await save_data(prefs, data)

    def notify(message: str) -> None:
        page.show_dialog(
            ft.SnackBar(ft.Text(message))
        )

    def heading(text: str) -> ft.Text:
        return ft.Text(
            text,
            size=20,
            weight=ft.FontWeight.BOLD,
        )

    def set_content(*controls: ft.Control) -> None:
        content.controls.clear()
        content.controls.extend(controls)
        page.update()

    def get_active_wiki():
        return next(
            (
                wiki
                for wiki in data["wikis"]
                if wiki["id"] == active_wiki_id
            ),
            None,
        )

    def back_button():
        return ft.Button(
            "Back",
            icon=ft.Icons.ARROW_BACK,
            on_click=lambda e: show_home(),
        )

    async def copy_text(value: str) -> None:
        await clipboard.set(value)
        notify("Markup copied.")


    def show_home() -> None:
        wiki_controls = []

        if not data["wikis"]:
            wiki_controls.append(
                ft.Text(
                    "No wikis saved yet. Add one to get started.",
                    color=ft.Colors.GREY,
                )
            )

        for wiki in data["wikis"]:

            async def on_delete_wiki(e, wid=wiki["id"]):
                await delete_wiki(wid)

            wiki_controls.append(
                ft.Card(
                    content=ft.Container(
                        padding=12,
                        content=ft.Row(
                            [
                                ft.Column(
                                    [
                                        ft.Text(
                                            wiki["name"],
                                            weight=ft.FontWeight.BOLD,
                                        ),
                                        ft.Text(
                                            wiki.get("url", ""),
                                            size=12,
                                            color=ft.Colors.GREY,
                                        ),
                                    ],
                                    expand=True,
                                    spacing=3,
                                ),
                                ft.Button(
                                    "Open",
                                    on_click=lambda e, wid=wiki["id"]:
                                        open_wiki(wid),
                                ),
                                ft.IconButton(
                                    icon=ft.Icons.DELETE_OUTLINE,
                                    tooltip="Delete wiki",
                                    on_click=on_delete_wiki,
                                ),
                            ]
                        ),
                    )
                )
            )

        template_controls = []

        if not data["templates"]:
            template_controls.append(
                ft.Text(
                    "No templates saved yet.",
                    color=ft.Colors.GREY,
                )
            )

        for template in data["templates"]:

            async def on_delete_template(e, tid=template["id"]):
                await delete_template(tid)

            template_controls.append(
                ft.ListTile(
                    title=ft.Text(template["name"]),
                    subtitle=ft.Text(
                        f"{len(variables_in(template['markup']))} variable(s)"
                    ),
                    trailing=ft.Row(
                        [
                            ft.IconButton(
                                icon=ft.Icons.EDIT_OUTLINED,
                                tooltip="Edit template",
                                on_click=lambda e, tid=template["id"]:
                                    show_template_editor(tid),
                            ),
                            ft.IconButton(
                                icon=ft.Icons.DELETE_OUTLINE,
                                tooltip="Delete template",
                                on_click=on_delete_template,
                            ),
                        ],
                        tight=True,
                    ),
                )
            )

        set_content(
            title_text,
            ft.Text(
                "Manage your wikis and reusable page templates."
            ),
            heading("My wikis"),
            *wiki_controls,
            ft.Button(
                "Add a wiki",
                icon=ft.Icons.ADD,
                on_click=lambda e: show_add_wiki(),
            ),
            ft.Divider(),
            ft.Row(
                [
                    heading("Page templates"),
                    ft.Container(expand=True),
                    ft.Button(
                        "New template",
                        icon=ft.Icons.ADD,
                        on_click=lambda e: show_template_editor(),
                    ),
                ]
            ),
            *template_controls,
            ft.Text(
                "Beta: everything is stored locally on this device. "
                "Miraheze login, publishing and image uploading "
                "are not enabled yet.",
                size=12,
                color=ft.Colors.GREY,
            ),
        )


    def show_add_wiki() -> None:
        name = ft.TextField(
            label="Wiki name",
            autofocus=True,
        )

        url = ft.TextField(
            label="Wiki URL",
            hint_text="https://example.miraheze.org",
        )

        async def save_wiki(e) -> None:
            wiki_name = (name.value or "").strip()
            wiki_url = (url.value or "").strip().rstrip("/")

            if not wiki_name or not wiki_url.startswith(
                ("https://", "http://")
            ):
                notify("Enter a wiki name and a valid http(s) URL.")
                return

            data["wikis"].append(
                {
                    "id": str(uuid.uuid4()),
                    "name": wiki_name,
                    "url": wiki_url,
                }
            )

            await persist()
            show_home()

        set_content(
            title_text,
            back_button(),
            heading("Add a wiki"),
            name,
            url,
            ft.Button(
                "Save wiki",
                icon=ft.Icons.SAVE,
                on_click=save_wiki,
            ),
        )

    async def delete_wiki(wiki_id: str) -> None:
        data["wikis"] = [
            wiki
            for wiki in data["wikis"]
            if wiki["id"] != wiki_id
        ]

        await persist()
        show_home()


    def open_wiki(wiki_id: str) -> None:
        nonlocal active_wiki_id
        active_wiki_id = wiki_id

        wiki = get_active_wiki()

        if not wiki:
            show_home()
            return

        template_options = [
            ft.DropdownOption(
                key=template["id"],
                text=template["name"],
            )
            for template in data["templates"]
        ]

        template_dropdown = ft.Dropdown(
            label="Start from a template",
            options=template_options,
        )

        page_title = ft.TextField(
            label="Page title",
        )

        fields_host = ft.Column(spacing=10)

        preview = ft.TextField(
            label="Generated wiki markup",
            multiline=True,
            min_lines=10,
            max_lines=22,
        )

        draft_fields: dict[str, ft.Control] = {}

        async def choose_image(field_name: str) -> None:
            files = await file_picker.pick_files(
                allow_multiple=False,
                file_type=ft.FilePickerFileType.IMAGE,
            )

            if not files:
                return

            control = draft_fields.get(field_name)

            if isinstance(control, ft.TextField):
                control.value = files[0].path or files[0].name
                page.update()

        def render_template_fields(template_id: str | None) -> None:
            fields_host.controls.clear()
            draft_fields.clear()

            template = next(
                (
                    t for t in data["templates"]
                    if t["id"] == template_id
                ),
                None,
            )

            if not template:
                fields_host.controls.append(
                    ft.Text(
                        "Choose a template, or leave this blank "
                        "to create a blank page."
                    )
                )
                page.update()
                return

            fields_host.controls.append(
                ft.Text("Fill in the template variables below.")
            )

            for field_name, kind in variables_in(template["markup"]):

                if kind == "textarea":
                    control = ft.TextField(
                        label=field_name,
                        multiline=True,
                        min_lines=3,
                        max_lines=7,
                    )

                    fields_host.controls.append(control)

                elif kind == "number":
                    control = ft.TextField(
                        label=field_name,
                        keyboard_type=ft.KeyboardType.NUMBER,
                    )

                    fields_host.controls.append(control)

                elif kind == "image":
                    image_path = ft.TextField(
                        label=f"{field_name} (image)",
                        read_only=True,
                        expand=True,
                    )

                    draft_fields[field_name] = image_path

                    async def on_choose_image(
                        e,
                        fname=field_name,
                    ):
                        await choose_image(fname)

                    fields_host.controls.append(
                        ft.Row(
                            [
                                image_path,
                                ft.Button(
                                    "Choose image",
                                    icon=ft.Icons.IMAGE,
                                    on_click=on_choose_image,
                                ),
                            ]
                        )
                    )

                    continue

                else:
                    control = ft.TextField(
                        label=field_name,
                    )

                    fields_host.controls.append(control)

                draft_fields[field_name] = control

            page.update()

        def make_markup() -> str:
            template = next(
                (
                    t for t in data["templates"]
                    if t["id"] == template_dropdown.value
                ),
                None,
            )

            if not template:
                return ""

            result = template["markup"]

            for field_name, kind in variables_in(template["markup"]):
                control = draft_fields.get(field_name)

                value = (
                    getattr(control, "value", "") or ""
                ).strip() if control else ""

                if kind == "image" and value:
                    value = f"[[File:{Path(value).name}|thumb]]"

                pattern = (
                    r"\{\{\{\s*"
                    + re.escape(field_name)
                    + r"\s*(?:\|\s*(?:text|textarea|image|number)\s*)?\}\}\}"
                )

                result = re.sub(
                    pattern,
                    lambda match, replacement=value: replacement,
                    result,
                    flags=re.I,
                )

            return result

        def generate_preview(e) -> None:
            preview.value = make_markup()
            page.update()

        def on_template_change(e) -> None:
            render_template_fields(template_dropdown.value)

        template_dropdown.on_change = on_template_change

        async def save_draft(e) -> None:
            title = (page_title.value or "").strip()
            markup = preview.value or make_markup()

            if not title:
                notify("Enter a page title first.")
                return

            data["drafts"].append(
                {
                    "id": str(uuid.uuid4()),
                    "wiki_id": wiki_id,
                    "title": title,
                    "markup": markup,
                }
            )

            await persist()
            notify("Draft saved locally on this device.")
            show_wiki(wiki_id)

        def clear_preview(e) -> None:
            preview.value = ""
            page.update()

        set_content(
            title_text,
            back_button(),
            heading(wiki["name"]),
            ft.Text(
                "Create a page draft. Nothing is sent to Miraheze yet.",
                color=ft.Colors.GREY,
            ),
            page_title,
            template_dropdown,
            fields_host,
            ft.Button(
                "Generate markup",
                icon=ft.Icons.PREVIEW,
                on_click=generate_preview,
            ),
            preview,
            ft.Row(
                [
                    ft.Button(
                        "Save draft locally",
                        icon=ft.Icons.SAVE,
                        on_click=save_draft,
                    ),
                    ft.Button(
                        "Clear preview",
                        on_click=clear_preview,
                    ),
                ],
                wrap=True,
            ),
        )

        render_template_fields(None)


    def show_wiki(wiki_id: str) -> None:
        wiki = next(
            (
                w for w in data["wikis"]
                if w["id"] == wiki_id
            ),
            None,
        )

        if not wiki:
            show_home()
            return

        drafts = [
            draft
            for draft in data["drafts"]
            if draft.get("wiki_id") == wiki_id
        ]

        draft_controls = []

        if not drafts:
            draft_controls.append(
                ft.Text(
                    "No saved drafts for this wiki yet.",
                    color=ft.Colors.GREY,
                )
            )

        for draft in drafts:

            async def on_delete_draft(
                e,
                did=draft["id"],
            ):
                await delete_draft(did, wiki_id)

            async def on_copy_draft(
                e,
                markup=draft["markup"],
            ):
                await copy_text(markup)

            draft_controls.append(
                ft.ExpansionTile(
                    title=ft.Text(draft["title"]),
                    controls=[
                        ft.TextField(
                            value=draft["markup"],
                            multiline=True,
                            min_lines=5,
                            read_only=True,
                        ),
                        ft.Row(
                            [
                                ft.Button(
                                    "Copy markup",
                                    icon=ft.Icons.COPY,
                                    on_click=on_copy_draft,
                                ),
                                ft.IconButton(
                                    icon=ft.Icons.DELETE_OUTLINE,
                                    tooltip="Delete draft",
                                    on_click=on_delete_draft,
                                ),
                            ]
                        ),
                    ],
                )
            )

        set_content(
            title_text,
            back_button(),
            heading(wiki["name"]),
            ft.Text(
                wiki.get("url", ""),
                color=ft.Colors.GREY,
            ),
            ft.Button(
                "Create page draft",
                icon=ft.Icons.ADD,
                on_click=lambda e: open_wiki(wiki_id),
            ),
            heading("Saved drafts"),
            *draft_controls,
        )

    async def delete_draft(
        draft_id: str,
        wiki_id: str,
    ) -> None:
        data["drafts"] = [
            draft
            for draft in data["drafts"]
            if draft["id"] != draft_id
        ]

        await persist()
        show_wiki(wiki_id)


    def show_template_editor(
        template_id: str | None = None,
    ) -> None:

        existing = next(
            (
                t for t in data["templates"]
                if t["id"] == template_id
            ),
            None,
        )

        name = ft.TextField(
            label="Template name",
            value=existing["name"] if existing else "",
        )

        default_markup = (
            "{{Infobox\n"
            "| name = {{{name}}}\n"
            "| age = {{{age|number}}}\n"
            "| gender = {{{gender}}}\n"
            "}}\n\n"
            "==Description==\n"
            "{{{description|textarea}}}"
        )

        markup = ft.TextField(
            label="Wiki markup template",
            value=existing["markup"] if existing else default_markup,
            multiline=True,
            min_lines=12,
            max_lines=24,
        )

        help_text = ft.Text(
            "Variables use triple braces: {{{name}}}.\n"
            "Available types:\n"
            "• {{{name}}} or {{{name|text}}} - Text field\n"
            "• {{{age|number}}} - Numeric field\n"
            "• {{{description|textarea}}} - Multiline field\n"
            "• {{{image|image}}} - Image picker",
            size=12,
            color=ft.Colors.GREY,
        )

        detected = ft.Text()

        def update_detected(e=None) -> None:
            vars_found = variables_in(markup.value or "")

            detected.value = (
                "Detected: "
                + (
                    ", ".join(
                        f"{n} ({k})"
                        for n, k in vars_found
                    )
                    if vars_found
                    else "no variables"
                )
            )

            page.update()

        markup.on_change = update_detected

        async def save_template(e) -> None:
            template_name = (name.value or "").strip()
            template_markup = (markup.value or "").strip()

            if not template_name or not template_markup:
                notify(
                    "Enter a template name and some wiki markup."
                )
                return

            if existing:
                existing["name"] = template_name
                existing["markup"] = template_markup

            else:
                data["templates"].append(
                    {
                        "id": str(uuid.uuid4()),
                        "name": template_name,
                        "markup": template_markup,
                    }
                )

            await persist()
            show_home()

        set_content(
            title_text,
            back_button(),
            heading(
                "Edit template" if existing else "Create template"
            ),
            name,
            markup,
            help_text,
            detected,
            ft.Button(
                "Save template",
                icon=ft.Icons.SAVE,
                on_click=save_template,
            ),
        )

        update_detected()

    async def delete_template(template_id: str) -> None:
        data["templates"] = [
            template
            for template in data["templates"]
            if template["id"] != template_id
        ]

        await persist()
        show_home()


    page.add(content)
    show_home()


if __name__ == "__main__":
    ft.run(main)
