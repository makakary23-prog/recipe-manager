"""Окна программы «Менеджер рецептов» (Tkinter)."""

import tkinter as tk
from tkinter import messagebox, ttk

from config import APP_TITLE
from service import ServiceError
from theme import apply_theme, style_listbox, style_text, style_window
from validators import ValidationError

ALL_CATEGORIES = "Все категории"
NO_CATEGORY = "Без категории"


def show_error(parent, error):
    messagebox.showerror("Ошибка", str(error), parent=parent)


class RecipeApp(tk.Tk):
    """Главное окно: поиск, фильтры, список рецептов и кнопки."""

    def __init__(self, service):
        super().__init__()
        apply_theme(self)
        self.service = service
        self.title(APP_TITLE)
        self.geometry("900x540")
        self.minsize(760, 420)
        self.category_ids = {}

        self.search_var = tk.StringVar()
        self.category_var = tk.StringVar(value=ALL_CATEGORIES)
        self.product_var = tk.StringVar()
        self.sort_var = tk.StringVar(value=self.service.sort_options()[0])

        self._build_filters()
        self._build_table()
        self._build_buttons()
        self.bind("<Return>", lambda event: self.refresh_recipes())
        self.refresh_categories()
        self.refresh_recipes()

    def _build_filters(self):
        frame = ttk.LabelFrame(self, text="Поиск и фильтры", padding=8)
        frame.pack(fill="x", padx=10, pady=(10, 5))

        ttk.Label(frame, text="Поиск:").grid(row=0, column=0, sticky="w")
        ttk.Entry(frame, textvariable=self.search_var, width=26).grid(
            row=0, column=1, padx=5
        )

        ttk.Label(frame, text="Категория:").grid(row=0, column=2, sticky="w")
        self.category_box = ttk.Combobox(
            frame, textvariable=self.category_var, state="readonly", width=20
        )
        self.category_box.grid(row=0, column=3, padx=5)

        ttk.Label(frame, text="Продукт:").grid(
            row=1, column=0, sticky="w", pady=(6, 0)
        )
        ttk.Entry(frame, textvariable=self.product_var, width=26).grid(
            row=1, column=1, padx=5, pady=(6, 0)
        )

        ttk.Label(frame, text="Сортировка:").grid(
            row=1, column=2, sticky="w", pady=(6, 0)
        )
        ttk.Combobox(
            frame,
            textvariable=self.sort_var,
            values=self.service.sort_options(),
            state="readonly",
            width=20,
        ).grid(row=1, column=3, padx=5, pady=(6, 0))

        ttk.Button(
            frame, text="Найти", command=self.refresh_recipes,
            style="Accent.TButton",
        ).grid(row=0, column=4, padx=5)
        ttk.Button(frame, text="Сбросить", command=self.reset_filters).grid(
            row=1, column=4, padx=5, pady=(6, 0)
        )

    def _build_table(self):
        frame = ttk.Frame(self, padding=(10, 0))
        frame.pack(fill="both", expand=True)

        columns = ("title", "category", "servings", "time")
        self.table = ttk.Treeview(
            frame, columns=columns, show="headings", selectmode="browse"
        )
        headings = (
            ("title", "Название", 300),
            ("category", "Категория", 180),
            ("servings", "Порции", 80),
            ("time", "Время, мин", 100),
        )
        for column, text, width in headings:
            self.table.heading(column, text=text)
            self.table.column(column, width=width, anchor="w")

        scrollbar = ttk.Scrollbar(
            frame, orient="vertical", command=self.table.yview
        )
        self.table.configure(yscrollcommand=scrollbar.set)
        self.table.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        self.table.bind("<Double-1>", lambda event: self.edit_recipe())

    def _build_buttons(self):
        frame = ttk.Frame(self, padding=10)
        frame.pack(fill="x")

        ttk.Button(
            frame, text="Добавить рецепт", command=self.add_recipe,
            style="Accent.TButton",
        ).pack(side="left")
        ttk.Button(frame, text="Изменить", command=self.edit_recipe).pack(
            side="left", padx=5
        )
        ttk.Button(frame, text="Удалить", command=self.delete_recipe).pack(
            side="left"
        )
        ttk.Button(
            frame, text="Категории", command=self.open_categories
        ).pack(side="right")

    def refresh_categories(self):
        try:
            categories = self.service.list_categories()
        except ServiceError as error:
            show_error(self, error)
            return
        self.category_ids = {item.name: item.id for item in categories}
        values = [ALL_CATEGORIES] + list(self.category_ids)
        self.category_box["values"] = values
        if self.category_var.get() not in values:
            self.category_var.set(ALL_CATEGORIES)

    def refresh_recipes(self):
        category_id = self.category_ids.get(self.category_var.get())
        try:
            rows = self.service.list_recipes(
                search=self.search_var.get(),
                category_id=category_id,
                product=self.product_var.get(),
                sort_label=self.sort_var.get(),
            )
        except ServiceError as error:
            show_error(self, error)
            return
        self.table.delete(*self.table.get_children())
        for row in rows:
            self.table.insert(
                "",
                "end",
                iid=str(row["id"]),
                values=(
                    row["title"],
                    row["category_name"],
                    row["servings"],
                    row["cooking_time"],
                ),
            )

    def reset_filters(self):
        self.search_var.set("")
        self.product_var.set("")
        self.category_var.set(ALL_CATEGORIES)
        self.sort_var.set(self.service.sort_options()[0])
        self.refresh_recipes()

    def selected_recipe_id(self):
        selection = self.table.selection()
        if not selection:
            messagebox.showinfo(
                "Нет выбора", "Сначала выберите рецепт в списке.", parent=self
            )
            return None
        return int(selection[0])

    def add_recipe(self):
        RecipeForm(self, self.service, on_saved=self.refresh_recipes)

    def edit_recipe(self):
        recipe_id = self.selected_recipe_id()
        if recipe_id is None:
            return
        try:
            recipe = self.service.get_recipe(recipe_id)
        except ServiceError as error:
            show_error(self, error)
            return
        RecipeForm(self, self.service, recipe, on_saved=self.refresh_recipes)

    def delete_recipe(self):
        recipe_id = self.selected_recipe_id()
        if recipe_id is None:
            return
        question = "Удалить рецепт вместе с его составом?"
        if not messagebox.askyesno("Удаление", question, parent=self):
            return
        try:
            self.service.delete_recipe(recipe_id)
        except ServiceError as error:
            show_error(self, error)
            return
        self.refresh_recipes()

    def open_categories(self):
        CategoryWindow(self, self.service, on_changed=self.refresh_all)

    def refresh_all(self):
        self.refresh_categories()
        self.refresh_recipes()


