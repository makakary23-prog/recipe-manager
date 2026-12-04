"""Графический интерфейс приложения на Tkinter."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk
from typing import Callable

from config import APP_AUTHOR, APP_GROUP, APP_TITLE, APP_VERSION
from models import Recipe, RecipeIngredient
from service import (
    RecipeService,
    ServiceError,
    ValidationError,
    normalize_text,
    parse_amount,
)

CATEGORY_ANY = "Все категории"
INGREDIENT_ANY = "Все ингредиенты"
NO_CATEGORY = "— без категории —"

SORT_OPTIONS = {
    "По названию (А–Я)": "title_asc",
    "По названию (Я–А)": "title_desc",
    "По времени (быстрее)": "time_asc",
    "По времени (дольше)": "time_desc",
    "Сначала новые": "new_first",
    "Сначала старые": "old_first",
}

UNIT_OPTIONS = ["г", "кг", "мл", "л", "шт", "ст. л.", "ч. л.", "щепотка"]

COLOR_HEADER = "#2f5d50"
COLOR_HEADER_TEXT = "#ffffff"
COLOR_SOFT = "#e8f1ec"
COLOR_MUTED = "#5f6f68"


def format_amount(value: float) -> str:
    if float(value).is_integer():
        return str(int(value))
    return f"{value:.2f}".rstrip("0").rstrip(".")


class RecipeApp(tk.Tk):
    def __init__(self, service: RecipeService) -> None:
        super().__init__()
        self.service = service
        self.category_ids: dict[str, int] = {}
        self.ingredient_ids: dict[str, int] = {}
        self.current_recipe_count = 0

        self.title(APP_TITLE)
        self.geometry("1250x760")
        self.minsize(1040, 620)
        self.configure(bg="#f6f8f7")

        self._configure_style()
        self._build_menu()
        self._build_header()
        self._build_toolbar()
        self._build_filters()
        self._build_statusbar()
        self._build_content()
        self._bind_shortcuts()

        self.refresh_all()

    # ---------- Построение интерфейса ----------

    def _configure_style(self) -> None:
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure(".", font=("Segoe UI", 10), background="#f6f8f7")
        style.configure("TFrame", background="#f6f8f7")
        style.configure("TLabel", background="#f6f8f7")
        style.configure("TLabelframe", background="#f6f8f7")
        style.configure("TLabelframe.Label", font=("Segoe UI", 10, "bold"))
        style.configure("TButton", padding=(10, 6))
        style.configure("Accent.TButton", font=("Segoe UI", 10, "bold"))
        style.configure(
            "Treeview",
            rowheight=28,
            font=("Segoe UI", 10),
            fieldbackground="#ffffff",
            background="#ffffff",
        )
        style.configure(
            "Treeview.Heading", font=("Segoe UI", 10, "bold"), padding=(6, 8)
        )
        style.map(
            "Treeview",
            background=[("selected", "#4f8a75")],
            foreground=[("selected", "#ffffff")],
        )

    def _build_menu(self) -> None:
        menubar = tk.Menu(self)
        file_menu = tk.Menu(menubar, tearoff=0)
        file_menu.add_command(
            label="Обновить данные", accelerator="F5", command=self.refresh_all
        )
        file_menu.add_separator()
        file_menu.add_command(label="Выход", command=self.destroy)
        menubar.add_cascade(label="Файл", menu=file_menu)

        help_menu = tk.Menu(menubar, tearoff=0)
        help_menu.add_command(label="О программе", command=self.show_about)
        menubar.add_cascade(label="Справка", menu=help_menu)
        self.config(menu=menubar)

    def _build_header(self) -> None:
        header = tk.Frame(self, bg=COLOR_HEADER, height=78)
        header.pack(fill="x")
        header.pack_propagate(False)

        left = tk.Frame(header, bg=COLOR_HEADER)
        left.pack(side="left", padx=22, pady=12)
        tk.Label(
            left,
            text=APP_TITLE,
            font=("Segoe UI", 20, "bold"),
            fg=COLOR_HEADER_TEXT,
            bg=COLOR_HEADER,
        ).pack(anchor="w")
        tk.Label(
            left,
            text="Рецепты · ингредиенты · категории",
            font=("Segoe UI", 10),
            fg="#cfe3da",
            bg=COLOR_HEADER,
        ).pack(anchor="w")

        tk.Label(
            header,
            text="УП.01 · вариант 20",
            font=("Segoe UI", 10),
            fg="#cfe3da",
            bg=COLOR_HEADER,
        ).pack(side="right", padx=22)

    def _build_toolbar(self) -> None:
        toolbar = ttk.Frame(self, padding=(16, 12, 16, 0))
        toolbar.pack(fill="x")

        ttk.Button(
            toolbar,
            text="+ Новый рецепт",
            style="Accent.TButton",
            command=self.add_recipe,
        ).pack(side="left")
        ttk.Button(
            toolbar, text="Редактировать", command=self.edit_recipe
        ).pack(side="left", padx=(8, 0))
        ttk.Button(toolbar, text="Удалить", command=self.delete_recipe).pack(
            side="left", padx=(8, 0)
        )
        ttk.Separator(toolbar, orient="vertical").pack(
            side="left", fill="y", padx=14
        )
        ttk.Button(toolbar, text="Категории", command=self.open_categories).pack(
            side="left"
        )
        ttk.Button(toolbar, text="Ингредиенты", command=self.open_ingredients).pack(
            side="left", padx=(8, 0)
        )

        ttk.Button(toolbar, text="Обновить", command=self.refresh_all).pack(
            side="right"
        )

    def _build_filters(self) -> None:
        box = ttk.Labelframe(self, text=" Поиск и фильтры ", padding=12)
        box.pack(fill="x", padx=16, pady=12)

        self.search_var = tk.StringVar()
        self.category_var = tk.StringVar(value=CATEGORY_ANY)
        self.ingredient_var = tk.StringVar(value=INGREDIENT_ANY)
        self.sort_var = tk.StringVar(value=next(iter(SORT_OPTIONS)))

        ttk.Label(box, text="Название или описание:").grid(
            row=0, column=0, sticky="w", padx=(0, 8)
        )
        search_entry = ttk.Entry(box, textvariable=self.search_var, width=32)
        search_entry.grid(row=0, column=1, sticky="ew", padx=(0, 18))
        search_entry.bind("<Return>", lambda _event: self.apply_filters())

        ttk.Label(box, text="Категория:").grid(
            row=0, column=2, sticky="w", padx=(0, 8)
        )
        self.category_combo = ttk.Combobox(
            box,
            textvariable=self.category_var,
            state="readonly",
            width=24,
            values=[CATEGORY_ANY],
        )
        self.category_combo.grid(row=0, column=3, sticky="w", padx=(0, 18))
        self.category_combo.bind(
            "<<ComboboxSelected>>", lambda _event: self.apply_filters()
        )

        ttk.Label(box, text="Ингредиент:").grid(
            row=0, column=4, sticky="w", padx=(0, 8)
        )
        self.ingredient_combo = ttk.Combobox(
            box,
            textvariable=self.ingredient_var,
            state="readonly",
            width=24,
            values=[INGREDIENT_ANY],
        )
        self.ingredient_combo.grid(row=0, column=5, sticky="w", padx=(0, 18))
        self.ingredient_combo.bind(
            "<<ComboboxSelected>>", lambda _event: self.apply_filters()
        )

        ttk.Label(box, text="Сортировка:").grid(
            row=0, column=6, sticky="w", padx=(0, 8)
        )
        self.sort_combo = ttk.Combobox(
            box,
            textvariable=self.sort_var,
            state="readonly",
            width=24,
            values=list(SORT_OPTIONS.keys()),
        )
        self.sort_combo.grid(row=0, column=7, sticky="w")
        self.sort_combo.bind(
            "<<ComboboxSelected>>", lambda _event: self.apply_filters()
        )

        buttons = ttk.Frame(box)
        buttons.grid(row=0, column=8, sticky="e", padx=(18, 0))
        ttk.Button(buttons, text="Найти", command=self.apply_filters).pack(
            side="left"
        )
        ttk.Button(buttons, text="Сбросить", command=self.reset_filters).pack(
            side="left", padx=(8, 0)
        )

        box.columnconfigure(1, weight=1)

    def _build_content(self) -> None:
        paned = ttk.Panedwindow(self, orient=tk.HORIZONTAL)
        paned.pack(fill="both", expand=True, padx=16, pady=(0, 12))

        left = ttk.Frame(paned)
        paned.add(left, weight=3)

        columns = ("title", "category", "time", "servings")
        self.tree = ttk.Treeview(
            left, columns=columns, show="headings", selectmode="browse"
        )
        self.tree.heading("title", text="Название рецепта")
        self.tree.heading("category", text="Категория")
        self.tree.heading("time", text="Время")
        self.tree.heading("servings", text="Порции")
        self.tree.column("title", width=340, minwidth=200, anchor="w")
        self.tree.column("category", width=170, minwidth=120, anchor="w")
        self.tree.column("time", width=90, minwidth=70, anchor="center")
        self.tree.column("servings", width=80, minwidth=60, anchor="center")

        tree_scroll = ttk.Scrollbar(
            left, orient="vertical", command=self.tree.yview
        )
        self.tree.configure(yscrollcommand=tree_scroll.set)
        self.tree.pack(side="left", fill="both", expand=True)
        tree_scroll.pack(side="right", fill="y")

        self.tree.bind("<<TreeviewSelect>>", self._on_recipe_selected)
        self.tree.bind("<Double-1>", lambda _event: self.edit_recipe())
        self.tree.bind("<Delete>", lambda _event: self.delete_recipe())

        right = ttk.Labelframe(paned, text=" Карточка рецепта ", padding=10)
        paned.add(right, weight=2)

        self.details = tk.Text(
            right,
            wrap="word",
            state="disabled",
            font=("Segoe UI", 10),
            bg="#ffffff",
            relief="flat",
            padx=14,
            pady=12,
            spacing1=2,
            spacing3=4,
        )
        details_scroll = ttk.Scrollbar(
            right, orient="vertical", command=self.details.yview
        )
        self.details.configure(yscrollcommand=details_scroll.set)
        self.details.pack(side="left", fill="both", expand=True)
        details_scroll.pack(side="right", fill="y")

        self.details.tag_configure(
            "title", font=("Segoe UI", 16, "bold"), spacing3=10
        )
        self.details.tag_configure(
            "section", font=("Segoe UI", 10, "bold"), spacing1=10, spacing3=4
        )
        self.details.tag_configure("muted", foreground=COLOR_MUTED)
        self.details.tag_configure("ingredient", lmargin1=8, lmargin2=20)

        self._show_placeholder()

    def _build_statusbar(self) -> None:
        bar = tk.Frame(self, bg=COLOR_SOFT, height=30)
        bar.pack(fill="x", side="bottom")
        bar.pack_propagate(False)
        self.status_var = tk.StringVar(value="Готово")
        tk.Label(
            bar,
            textvariable=self.status_var,
            bg=COLOR_SOFT,
            fg=COLOR_MUTED,
            font=("Segoe UI", 9),
            anchor="w",
        ).pack(side="left", padx=16)
        tk.Label(
            bar,
            text="MySQL 8.4 · recipe_manager",
            bg=COLOR_SOFT,
            fg=COLOR_MUTED,
            font=("Segoe UI", 9),
        ).pack(side="right", padx=16)

    def _bind_shortcuts(self) -> None:
        self.bind("<Control-n>", lambda _event: self.add_recipe())
        self.bind("<F5>", lambda _event: self.refresh_all())

    # ---------- Данные и обновление ----------

    def refresh_all(self) -> None:
        try:
            self._reload_dictionaries()
            self.apply_filters()
            self._reload_details()
        except ServiceError as error:
            messagebox.showerror("Ошибка", str(error), parent=self)
        except Exception as error:  # ошибки подключения к MySQL
            messagebox.showerror(
                "Ошибка подключения",
                "Не удалось получить данные из MySQL.\n\n"
                f"{error}\n\nПроверьте, что сервер MySQL запущен "
                "(start-mysql.bat).",
                parent=self,
            )

    def _reload_dictionaries(self) -> None:
        categories = self.service.list_categories()
        ingredients = self.service.list_ingredients()

        self.category_ids = {item.name: int(item.id) for item in categories}
        self.ingredient_ids = {item.name: int(item.id) for item in ingredients}

        category_values = [CATEGORY_ANY] + list(self.category_ids.keys())
        ingredient_values = [INGREDIENT_ANY] + list(self.ingredient_ids.keys())

        self.category_combo["values"] = category_values
        self.ingredient_combo["values"] = ingredient_values

        if self.category_var.get() not in category_values:
            self.category_var.set(CATEGORY_ANY)
        if self.ingredient_var.get() not in ingredient_values:
            self.ingredient_var.set(INGREDIENT_ANY)

    def apply_filters(self) -> None:
        selected = self._selected_recipe_id()
        category_id = self.category_ids.get(self.category_var.get())
        ingredient_id = self.ingredient_ids.get(self.ingredient_var.get())
        sort = SORT_OPTIONS.get(self.sort_var.get(), "title_asc")

        try:
            rows = self.service.list_recipes(
                search=self.search_var.get(),
                category_id=category_id,
                ingredient_id=ingredient_id,
                sort=sort,
            )
        except Exception as error:
            messagebox.showerror("Ошибка поиска", str(error), parent=self)
            return

        self.tree.delete(*self.tree.get_children())
        for row in rows:
            self.tree.insert(
                "",
                "end",
                iid=str(row["id"]),
                values=(
                    row["title"],
                    row["category_name"],
                    f"{row['cooking_time']} мин",
                    row["servings"],
                ),
            )

        self.current_recipe_count = len(rows)
        total = self.service.recipe_count()
        self.status_var.set(f"Найдено рецептов: {len(rows)} из {total}")

        if selected and self.tree.exists(str(selected)):
            self.tree.selection_set(str(selected))
        elif rows:
            first = str(rows[0]["id"])
            self.tree.selection_set(first)
            self.tree.focus(first)
        else:
            self._show_placeholder()

    def reset_filters(self) -> None:
        self.search_var.set("")
        self.category_var.set(CATEGORY_ANY)
        self.ingredient_var.set(INGREDIENT_ANY)
        self.sort_var.set(next(iter(SORT_OPTIONS)))
        self.apply_filters()

    def _selected_recipe_id(self) -> int | None:
        selection = self.tree.selection()
        return int(selection[0]) if selection else None

    def _on_recipe_selected(self, _event=None) -> None:
        self._reload_details()

    def _reload_details(self) -> None:
        recipe_id = self._selected_recipe_id()
        if recipe_id is None:
            self._show_placeholder()
            return
        try:
            recipe = self.service.get_recipe(recipe_id)
        except ServiceError as error:
            self._show_placeholder(str(error))
            return
        self._render_recipe(recipe)

    def _show_placeholder(self, text: str | None = None) -> None:
        self.details.configure(state="normal")
        self.details.delete("1.0", "end")
        self.details.insert(
            "1.0",
            text
            or "Выберите рецепт в списке, чтобы увидеть состав, время "
            "приготовления и описание.",
            "muted",
        )
        self.details.configure(state="disabled")

    def _render_recipe(self, recipe: Recipe) -> None:
        self.details.configure(state="normal")
        self.details.delete("1.0", "end")

        self.details.insert("end", f"{recipe.title}\n", "title")
        self.details.insert("end", "Категория: ", "section")
        self.details.insert("end", f"{recipe.category_name}\n")
        self.details.insert("end", "Время приготовления: ", "section")
        self.details.insert("end", f"{recipe.cooking_time} мин\n")
        self.details.insert("end", "Количество порций: ", "section")
        self.details.insert("end", f"{recipe.servings}\n")

        self.details.insert("end", "\nИнгредиенты\n", "section")
        if recipe.ingredients:
            for item in recipe.ingredients:
                self.details.insert(
                    "end",
                    f"• {item.name} — {format_amount(item.amount)} {item.unit}\n",
                    "ingredient",
                )
        else:
            self.details.insert("end", "Состав не указан.\n", "muted")

        self.details.insert("end", "\nОписание\n", "section")
        description = recipe.description.strip() if recipe.description else ""
        if description:
            self.details.insert("end", f"{description}\n")
        else:
            self.details.insert("end", "Описание не заполнено.\n", "muted")

        self.details.configure(state="disabled")

    # ---------- Действия ----------

    def add_recipe(self) -> None:
        dialog = RecipeDialog(self, self.service)
        self.wait_window(dialog)
        if dialog.saved:
            self.refresh_all()
            if dialog.result_id and self.tree.exists(str(dialog.result_id)):
                self.tree.selection_set(str(dialog.result_id))
                self.tree.see(str(dialog.result_id))

    def edit_recipe(self) -> None:
        recipe_id = self._selected_recipe_id()
        if recipe_id is None:
            messagebox.showinfo(
                "Рецепт не выбран",
                "Выберите рецепт в списке, чтобы изменить его.",
                parent=self,
            )
            return
        try:
            recipe = self.service.get_recipe(recipe_id)
        except ServiceError as error:
            messagebox.showerror("Ошибка", str(error), parent=self)
            self.refresh_all()
            return
        dialog = RecipeDialog(self, self.service, recipe=recipe)
        self.wait_window(dialog)
        if dialog.saved:
            self.refresh_all()
            if self.tree.exists(str(recipe_id)):
                self.tree.selection_set(str(recipe_id))

    def delete_recipe(self) -> None:
        recipe_id = self._selected_recipe_id()
        if recipe_id is None:
            messagebox.showinfo(
                "Рецепт не выбран",
                "Выберите рецепт в списке, чтобы удалить его.",
                parent=self,
            )
            return
        title = self.tree.item(str(recipe_id), "values")[0]
        if not messagebox.askyesno(
            "Удаление рецепта",
            f"Удалить рецепт «{title}»?\n\nДействие нельзя отменить.",
            parent=self,
        ):
            return
        try:
            self.service.delete_recipe(recipe_id)
        except ServiceError as error:
            messagebox.showerror("Ошибка", str(error), parent=self)
            return
        self.refresh_all()

    def open_categories(self) -> None:
        CategoryDialog(self, self.service, on_change=self.refresh_all)

    def open_ingredients(self) -> None:
        IngredientDialog(self, self.service, on_change=self.refresh_all)

    def show_about(self) -> None:
        messagebox.showinfo(
            "О программе",
            f"{APP_TITLE}\nВерсия {APP_VERSION}\n\n"
            f"{APP_GROUP}\nАвтор: {APP_AUTHOR}\n\n"
            "Учебная практика УП.01, ПМ.01.\n"
            "Технологии: Python 3, Tkinter, MySQL 8.4.",
            parent=self,
        )


class RecipeDialog(tk.Toplevel):
    """Диалог добавления и редактирования рецепта."""

    def __init__(
        self,
        parent: RecipeApp,
        service: RecipeService,
        recipe: Recipe | None = None,
    ) -> None:
        super().__init__(parent)
        self.parent = parent
        self.service = service
        self.recipe = recipe
        self.saved = False
        self.result_id: int | None = None

        self.categories = service.list_categories()
        self.ingredients = service.list_ingredients()
        self.category_by_name = {
            item.name: int(item.id) for item in self.categories
        }
        self.ingredient_by_name = {
            item.name: item for item in self.ingredients
        }
        self.items: list[RecipeIngredient] = (
            list(recipe.ingredients) if recipe else []
        )

        self.title("Редактирование рецепта" if recipe else "Новый рецепт")
        self.transient(parent)
        self.grab_set()
        self.geometry("820x700")
        self.minsize(760, 640)

        self._build()
        self._fill()
        self._refresh_items()
        self._center(parent)

    def _build(self) -> None:
        outer = ttk.Frame(self, padding=16)
        outer.pack(fill="both", expand=True)
        outer.columnconfigure(0, weight=1)
        outer.rowconfigure(3, weight=1)

        ttk.Label(outer, text="Название рецепта:").grid(
            row=0, column=0, sticky="w"
        )
        self.title_var = tk.StringVar()
        title_entry = ttk.Entry(outer, textvariable=self.title_var)
        title_entry.grid(row=1, column=0, sticky="ew", pady=(4, 12))
        title_entry.focus_set()

        params = ttk.Frame(outer)
        params.grid(row=2, column=0, sticky="ew", pady=(0, 12))
        params.columnconfigure(1, weight=1)

        ttk.Label(params, text="Категория:").grid(
            row=0, column=0, sticky="w", padx=(0, 8)
        )
        self.category_var = tk.StringVar(value=NO_CATEGORY)
        category_values = [NO_CATEGORY] + list(self.category_by_name.keys())
        self.category_combo = ttk.Combobox(
            params,
            textvariable=self.category_var,
            state="readonly",
            values=category_values,
            width=26,
        )
        self.category_combo.grid(row=0, column=1, sticky="w", padx=(0, 20))

        ttk.Label(params, text="Время, мин:").grid(
            row=0, column=2, sticky="w", padx=(0, 8)
        )
        self.time_var = tk.StringVar(value="30")
        ttk.Spinbox(
            params, from_=0, to=1440, textvariable=self.time_var, width=8
        ).grid(row=0, column=3, sticky="w", padx=(0, 20))

        ttk.Label(params, text="Порции:").grid(
            row=0, column=4, sticky="w", padx=(0, 8)
        )
        self.servings_var = tk.StringVar(value="2")
        ttk.Spinbox(
            params, from_=1, to=100, textvariable=self.servings_var, width=8
        ).grid(row=0, column=5, sticky="w")

        description_box = ttk.Labelframe(outer, text=" Описание ", padding=8)
        description_box.grid(row=3, column=0, sticky="nsew", pady=(0, 12))
        self.description_text = tk.Text(
            description_box,
            height=6,
            wrap="word",
            font=("Segoe UI", 10),
            relief="solid",
            borderwidth=1,
        )
        description_scroll = ttk.Scrollbar(
            description_box, orient="vertical", command=self.description_text.yview
        )
        self.description_text.configure(yscrollcommand=description_scroll.set)
        self.description_text.pack(side="left", fill="both", expand=True)
        description_scroll.pack(side="right", fill="y")

        ingredients_box = ttk.Labelframe(
            outer, text=" Ингредиенты ", padding=8
        )
        ingredients_box.grid(row=4, column=0, sticky="nsew")
        ingredients_box.columnconfigure(0, weight=1)
        ingredients_box.rowconfigure(1, weight=1)

        editor = ttk.Frame(ingredients_box)
        editor.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 8))

        self.ingredient_var = tk.StringVar()
        ingredient_values = list(self.ingredient_by_name.keys())
        self.ingredient_combo = ttk.Combobox(
            editor,
            textvariable=self.ingredient_var,
            state="readonly",
            values=ingredient_values,
            width=28,
        )
        self.ingredient_combo.pack(side="left")
        self.ingredient_combo.bind(
            "<<ComboboxSelected>>", self._on_ingredient_selected
        )

        self.amount_var = tk.StringVar()
        amount_entry = ttk.Entry(editor, textvariable=self.amount_var, width=10)
        amount_entry.pack(side="left", padx=(8, 4))
        amount_entry.bind("<Return>", lambda _event: self._add_ingredient())

        self.unit_var = tk.StringVar(value="г")
        ttk.Label(editor, textvariable=self.unit_var, width=8).pack(
            side="left", padx=(0, 8)
        )
        ttk.Button(
            editor, text="Добавить", command=self._add_ingredient
        ).pack(side="left")

        self.items_tree = ttk.Treeview(
            ingredients_box,
            columns=("name", "amount", "unit"),
            show="headings",
            height=7,
            selectmode="browse",
        )
        self.items_tree.heading("name", text="Ингредиент")
        self.items_tree.heading("amount", text="Количество")
        self.items_tree.heading("unit", text="Ед. изм.")
        self.items_tree.column("name", width=420, anchor="w")
        self.items_tree.column("amount", width=120, anchor="center")
        self.items_tree.column("unit", width=100, anchor="center")
        items_scroll = ttk.Scrollbar(
            ingredients_box, orient="vertical", command=self.items_tree.yview
        )
        self.items_tree.configure(yscrollcommand=items_scroll.set)
        self.items_tree.grid(row=1, column=0, sticky="nsew")
        items_scroll.grid(row=1, column=1, sticky="ns")
        self.items_tree.bind("<Delete>", lambda _event: self._remove_ingredient())

        ttk.Button(
            ingredients_box,
            text="Удалить выбранный ингредиент",
            command=self._remove_ingredient,
        ).grid(row=2, column=0, sticky="w", pady=(8, 0))

        buttons = ttk.Frame(outer)
        buttons.grid(row=5, column=0, sticky="e", pady=(14, 0))
        ttk.Button(buttons, text="Отмена", command=self.destroy).pack(
            side="right"
        )
        ttk.Button(
            buttons,
            text="Сохранить",
            style="Accent.TButton",
            command=self._save,
        ).pack(side="right", padx=(0, 8))

    def _fill(self) -> None:
        if self.recipe is None:
            if self.ingredient_by_name:
                first = next(iter(self.ingredient_by_name))
                self.ingredient_var.set(first)
                self.unit_var.set(self.ingredient_by_name[first].unit)
            return
        self.title_var.set(self.recipe.title)
        if self.recipe.category_id and self.recipe.category_name in self.category_by_name:
            self.category_var.set(self.recipe.category_name)
        else:
            self.category_var.set(NO_CATEGORY)
        self.time_var.set(str(self.recipe.cooking_time))
        self.servings_var.set(str(self.recipe.servings))
        self.description_text.delete("1.0", "end")
        self.description_text.insert("1.0", self.recipe.description or "")

    def _on_ingredient_selected(self, _event=None) -> None:
        ingredient = self.ingredient_by_name.get(self.ingredient_var.get())
        if ingredient:
            self.unit_var.set(ingredient.unit)

    def _add_ingredient(self) -> None:
        ingredient = self.ingredient_by_name.get(self.ingredient_var.get())
        if ingredient is None:
            messagebox.showwarning(
                "Ингредиент не выбран",
                "Выберите ингредиент из списка.",
                parent=self,
            )
            return
        if any(item.ingredient_id == ingredient.id for item in self.items):
            messagebox.showwarning(
                "Ингредиент уже добавлен",
                f"«{ingredient.name}» уже есть в рецепте. "
                "Измените количество в списке.",
                parent=self,
            )
            return
        try:
            amount = parse_amount(self.amount_var.get())
        except ValidationError as error:
            messagebox.showwarning("Количество", str(error), parent=self)
            return
        self.items.append(
            RecipeIngredient(
                ingredient_id=int(ingredient.id),
                name=ingredient.name,
                amount=amount,
                unit=ingredient.unit,
            )
        )
        self.items.sort(key=lambda item: item.name.lower())
        self.amount_var.set("")
        self._refresh_items()

    def _remove_ingredient(self) -> None:
        selection = self.items_tree.selection()
        if not selection:
            return
        index = int(selection[0])
        if 0 <= index < len(self.items):
            self.items.pop(index)
            self._refresh_items()

    def _refresh_items(self) -> None:
        self.items_tree.delete(*self.items_tree.get_children())
        for index, item in enumerate(self.items):
            self.items_tree.insert(
                "",
                "end",
                iid=str(index),
                values=(item.name, format_amount(item.amount), item.unit),
            )

    def _save(self) -> None:
        category_id = self.category_by_name.get(self.category_var.get())
        try:
            if self.recipe is None:
                self.result_id = self.service.create_recipe(
                    title=self.title_var.get(),
                    description=self.description_text.get("1.0", "end-1c"),
                    category_id=category_id,
                    servings=self.servings_var.get(),
                    cooking_time=self.time_var.get(),
                    ingredients=self.items,
                )
            else:
                self.service.update_recipe(
                    recipe_id=int(self.recipe.id),
                    title=self.title_var.get(),
                    description=self.description_text.get("1.0", "end-1c"),
                    category_id=category_id,
                    servings=self.servings_var.get(),
                    cooking_time=self.time_var.get(),
                    ingredients=self.items,
                )
                self.result_id = self.recipe.id
        except ValidationError as error:
            messagebox.showwarning("Проверьте данные", str(error), parent=self)
            return
        except ServiceError as error:
            messagebox.showerror("Ошибка", str(error), parent=self)
            return
        self.saved = True
        self.destroy()

    def _center(self, parent: tk.Misc) -> None:
        self.update_idletasks()
        width = self.winfo_width()
        height = self.winfo_height()
        x = parent.winfo_rootx() + max(0, (parent.winfo_width() - width) // 2)
        y = parent.winfo_rooty() + max(0, (parent.winfo_height() - height) // 2)
        self.geometry(f"+{x}+{y}")


class CategoryDialog(tk.Toplevel):
    def __init__(
        self,
        parent: RecipeApp,
        service: RecipeService,
        on_change: Callable[[], None] | None = None,
    ) -> None:
        super().__init__(parent)
        self.service = service
        self.on_change = on_change
        self.title("Категории рецептов")
        self.transient(parent)
        self.grab_set()
        self.geometry("680x480")
        self.minsize(620, 420)

        self._build()
        self._reload()
        self._center(parent)

    def _build(self) -> None:
        outer = ttk.Frame(self, padding=16)
        outer.pack(fill="both", expand=True)
        outer.columnconfigure(0, weight=1)
        outer.rowconfigure(1, weight=1)

        top = ttk.Labelframe(outer, text=" Список категорий ", padding=8)
        top.grid(row=0, column=0, sticky="nsew", pady=(0, 12))
        top.columnconfigure(0, weight=1)
        top.rowconfigure(0, weight=1)

        self.tree = ttk.Treeview(
            top, columns=("name", "description"), show="headings", height=9
        )
        self.tree.heading("name", text="Название")
        self.tree.heading("description", text="Описание")
        self.tree.column("name", width=220, anchor="w")
        self.tree.column("description", width=360, anchor="w")
        scroll = ttk.Scrollbar(top, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        scroll.grid(row=0, column=1, sticky="ns")
        self.tree.bind("<<TreeviewSelect>>", self._on_select)

        form = ttk.Labelframe(outer, text=" Данные категории ", padding=10)
        form.grid(row=1, column=0, sticky="ew", pady=(0, 12))
        form.columnconfigure(1, weight=1)

        ttk.Label(form, text="Название:").grid(
            row=0, column=0, sticky="w", padx=(0, 8)
        )
        self.name_var = tk.StringVar()
        ttk.Entry(form, textvariable=self.name_var).grid(
            row=0, column=1, sticky="ew"
        )

        ttk.Label(form, text="Описание:").grid(
            row=1, column=0, sticky="w", padx=(0, 8), pady=(8, 0)
        )
        self.description_var = tk.StringVar()
        ttk.Entry(form, textvariable=self.description_var).grid(
            row=1, column=1, sticky="ew", pady=(8, 0)
        )

        buttons = ttk.Frame(outer)
        buttons.grid(row=2, column=0, sticky="ew")
        ttk.Button(
            buttons, text="Добавить", command=self._add
        ).pack(side="left")
        ttk.Button(
            buttons, text="Сохранить изменения", command=self._update
        ).pack(side="left", padx=(8, 0))
        ttk.Button(
            buttons, text="Удалить", command=self._delete
        ).pack(side="left", padx=(8, 0))
        ttk.Button(buttons, text="Закрыть", command=self._close).pack(
            side="right"
        )

    def _reload(self, select_id: int | None = None) -> None:
        self.tree.delete(*self.tree.get_children())
        for category in self.service.list_categories():
            self.tree.insert(
                "",
                "end",
                iid=str(category.id),
                values=(category.name, category.description),
            )
        if select_id is not None and self.tree.exists(str(select_id)):
            self.tree.selection_set(str(select_id))
            self.tree.see(str(select_id))

    def _on_select(self, _event=None) -> None:
        selection = self.tree.selection()
        if not selection:
            return
        values = self.tree.item(selection[0], "values")
        self.name_var.set(values[0])
        self.description_var.set(values[1] if len(values) > 1 else "")

    def _selected_id(self) -> int | None:
        selection = self.tree.selection()
        return int(selection[0]) if selection else None

    def _notify(self) -> None:
        if self.on_change:
            self.on_change()

    def _add(self) -> None:
        try:
            new_id = self.service.create_category(
                self.name_var.get(), self.description_var.get()
            )
        except (ValidationError, ServiceError) as error:
            messagebox.showwarning("Категория", str(error), parent=self)
            return
        self.name_var.set("")
        self.description_var.set("")
        self._reload(select_id=new_id)
        self._notify()

    def _update(self) -> None:
        category_id = self._selected_id()
        if category_id is None:
            messagebox.showinfo(
                "Категория не выбрана",
                "Выберите категорию в списке.",
                parent=self,
            )
            return
        try:
            self.service.update_category(
                category_id, self.name_var.get(), self.description_var.get()
            )
        except (ValidationError, ServiceError) as error:
            messagebox.showwarning("Категория", str(error), parent=self)
            return
        self._reload(select_id=category_id)
        self._notify()

    def _delete(self) -> None:
        category_id = self._selected_id()
        if category_id is None:
            messagebox.showinfo(
                "Категория не выбрана",
                "Выберите категорию в списке.",
                parent=self,
            )
            return
        name = self.tree.item(str(category_id), "values")[0]
        if not messagebox.askyesno(
            "Удаление категории",
            f"Удалить категорию «{name}»?\n\n"
            "Рецепты этой категории останутся, но станут «Без категории».",
            parent=self,
        ):
            return
        try:
            self.service.delete_category(category_id)
        except ServiceError as error:
            messagebox.showerror("Ошибка", str(error), parent=self)
            return
        self.name_var.set("")
        self.description_var.set("")
        self._reload()
        self._notify()

    def _close(self) -> None:
        self.destroy()

    def _center(self, parent: tk.Misc) -> None:
        self.update_idletasks()
        width = self.winfo_width()
        height = self.winfo_height()
        x = parent.winfo_rootx() + max(0, (parent.winfo_width() - width) // 2)
        y = parent.winfo_rooty() + max(0, (parent.winfo_height() - height) // 2)
        self.geometry(f"+{x}+{y}")


class IngredientDialog(tk.Toplevel):
    def __init__(
        self,
        parent: RecipeApp,
        service: RecipeService,
        on_change: Callable[[], None] | None = None,
    ) -> None:
        super().__init__(parent)
        self.service = service
        self.on_change = on_change
        self.title("Справочник ингредиентов")
        self.transient(parent)
        self.grab_set()
        self.geometry("680x480")
        self.minsize(620, 420)

        self._build()
        self._reload()
        self._center(parent)

    def _build(self) -> None:
        outer = ttk.Frame(self, padding=16)
        outer.pack(fill="both", expand=True)
        outer.columnconfigure(0, weight=1)
        outer.rowconfigure(1, weight=1)

        top = ttk.Labelframe(outer, text=" Список ингредиентов ", padding=8)
        top.grid(row=0, column=0, sticky="nsew", pady=(0, 12))
        top.columnconfigure(0, weight=1)
        top.rowconfigure(0, weight=1)

        self.tree = ttk.Treeview(
            top, columns=("name", "unit"), show="headings", height=9
        )
        self.tree.heading("name", text="Название")
        self.tree.heading("unit", text="Единица измерения")
        self.tree.column("name", width=420, anchor="w")
        self.tree.column("unit", width=180, anchor="center")
        scroll = ttk.Scrollbar(top, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        scroll.grid(row=0, column=1, sticky="ns")
        self.tree.bind("<<TreeviewSelect>>", self._on_select)

        form = ttk.Labelframe(outer, text=" Данные ингредиента ", padding=10)
        form.grid(row=1, column=0, sticky="ew", pady=(0, 12))
        form.columnconfigure(1, weight=1)

        ttk.Label(form, text="Название:").grid(
            row=0, column=0, sticky="w", padx=(0, 8)
        )
        self.name_var = tk.StringVar()
        ttk.Entry(form, textvariable=self.name_var).grid(
            row=0, column=1, sticky="ew"
        )

        ttk.Label(form, text="Ед. изм.:").grid(
            row=1, column=0, sticky="w", padx=(0, 8), pady=(8, 0)
        )
        self.unit_var = tk.StringVar(value="г")
        ttk.Combobox(
            form,
            textvariable=self.unit_var,
            values=UNIT_OPTIONS,
            width=16,
        ).grid(row=1, column=1, sticky="w", pady=(8, 0))

        buttons = ttk.Frame(outer)
        buttons.grid(row=2, column=0, sticky="ew")
        ttk.Button(buttons, text="Добавить", command=self._add).pack(
            side="left"
        )
        ttk.Button(
            buttons, text="Сохранить изменения", command=self._update
        ).pack(side="left", padx=(8, 0))
        ttk.Button(buttons, text="Удалить", command=self._delete).pack(
            side="left", padx=(8, 0)
        )
        ttk.Button(buttons, text="Закрыть", command=self._close).pack(
            side="right"
        )

    def _reload(self, select_id: int | None = None) -> None:
        self.tree.delete(*self.tree.get_children())
        for ingredient in self.service.list_ingredients():
            self.tree.insert(
                "",
                "end",
                iid=str(ingredient.id),
                values=(ingredient.name, ingredient.unit),
            )
        if select_id is not None and self.tree.exists(str(select_id)):
            self.tree.selection_set(str(select_id))
            self.tree.see(str(select_id))

    def _on_select(self, _event=None) -> None:
        selection = self.tree.selection()
        if not selection:
            return
        values = self.tree.item(selection[0], "values")
        self.name_var.set(values[0])
        if len(values) > 1:
            self.unit_var.set(values[1])

    def _selected_id(self) -> int | None:
        selection = self.tree.selection()
        return int(selection[0]) if selection else None

    def _notify(self) -> None:
        if self.on_change:
            self.on_change()

    def _add(self) -> None:
        try:
            new_id = self.service.create_ingredient(
                self.name_var.get(), self.unit_var.get()
            )
        except (ValidationError, ServiceError) as error:
            messagebox.showwarning("Ингредиент", str(error), parent=self)
            return
        self.name_var.set("")
        self.unit_var.set("г")
        self._reload(select_id=new_id)
        self._notify()

    def _update(self) -> None:
        ingredient_id = self._selected_id()
        if ingredient_id is None:
            messagebox.showinfo(
                "Ингредиент не выбран",
                "Выберите ингредиент в списке.",
                parent=self,
            )
            return
        try:
            self.service.update_ingredient(
                ingredient_id, self.name_var.get(), self.unit_var.get()
            )
        except (ValidationError, ServiceError) as error:
            messagebox.showwarning("Ингредиент", str(error), parent=self)
            return
        self._reload(select_id=ingredient_id)
        self._notify()

    def _delete(self) -> None:
        ingredient_id = self._selected_id()
        if ingredient_id is None:
            messagebox.showinfo(
                "Ингредиент не выбран",
                "Выберите ингредиент в списке.",
                parent=self,
            )
            return
        name = self.tree.item(str(ingredient_id), "values")[0]
        if not messagebox.askyesno(
            "Удаление ингредиента",
            f"Удалить ингредиент «{name}»?",
            parent=self,
        ):
            return
        try:
            self.service.delete_ingredient(ingredient_id)
        except ServiceError as error:
            messagebox.showerror("Ошибка", str(error), parent=self)
            return
        self.name_var.set("")
        self.unit_var.set("г")
        self._reload()
        self._notify()

    def _close(self) -> None:
        self.destroy()

    def _center(self, parent: tk.Misc) -> None:
        self.update_idletasks()
        width = self.winfo_width()
        height = self.winfo_height()
        x = parent.winfo_rootx() + max(0, (parent.winfo_width() - width) // 2)
        y = parent.winfo_rooty() + max(0, (parent.winfo_height() - height) // 2)
        self.geometry(f"+{x}+{y}")


__all__ = [
    "RecipeApp",
    "RecipeDialog",
    "CategoryDialog",
    "IngredientDialog",
    "format_amount",
    "normalize_text",
]
