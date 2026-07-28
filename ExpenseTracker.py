import tkinter as tk
from tkinter import messagebox
import json
import os
from datetime import datetime, date, timedelta
import calendar

APP_TITLE = "Student Budget Tracker"
USER_FILE = "users.json"

APP_BG = "#eef3f8"
CARD_BG = "#ffffff"
TEXT = "#1f2937"
MUTED = "#64748b"
PRIMARY = "#2563eb"
PRIMARY_DARK = "#1d4ed8"
SUCCESS = "#15803d"
WARNING = "#b45309"
DANGER = "#b91c1c"
BORDER = "#d8e1ea"
DISABLED_BG = "#cbd5e1"
DISABLED_FG = "#f8fafc"

CATEGORIES = ["Food", "Travel", "Entertainment", "Friends", "Miscellaneous"]
MONTH_NAMES = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December"
]


def format_money(value):
    return f"Rs. {value:.2f}"


class BudgetTrackerApp:
    def __init__(self, root):
        self.root = root
        self.root.title(APP_TITLE)
        self.root.geometry("1200x750")
        self.root.configure(bg=APP_BG)
        self.root.minsize(1000, 650)

        self.current_user = None
        self.user_data = {}
        self.transactions = []
        self.periods = []
        self.budget_configured = False
        self.selected_transaction_index = None
        self.editing_transaction_id = None

        # menu / picker state
        self.menu_popup = None
        self.menu_click_processed = False
        self.date_picker_window = None
        self.active_date_target = None

        # UI state
        self.graph_button = None
        self.add_expense_button = None
        self.allowed_range_var = tk.StringVar(value="Allowed expense dates: Setup required")
        self.completion_note_var = tk.StringVar(value="")

        # text variables
        self.login_message_var = tk.StringVar(value="")
        self.start_date_var = tk.StringVar(value="")
        self.end_date_var = tk.StringVar(value="")
        self.budget_cycle_var = tk.StringVar(value="Monthly")
        self.base_budget_var = tk.StringVar(value="")
        self.flexible_var = tk.StringVar(value="No")
        self.flex_percent_var = tk.StringVar(value="")
        self.category_var = tk.StringVar(value=CATEGORIES[0])
        self.item_var = tk.StringVar(value="")
        self.amount_var = tk.StringVar(value="")
        self.date_var = tk.StringVar(value="")
        self.total_spent_var = tk.StringVar(value=format_money(0))
        self.remaining_var = tk.StringVar(value=format_money(0))
        self.status_var = tk.StringVar(value="Setup required")
        self.current_period_var = tk.StringVar(value="No active period")
        self.top_category_var = tk.StringVar(value="-")
        self.last_five_var = tk.StringVar(value="No transactions yet")
        self.setup_message_var = tk.StringVar(value="Select duration and budget settings to begin.")
        self.entry_message_var = tk.StringVar(value="")

        # some UI refs we set later
        self.login_username_entry = None
        self.login_password_entry = None
        self.flex_entry = None
        self.transaction_listbox = None
        self.history_canvas = None
        self.setup_message_label = None
        self.entry_message_label = None
        self.login_message_label = None

        self.build_login_screen()

    # ---------- utilities ----------

    def clear_root(self):
        for widget in self.root.winfo_children():
            widget.destroy()

    def make_card(self, parent, **kwargs):
        return tk.Frame(parent, bg=CARD_BG, highlightbackground=BORDER, highlightthickness=1, **kwargs)

    def make_button(self, parent, text, command, bg=PRIMARY, fg="white", width=None):
        btn = tk.Label(
            parent,
            text=text,
            bg=bg,
            fg=fg,
            font=("Helvetica", 12, "bold"),
            padx=16,
            pady=8,
            cursor="hand2"
        )
        btn.base_bg = bg
        btn.base_fg = fg
        btn.enabled = True
        if width:
            btn.config(width=width)

        def on_click(_event):
            if btn.enabled:
                command()

        btn.bind("<Button-1>", on_click)
        btn.bind(
            "<Enter>",
            lambda e: btn.config(
                bg=PRIMARY_DARK if btn.enabled and bg == PRIMARY else btn.cget("bg")
            ),
        )
        btn.bind(
            "<Leave>",
            lambda e: btn.config(bg=btn.base_bg if btn.enabled else DISABLED_BG),
        )
        return btn

    def set_button_state(self, button, enabled=True):
        if not button:
            return
        button.enabled = enabled
        if enabled:
            button.config(bg=button.base_bg, fg=button.base_fg, cursor="hand2")
        else:
            button.config(bg=DISABLED_BG, fg=DISABLED_FG, cursor="arrow")

    def set_message(self, var, text, color):
        var.set(text)
        if var == self.setup_message_var and self.setup_message_label:
            self.setup_message_label.config(fg=color)
        if var == self.entry_message_var and self.entry_message_label:
            self.entry_message_label.config(fg=color)
        if var == self.login_message_var and self.login_message_label:
            self.login_message_label.config(fg=color)

    def ensure_user_file(self):
        if not os.path.exists(USER_FILE):
            with open(USER_FILE, "w", encoding="utf-8") as file:
                json.dump({}, file, indent=4)

    def load_users(self):
        self.ensure_user_file()
        with open(USER_FILE, "r", encoding="utf-8") as file:
            return json.load(file)

    def save_users(self, users):
        with open(USER_FILE, "w", encoding="utf-8") as file:
            json.dump(users, file, indent=4)

    # ---------- login / register ----------

    def build_login_screen(self):
        self.clear_root()
        self.root.geometry("800x560")
        self.root.configure(bg=APP_BG)

        outer = tk.Frame(self.root, bg=APP_BG)
        outer.pack(fill="both", expand=True, padx=60, pady=50)

        card = self.make_card(outer, padx=36, pady=30)
        card.pack(expand=True)

        tk.Label(card, text="Student Budget Tracker", font=("Helvetica", 22, "bold"), bg=CARD_BG, fg=TEXT).pack(pady=(0, 10))
        tk.Label(card, text="Plan budgets, track spending, and stay within your limits.", font=("Helvetica", 11), bg=CARD_BG, fg=MUTED).pack(pady=(0, 24))

        form = tk.Frame(card, bg=CARD_BG)
        form.pack()

        tk.Label(form, text="Username", font=("Helvetica", 11), bg=CARD_BG, fg=MUTED).grid(row=0, column=0, sticky="e", padx=(0, 16), pady=10)
        self.login_username_entry = tk.Entry(form, font=("Helvetica", 11), width=26, relief="solid", bd=1)
        self.login_username_entry.grid(row=0, column=1, pady=10, ipady=5)

        tk.Label(form, text="Password", font=("Helvetica", 11), bg=CARD_BG, fg=MUTED).grid(row=1, column=0, sticky="e", padx=(0, 16), pady=10)
        self.login_password_entry = tk.Entry(form, font=("Helvetica", 11), width=26, relief="solid", bd=1, show="*")
        self.login_password_entry.grid(row=1, column=1, pady=10, ipady=5)

        self.login_message_label = tk.Label(card, textvariable=self.login_message_var, font=("Helvetica", 9), bg=CARD_BG, fg=DANGER)
        self.login_message_label.pack(pady=(12, 8))

        btn_row = tk.Frame(card, bg=CARD_BG)
        btn_row.pack(pady=(6, 0))
        self.make_button(btn_row, "Login", self.login_user).grid(row=0, column=0, padx=6)
        self.make_button(btn_row, "Register", self.open_register_window, bg="#0f766e").grid(row=0, column=1, padx=6)

        tk.Label(
            card,
            text="Use Register once, then log in with the same username and password.",
            font=("Helvetica", 9),
            bg=CARD_BG,
            fg=MUTED,
        ).pack(pady=(16, 0))

        self.root.bind("<Return>", lambda e: self.login_user())

    def open_register_window(self):
        register_window = tk.Toplevel(self.root)
        register_window.title("Register")
        register_window.configure(bg=APP_BG)
        register_window.resizable(False, False)
        register_window.transient(self.root)

        card = self.make_card(register_window, padx=30, pady=22)
        card.pack(fill="both", expand=True, padx=28, pady=28)

        tk.Label(card, text="Create Account", font=("Helvetica", 18, "bold"), bg=CARD_BG, fg=TEXT).pack(pady=(0, 18))

        form = tk.Frame(card, bg=CARD_BG)
        form.pack()

        tk.Label(form, text="Username", font=("Helvetica", 11), bg=CARD_BG, fg=MUTED).grid(row=0, column=0, sticky="e", padx=(0, 16), pady=8)
        reg_user = tk.Entry(form, font=("Helvetica", 11), width=24, relief="solid", bd=1)
        reg_user.grid(row=0, column=1, pady=8, ipady=4)

        tk.Label(form, text="Password", font=("Helvetica", 11), bg=CARD_BG, fg=MUTED).grid(row=1, column=0, sticky="e", padx=(0, 16), pady=8)
        reg_pass = tk.Entry(form, font=("Helvetica", 11), width=24, relief="solid", bd=1, show="*")
        reg_pass.grid(row=1, column=1, pady=8, ipady=4)

        tk.Label(form, text="Confirm Password", font=("Helvetica", 11), bg=CARD_BG, fg=MUTED).grid(row=2, column=0, sticky="e", padx=(0, 16), pady=8)
        reg_confirm = tk.Entry(form, font=("Helvetica", 11), width=24, relief="solid", bd=1, show="*")
        reg_confirm.grid(row=2, column=1, pady=8, ipady=4)

        reg_message = tk.StringVar(value="")
        reg_label = tk.Label(card, textvariable=reg_message, font=("Helvetica", 9), bg=CARD_BG, fg=DANGER)
        reg_label.pack(pady=(14, 8))

        def register_action():
            username = reg_user.get().strip()
            password = reg_pass.get().strip()
            confirm = reg_confirm.get().strip()

            if not username or not password or not confirm:
                reg_message.set("Please fill all fields")
                reg_label.config(fg=DANGER)
                return
            if password != confirm:
                reg_message.set("Passwords do not match")
                reg_label.config(fg=DANGER)
                return

            users = self.load_users()
            if username in users:
                reg_message.set("Username already exists")
                reg_label.config(fg=DANGER)
                return

            users[username] = {
                "password": password,
                "profile": {
                    "transactions": [],
                    "budget_setup": {}
                }
            }
            self.save_users(users)
            reg_message.set("Registration successful")
            reg_label.config(fg=SUCCESS)
            messagebox.showinfo("Success", "Account created successfully")
            register_window.destroy()

        self.make_button(card, "Register", register_action, bg="#0f766e").pack(pady=(14, 0))
        register_window.bind("<Return>", lambda e: register_action())

        register_window.update_idletasks()
        w = register_window.winfo_width()
        h = register_window.winfo_height()
        x = self.root.winfo_rootx() + (self.root.winfo_width() - w) // 2
        y = self.root.winfo_rooty() + (self.root.winfo_height() - h) // 2
        register_window.geometry(f"{w}x{h}+{x}+{y}")

    def login_user(self):
        username = self.login_username_entry.get().strip()
        password = self.login_password_entry.get().strip()

        if not username or not password:
            self.set_message(self.login_message_var, "Please enter username and password", DANGER)
            return

        users = self.load_users()
        if username in users and users[username]["password"] == password:
            self.current_user = username
            self.user_data = users[username].get("profile", {"transactions": [], "budget_setup": {}})
            self.transactions = self.user_data.get("transactions", [])
            self.set_message(self.login_message_var, "Login successful", SUCCESS)
            self.build_main_app()
        else:
            self.set_message(self.login_message_var, "Invalid username or password", DANGER)

    def save_current_user_profile(self):
        if not self.current_user:
            return
        users = self.load_users()
        if self.current_user in users:
            users[self.current_user]["profile"] = {
                "transactions": self.transactions,
                "budget_setup": {
                    "start_date": self.start_date_var.get(),
                    "end_date": self.end_date_var.get(),
                    "budget_cycle": self.budget_cycle_var.get(),
                    "base_budget": self.base_budget_var.get(),
                    "flexible": self.flexible_var.get(),
                    "flex_percent": self.flex_percent_var.get(),
                    "periods": self.periods,
                }
            }
            self.save_users(users)

    # ---------- main layout ----------

    def build_main_app(self):
        self.clear_root()
        self.root.geometry("1240x770")
        self.root.configure(bg=APP_BG)

        wrapper = tk.Frame(self.root, bg=APP_BG)
        wrapper.pack(fill="both", expand=True, padx=20, pady=16)

        topbar = tk.Frame(wrapper, bg=APP_BG)
        topbar.pack(fill="x", pady=(0, 12))

        left = tk.Frame(topbar, bg=APP_BG)
        left.pack(side="left")
        tk.Label(left, text="Student Budget Tracker", font=("Helvetica", 22, "bold"), bg=APP_BG, fg=TEXT).pack(anchor="w")
        tk.Label(left, text=f"Welcome, {self.current_user}", font=("Helvetica", 10), bg=APP_BG, fg=MUTED).pack(anchor="w", pady=(4, 0))

        right = tk.Frame(topbar, bg=APP_BG)
        right.pack(side="right")
        more_btn = tk.Label(right, text="...", font=("Helvetica", 18, "bold"), bg=APP_BG, fg=TEXT, cursor="hand2")
        more_btn.pack(anchor="e")
        more_btn.bind("<Button-1>", self.toggle_more_menu)

        content = tk.Frame(wrapper, bg=APP_BG)
        content.pack(fill="both", expand=True)

        left_panel = tk.Frame(content, bg=APP_BG)
        left_panel.pack(side="left", fill="y")

        center_panel = tk.Frame(content, bg=APP_BG)
        center_panel.pack(side="left", fill="both", expand=True, padx=14)

        right_panel = tk.Frame(content, bg=APP_BG)
        right_panel.pack(side="right", fill="y")

        self.build_setup_panel(left_panel)
        self.build_summary_panel(right_panel)
        self.build_transaction_panel(center_panel)
        self.load_saved_setup()
        self.refresh_dashboard()

    # ---------- setup panel ----------

    def build_setup_panel(self, parent):
        card = self.make_card(parent, padx=18, pady=18)
        card.pack(fill="y")

        tk.Label(card, text="Budget Setup", font=("Helvetica", 16, "bold"), bg=CARD_BG, fg=TEXT).pack(anchor="w")
        tk.Label(card, text="Choose duration, budget, and flexibility rules.", font=("Helvetica", 9), bg=CARD_BG, fg=MUTED).pack(anchor="w", pady=(4, 14))

        self.build_field_with_button(card, "Start Date", self.start_date_var, lambda: self.open_date_picker("start"))
        self.build_field_with_button(card, "End Date", self.end_date_var, lambda: self.open_date_picker("end"))
        self.build_option_menu(card, "Tracking Type", self.budget_cycle_var, ["Monthly", "Weekly"])
        self.build_entry_field(card, "Default Budget", self.base_budget_var)
        self.build_option_menu(card, "Flexible Budget", self.flexible_var, ["No", "Yes"], command=self.on_flexible_change)

        self.flex_field_container = tk.Frame(card, bg=CARD_BG)
        tk.Label(self.flex_field_container, text="Max Increase %", font=("Helvetica", 10), bg=CARD_BG, fg=MUTED).pack(anchor="w")
        self.flex_entry = tk.Entry(self.flex_field_container, textvariable=self.flex_percent_var, font=("Helvetica", 10), relief="solid", bd=1)
        self.flex_entry.pack(fill="x", pady=(6, 0), ipady=4)

        self.setup_message_label = tk.Label(
            card,
            textvariable=self.setup_message_var,
            font=("Helvetica", 9),
            bg=CARD_BG,
            fg=MUTED,
            justify="left",
            wraplength=230,
        )
        self.setup_message_label.pack(anchor="w", pady=(12, 10))
        self.make_button(card, "Apply Setup", self.apply_budget_setup).pack(fill="x")

        close_card = tk.Frame(card, bg="#f8fafc", highlightbackground=BORDER, highlightthickness=1, padx=12, pady=10)
        close_card.pack(fill="x", pady=(12, 0))
        tk.Label(close_card, text="Period Controls", font=("Helvetica", 10, "bold"), bg="#f8fafc", fg=TEXT).pack(anchor="w")
        tk.Label(
            close_card,
            text="Close the current active period so no more expenses can be added to it.",
            font=("Helvetica", 9),
            bg="#f8fafc",
            fg=MUTED,
            justify="left",
            wraplength=225,
        ).pack(anchor="w", pady=(4, 8))
        self.make_button(close_card, "Close Current Period", self.close_current_period, bg="#7c3aed").pack(fill="x")
        tk.Label(
            close_card,
            textvariable=self.completion_note_var,
            font=("Helvetica", 9),
            bg="#f8fafc",
            fg=WARNING,
            justify="left",
            wraplength=225,
        ).pack(anchor="w", pady=(8, 0))

        self.on_flexible_change()

    # ---------- transaction panel ----------

    def build_transaction_panel(self, parent):
        card = self.make_card(parent, padx=20, pady=18)
        card.pack(fill="both", expand=True)

        tk.Label(card, text="Spending Table", font=("Helvetica", 16, "bold"), bg=CARD_BG, fg=TEXT).pack(anchor="w")
        tk.Label(card, text="Add, edit, or delete expense records.", font=("Helvetica", 9), bg=CARD_BG, fg=MUTED).pack(anchor="w", pady=(4, 10))
        tk.Label(
            card,
            textvariable=self.allowed_range_var,
            font=("Helvetica", 9, "bold"),
            bg=CARD_BG,
            fg=PRIMARY,
            justify="left",
        ).pack(anchor="w", pady=(0, 10))

        form = tk.Frame(card, bg=CARD_BG)
        form.pack(fill="x")

        labels = [("Category", 0, 0), ("Spent On", 0, 2), ("Amount", 1, 0), ("Date", 1, 2)]
        for text, r, c in labels:
            tk.Label(form, text=text, font=("Helvetica", 10), bg=CARD_BG, fg=MUTED).grid(row=r, column=c, sticky="w", padx=(0, 8), pady=(0, 4))

        category_menu = tk.OptionMenu(form, self.category_var, *CATEGORIES)
        self.style_option_menu(category_menu)
        category_menu.grid(row=0, column=1, sticky="ew", padx=(0, 18), pady=(0, 10))

        tk.Entry(form, textvariable=self.item_var, font=("Helvetica", 10), relief="solid", bd=1).grid(row=0, column=3, sticky="ew", pady=(0, 10), ipady=4)
        tk.Entry(form, textvariable=self.amount_var, font=("Helvetica", 10), relief="solid", bd=1).grid(row=1, column=1, sticky="ew", padx=(0, 18), ipady=4)

        date_row = tk.Frame(form, bg=CARD_BG)
        date_row.grid(row=1, column=3, sticky="ew")
        tk.Entry(date_row, textvariable=self.date_var, font=("Helvetica", 10), relief="solid", bd=1).pack(side="left", fill="x", expand=True, ipady=4)
        pick_btn = tk.Label(date_row, text="Pick", bg="#e2e8f0", fg=TEXT, font=("Helvetica", 9, "bold"), padx=8, pady=6, cursor="hand2")
        pick_btn.pack(side="left", padx=(6, 0))
        pick_btn.bind("<Button-1>", lambda e: self.open_date_picker("expense"))

        form.grid_columnconfigure(1, weight=1)
        form.grid_columnconfigure(3, weight=1)

        btn_row = tk.Frame(card, bg=CARD_BG)
        btn_row.pack(fill="x", pady=(14, 8))
        self.add_expense_button = self.make_button(btn_row, "Add Expense", self.add_or_update_transaction)
        self.add_expense_button.pack(side="left")
        self.make_button(btn_row, "Clear Form", self.clear_transaction_form, bg="#475569").pack(side="left", padx=8)

        self.entry_message_label = tk.Label(
            card,
            textvariable=self.entry_message_var,
            font=("Helvetica", 9),
            bg=CARD_BG,
            fg=MUTED,
            justify="left",
            wraplength=700,
        )
        self.entry_message_label.pack(anchor="w", pady=(0, 8))

        list_wrap = tk.Frame(card, bg=CARD_BG)
        list_wrap.pack(fill="both", expand=True)

        header = tk.Frame(list_wrap, bg="#e8eef6")
        header.pack(fill="x")
        cols = ["Date", "Category", "Spent On", "Amount"]
        widths = [16, 16, 30, 14]
        for col, w in zip(cols, widths):
            tk.Label(header, text=col, width=w, anchor="w", font=("Helvetica", 9, "bold"), bg="#e8eef6", fg=TEXT, padx=4, pady=6).pack(side="left")

        body = tk.Frame(list_wrap, bg=CARD_BG)
        body.pack(fill="both", expand=True)
        scrollbar = tk.Scrollbar(body)
        scrollbar.pack(side="right", fill="y")

        self.transaction_listbox = tk.Listbox(
            body,
            font=("Courier", 10),
            bg="white",
            fg=TEXT,
            selectbackground="#dbeafe",
            activestyle="none",
            relief="solid",
            bd=1,
            yscrollcommand=scrollbar.set,
        )
        self.transaction_listbox.pack(fill="both", expand=True)
        scrollbar.config(command=self.transaction_listbox.yview)
        self.transaction_listbox.bind("<<ListboxSelect>>", self.on_transaction_select)

        action_row = tk.Frame(card, bg=CARD_BG)
        action_row.pack(fill="x", pady=(10, 0))
        self.make_button(action_row, "Edit Selected", self.edit_selected_transaction, bg="#7c3aed").pack(side="left")
        self.make_button(action_row, "Delete Selected", self.delete_selected_transaction, bg="#dc2626").pack(side="left", padx=8)

    # ---------- summary panel ----------

    def build_summary_panel(self, parent):
        summary_frame = tk.Frame(parent, bg=APP_BG)
        summary_frame.pack(fill="y")

        card = self.make_card(summary_frame, padx=16, pady=16)
        card.pack(fill="x")
        tk.Label(card, text="Summary Dashboard", font=("Helvetica", 16, "bold"), bg=CARD_BG, fg=TEXT).pack(anchor="w")
        tk.Label(
            card,
            textvariable=self.current_period_var,
            font=("Helvetica", 10),
            bg=CARD_BG,
            fg=MUTED,
            wraplength=240,
            justify="left",
        ).pack(anchor="w", pady=(4, 14))

        self.make_stat_card(card, "Total Spent", self.total_spent_var, "#eff6ff", PRIMARY).pack(fill="x", pady=(0, 8))
        self.make_stat_card(card, "Remaining Budget", self.remaining_var, "#f0fdf4", SUCCESS).pack(fill="x", pady=(0, 8))
        self.make_stat_card(card, "Status", self.status_var, "#fff7ed", WARNING).pack(fill="x", pady=(0, 8))
        self.make_stat_card(card, "Top Category", self.top_category_var, "#f8fafc", TEXT).pack(fill="x", pady=(0, 8))

        self.graph_button = self.make_button(card, "View Usage Graph", self.open_history_window, bg="#0f766e")
        self.graph_button.pack(fill="x", pady=(2, 0))

        recent = self.make_card(summary_frame, padx=16, pady=16)
        recent.pack(fill="x", pady=(14, 0))
        tk.Label(recent, text="Recent 5 Expenses", font=("Helvetica", 14, "bold"), bg=CARD_BG, fg=TEXT).pack(anchor="w")
        tk.Label(
            recent,
            textvariable=self.last_five_var,
            font=("Helvetica", 9),
            bg=CARD_BG,
            fg=MUTED,
            justify="left",
            wraplength=230,
        ).pack(anchor="w", pady=(8, 0))

    def make_stat_card(self, parent, title, value_var, bg, accent):
        frame = tk.Frame(parent, bg=bg, padx=12, pady=10, highlightbackground=BORDER, highlightthickness=1)
        tk.Label(frame, text=title, font=("Helvetica", 9, "bold"), bg=bg, fg=MUTED).pack(anchor="w")
        tk.Label(frame, textvariable=value_var, font=("Helvetica", 16, "bold"), bg=bg, fg=accent).pack(anchor="w", pady=(4, 0))
        return frame

    # ---------- helpers ----------

    def build_field_with_button(self, parent, label, var, command):
        wrap = tk.Frame(parent, bg=CARD_BG)
        wrap.pack(fill="x", pady=(0, 10))
        tk.Label(wrap, text=label, font=("Helvetica", 10), bg=CARD_BG, fg=MUTED).pack(anchor="w")
        row = tk.Frame(wrap, bg=CARD_BG)
        row.pack(fill="x", pady=(4, 0))
        tk.Entry(row, textvariable=var, font=("Helvetica", 10), relief="solid", bd=1).pack(side="left", fill="x", expand=True, ipady=4)
        btn = tk.Label(row, text="Pick", bg="#e2e8f0", fg=TEXT, font=("Helvetica", 9, "bold"), padx=8, pady=6, cursor="hand2")
        btn.pack(side="left", padx=(6, 0))
        btn.bind("<Button-1>", lambda e: command())

    def build_entry_field(self, parent, label, var):
        wrap = tk.Frame(parent, bg=CARD_BG)
        wrap.pack(fill="x", pady=(0, 10))
        tk.Label(wrap, text=label, font=("Helvetica", 10), bg=CARD_BG, fg=MUTED).pack(anchor="w")
        tk.Entry(wrap, textvariable=var, font=("Helvetica", 10), relief="solid", bd=1).pack(fill="x", pady=(4, 0), ipady=4)

    def build_option_menu(self, parent, label, var, options, command=None):
        wrap = tk.Frame(parent, bg=CARD_BG)
        wrap.pack(fill="x", pady=(0, 10))
        tk.Label(wrap, text=label, font=("Helvetica", 10), bg=CARD_BG, fg=MUTED).pack(anchor="w")
        menu = tk.OptionMenu(wrap, var, *options, command=command)
        self.style_option_menu(menu)
        menu.pack(fill="x", pady=(4, 0))
        return menu

    def style_option_menu(self, menu):
        menu.config(font=("Helvetica", 10), bg="white", fg=TEXT, highlightthickness=1, relief="solid", bd=1, activebackground="#dbeafe")
        menu["menu"].config(font=("Helvetica", 10), bg="white", fg=TEXT)

    def on_flexible_change(self, *_):
        if self.flexible_var.get() == "Yes":
            self.flex_field_container.pack(fill="x", pady=(8, 0))
        else:
            self.flex_field_container.pack_forget()
            self.flex_percent_var.set("")

    # ---------- date utilities ----------

    def get_duration_bounds(self):
        try:
            start_d = datetime.strptime(self.start_date_var.get().strip(), "%Y-%m-%d").date()
            end_d = datetime.strptime(self.end_date_var.get().strip(), "%Y-%m-%d").date()
            return start_d, end_d
        except ValueError:
            return None, None

    def get_active_period(self, reference_date=None):
        if reference_date is None:
            reference_date = date.today()
        for period in self.periods:
            start = datetime.strptime(period["start"], "%Y-%m-%d").date()
            end = datetime.strptime(period["end"], "%Y-%m-%d").date()
            if start <= reference_date <= end:
                return period
        return None

    def get_last_period(self):
        return self.periods[-1] if self.periods else None

    def is_period_closed(self, period):
        return bool(period.get("closed", False))

    def get_period_spent(self, period_name, excluding_id=None):
        total = 0.0
        for tx in self.transactions:
            if tx["period_name"] == period_name and tx["id"] != excluding_id:
                total += tx["amount"]
        return total

    def is_duration_complete(self):
        last_period = self.get_last_period()
        return bool(last_period and self.is_period_closed(last_period))

    # ---------- date picker ----------

    def open_date_picker(self, target):
        self.active_date_target = target

        if self.date_picker_window and self.date_picker_window.winfo_exists():
            self.date_picker_window.destroy()

        picker = tk.Toplevel(self.root)
        picker.title("Select Date")
        picker.configure(bg=APP_BG)
        picker.resizable(False, False)
        picker.transient(self.root)
        self.date_picker_window = picker

        today = date.today()
        default_day = today
        if target == "expense":
            start_d, _ = self.get_duration_bounds()
            if start_d and start_d >= today:
                default_day = start_d

        year_var = tk.IntVar(value=default_day.year)
        month_var = tk.StringVar(value=MONTH_NAMES[default_day.month - 1])

        card = self.make_card(picker, padx=16, pady=16)
        card.pack(fill="both", expand=True, padx=16, pady=16)

        top = tk.Frame(card, bg=CARD_BG)
        top.pack(fill="x")

        month_menu = tk.OptionMenu(top, month_var, *MONTH_NAMES)
        self.style_option_menu(month_menu)
        month_menu.pack(side="left", fill="x", expand=True)

        year_spin = tk.Spinbox(top, from_=today.year, to=today.year + 10, textvariable=year_var, width=7, font=("Helvetica", 10), relief="solid", bd=1)
        year_spin.pack(side="left", padx=(8, 0), ipady=2)

        helper_var = tk.StringVar(value="")
        tk.Label(card, textvariable=helper_var, font=("Helvetica", 9), bg=CARD_BG, fg=MUTED, justify="left", wraplength=260).pack(anchor="w", pady=(10, 0))

        days_frame = tk.Frame(card, bg=CARD_BG)
        days_frame.pack(fill="both", expand=True, pady=(12, 0))

        def render_days(*_):
            for child in days_frame.winfo_children():
                child.destroy()

            month_index = MONTH_NAMES.index(month_var.get()) + 1
            year_value = year_var.get()
            min_date = today
            max_date = None

            if self.active_date_target == "expense":
                start_d, end_d = self.get_duration_bounds()
                if start_d and end_d:
                    # clamp start at today
                    min_date = max(today, start_d)
                    max_date = end_d
                    helper_var.set(f"Expense dates must be between {min_date.isoformat()} and {max_date.isoformat()}.")
                else:
                    helper_var.set("Complete setup first. Expense dates can only be picked inside the configured duration.")
            elif self.active_date_target in ("start", "end"):
                helper_var.set("Pick only today or a future date (no past dates).")
            else:
                helper_var.set("Select a valid date.")

            headers = ["Mo", "Tu", "We", "Th", "Fr", "Sa", "Su"]
            for idx, h in enumerate(headers):
                tk.Label(days_frame, text=h, font=("Helvetica", 9, "bold"), bg=CARD_BG, fg=MUTED, width=4).grid(row=0, column=idx, pady=(0, 6), padx=2)

            cal = calendar.monthcalendar(year_value, month_index)
            for r, week in enumerate(cal, start=1):
                for c, day_num in enumerate(week):
                    if day_num == 0:
                        tk.Label(days_frame, text="", bg=CARD_BG, width=4).grid(row=r, column=c, padx=2, pady=2)
                        continue

                    current_day = date(year_value, month_index, day_num)
                    disabled = False

                    # Global rule: no past dates for start/end/expense
                    if current_day < today:
                        disabled = True

                    if min_date and current_day < min_date:
                        disabled = True
                    if max_date and current_day > max_date:
                        disabled = True

                    bg_color = "#f8fafc" if not disabled else "#e5e7eb"
                    fg_color = TEXT if not disabled else "#9ca3af"
                    btn = tk.Label(
                        days_frame,
                        text=str(day_num),
                        bg=bg_color,
                        fg=fg_color,
                        width=4,
                        padx=2,
                        pady=4,
                        cursor="hand2" if not disabled else "arrow",
                        highlightbackground=BORDER,
                        highlightthickness=1,
                    )
                    btn.grid(row=r, column=c, padx=2, pady=2)

                    if not disabled:
                        btn.bind(
                            "<Button-1>",
                            lambda e, d=day_num: self.select_date_from_picker(
                                year_var.get(),
                                MONTH_NAMES.index(month_var.get()) + 1,
                                d,
                            ),
                        )

        month_var.trace_add("write", render_days)
        year_var.trace_add("write", render_days)
        render_days()

        picker.update_idletasks()
        w = picker.winfo_width()
        h = picker.winfo_height()
        x = self.root.winfo_rootx() + 80
        y = self.root.winfo_rooty() + 80
        picker.geometry(f"{w}x{h}+{x}+{y}")

    def select_date_from_picker(self, year, month, day):
        selected_date = date(year, month, day)
        today = date.today()

        if selected_date < today:
            # double safety: reject any past date
            self.set_message(self.setup_message_var, "You can only pick today or a future date.", DANGER)
            return

        selected = selected_date.isoformat()

        if self.active_date_target == "start":
            self.start_date_var.set(selected)
            if self.end_date_var.get().strip():
                try:
                    end_d = datetime.strptime(self.end_date_var.get().strip(), "%Y-%m-%d").date()
                    if end_d < selected_date:
                        self.end_date_var.set("")
                        self.set_message(
                            self.setup_message_var,
                            "End date cleared because it was before the new start date.",
                            WARNING,
                        )
                except ValueError:
                    pass
        elif self.active_date_target == "end":
            if self.start_date_var.get().strip():
                try:
                    start_d = datetime.strptime(self.start_date_var.get().strip(), "%Y-%m-%d").date()
                    if selected_date < start_d:
                        self.set_message(self.setup_message_var, "End date cannot be before start date.", DANGER)
                        return
                except ValueError:
                    pass
            self.end_date_var.set(selected)
        elif self.active_date_target == "expense":
            start_d, end_d = self.get_duration_bounds()
            if not start_d or not end_d:
                self.set_message(self.entry_message_var, "Complete budget setup before adding expenses.", DANGER)
                return
            if not (start_d <= selected_date <= end_d):
                self.set_message(self.entry_message_var, "Expense date must stay inside the configured duration.", DANGER)
                return
            self.date_var.set(selected)

        if self.date_picker_window and self.date_picker_window.winfo_exists():
            self.date_picker_window.destroy()

    # ---------- setup logic ----------

    def apply_budget_setup(self):
        start = self.start_date_var.get().strip()
        end = self.end_date_var.get().strip()
        budget_value = self.base_budget_var.get().strip()
        cycle = self.budget_cycle_var.get()
        flexible = self.flexible_var.get()
        percent = self.flex_percent_var.get().strip()

        if not start or not end or not budget_value:
            self.set_message(self.setup_message_var, "Please select dates and enter a budget.", DANGER)
            return

        try:
            start_date = datetime.strptime(start, "%Y-%m-%d").date()
            end_date = datetime.strptime(end, "%Y-%m-%d").date()
        except ValueError:
            self.set_message(self.setup_message_var, "Use valid dates from the picker.", DANGER)
            return

        today = date.today()
        if start_date < today or end_date < today:
            self.set_message(self.setup_message_var, "Start and end must be today or a future date.", DANGER)
            return

        if end_date < start_date:
            self.set_message(self.setup_message_var, "End date must be after or equal to start date.", DANGER)
            return

        try:
            base_budget = float(budget_value)
            if base_budget <= 0:
                raise ValueError
        except ValueError:
            self.set_message(self.setup_message_var, "Budget must be a positive number.", DANGER)
            return

        if flexible == "Yes":
            if not percent:
                self.set_message(self.setup_message_var, "Enter max increase percentage for flexible mode.", DANGER)
                return
            try:
                max_percent = float(percent)
            except ValueError:
                self.set_message(self.setup_message_var, "Increase % must be a number.", DANGER)
                return
            if max_percent <= 0 or max_percent > 20:
                self.set_message(self.setup_message_var, "Flexible increase must be between 1 and 20%.", DANGER)
                return

        old_closed = {p["name"]: p.get("closed", False) for p in self.periods}
        self.periods = self.generate_periods(start_date, end_date, cycle, base_budget)
        for period in self.periods:
            if period["name"] in old_closed:
                period["closed"] = old_closed[period["name"]]

        if not self.periods:
            self.set_message(self.setup_message_var, "Could not create tracking periods.", DANGER)
            return

        self.budget_configured = True
        self.set_message(self.setup_message_var, f"Setup complete. Tracking {len(self.periods)} period(s).", SUCCESS)
        self.save_current_user_profile()
        self.refresh_dashboard()

    def generate_periods(self, start_date, end_date, cycle, amount):
        periods = []
        if cycle == "Monthly":
            year = start_date.year
            month = start_date.month
            while date(year, month, 1) <= end_date:
                period_start = date(year, month, 1)
                last_day = calendar.monthrange(year, month)[1]
                period_end = date(year, month, last_day)
                effective_start = max(period_start, start_date)
                effective_end = min(period_end, end_date)
                if effective_start <= effective_end:
                    periods.append({
                        "name": f"{MONTH_NAMES[month - 1]} {year}",
                        "start": effective_start.isoformat(),
                        "end": effective_end.isoformat(),
                        "budget": amount,
                        "closed": False,
                    })
                month += 1
                if month == 13:
                    month = 1
                    year += 1
        else:
            current = start_date
            week_number = 1
            while current <= end_date:
                period_end = min(current + timedelta(days=6), end_date)
                periods.append({
                    "name": f"Week {week_number}: {current.strftime('%d %b')} - {period_end.strftime('%d %b')}",
                    "start": current.isoformat(),
                    "end": period_end.isoformat(),
                    "budget": amount,
                    "closed": False,
                })
                current = period_end + timedelta(days=1)
                week_number += 1
        return periods

    def find_period_by_date(self, expense_date):
        for period in self.periods:
            start = datetime.strptime(period["start"], "%Y-%m-%d").date()
            end = datetime.strptime(period["end"], "%Y-%m-%d").date()
            if start <= expense_date <= end:
                return period
        return None

    # ---------- transactions ----------

    def get_transactions_for_period(self, period_name):
        return [t for t in self.transactions if t["period_name"] == period_name]

    def add_or_update_transaction(self):
        if not self.budget_configured:
            self.set_message(self.entry_message_var, "Complete budget setup before adding expenses.", DANGER)
            return

        category = self.category_var.get().strip()
        item = self.item_var.get().strip()
        amount_str = self.amount_var.get().strip()
        date_str = self.date_var.get().strip()

        if not item or not amount_str or not date_str:
            self.set_message(self.entry_message_var, "Please fill category, item, amount, and date.", DANGER)
            return

        try:
            amount = float(amount_str)
            if amount <= 0:
                raise ValueError
        except ValueError:
            self.set_message(self.entry_message_var, "Amount must be a positive number.", DANGER)
            return

        try:
            expense_date = datetime.strptime(date_str, "%Y-%m-%d").date()
        except ValueError:
            self.set_message(self.entry_message_var, "Use a valid date in YYYY-MM-DD format.", DANGER)
            return

        today = date.today()
        if expense_date < today:
            self.set_message(self.entry_message_var, "Expense date cannot be in the past.", DANGER)
            return

        start_d, end_d = self.get_duration_bounds()
        if not start_d or not end_d:
            self.set_message(self.entry_message_var, "Complete budget setup before adding expenses.", DANGER)
            return
        if not (start_d <= expense_date <= end_d):
            self.set_message(self.entry_message_var, "Expense date is outside the selected duration.", DANGER)
            return

        period = self.find_period_by_date(expense_date)
        if not period:
            self.set_message(self.entry_message_var, "Expense date is outside the selected duration.", DANGER)
            return
        if self.is_period_closed(period):
            self.set_message(
                self.entry_message_var,
                f"{period['name']} is closed. No new entries are allowed in this period.",
                DANGER,
            )
            return

        period_name = period["name"]
        period_budget = float(period["budget"])
        current_spent = self.get_period_spent(period_name, excluding_id=self.editing_transaction_id)
        new_total = current_spent + amount

        if new_total > period_budget:
            if self.flexible_var.get() == "No":
                self.set_message(
                    self.entry_message_var,
                    "Budget limit reached. Non-flexible mode blocks this expense.",
                    DANGER,
                )
                return

            overflow = new_total - period_budget
            choice = self.ask_flexible_decision(period_name, overflow)
            if choice is None:
                return
            if choice == "next":
                if not self.apply_cut_from_next_period(period_name, overflow):
                    self.set_message(
                        self.entry_message_var,
                        "No next period available to cut budget from.",
                        DANGER,
                    )
                    return
            elif choice in ("next_only", "forward"):
                if not self.apply_budget_increase(period_name, choice, overflow):
                    return

        record = {
            "id": self.editing_transaction_id if self.editing_transaction_id is not None else int(datetime.now().timestamp() * 1000000),
            "date": date_str,
            "category": category,
            "item": item,
            "amount": amount,
            "period_name": period_name,
        }

        if self.editing_transaction_id is not None:
            for idx, tx in enumerate(self.transactions):
                if tx["id"] == self.editing_transaction_id:
                    self.transactions[idx] = record
                    break
            self.set_message(self.entry_message_var, "Expense updated successfully.", SUCCESS)
        else:
            self.transactions.append(record)
            self.set_message(self.entry_message_var, "Expense added successfully.", SUCCESS)

        self.transactions.sort(key=lambda x: (x["date"], x["id"]))
        self.save_current_user_profile()
        self.clear_transaction_form()
        self.refresh_dashboard()

    def ask_flexible_decision(self, period_name, overflow):
        dialog = tk.Toplevel(self.root)
        dialog.title("Budget Flexibility")
        dialog.configure(bg=APP_BG)
        dialog.resizable(False, False)
        dialog.transient(self.root)
        dialog.grab_set()

        result = {"choice": None}
        card = self.make_card(dialog, padx=22, pady=18)
        card.pack(fill="both", expand=True, padx=20, pady=20)

        tk.Label(card, text="Budget Limit Exceeded", font=("Helvetica", 15, "bold"), bg=CARD_BG, fg=TEXT).pack(anchor="w")
        tk.Label(
            card,
            text=f"You exceeded {period_name} by {format_money(overflow)}. Choose how to handle it.",
            font=("Helvetica", 10),
            bg=CARD_BG,
            fg=MUTED,
            wraplength=380,
            justify="left",
        ).pack(anchor="w", pady=(8, 14))

        self.make_button(card, "Cut from next period", lambda: self.close_choice(dialog, result, "next"), bg="#7c3aed").pack(fill="x", pady=4)
        self.make_button(card, "Change next period only", lambda: self.close_choice(dialog, result, "next_only"), bg="#0f766e").pack(fill="x", pady=4)
        self.make_button(card, "Change all periods going forward", lambda: self.close_choice(dialog, result, "forward"), bg="#2563eb").pack(fill="x", pady=4)
        self.make_button(card, "Cancel", lambda: self.close_choice(dialog, result, None), bg="#64748b").pack(fill="x", pady=4)

        dialog.update_idletasks()
        w = dialog.winfo_width()
        h = dialog.winfo_height()
        x = self.root.winfo_rootx() + (self.root.winfo_width() - w) // 2
        y = self.root.winfo_rooty() + (self.root.winfo_height() - h) // 2
        dialog.geometry(f"{w}x{h}+{x}+{y}")

        dialog.wait_window()
        return result["choice"]

    def close_choice(self, dialog, result, value):
        result["choice"] = value
        dialog.destroy()

    def apply_cut_from_next_period(self, current_period_name, overflow):
        names = [p["name"] for p in self.periods]
        if current_period_name not in names:
            return False
        idx = names.index(current_period_name)
        if idx + 1 >= len(self.periods):
            return False
        self.periods[idx + 1]["budget"] = max(0, float(self.periods[idx + 1]["budget"]) - overflow)
        self.save_current_user_profile()
        return True

    def apply_budget_increase(self, current_period_name, mode, overflow):
        names = [p["name"] for p in self.periods]
        idx = names.index(current_period_name)

        if mode == "next_only":
            target_indexes = [idx + 1] if idx + 1 < len(self.periods) else []
        else:
            target_indexes = list(range(idx + 1, len(self.periods)))

        if not target_indexes:
            self.set_message(self.entry_message_var, "No future period available to update.", DANGER)
            return False

        max_percent = float(self.flex_percent_var.get()) if self.flex_percent_var.get() else 0.0
        for i in target_indexes:
            current_budget = float(self.periods[i]["budget"])
            max_allowed = current_budget * (1 + max_percent / 100.0)
            if current_budget + overflow > max_allowed:
                self.set_message(
                    self.entry_message_var,
                    f"Increase exceeds the {max_percent:.0f}% flexibility rule.",
                    DANGER,
                )
                return False

        for i in target_indexes:
            self.periods[i]["budget"] = float(self.periods[i]["budget"]) + overflow

        self.save_current_user_profile()
        return True

    # ---------- transaction helpers ----------

    def clear_transaction_form(self):
        self.category_var.set(CATEGORIES[0])
        self.item_var.set("")
        self.amount_var.set("")
        self.date_var.set("")
        self.editing_transaction_id = None
        if self.transaction_listbox:
            self.transaction_listbox.selection_clear(0, "end")
        self.selected_transaction_index = None

    def on_transaction_select(self, _event=None):
        selection = self.transaction_listbox.curselection()
        self.selected_transaction_index = selection[0] if selection else None

    def get_selected_transaction(self):
        if self.selected_transaction_index is None:
            return None
        sorted_transactions = sorted(self.transactions, key=lambda x: (x["date"], x["id"]))
        if 0 <= self.selected_transaction_index < len(sorted_transactions):
            return sorted_transactions[self.selected_transaction_index]
        return None

    def edit_selected_transaction(self):
        tx = self.get_selected_transaction()
        if not tx:
            self.set_message(self.entry_message_var, "Select a transaction to edit.", DANGER)
            return
        period = self.find_period_by_date(datetime.strptime(tx["date"], "%Y-%m-%d").date())
        if period and self.is_period_closed(period):
            self.set_message(self.entry_message_var, f"{period['name']} is closed. Reopen by editing setup later if needed.", DANGER)
            return
        self.category_var.set(tx["category"])
        self.item_var.set(tx["item"])
        self.amount_var.set(f"{tx['amount']:.2f}")
        self.date_var.set(tx["date"])
        self.editing_transaction_id = tx["id"]
        self.set_message(
            self.entry_message_var,
            "Editing selected transaction. Update fields and click Add Expense.",
            WARNING,
        )

    def delete_selected_transaction(self):
        tx = self.get_selected_transaction()
        if not tx:
            self.set_message(self.entry_message_var, "Select a transaction to delete.", DANGER)
            return
        period = self.find_period_by_date(datetime.strptime(tx["date"], "%Y-%m-%d").date())
        if period and self.is_period_closed(period):
            self.set_message(
                self.entry_message_var,
                f"{period['name']} is closed. Delete is blocked for closed periods in v1.",
                DANGER,
            )
            return
        if messagebox.askyesno("Delete Expense", "Delete the selected expense?"):
            self.transactions = [t for t in self.transactions if t["id"] != tx["id"]]
            self.save_current_user_profile()
            self.refresh_dashboard()
            self.set_message(self.entry_message_var, "Expense deleted.", SUCCESS)

    # ---------- period closing ----------

    def close_current_period(self):
        if not self.budget_configured or not self.periods:
            self.set_message(self.setup_message_var, "Complete setup before closing a period.", DANGER)
            return
        active_period = self.get_active_period()
        if not active_period:
            self.set_message(self.setup_message_var, "There is no active period today to close.", DANGER)
            return
        if self.is_period_closed(active_period):
            self.set_message(self.setup_message_var, f"{active_period['name']} is already closed.", WARNING)
            return

        active_period["closed"] = True
        self.save_current_user_profile()

        last_period = self.get_last_period()
        if last_period and active_period["name"] == last_period["name"]:
            self.set_message(self.setup_message_var, f"{active_period['name']} closed. Duration complete.", SUCCESS)
            self.set_message(
                self.entry_message_var,
                "Duration complete. Use the View Usage Graph button to review spending.",
                SUCCESS,
            )
        else:
            self.set_message(
                self.setup_message_var,
                f"{active_period['name']} closed. No new entries can be added to this period.",
                SUCCESS,
            )
        self.refresh_dashboard()

    # ---------- dashboard refresh ----------

    def refresh_dashboard(self):
        if self.transaction_listbox:
            self.transaction_listbox.delete(0, "end")
            sorted_transactions = sorted(self.transactions, key=lambda x: (x["date"], x["id"]))
            for tx in sorted_transactions:
                line = f"{tx['date']:<14}{tx['category']:<16}{tx['item']:<30}{tx['amount']:.2f}"
                self.transaction_listbox.insert("end", line)

        total_spent = sum(t["amount"] for t in self.transactions)
        self.total_spent_var.set(format_money(total_spent))

        start_d, end_d = self.get_duration_bounds()
        if start_d and end_d:
            self.allowed_range_var.set(f"Allowed expense dates: {start_d.isoformat()} to {end_d.isoformat()}")
        else:
            self.allowed_range_var.set("Allowed expense dates: Setup required")

        today_date = date.today()
        active_period = self.get_active_period(today_date)
        completed = self.is_duration_complete()

        if active_period:
            closed_note = " (Closed)" if self.is_period_closed(active_period) else ""
            self.current_period_var.set(f"Current period: {active_period['name']}{closed_note}")
            period_spent = self.get_period_spent(active_period["name"])
            remaining = float(active_period["budget"]) - period_spent
        elif self.periods:
            closed_count = sum(1 for p in self.periods if self.is_period_closed(p))
            self.current_period_var.set(f"Configured periods: {len(self.periods)} | Closed: {closed_count}")
            last_period = self.get_last_period()
            remaining = float(last_period["budget"]) - self.get_period_spent(last_period["name"]) if last_period else 0.0
        else:
            self.current_period_var.set("No active period")
            remaining = 0.0

        self.remaining_var.set(format_money(remaining))

        if not self.budget_configured:
            self.status_var.set("Setup required")
            self.completion_note_var.set("")
        elif completed:
            self.status_var.set("Duration Complete")
            self.completion_note_var.set("Duration complete. You can now review the usage graph.")
        elif active_period and self.is_period_closed(active_period):
            self.status_var.set("Current Period Closed")
            self.completion_note_var.set(f"{active_period['name']} is closed. No new entries are allowed in it.")
        elif remaining <= 0 and self.flexible_var.get() == "No":
            self.status_var.set("Limit reached")
            self.completion_note_var.set("")
        elif remaining <= 500:
            self.status_var.set("Warning: 500 or less left")
            self.completion_note_var.set("")
        else:
            self.status_var.set("Safe")
            self.completion_note_var.set("")

        category_totals = {}
        for tx in self.transactions:
            category_totals[tx["category"]] = category_totals.get(tx["category"], 0) + tx["amount"]
        if category_totals:
            top_cat = max(category_totals, key=category_totals.get)
            self.top_category_var.set(f"{top_cat} ({format_money(category_totals[top_cat])})")
        else:
            self.top_category_var.set("-")

        last_five = sorted(self.transactions, key=lambda x: (x["date"], x["id"]), reverse=True)[:5]
        if last_five:
            self.last_five_var.set(
                "\n".join([f"{tx['date']} - {tx['item']} - {format_money(tx['amount'])}" for tx in last_five])
            )
        else:
            self.last_five_var.set("No transactions yet")

        self.set_button_state(self.add_expense_button, enabled=self.budget_configured and not completed)
        graph_enabled = completed or len(self.transactions) > 0
        self.set_button_state(self.graph_button, enabled=graph_enabled)

        if not self.budget_configured:
            self.set_message(self.entry_message_var, "Complete setup first, then add expenses.", WARNING)
        elif completed:
            self.set_message(
                self.entry_message_var,
                "Duration complete. No more expenses can be added in v1. Use View Usage Graph to review spending.",
                WARNING,
            )
        elif active_period and self.is_period_closed(active_period):
            self.set_message(
                self.entry_message_var,
                f"{active_period['name']} is closed. Wait for the next active period or review your graph.",
                WARNING,
            )
        elif remaining <= 500 and remaining > 0:
            self.set_message(self.entry_message_var, "Heads up: you are down to the last 500 or less.", WARNING)

    # ---------- 3-dots menu ----------

    def toggle_more_menu(self, event):
        # mark that this click is being processed so the close handler doesn't eat it
        self.menu_click_processed = False

        # If menu open, close it first (but allow same click to reopen)
        if self.menu_popup and self.menu_popup.winfo_exists():
            try:
                self.menu_popup.destroy()
            except tk.TclError:
                pass
            self.menu_popup = None

        # Now open fresh menu for this click
        menu = tk.Toplevel(self.root)
        menu.overrideredirect(True)
        menu.configure(bg="white")
        menu.wm_attributes("-topmost", True)
        self.menu_popup = menu

        container = tk.Frame(menu, bg="white", highlightbackground=BORDER, highlightthickness=1)
        container.pack(fill="both", expand=True)

        self.menu_item(container, "History", self.open_history_window).pack(fill="x")
        self.menu_item(container, "About", self.open_about_window).pack(fill="x")
        self.menu_item(container, "Logout", self.logout).pack(fill="x")

        x = event.x_root - 150
        y = event.y_root + 8
        menu.update_idletasks()
        w = menu.winfo_width()
        h = menu.winfo_height()
        menu.geometry(f"{w}x{h}+{x}+{y}")

        # Bind global click to close menu; we store a flag so back-to-back clicks on icon still work
        self.root.bind("<Button-1>", self.close_menu_on_click)

    def menu_item(self, parent, text, command):
        item = tk.Label(parent, text=text, font=("Helvetica", 10), bg="white", fg=TEXT, anchor="w", padx=12, pady=8, cursor="hand2")
        item.bind("<Button-1>", lambda e: command())
        item.bind("<Enter>", lambda e: item.config(bg="#f1f5f9"))
        item.bind("<Leave>", lambda e: item.config(bg="white"))
        return item

    def close_menu_on_click(self, event):
        # prevent processing the same click that just opened the menu
        if not self.menu_click_processed:
            self.menu_click_processed = True
            self.root.unbind("<Button-1>")
            return

        if self.menu_popup and self.menu_popup.winfo_exists():
            try:
                x1 = self.menu_popup.winfo_rootx()
                y1 = self.menu_popup.winfo_rooty()
                x2 = x1 + self.menu_popup.winfo_width()
                y2 = y1 + self.menu_popup.winfo_height()
                # click inside menu: let item handlers run, keep menu
                if x1 <= event.x_root <= x2 and y1 <= event.y_root <= y2:
                    return
                self.menu_popup.destroy()
            except tk.TclError:
                pass
            self.menu_popup = None

        self.root.unbind("<Button-1>")

    # ---------- about & history ----------

    def open_about_window(self):
        if self.menu_popup and self.menu_popup.winfo_exists():
            self.menu_popup.destroy()
            self.menu_popup = None

        win = tk.Toplevel(self.root)
        win.title("About")
        win.configure(bg=APP_BG)
        win.resizable(False, False)
        win.transient(self.root)

        card = self.make_card(win, padx=22, pady=18)
        card.pack(fill="both", expand=True, padx=22, pady=22)

        tk.Label(card, text="About Student Budget Tracker", font=("Helvetica", 16, "bold"), bg=CARD_BG, fg=TEXT).pack(anchor="w")
        about = (
            "This app helps students plan monthly or weekly budgets, track expenses, stay under limits, close periods, and review usage history.\n\n"
            "How it works:\n"
            "1. Choose start and end dates.\n"
            "2. Select monthly or weekly tracking.\n"
            "3. Enter default budget.\n"
            "4. Optionally enable flexible budget.\n"
            "5. Add expenses only within the configured duration.\n"
            "6. Close the current period when spending for it is done.\n"
            "7. Review the graph once duration is complete.\n\n"
            "Creator: Beryl Bejoy"
        )
        tk.Label(
            card,
            text=about,
            font=("Helvetica", 10),
            bg=CARD_BG,
            fg=MUTED,
            justify="left",
            wraplength=460,
        ).pack(anchor="w", pady=(10, 0))

        win.update_idletasks()
        w = win.winfo_width()
        h = win.winfo_height()
        x = self.root.winfo_rootx() + (self.root.winfo_width() - w) // 2
        y = self.root.winfo_rooty() + (self.root.winfo_height() - h) // 2
        win.geometry(f"{w}x{h}+{x}+{y}")

    def open_history_window(self):
        if self.menu_popup and self.menu_popup.winfo_exists():
            self.menu_popup.destroy()
            self.menu_popup = None

        win = tk.Toplevel(self.root)
        win.title("Usage Graph")
        win.configure(bg=APP_BG)
        win.resizable(False, False)
        win.transient(self.root)

        card = self.make_card(win, padx=20, pady=18)
        card.pack(fill="both", expand=True, padx=20, pady=20)

        tk.Label(card, text="Usage Graph", font=("Helvetica", 16, "bold"), bg=CARD_BG, fg=TEXT).pack(anchor="w")
        graph_note = "Period-wise chart of your spending."
        if self.is_duration_complete():
            graph_note = "Duration complete. This graph shows how each period was used."
        tk.Label(card, text=graph_note, font=("Helvetica", 9), bg=CARD_BG, fg=MUTED).pack(anchor="w", pady=(4, 10))

        self.history_canvas = tk.Canvas(card, width=760, height=380, bg="white", highlightbackground=BORDER, highlightthickness=1)
        self.history_canvas.pack(pady=(10, 6))
        self.draw_history_chart()

        win.update_idletasks()
        w = win.winfo_width()
        h = win.winfo_height()
        x = self.root.winfo_rootx() + (self.root.winfo_width() - w) // 2
        y = self.root.winfo_rooty() + (self.root.winfo_height() - h) // 2
        win.geometry(f"{w}x{h}+{x}+{y}")

    def draw_history_chart(self):
        canvas = self.history_canvas
        canvas.delete("all")

        if not self.periods:
            canvas.create_text(380, 190, text="No setup available yet", fill=MUTED, font=("Helvetica", 13, "bold"))
            return

        grouped = {period["name"]: self.get_period_spent(period["name"]) for period in self.periods}
        budgets = {period["name"]: float(period["budget"]) for period in self.periods}

        if not any(value > 0 for value in grouped.values()):
            canvas.create_text(380, 190, text="No history available yet", fill=MUTED, font=("Helvetica", 13, "bold"))
            return

        items = list(grouped.items())[:8]
        values = [max(v, budgets.get(name, 0.0)) for name, v in items]
        max_val = max(values) if values else 1

        origin_x, origin_y, chart_h, bar_w, gap = 70, 315, 230, 46, 22
        canvas.create_line(origin_x, 45, origin_x, origin_y, fill="#94a3b8", width=2)
        canvas.create_line(origin_x, origin_y, 730, origin_y, fill="#94a3b8", width=2)

        for i, (label, spent_value) in enumerate(items):
            budget_value = budgets.get(label, 0.0)
            x1 = origin_x + 20 + i * (bar_w + gap)
            x2 = x1 + bar_w
            spent_h = (spent_value / max_val) * chart_h if max_val else 0
            budget_h = (budget_value / max_val) * chart_h if max_val else 0
            y_spent = origin_y - spent_h
            y_budget = origin_y - budget_h

            canvas.create_rectangle(x1, y_budget, x2, origin_y, fill="#dbeafe", outline="")
            canvas.create_rectangle(x1, y_spent, x2, origin_y, fill=PRIMARY, outline="")
            canvas.create_text(
                (x1 + x2) / 2,
                min(y_spent, y_budget) - 12,
                text=f"{spent_value:.2f}",
                fill=TEXT,
                font=("Helvetica", 9, "bold"),
            )

            short_label = label[:12] + ".." if len(label) > 12 else label
            canvas.create_text(
                (x1 + x2) / 2,
                origin_y + 24,
                text=short_label,
                fill=MUTED,
                font=("Helvetica", 9),
                width=80,
            )

        canvas.create_text(
            135,
            20,
            text="Blue = spent | Light blue = budget",
            fill=MUTED,
            font=("Helvetica", 9, "bold"),
            anchor="w",
        )

    # ---------- logout & load ----------

    def logout(self):
        if self.menu_popup and self.menu_popup.winfo_exists():
            self.menu_popup.destroy()
            self.menu_popup = None

        self.current_user = None
        self.user_data = {}
        self.transactions = []
        self.periods = []
        self.budget_configured = False
        self.selected_transaction_index = None
        self.editing_transaction_id = None

        self.login_message_var.set("")
        self.start_date_var.set("")
        self.end_date_var.set("")
        self.budget_cycle_var.set("Monthly")
        self.base_budget_var.set("")
        self.flexible_var.set("No")
        self.flex_percent_var.set("")
        self.category_var.set(CATEGORIES[0])
        self.item_var.set("")
        self.amount_var.set("")
        self.date_var.set("")
        self.allowed_range_var.set("Allowed expense dates: Setup required")
        self.completion_note_var.set("")

        self.root.unbind("<Return>")
        self.root.unbind("<Button-1>")
        self.build_login_screen()

    def load_saved_setup(self):
        setup = self.user_data.get("budget_setup", {}) if self.user_data else {}
        if not setup:
            return

        self.start_date_var.set(setup.get("start_date", ""))
        self.end_date_var.set(setup.get("end_date", ""))
        self.budget_cycle_var.set(setup.get("budget_cycle", "Monthly"))
        self.base_budget_var.set(setup.get("base_budget", ""))
        self.flexible_var.set(setup.get("flexible", "No"))
        self.flex_percent_var.set(setup.get("flex_percent", ""))
        self.periods = setup.get("periods", [])
        for period in self.periods:
            if "closed" not in period:
                period["closed"] = False

        self.on_flexible_change()
        if self.periods:
            self.budget_configured = True
            self.refresh_dashboard()


if __name__ == "__main__":
    root = tk.Tk()
    app = BudgetTrackerApp(root)
    root.mainloop()