class RecipeForm(tk.Toplevel):
    """Окно добавления и изменения рецепта."""

    def __init__(self, parent, service, recipe=None, on_saved=None):
        super().__init__(parent)
        self.service = service
        self.recipe = recipe
        self.on_saved = on_saved
        self.category_ids = {}
        self.title("Новый рецепт" if recipe is None else "Изменение рецепта")
        self.transient(parent)
        style_window(self)

        self.title_var = tk.StringVar()
        self.category_var = tk.StringVar(value=NO_CATEGORY)
        self.servings_var = tk.StringVar(value="2")
        self.time_var = tk.StringVar(value="30")

        self._build_fields()
        self._fill_fields()

    def _build_fields(self):
        frame = ttk.Frame(self, padding=12)
        frame.pack(fill="both", expand=True)

        ttk.Label(frame, text="Название:").grid(row=0, column=0, sticky="w")
        ttk.Entry(frame, textvariable=self.title_var, width=60).grid(
            row=0, column=1, columnspan=3, sticky="we", pady=2
        )

        ttk.Label(frame, text="Категория:").grid(row=1, column=0, sticky="w")
        self.category_box = ttk.Combobox(
            frame, textvariable=self.category_var, state="readonly", width=30
        )
        self.category_box.grid(row=1, column=1, sticky="w", pady=2)

        ttk.Label(frame, text="Порции:").grid(row=2, column=0, sticky="w")
        ttk.Entry(frame, textvariable=self.servings_var, width=10).grid(
            row=2, column=1, sticky="w", pady=2
        )

        ttk.Label(frame, text="Время, мин:").grid(row=3, column=0, sticky="w")
        ttk.Entry(frame, textvariable=self.time_var, width=10).grid(
            row=3, column=1, sticky="w", pady=2
        )

        ttk.Label(frame, text="Описание:").grid(
            row=4, column=0, sticky="nw", pady=2
        )
        self.description_text = tk.Text(frame, height=5, width=60, wrap="word")
        style_text(self.description_text)
        self.description_text.grid(row=4, column=1, columnspan=3, pady=2)

        ttk.Label(frame, text="Ингредиенты:").grid(
            row=5, column=0, sticky="nw", pady=2
        )
        self.ingredients_text = tk.Text(frame, height=7, width=60, wrap="word")
        style_text(self.ingredients_text)
        self.ingredients_text.grid(row=5, column=1, columnspan=3, pady=2)

        hint = (
            "Каждый ингредиент с новой строки:\n"
            "название; количество; единица (например: Мука; 200; г)"
        )
        ttk.Label(frame, text=hint, style="Muted.TLabel").grid(
            row=6, column=1, columnspan=3, sticky="w"
        )

        buttons = ttk.Frame(frame)
        buttons.grid(row=7, column=1, columnspan=3, sticky="e", pady=(10, 0))
        ttk.Button(
            buttons, text="Сохранить", command=self.save_form,
            style="Accent.TButton",
        ).pack(
            side="left"
        )
        ttk.Button(buttons, text="Отмена", command=self.destroy).pack(
            side="left", padx=5
        )

    def _fill_fields(self):
        try:
            categories = self.service.list_categories()
        except ServiceError as error:
            show_error(self, error)
            self.destroy()
            return
        self.category_ids = {item.name: item.id for item in categories}
        self.category_box["values"] = [NO_CATEGORY] + list(self.category_ids)

        if self.recipe is None:
            return
        self.title_var.set(self.recipe.title)
        self.category_var.set(self.recipe.category_name or NO_CATEGORY)
        self.servings_var.set(str(self.recipe.servings))
        self.time_var.set(str(self.recipe.cooking_time))
        self.description_text.insert("1.0", self.recipe.description)
        lines = [
            f"{item.name}; {item.amount:g}; {item.unit}"
            for item in self.recipe.ingredients
        ]
        self.ingredients_text.insert("1.0", "\n".join(lines))

    def save_form(self):
        try:
            self.service.save_recipe(
                title=self.title_var.get(),
                description=self.description_text.get("1.0", "end"),
                category_id=self.category_ids.get(self.category_var.get()),
                servings=self.servings_var.get(),
                cooking_time=self.time_var.get(),
                ingredients_text=self.ingredients_text.get("1.0", "end"),
                recipe_id=self.recipe.id if self.recipe else None,
            )
        except (ValidationError, ServiceError) as error:
            messagebox.showerror("Проверьте данные", str(error), parent=self)
            return
        if self.on_saved:
            self.on_saved()
        self.destroy()


