import tkinter as tk
from tkinter import messagebox, simpledialog, filedialog, ttk
from models import Database, Table, Column, join_tables
from storage import save_to_file, load_from_file

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Mini DBMS (Desktop)")
        self.geometry("960x540")
        self.minsize(880, 520)
        self.db: Database = Database("Untitled")
        self._build_ui()

    def _center_dialog(self, win: tk.Toplevel):
        win.update_idletasks()
        sw = self.winfo_width()
        sh = self.winfo_height()
        sx = self.winfo_rootx()
        sy = self.winfo_rooty()
        ww = win.winfo_reqwidth()
        wh = win.winfo_reqheight()
        x = sx + (sw - ww) // 2
        y = sy + (sh - wh) // 2
        win.geometry(f"+{max(0,x)}+{max(0,y)}")

    def _build_ui(self):
        menubar = tk.Menu(self)
        filem = tk.Menu(menubar, tearoff=0)
        filem.add_command(label="New DB", command=self.new_db)
        filem.add_command(label="Open…", command=self.open_db)
        filem.add_command(label="Save As…", command=self.save_db)
        filem.add_separator()
        filem.add_command(label="Exit", command=self.destroy)
        menubar.add_cascade(label="File", menu=filem)
        self.config(menu=menubar)

        style = ttk.Style(self)
        style.configure("Treeview", rowheight=26, font=("Segoe UI", 10))
        style.configure("Treeview.Heading", font=("Segoe UI", 10, "bold"))
        style.configure("TButton", font=("Segoe UI", 10))

        toolbar = tk.Frame(self, bd=0)
        toolbar.pack(side="top", fill="x", padx=8, pady=8)
        ttk.Button(toolbar, text="➕  Add table", command=self.add_table, width=16).pack(side="left")
        ttk.Button(toolbar, text="⤷  Join…", command=self.join_tables_dialog, width=12).pack(side="left", padx=(12, 0))

        center = tk.Frame(self)
        center.pack(fill="both", expand=True, padx=8, pady=(0, 6))
        center.grid_columnconfigure(0, weight=0)
        center.grid_columnconfigure(1, weight=1)
        center.grid_rowconfigure(0, weight=1)

        left_col = tk.Frame(center)
        left_col.grid(row=0, column=0, sticky="nsw", padx=(0, 8))
        left_col.grid_rowconfigure(0, weight=1)
        left_col.grid_columnconfigure(0, weight=1)

        lf_tables = tk.LabelFrame(left_col, text="Tables")
        lf_tables.grid(row=0, column=0, sticky="nsew")
        self.tables_list = tk.Listbox(lf_tables, width=26, activestyle="dotbox", exportselection=False)
        self.tables_list.pack(fill="both", expand=True, padx=8, pady=8)
        self.tables_list.bind("<<ListboxSelect>>", lambda e: self.refresh_table_view())

        tbl_btns = tk.Frame(left_col)
        tbl_btns.grid(row=1, column=0, sticky="ew", pady=(6, 0))
        ttk.Button(tbl_btns, text="Rename", command=self.rename_table).pack(side="left", expand=True, fill="x", padx=(0,4))
        ttk.Button(tbl_btns, text="Delete", command=self.delete_table).pack(side="left", expand=True, fill="x", padx=(4,0))

        right_col = tk.Frame(center)
        right_col.grid(row=0, column=1, sticky="nsew")
        right_col.grid_columnconfigure(0, weight=1)
        right_col.grid_rowconfigure(2, weight=1)

        self.table_name_var = tk.StringVar(value="(no table)")
        tk.Label(right_col, textvariable=self.table_name_var, font=("Segoe UI", 14, "bold")).grid(row=0, column=0, sticky="w", pady=(2, 4))

        lf_cols = tk.LabelFrame(right_col, text="Columns")
        lf_cols.grid(row=1, column=0, sticky="new")
        lf_cols.grid_columnconfigure(0, weight=1)
        lf_cols.grid_columnconfigure(1, weight=0)

        cols_wrap = tk.Frame(lf_cols)
        cols_wrap.grid(row=0, column=0, sticky="nsew", padx=6, pady=6)
        cols_wrap.grid_columnconfigure(0, weight=1)

        self.cols_tree = ttk.Treeview(cols_wrap, columns=("name", "dtype", "enum"), show="headings", height=6)
        self.cols_tree.heading("name", text="Column")
        self.cols_tree.heading("dtype", text="Type")
        self.cols_tree.heading("enum", text="Enum values")
        self.cols_tree.column("name", width=240, anchor="w", stretch=True)
        self.cols_tree.column("dtype", width=120, anchor="center", stretch=False)
        self.cols_tree.column("enum", width=260, anchor="w", stretch=True)
        self.cols_tree.grid(row=0, column=0, sticky="nsew")
        self.cols_tree.bind("<Double-1>", lambda e: self.edit_column())

        cols_btns = tk.Frame(lf_cols)
        cols_btns.grid(row=0, column=1, sticky="ne", padx=(0, 6), pady=6)
        ttk.Button(cols_btns, text="Add column", command=self.add_column, width=14).pack(fill="x", pady=2)
        ttk.Button(cols_btns, text="Edit column", command=self.edit_column, width=14).pack(fill="x", pady=2)
        ttk.Button(cols_btns, text="Delete column", command=self.delete_column, width=14).pack(fill="x", pady=2)

        lf_rows = tk.LabelFrame(right_col, text="Rows")
        lf_rows.grid(row=2, column=0, sticky="nsew", pady=(8, 0))
        lf_rows.grid_columnconfigure(0, weight=1)
        lf_rows.grid_rowconfigure(0, weight=1)

        rows_wrap = tk.Frame(lf_rows)
        rows_wrap.grid(row=0, column=0, sticky="nsew", padx=6, pady=6)
        rows_wrap.grid_columnconfigure(0, weight=1)
        rows_wrap.grid_rowconfigure(0, weight=1)

        self.rows_tree = ttk.Treeview(rows_wrap, show="headings")
        self.rows_tree.grid(row=0, column=0, sticky="nsew")

        rows_btns = tk.Frame(lf_rows)
        rows_btns.grid(row=0, column=1, sticky="ne", padx=(0, 6), pady=6)
        ttk.Button(rows_btns, text="Add row", command=self.add_row, width=14).pack(fill="x", pady=3)
        ttk.Button(rows_btns, text="Edit row", command=self.edit_row, width=14).pack(fill="x", pady=3)
        ttk.Button(rows_btns, text="Delete row", command=self.delete_row, width=14).pack(fill="x", pady=3)

        status_bar = tk.Frame(self, height=26)
        status_bar.pack(side="bottom", fill="x")
        dot = tk.Canvas(status_bar, width=20, height=20, highlightthickness=0)
        dot.pack(side="left", padx=(6, 2), pady=2)
        dot.create_oval(4, 4, 16, 16, fill="#2ecc71", outline="")
        self.status_var = tk.StringVar(value="Ready")
        tk.Label(status_bar, textvariable=self.status_var, font=("Segoe UI", 10)).pack(side="left")

        self.refresh_tables_list()

    def current_table(self) -> Table | None:
        sel = self.tables_list.curselection()
        if not sel:
            return None
        name = self.tables_list.get(sel[0])
        return self.db.get_table(name)

    def refresh_tables_list(self, select_name: str | None = None):
        self.tables_list.delete(0, tk.END)
        names = self.db.list_tables()
        for t in names:
            self.tables_list.insert(tk.END, t)
        target = select_name
        if target is None:
            sel = self.tables_list.curselection()
            if sel:
                target = self.tables_list.get(sel[0])
        if target in names:
            idx = names.index(target)
            self.tables_list.selection_clear(0, tk.END)
            self.tables_list.selection_set(idx)
            self.tables_list.activate(idx)
        else:
            self.tables_list.selection_clear(0, tk.END)
        self.refresh_table_view()

    def refresh_table_view(self):
        t = self.current_table()
        if not t:
            self.table_name_var.set("(no table)")
            for w in (self.cols_tree, self.rows_tree):
                for i in w.get_children():
                    w.delete(i)
            self.rows_tree["columns"] = tuple()
            return
        self.table_name_var.set(t.name)
        for i in self.cols_tree.get_children():
            self.cols_tree.delete(i)
        for c in t.columns:
            self.cols_tree.insert("", "end", values=(c.name, c.dtype, ",".join(c.enum_values or [])))
        sel_id = self.rows_tree.selection()
        ypos = self.rows_tree.yview()
        self.rows_tree["columns"] = tuple(t.column_names())
        self.rows_tree["show"] = "headings"
        for col in t.column_names():
            self.rows_tree.heading(col, text=col)
            self.rows_tree.column(col, width=120, stretch=True)
        for i in self.rows_tree.get_children():
            self.rows_tree.delete(i)
        for r in t.rows:
            self.rows_tree.insert("", "end", values=[r.get(c) for c in t.column_names()])
        try:
            if sel_id:
                self.rows_tree.selection_set(sel_id)
            if ypos:
                self.rows_tree.yview_moveto(ypos[0])
        except Exception:
            pass

    def new_db(self):
        name = simpledialog.askstring("New DB", "Database name:")
        if not name:
            return
        self.db = Database(name=name)
        self.refresh_tables_list()
        self.status_var.set("Ready")

    def open_db(self):
        path = filedialog.askopenfilename(filetypes=[("JSON", "*.json")])
        if not path:
            return
        try:
            self.db = load_from_file(path)
            self.refresh_tables_list()
            messagebox.showinfo("Open", "Database loaded successfully.")
            self.status_var.set("Ready")
        except Exception as e:
            messagebox.showerror("Error", str(e))
            self.status_var.set("Error while opening")

    def save_db(self):
        path = filedialog.asksaveasfilename(defaultextension=".json", filetypes=[("JSON", "*.json")])
        if not path:
            return
        try:
            save_to_file(self.db, path)
            messagebox.showinfo("Save", "Database saved successfully.")
            self.status_var.set("Ready")
        except Exception as e:
            messagebox.showerror("Error", str(e))
            self.status_var.set("Error while saving")

    def add_table(self):
        name = simpledialog.askstring("Add table", "Table name:")
        if not name:
            return
        try:
            self.db.create_table(name)
            self.refresh_tables_list(select_name=name)
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def rename_table(self):
        t = self.current_table()
        if not t:
            return
        new_name = simpledialog.askstring("Rename table", "New name:", initialvalue=t.name)
        if not new_name:
            return
        if new_name in self.db.tables and new_name != t.name:
            messagebox.showerror("Error", "Table with this name exists.")
            return
        del self.db.tables[t.name]
        t.name = new_name
        self.db.tables[new_name] = t
        self.refresh_tables_list(select_name=new_name)

    def delete_table(self):
        t = self.current_table()
        if not t:
            return
        if not messagebox.askyesno("Delete table", f"Delete table '{t.name}'?"):
            return
        try:
            self.db.delete_table(t.name)
            self.refresh_tables_list()
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def add_column(self):
        t = self.current_table()
        if not t:
            return
        dlg = tk.Toplevel(self)
        dlg.title("Add column")
        dlg.resizable(False, False)
        dlg.transient(self)
        dlg.grab_set()
        frm = tk.Frame(dlg)
        frm.pack(padx=12, pady=10)
        tk.Label(frm, text="Name:").grid(row=0, column=0, sticky="e", padx=6, pady=4)
        name_var = tk.StringVar()
        tk.Entry(frm, textvariable=name_var, width=24).grid(row=0, column=1, sticky="w", padx=6, pady=4)
        tk.Label(frm, text="Type:").grid(row=1, column=0, sticky="e", padx=6, pady=4)
        dtype_var = tk.StringVar(value="string")
        dtype_box = ttk.Combobox(frm, textvariable=dtype_var, values=["integer","real","char","string","email","enum"], state="readonly", width=21)
        dtype_box.grid(row=1, column=1, sticky="w", padx=6, pady=4)
        enum_lbl = tk.Label(frm, text="Enum values (comma-separated):")
        enum_var = tk.StringVar()
        enum_entry = tk.Entry(frm, textvariable=enum_var, width=24)
        def on_dtype_change(*_):
            if dtype_var.get() == "enum":
                enum_lbl.grid(row=2, column=0, sticky="e", padx=6, pady=4)
                enum_entry.grid(row=2, column=1, sticky="w", padx=6, pady=4)
            else:
                enum_lbl.grid_forget(); enum_entry.grid_forget()
        dtype_box.bind("<<ComboboxSelected>>", on_dtype_change)
        btns = tk.Frame(dlg)
        btns.pack(pady=8)
        res = {"ok": False}
        def submit():
            name = name_var.get().strip()
            if not name:
                messagebox.showerror("Error", "Name cannot be empty"); return
            dtype = dtype_var.get().strip().lower()
            enum_values = None
            if dtype == "enum":
                enum_values = [x.strip() for x in enum_var.get().split(",") if x.strip()]
                if not enum_values:
                    messagebox.showerror("Error", "Enum values cannot be empty"); return
            try:
                t.add_column(Column(name=name, dtype=dtype, enum_values=enum_values))
                res["ok"] = True
                dlg.destroy()
            except Exception as e:
                messagebox.showerror("Error", str(e))
        ttk.Button(btns, text="OK", command=submit, width=10).grid(row=0, column=0, padx=6)
        ttk.Button(btns, text="Cancel", command=dlg.destroy, width=10).grid(row=0, column=1, padx=6)
        self._center_dialog(dlg)
        self.wait_window(dlg)
        if res["ok"]:
            self.refresh_table_view()

    def edit_column(self):
        t = self.current_table()
        if not t or not t.columns:
            return
        sel = self.cols_tree.selection()
        initial_col = t.column_names()[0]
        if sel:
            try:
                initial_col = self.cols_tree.item(sel[0])["values"][0]
            except Exception:
                pass
        dlg = tk.Toplevel(self)
        dlg.title("Edit column")
        dlg.resizable(False, False)
        dlg.transient(self)
        dlg.grab_set()
        frm = tk.Frame(dlg)
        frm.pack(padx=12, pady=10)
        tk.Label(frm, text="Column:").grid(row=0, column=0, sticky="e", padx=6, pady=4)
        col_names = t.column_names()
        col_var = tk.StringVar(value=initial_col)
        col_box = ttk.Combobox(frm, values=col_names, textvariable=col_var, state="readonly", width=24)
        col_box.grid(row=0, column=1, sticky="w", padx=6, pady=4)
        tk.Label(frm, text="New type:").grid(row=1, column=0, sticky="e", padx=6, pady=4)
        dtype_var = tk.StringVar()
        dtype_box = ttk.Combobox(frm, values=["integer","real","char","string","email","enum"], textvariable=dtype_var, state="readonly", width=21)
        dtype_box.grid(row=1, column=1, sticky="w", padx=6, pady=4)
        enum_lbl = tk.Label(frm, text="Enum values (comma-separated):")
        enum_var = tk.StringVar()
        enum_entry = tk.Entry(frm, textvariable=enum_var, width=24)
        def set_dtype_from_selected_column(*_):
            cname = col_var.get()
            col = next(c for c in t.columns if c.name == cname)
            dtype_var.set(col.dtype)
            if col.dtype == "enum":
                enum_lbl.grid(row=2, column=0, sticky="e", padx=6, pady=4)
                enum_entry.grid(row=2, column=1, sticky="w", padx=6, pady=4)
                enum_var.set(",".join(col.enum_values or []))
            else:
                enum_lbl.grid_forget(); enum_entry.grid_forget(); enum_var.set("")
        def refresh_enum_visibility(*_):
            if dtype_var.get() == "enum":
                enum_lbl.grid(row=2, column=0, sticky="e", padx=6, pady=4)
                enum_entry.grid(row=2, column=1, sticky="w", padx=6, pady=4)
            else:
                enum_lbl.grid_forget(); enum_entry.grid_forget()
        col_box.bind("<<ComboboxSelected>>", set_dtype_from_selected_column)
        dtype_box.bind("<<ComboboxSelected>>", refresh_enum_visibility)
        set_dtype_from_selected_column()
        btns = tk.Frame(dlg)
        btns.pack(pady=8)
        result = {"ok": False}
        def submit():
            name = col_var.get()
            new_dtype = dtype_var.get()
            enum_values = None
            if new_dtype == "enum":
                enum_values = [x.strip() for x in enum_var.get().split(",") if x.strip()]
                if not enum_values:
                    messagebox.showerror("Error", "Enum values cannot be empty"); return
            from models import Column as _Col
            validator = _Col(name, new_dtype, enum_values)
            try:
                for r in t.rows:
                    v = r.get(name)
                    if v is None:
                        continue
                    r[name] = validator.validate(v)
            except Exception as e:
                messagebox.showerror("Error", f"Cannot convert existing values: {e}")
                return
            for c in t.columns:
                if c.name == name:
                    c.dtype = new_dtype
                    c.enum_values = enum_values
                    break
            result["ok"] = True
            dlg.destroy()
        ttk.Button(btns, text="OK", command=submit, width=10).grid(row=0, column=0, padx=6)
        ttk.Button(btns, text="Cancel", command=dlg.destroy, width=10).grid(row=0, column=1, padx=6)
        self._center_dialog(dlg)
        self.wait_window(dlg)
        if result["ok"]:
            self.refresh_table_view()

    def delete_column(self):
        t = self.current_table()
        if not t:
            return
        sel = self.cols_tree.selection()
        name = None
        if sel:
            try:
                name = self.cols_tree.item(sel[0])["values"][0]
            except Exception:
                name = None
        if not name:
            name = simpledialog.askstring("Delete column", "Column name to delete:")
        if not name:
            return
        try:
            t.delete_column(name)
            self.refresh_table_view()
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def _prompt_row_values(self, t: Table, initial=None):
        dlg = tk.Toplevel(self)
        dlg.title("Row values")
        dlg.resizable(False, False)
        dlg.transient(self)
        dlg.grab_set()
        frm = tk.Frame(dlg)
        frm.pack(padx=12, pady=10, fill="both", expand=True)
        widgets = {}
        for i, c in enumerate(t.columns):
            tk.Label(frm, text=f"{c.name} ({c.dtype})").grid(row=i, column=0, sticky="e", padx=6, pady=4)
            init_val = "" if initial is None else ("" if initial.get(c.name) is None else str(initial.get(c.name)))
            if c.dtype == "enum" and c.enum_values:
                var = tk.StringVar(value=init_val if init_val in c.enum_values else (c.enum_values[0]))
                w = ttk.Combobox(frm, values=c.enum_values, textvariable=var, state="readonly", width=24)
                w.grid(row=i, column=1, sticky="w", padx=6, pady=4)
                widgets[c.name] = ("enum", var, c)
            else:
                var = tk.StringVar(value=init_val)
                w = tk.Entry(frm, textvariable=var, width=26)
                w.grid(row=i, column=1, sticky="w", padx=6, pady=4)
                widgets[c.name] = ("entry", var, c)
        btns = tk.Frame(dlg)
        btns.pack(pady=8)
        res = {"ok": False, "vals": None}
        def submit():
            vals = {}
            for name, (_kind, var, col) in widgets.items():
                raw = var.get()
                if raw == "":
                    vals[name] = None
                else:
                    try:
                        vals[name] = col.validate(raw)
                    except Exception as e:
                        messagebox.showerror("Validation error", f"{name}: {e}")
                        return
            res["ok"] = True
            res["vals"] = vals
            dlg.destroy()
        ttk.Button(btns, text="OK", command=submit, width=10).grid(row=0, column=0, padx=6)
        ttk.Button(btns, text="Cancel", command=dlg.destroy, width=10).grid(row=0, column=1, padx=6)
        try:
            frm.grid_slaves(row=0, column=1)[0].focus_set()
        except Exception:
            pass
        self._center_dialog(dlg)
        dlg.bind("<Return>", lambda e: submit())
        dlg.bind("<Escape>", lambda e: dlg.destroy())
        self.wait_window(dlg)
        return res["vals"] if res["ok"] else None

    def add_row(self):
        t = self.current_table()
        if not t:
            return
        vals = self._prompt_row_values(t)
        if vals is None:
            return
        try:
            t.add_row(vals)
            self.refresh_table_view()
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def edit_row(self):
        t = self.current_table()
        if not t:
            return
        sel = self.rows_tree.selection()
        if not sel:
            return
        idx = self.rows_tree.index(sel[0])
        vals = self._prompt_row_values(t, t.rows[idx])
        if vals is None:
            return
        try:
            t.edit_row(idx, vals)
            self.refresh_table_view()
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def delete_row(self):
        t = self.current_table()
        if not t:
            return
        sel = self.rows_tree.selection()
        if not sel:
            return
        idx = self.rows_tree.index(sel[0])
        t.delete_row(idx)
        self.refresh_table_view()

    def join_tables_dialog(self):
        if len(self.db.tables) < 2:
            messagebox.showerror("Join", "Need at least 2 tables")
            return
        names = self.db.list_tables()
        dlg = tk.Toplevel(self)
        dlg.title("Join tables")
        dlg.resizable(False, False)
        dlg.transient(self)
        dlg.grab_set()
        frm = tk.Frame(dlg)
        frm.pack(padx=12, pady=10)
        tk.Label(frm, text="Left table:").grid(row=0, column=0, sticky="e", padx=6, pady=4)
        left_var = tk.StringVar(value=names[0])
        left_box = ttk.Combobox(frm, values=names, textvariable=left_var, state="readonly", width=28)
        left_box.grid(row=0, column=1, sticky="w", padx=6, pady=4)
        tk.Label(frm, text="Right table:").grid(row=1, column=0, sticky="e", padx=6, pady=4)
        right_init = names[1] if len(names) > 1 else names[0]
        right_var = tk.StringVar(value=right_init)
        right_box = ttk.Combobox(frm, values=names, textvariable=right_var, state="readonly", width=28)
        right_box.grid(row=1, column=1, sticky="w", padx=6, pady=4)
        tk.Label(frm, text="Join key:").grid(row=2, column=0, sticky="e", padx=6, pady=4)
        key_var = tk.StringVar()
        key_box = ttk.Combobox(frm, values=[], textvariable=key_var, state="readonly", width=28)
        key_box.grid(row=2, column=1, sticky="w", padx=6, pady=4)
        def refresh_keys(*_):
            lt = self.db.get_table(left_var.get())
            rt = self.db.get_table(right_var.get())
            common = sorted(list(set(lt.column_names()).intersection(rt.column_names())))
            key_box["values"] = common
            if common:
                if key_var.get() not in common:
                    key_var.set(common[0])
            else:
                key_var.set("")
        left_box.bind("<<ComboboxSelected>>", refresh_keys)
        right_box.bind("<<ComboboxSelected>>", refresh_keys)
        refresh_keys()
        btns = tk.Frame(dlg)
        btns.pack(pady=8)
        result = {"ok": False}
        def submit():
            left = left_var.get()
            right = right_var.get()
            key = key_var.get().strip()
            if not key:
                messagebox.showerror("Join", "No common key between selected tables.")
                return
            try:
                res = join_tables(self.db.get_table(left), self.db.get_table(right), key)
                base = res.name
                i = 1
                while base in self.db.tables:
                    base = f"{res.name}_{i}"
                    i += 1
                res.name = base
                self.db.tables[res.name] = res
                result["ok"] = True
                dlg.destroy()
                messagebox.showinfo("Join", f"Join created as table '{res.name}'")
            except Exception as e:
                messagebox.showerror("Join error", str(e))
        ttk.Button(btns, text="OK", width=10, command=submit).grid(row=0, column=0, padx=6)
        ttk.Button(btns, text="Cancel", width=10, command=dlg.destroy).grid(row=0, column=1, padx=6)
        self._center_dialog(dlg)
        self.wait_window(dlg)
        if result["ok"]:
            cur = self.current_table().name if self.current_table() else None
            self.refresh_tables_list(select_name=cur)

def run():
    app = App()
    app.mainloop()

if __name__ == "__main__":
    run()