class CategoryWindow(tk.Toplevel):
    """Окно категорий: добавление, изменение и удаление."""

    def __init__(self, parent, service, on_changed):
        super().__init__(parent)
        self.title("Категории")
        self.transient(parent)
        style_window(self)
        self.service = service
        self.on_changed = on_changed
        self.categories = []
        self.selected_id = None
        self.name_var = tk.StringVar()
        self.description_var = tk.StringVar()

        self.listbox = tk.Listbox(
            self, width=36, height=12, exportselection=False
        )
        style_listbox(self.listbox)
        self.listbox.grid(row=0, column=0, rowspan=3, padx=10, pady=10)
        self.listbox.bind("<<ListboxSelect>>", self.on_select)

        ttk.Label(self, text="Название:").grid(row=0, column=1, sticky="w")
        ttk.Entry(self, textvariable=self.name_var, width=32).grid(
            row=0, column=2, padx=10
        )
        ttk.Label(self, text="Описание:").grid(row=1, column=1, sticky="w")
        ttk.Entry(self, textvariable=self.description_var, width=32).grid(
            row=1, column=2, padx=10
        )

        buttons = ttk.Frame(self)
        buttons.grid(row=2, column=1, columnspan=2, sticky="w", padx=10)
        ttk.Button(
            buttons, text="Добавить", command=self.add_category,
            style="Accent.TButton",
        ).pack(side="left")
        ttk.Button(
            buttons, text="Сохранить", command=self.save_category_changes
        ).pack(side="left", padx=5)
        ttk.Button(
            buttons, text="Удалить", command=self.delete_category
        ).pack(side="left")
        ttk.Button(buttons, text="Очистить", command=self.clear_fields).pack(
            side="left", padx=5
        )

        self.load_list()

    def load_list(self):
        try:
            self.categories = self.service.list_categories()
        except ServiceError as error:
            show_error(self, error)
            return
        self.listbox.delete(0, "end")
        for category in self.categories:
            self.listbox.insert("end", category.name)

    def on_select(self, event):
        selection = self.listbox.curselection()
        if not selection:
            return
        category = self.categories[selection[0]]
        self.selected_id = category.id
        self.name_var.set(category.name)
        self.description_var.set(category.description)

    def clear_fields(self):
        self.selected_id = None
        self.name_var.set("")
        self.description_var.set("")
        self.listbox.selection_clear(0, "end")

    def add_category(self):
        self._apply(
            lambda: self.service.save_category(
                self.name_var.get(), self.description_var.get()
            )
        )

    def save_category_changes(self):
        if self.selected_id is None:
            messagebox.showinfo(
                "Нет выбора", "Выберите категорию в списке.", parent=self
            )
            return
        self._apply(
            lambda: self.service.save_category(
                self.name_var.get(),
                self.description_var.get(),
                self.selected_id,
            )
        )

    def delete_category(self):
        if self.selected_id is None:
            messagebox.showinfo(
                "Нет выбора", "Выберите категорию в списке.", parent=self
            )
            return
        question = "Удалить категорию? У рецептов она станет «Без категории»."
        if not messagebox.askyesno("Удаление", question, parent=self):
            return
        self._apply(lambda: self.service.delete_category(self.selected_id))

    def _apply(self, action):
        try:
            action()
        except (ValidationError, ServiceError) as error:
            messagebox.showerror("Ошибка", str(error), parent=self)
            return
        self.clear_fields()
        self.load_list()
        self.on_changed()
