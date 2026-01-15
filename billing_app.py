import tkinter as tk
from tkinter import ttk, messagebox, simpledialog, filedialog
from datetime import datetime, timedelta
import sqlite3
import os
import tempfile
import shutil
import json

try:
    # Date dropdown picker (pip install tkcalendar)
    from tkcalendar import DateEntry
except Exception:
    DateEntry = None

# PDF generation (pip install reportlab)
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib.units import cm

class BillingApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Billing Management System")
        self.root.geometry("1200x700")
        self.root.configure(bg='#f0f0f0')
        self.settings_path = os.path.join(os.path.dirname(__file__), "settings.json")
        
        # Initialize database
        self.init_database()
        
        # Create notebook for tabs
        self.notebook = ttk.Notebook(root)
        self.notebook.pack(fill='both', expand=True, padx=10, pady=10)
        
        # Create tabs
        self.create_billing_tab()
        self.create_view_tab()
        
    def init_database(self):
        """Initialize SQLite database"""
        db_path = os.path.join(os.path.dirname(__file__), 'billing_data.db')
        self.conn = sqlite3.connect(db_path)
        self.cursor = self.conn.cursor()
        
        # Create table if not exists
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS bills (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                bill_date TEXT NOT NULL,
                bill_no TEXT NOT NULL,
                supplier_name TEXT NOT NULL,
                buyer_name TEXT NOT NULL,
                payment_term INTEGER NOT NULL,
                overdue_days INTEGER,
                payment_date TEXT,
                bill_amount REAL NOT NULL,
                commission_percent REAL NOT NULL,
                commission_amount REAL NOT NULL,
                commission_received_amount REAL NOT NULL DEFAULT 0,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        # Migration: add missing columns on older databases
        self.cursor.execute("PRAGMA table_info(bills)")
        existing_cols = {row[1] for row in self.cursor.fetchall()}

        if "commission_received_amount" not in existing_cols:
            self.cursor.execute(
                "ALTER TABLE bills ADD COLUMN commission_received_amount REAL NOT NULL DEFAULT 0"
            )

        # Enforce uniqueness on bill_no. If old data has duplicates, clear it (per your request)
        try:
            self.cursor.execute(
                "CREATE UNIQUE INDEX IF NOT EXISTS idx_bills_bill_no_unique ON bills(bill_no)"
            )
        except sqlite3.IntegrityError:
            # Duplicate bill numbers exist; clear all old bills then retry.
            self.cursor.execute("DELETE FROM bills")
            self.cursor.execute("DROP INDEX IF EXISTS idx_bills_bill_no_unique")
            self.cursor.execute(
                "CREATE UNIQUE INDEX idx_bills_bill_no_unique ON bills(bill_no)"
            )
        self.conn.commit()
    
    def create_billing_tab(self):
        """Create the billing entry form tab"""
        billing_frame = ttk.Frame(self.notebook)
        self.notebook.add(billing_frame, text="New Bill Entry")
        
        # Main container with padding
        main_container = tk.Frame(billing_frame, bg='#f0f0f0')
        main_container.pack(fill='both', expand=True, padx=20, pady=20)
        
        # Title
        title_label = tk.Label(main_container, text="Bill Entry Form", 
                              font=('Arial', 18, 'bold'), bg='#f0f0f0')
        title_label.pack(pady=(0, 20))
        
        # Form frame
        form_frame = tk.Frame(main_container, bg='white', relief='raised', bd=2)
        form_frame.pack(fill='both', expand=True, padx=10, pady=10)
        
        # Form fields
        fields = [
            ("Bill Date:", "bill_date", "date"),
            ("Bill No:", "bill_no", "text"),
            ("Supplier Name:", "supplier_name", "text"),
            ("Buyer Name:", "buyer_name", "text"),
            ("Payment Term (days):", "payment_term", "text"),
            ("Payment Date:", "payment_date", "date"),
            ("Bill Amount:", "bill_amount", "text"),
            ("Commission Percent:", "commission_percent", "text"),
        ]

        self.entries = {}
        row = 0

        for label_text, field_name, field_type in fields:
            label = tk.Label(
                form_frame, text=label_text, font=('Arial', 10), bg='white', anchor='w'
            )
            label.grid(row=row, column=0, sticky='w', padx=20, pady=10)

            if field_type == "date" and DateEntry is not None:
                entry = DateEntry(
                    form_frame,
                    width=37,
                    date_pattern="dd/mm/y",
                    font=('Arial', 10),
                )
                entry.grid(row=row, column=1, padx=20, pady=10, sticky='w')
            else:
                entry = tk.Entry(form_frame, font=('Arial', 10), width=40)
                entry.grid(row=row, column=1, padx=20, pady=10, sticky='ew')

            self.entries[field_name] = entry
            row += 1
        
        # Configure grid weights
        form_frame.columnconfigure(1, weight=1)
        
        # Calculate button
        calc_frame = tk.Frame(main_container, bg='#f0f0f0')
        calc_frame.pack(pady=10)
        
        calc_btn = tk.Button(calc_frame, text="Calculate Commission", 
                           command=self.calculate_commission,
                           bg='#4CAF50', fg='white', font=('Arial', 10, 'bold'),
                           padx=20, pady=5)
        calc_btn.pack(side='left', padx=5)
        
        # Commission amount display
        self.commission_label = tk.Label(calc_frame, text="Commission Amount: Rs 0.00", 
                                        font=('Arial', 11, 'bold'), bg='#f0f0f0', fg='#2196F3')
        self.commission_label.pack(side='left', padx=20)
        
        # Overdue days display
        self.overdue_label = tk.Label(calc_frame, text="Overdue Days: 0", 
                                     font=('Arial', 11), bg='#f0f0f0', fg='#FF9800')
        self.overdue_label.pack(side='left', padx=20)

        # Commission received amount input
        commission_received_frame = tk.Frame(main_container, bg='#f0f0f0')
        commission_received_frame.pack(pady=10)
        
        commission_received_label = tk.Label(commission_received_frame, 
                                           text="Commission Received Amount:", 
                                           font=('Arial', 10), bg='#f0f0f0')
        commission_received_label.pack(side='left', padx=5)
        
        self.commission_received_entry = tk.Entry(commission_received_frame, 
                                                  font=('Arial', 10), width=20)
        self.commission_received_entry.pack(side='left', padx=5)
        self.commission_received_entry.insert(0, "0.00")
        
        # Auto-fill button to set to full commission
        auto_fill_btn = tk.Button(commission_received_frame, 
                                 text="Set to Full Commission", 
                                 command=self.auto_fill_commission_received,
                                 bg='#9C27B0', fg='white', font=('Arial', 9),
                                 padx=10, pady=3)
        auto_fill_btn.pack(side='left', padx=5)
        
        # Buttons frame
        button_frame = tk.Frame(main_container, bg='#f0f0f0')
        button_frame.pack(pady=20)
        
        save_btn = tk.Button(button_frame, text="Save Bill", 
                           command=self.save_bill,
                           bg='#2196F3', fg='white', font=('Arial', 11, 'bold'),
                           padx=30, pady=10, width=15)
        save_btn.pack(side='left', padx=10)
        
        clear_btn = tk.Button(button_frame, text="Clear Form", 
                            command=self.clear_form,
                            bg='#FF9800', fg='white', font=('Arial', 11, 'bold'),
                            padx=30, pady=10, width=15)
        clear_btn.pack(side='left', padx=10)
        
        demo_btn = tk.Button(button_frame, text="Load Demo Data", 
                            command=self.load_demo_data,
                            bg='#9C27B0', fg='white', font=('Arial', 11, 'bold'),
                            padx=30, pady=10, width=15)
        demo_btn.pack(side='left', padx=10)

        settings_btn = tk.Button(
            button_frame,
            text="Company Settings",
            command=self.open_company_settings,
            bg='#607D8B',
            fg='white',
            font=('Arial', 11, 'bold'),
            padx=30,
            pady=10,
            width=15,
        )
        settings_btn.pack(side='left', padx=10)
    
    def create_view_tab(self):
        """Create the view/search bills tab"""
        view_frame = ttk.Frame(self.notebook)
        self.notebook.add(view_frame, text="View Bills")
        
        # Search frame
        search_frame = tk.Frame(view_frame, bg='#f0f0f0')
        search_frame.pack(fill='x', padx=10, pady=10)
        
        search_label = tk.Label(search_frame, text="Global Search:", 
                               font=('Arial', 10), bg='#f0f0f0')
        search_label.pack(side='left', padx=5)
        
        self.search_entry = tk.Entry(search_frame, font=('Arial', 10), width=30)
        self.search_entry.pack(side='left', padx=5)
        self.search_entry.bind('<KeyRelease>', self.apply_filters)
        
        search_btn = tk.Button(search_frame, text="Search", 
                              command=self.apply_filters,
                              bg='#2196F3', fg='white', font=('Arial', 10))
        search_btn.pack(side='left', padx=5)
        
        refresh_btn = tk.Button(search_frame, text="Refresh", 
                               command=self.load_bills,
                               bg='#4CAF50', fg='white', font=('Arial', 10))
        refresh_btn.pack(side='left', padx=5)

        clear_filters_btn = tk.Button(
            search_frame,
            text="Clear Filters",
            command=self.clear_filters,
            bg="#9E9E9E",
            fg="white",
            font=("Arial", 10),
        )
        clear_filters_btn.pack(side="left", padx=5)

        # Per-column filters
        filters_frame = tk.LabelFrame(view_frame, text="Column Filters", padx=10, pady=10)
        filters_frame.pack(fill="x", padx=10, pady=(0, 10))

        self.filter_vars = {}
        filter_defs = [
            ("Bill Date", "bill_date"),
            ("Bill No", "bill_no"),
            ("Supplier", "supplier_name"),
            ("Buyer", "buyer_name"),
            ("Payment Term", "payment_term"),
            ("Overdue Days", "overdue_days"),
            ("Payment Date", "payment_date"),
            ("Bill Amount", "bill_amount"),
            ("Commission %", "commission_percent"),
            ("Commission Amount", "commission_amount"),
            ("Commission Received", "commission_received_amount"),
        ]

        for i, (label, key) in enumerate(filter_defs):
            r = i // 4
            c = (i % 4) * 2
            tk.Label(filters_frame, text=f"{label}:", anchor="w").grid(row=r, column=c, sticky="w", padx=5, pady=4)
            v = tk.StringVar()
            e = tk.Entry(filters_frame, textvariable=v, width=18)
            e.grid(row=r, column=c + 1, sticky="w", padx=5, pady=4)
            e.bind("<KeyRelease>", self.apply_filters)
            self.filter_vars[key] = v
        
        # Treeview for displaying bills
        tree_frame = tk.Frame(view_frame)
        tree_frame.pack(fill='both', expand=True, padx=10, pady=10)
        
        # Scrollbars
        scrollbar_y = ttk.Scrollbar(tree_frame, orient='vertical')
        scrollbar_x = ttk.Scrollbar(tree_frame, orient='horizontal')
        
        # Treeview
        columns = (
            'Bill Date', 'Bill No', 'Supplier', 'Buyer', 'Payment Term',
            'Overdue Days', 'Payment Date', 'Bill Amount', 'Commission %',
            'Commission Amount', 'Commission Received'
        )
        
        self.tree = ttk.Treeview(tree_frame, columns=columns, show='headings', 
                                yscrollcommand=scrollbar_y.set,
                                xscrollcommand=scrollbar_x.set)
        
        scrollbar_y.config(command=self.tree.yview)
        scrollbar_x.config(command=self.tree.xview)
        
        # Configure column headings and widths
        column_widths = {
            'Bill Date': 100,
            'Bill No': 80,
            'Supplier': 120,
            'Buyer': 120,
            'Payment Term': 100,
            'Overdue Days': 100,
            'Payment Date': 100,
            'Bill Amount': 100,
            'Commission %': 100,
            'Commission Amount': 120,
            'Commission Received': 140,
        }
        
        for col in columns:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=column_widths.get(col, 100), anchor='center')
        
        # Pack treeview and scrollbars
        self.tree.grid(row=0, column=0, sticky='nsew')
        scrollbar_y.grid(row=0, column=1, sticky='ns')
        scrollbar_x.grid(row=1, column=0, sticky='ew')
        
        tree_frame.grid_rowconfigure(0, weight=1)
        tree_frame.grid_columnconfigure(0, weight=1)
        
        # Action buttons
        action_frame = tk.Frame(view_frame, bg='#f0f0f0')
        action_frame.pack(fill='x', padx=10, pady=10)
        
        delete_btn = tk.Button(action_frame, text="Delete Selected", 
                              command=self.delete_bill,
                              bg='#f44336', fg='white', font=('Arial', 10, 'bold'),
                              padx=20, pady=5)
        delete_btn.pack(side='left', padx=5)

        pdf_btn = tk.Button(action_frame, text="Export Selected to PDF",
                            command=self.export_selected_to_pdf,
                            bg='#673AB7', fg='white', font=('Arial', 10, 'bold'),
                            padx=20, pady=5)
        pdf_btn.pack(side='left', padx=5)
        
        # Load initial data
        self.load_bills()
    
    def parse_date(self, date_str):
        """Parse date string in DD/MM/YYYY format"""
        try:
            return datetime.strptime(date_str.strip(), '%d/%m/%Y')
        except:
            try:
                return datetime.strptime(date_str.strip(), '%d-%m-%Y')
            except:
                return None
    
    def format_date(self, date_obj):
        """Format date object to DD/MM/YYYY string"""
        if date_obj:
            return date_obj.strftime('%d/%m/%Y')
        return ''

    def _get_entry_value(self, field_name):
        w = self.entries.get(field_name)
        if w is None:
            return ""
        try:
            return w.get().strip()
        except Exception:
            return ""

    def _set_entry_value(self, field_name, value):
        w = self.entries.get(field_name)
        if w is None:
            return
        try:
            if hasattr(w, "delete") and hasattr(w, "insert"):
                w.delete(0, tk.END)
                w.insert(0, value)
        except Exception:
            pass

    def _default_settings(self):
        return {
            "company_name": "Your Company Name",
            "company_phone": "+91-XXXXXXXXXX",
            "company_address": "Address line 1, Address line 2",
        }

    def load_settings(self):
        try:
            if os.path.exists(self.settings_path):
                with open(self.settings_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                base = self._default_settings()
                for k in list(base.keys()):
                    if k in data:
                        base[k] = str(data[k])
                return base
        except Exception:
            pass
        return self._default_settings()

    def save_settings(self, settings):
        with open(self.settings_path, "w", encoding="utf-8") as f:
            json.dump(settings, f, ensure_ascii=False, indent=2)

    def open_company_settings(self):
        settings = self.load_settings()

        win = tk.Toplevel(self.root)
        win.title("Company Settings")
        win.geometry("500x260")
        win.transient(self.root)
        win.grab_set()

        frame = tk.Frame(win, padx=15, pady=15)
        frame.pack(fill="both", expand=True)

        tk.Label(frame, text="Company Name").grid(row=0, column=0, sticky="w", pady=6)
        name_e = tk.Entry(frame, width=45)
        name_e.grid(row=0, column=1, sticky="w", pady=6)
        name_e.insert(0, settings.get("company_name", ""))

        tk.Label(frame, text="Phone").grid(row=1, column=0, sticky="w", pady=6)
        phone_e = tk.Entry(frame, width=45)
        phone_e.grid(row=1, column=1, sticky="w", pady=6)
        phone_e.insert(0, settings.get("company_phone", ""))

        tk.Label(frame, text="Address").grid(row=2, column=0, sticky="w", pady=6)
        addr_e = tk.Entry(frame, width=45)
        addr_e.grid(row=2, column=1, sticky="w", pady=6)
        addr_e.insert(0, settings.get("company_address", ""))

        def on_save():
            new_settings = {
                "company_name": name_e.get().strip(),
                "company_phone": phone_e.get().strip(),
                "company_address": addr_e.get().strip(),
            }
            self.save_settings(new_settings)
            messagebox.showinfo("Saved", "Company settings updated.")
            win.destroy()

        btns = tk.Frame(frame, pady=10)
        btns.grid(row=3, column=0, columnspan=2, sticky="e")

        tk.Button(btns, text="Cancel", command=win.destroy, width=10).pack(side="right", padx=6)
        tk.Button(btns, text="Save", command=on_save, bg="#4CAF50", fg="white", width=10).pack(side="right")
    
    def calculate_commission(self):
        """Calculate commission amount and overdue days"""
        try:
            bill_amount_str = self._get_entry_value('bill_amount')
            commission_percent_str = self._get_entry_value('commission_percent')
            
            if not bill_amount_str or not commission_percent_str:
                return
            
            bill_amount = float(bill_amount_str)
            commission_percent = float(commission_percent_str)
            commission_amount = (bill_amount * commission_percent) / 100
            
            self.commission_label.config(text=f"Commission Amount: Rs {commission_amount:,.2f}")
            
            # Auto-update commission received to full amount if empty or zero
            if hasattr(self, "commission_received_entry"):
                current_val = self.commission_received_entry.get().strip()
                if not current_val or float(current_val or 0) == 0:
                    self.commission_received_entry.delete(0, tk.END)
                    self.commission_received_entry.insert(0, f"{commission_amount:.2f}")
            
            # Calculate overdue days
            bill_date_str = self._get_entry_value('bill_date')
            payment_date_str = self._get_entry_value('payment_date')
            payment_term_str = self._get_entry_value('payment_term')
            
            if bill_date_str and payment_term_str:
                bill_date = self.parse_date(bill_date_str)
                if bill_date:
                    due_date = bill_date + timedelta(days=int(payment_term_str))
                    
                    if payment_date_str:
                        payment_date = self.parse_date(payment_date_str)
                        if payment_date:
                            overdue = (payment_date - due_date).days
                            self.overdue_label.config(text=f"Overdue Days: {overdue if overdue > 0 else 0}")
                        else:
                            # Calculate from today if payment date not provided
                            overdue = (datetime.now() - due_date).days
                            self.overdue_label.config(text=f"Overdue Days: {overdue if overdue > 0 else 0}")
                    else:
                        # Calculate from today
                        overdue = (datetime.now() - due_date).days
                        self.overdue_label.config(text=f"Overdue Days: {overdue if overdue > 0 else 0}")
        
        except ValueError:
            pass
    
    def auto_fill_commission_received(self):
        """Auto-fill commission received amount with full commission"""
        try:
            bill_amount_str = self._get_entry_value('bill_amount')
            commission_percent_str = self._get_entry_value('commission_percent')
            
            if bill_amount_str and commission_percent_str:
                bill_amount = float(bill_amount_str)
                commission_percent = float(commission_percent_str)
                commission_amount = (bill_amount * commission_percent) / 100
                
                if hasattr(self, "commission_received_entry"):
                    self.commission_received_entry.delete(0, tk.END)
                    self.commission_received_entry.insert(0, f"{commission_amount:.2f}")
        except ValueError:
            pass
    
    def save_bill(self):
        """Save bill to database"""
        try:
            # Get and validate all fields
            bill_date = self._get_entry_value('bill_date')
            bill_no = self._get_entry_value('bill_no')
            supplier_name = self._get_entry_value('supplier_name')
            buyer_name = self._get_entry_value('buyer_name')
            payment_term = self._get_entry_value('payment_term')
            payment_date = self._get_entry_value('payment_date')
            bill_amount = self._get_entry_value('bill_amount')
            commission_percent = self._get_entry_value('commission_percent')
            # Get commission received amount (defaults to full commission if not set)
            commission_received_str = self.commission_received_entry.get().strip()
            if not commission_received_str:
                commission_received_str = "0"
            try:
                commission_received_amount = float(commission_received_str)
            except ValueError:
                commission_received_amount = 0.0
            
            # Validate required fields
            if not all([bill_date, bill_no, supplier_name, buyer_name, payment_term, 
                       bill_amount, commission_percent]):
                messagebox.showerror("Error", "Please fill all required fields!")
                return
            
            # Parse dates
            bill_date_obj = self.parse_date(bill_date)
            if not bill_date_obj:
                messagebox.showerror("Error", "Invalid bill date format! Use DD/MM/YYYY")
                return
            
            payment_date_obj = None
            if payment_date:
                payment_date_obj = self.parse_date(payment_date)
                if not payment_date_obj:
                    messagebox.showerror("Error", "Invalid payment date format! Use DD/MM/YYYY")
                    return
            
            # Calculate overdue days
            due_date = bill_date_obj + timedelta(days=int(payment_term))
            overdue_days = 0
            if payment_date_obj:
                overdue_days = max(0, (payment_date_obj - due_date).days)
            else:
                overdue_days = max(0, (datetime.now() - due_date).days)
            
            # Calculate commission
            bill_amount_float = float(bill_amount)
            commission_percent_float = float(commission_percent)
            commission_amount = (bill_amount_float * commission_percent_float) / 100
            
            # Default commission_received_amount to full commission if not set
            if commission_received_amount == 0:
                commission_received_amount = commission_amount
            
            # Save to database
            self.cursor.execute('''
                INSERT INTO bills (bill_date, bill_no, supplier_name, buyer_name,
                                 payment_term, overdue_days, payment_date,
                                 bill_amount, commission_percent, commission_amount,
                                 commission_received_amount)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                self.format_date(bill_date_obj),
                bill_no,
                supplier_name,
                buyer_name,
                int(payment_term),
                int(overdue_days),
                self.format_date(payment_date_obj) if payment_date_obj else None,
                bill_amount_float,
                commission_percent_float,
                commission_amount,
                commission_received_amount,
            ))
            
            self.conn.commit()
            messagebox.showinfo("Success", "Bill saved successfully!")
            self.clear_form()
            self.load_bills()
            self.notebook.select(1)  # Switch to view tab
        
        except ValueError as e:
            messagebox.showerror("Error", f"Invalid number format: {str(e)}")
        except sqlite3.IntegrityError:
            messagebox.showerror("Error", f"Bill No '{bill_no}' already exists. Please use a unique Bill No.")
        except Exception as e:
            messagebox.showerror("Error", f"Error saving bill: {str(e)}")
    
    def clear_form(self):
        """Clear all form fields"""
        for k in list(self.entries.keys()):
            self._set_entry_value(k, "")
        self.commission_label.config(text="Commission Amount: Rs 0.00")
        self.overdue_label.config(text="Overdue Days: 0")
        if hasattr(self, "commission_received_entry"):
            self.commission_received_entry.delete(0, tk.END)
            self.commission_received_entry.insert(0, "0.00")
    
    def load_demo_data(self):
        """Load demo data for testing"""
        # Sample data from the image
        demo_data = {
            'bill_date': '01/01/2025',
            'bill_no': '2',
            'supplier_name': 'Anamika',
            'buyer_name': 'kunal textile',
            'payment_term': '90',
            'payment_date': '01/08/2025',
            'bill_amount': '22000',
            'commission_percent': '1'
        }
        
        # Populate form fields
        for field_name, value in demo_data.items():
            self._set_entry_value(field_name, value)
        
        # Calculate commission and overdue days (this will auto-fill commission_received)
        self.calculate_commission()
        messagebox.showinfo("Demo Data", "Demo data loaded! Click 'Calculate Commission' to see calculations.")
    
    def load_bills(self):
        """Load all bills from database"""
        # Clear existing items
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        # Fetch all bills
        self.cursor.execute('''
            SELECT bill_date, bill_no, supplier_name, buyer_name, payment_term,
                   overdue_days, payment_date, bill_amount, commission_percent,
                   commission_amount, commission_received_amount
            FROM bills
            ORDER BY bill_date DESC, bill_no DESC
        ''')
        
        bills = self.cursor.fetchall()
        for bill in bills:
            # Format the data for display
            formatted_bill = list(bill)  # 11 cols
            formatted_bill[7] = f"Rs {bill[7]:,.2f}"  # Bill amount
            formatted_bill[8] = f"{bill[8]}%"  # Commission percent
            formatted_bill[9] = f"Rs {bill[9]:,.2f}"  # Commission amount
            formatted_bill[10] = f"Rs {bill[10]:,.2f}"  # Commission received
            formatted_bill[5] = bill[5] if bill[5] is not None else 0  # Overdue days
            
            self.tree.insert('', 'end', values=formatted_bill)
    
    def apply_filters(self, event=None):
        """Apply global + per-column filters and refresh the table."""
        search_term = (self.search_entry.get() if hasattr(self, "search_entry") else "").strip().lower()

        clauses = []
        params = []

        if search_term:
            clauses.append(
                "("
                "LOWER(bill_no) LIKE ? OR LOWER(supplier_name) LIKE ? OR LOWER(buyer_name) LIKE ?"
                ")"
            )
            params.extend([f"%{search_term}%"] * 3)

        # Per-column filters (use LIKE on text, and CAST for numeric fields)
        for key, var in getattr(self, "filter_vars", {}).items():
            val = var.get().strip().lower()
            if not val:
                continue

            if key in ("payment_term", "overdue_days", "bill_amount", "commission_percent", "commission_amount", "commission_received_amount"):
                clauses.append(f"LOWER(CAST({key} AS TEXT)) LIKE ?")
            else:
                clauses.append(f"LOWER({key}) LIKE ?")
            params.append(f"%{val}%")

        where_sql = ""
        if clauses:
            where_sql = "WHERE " + " AND ".join(clauses)

        sql = f'''
            SELECT bill_date, bill_no, supplier_name, buyer_name, payment_term,
                   overdue_days, payment_date, bill_amount, commission_percent,
                   commission_amount, commission_received_amount
            FROM bills
            {where_sql}
            ORDER BY bill_date DESC, bill_no DESC
        '''

        # Clear existing items
        for item in self.tree.get_children():
            self.tree.delete(item)

        self.cursor.execute(sql, params)
        bills = self.cursor.fetchall()
        for bill in bills:
            formatted_bill = list(bill)
            formatted_bill[7] = f"Rs {bill[7]:,.2f}"
            formatted_bill[8] = f"{bill[8]}%"
            formatted_bill[9] = f"Rs {bill[9]:,.2f}"
            formatted_bill[10] = f"Rs {bill[10]:,.2f}"
            formatted_bill[5] = bill[5] if bill[5] is not None else 0
            self.tree.insert('', 'end', values=formatted_bill)

    def clear_filters(self):
        """Clear all filters and reload full list."""
        if hasattr(self, "search_entry"):
            self.search_entry.delete(0, tk.END)
        for v in getattr(self, "filter_vars", {}).values():
            v.set("")
        self.load_bills()
    
    def delete_bill(self):
        """Delete selected bill"""
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Warning", "Please select a bill to delete!")
            return
        
        item = self.tree.item(selected[0])
        bill_no = item['values'][1]
        
        confirm = messagebox.askyesno("Confirm", f"Delete bill {bill_no}?")
        if confirm:
            try:
                self.cursor.execute('DELETE FROM bills WHERE bill_no = ?', (bill_no,))
                self.conn.commit()
                messagebox.showinfo("Success", "Bill deleted successfully!")
                self.load_bills()
            except Exception as e:
                messagebox.showerror("Error", f"Error deleting bill: {str(e)}")

    def export_selected_to_pdf(self):
        """Preview a PDF bill for the selected row, then optionally save it."""
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Warning", "Please select a bill to export!")
            return

        item = self.tree.item(selected[0])
        values = item.get('values') or []
        if len(values) < 11:
            messagebox.showerror("Error", "Selected row data is incomplete.")
            return

        bill_data = {
            "Bill Date": values[0],
            "Bill No": values[1],
            "Supplier Name": values[2],
            "Buyer Name": values[3],
            "Payment Term": values[4],
            "Overdue Days": values[5],
            "Payment Date": values[6] if values[6] else "",
            "Bill Amount": values[7].replace("Rs ", "").replace(",", ""),
            "Commission Percent": values[8].replace("%", ""),
            "Commission Amount": values[9].replace("Rs ", "").replace(",", ""),
            "Commission Received Amount": values[10].replace("Rs ", "").replace(",", ""),
        }

        default_name = f"Bill_{values[1]}.pdf"

        tmp_dir = tempfile.mkdtemp(prefix="billing_pdf_")
        tmp_pdf = os.path.join(tmp_dir, default_name)

        try:
            # Generate to temp and open for preview
            self._generate_bill_pdf(tmp_pdf, bill_data)
            try:
                os.startfile(tmp_pdf)  # Windows preview (default PDF viewer)
            except Exception:
                # If startfile fails, still allow saving.
                pass

            save_now = messagebox.askyesno(
                "Preview Ready",
                "PDF preview opened.\n\nDo you want to save this PDF now?"
            )
            if not save_now:
                return

            save_path = filedialog.asksaveasfilename(
                title="Save PDF",
                defaultextension=".pdf",
                initialfile=default_name,
                filetypes=[("PDF files", "*.pdf")],
            )
            if not save_path:
                return

            shutil.copyfile(tmp_pdf, save_path)
            messagebox.showinfo("Success", f"PDF saved:\n{save_path}")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to generate/preview PDF: {str(e)}")
        finally:
            try:
                shutil.rmtree(tmp_dir, ignore_errors=True)
            except Exception:
                pass

    def _generate_bill_pdf(self, file_path, bill_data):
        """Create a simple, clean PDF invoice layout using reportlab."""
        c = canvas.Canvas(file_path, pagesize=A4)
        width, height = A4

        # Get company settings
        settings = self.load_settings()

        # Header
        c.setFont("Helvetica-Bold", 18)
        c.drawString(2 * cm, height - 2.5 * cm, "BILL / INVOICE")

        c.setFont("Helvetica", 10)
        c.drawString(2 * cm, height - 3.3 * cm, f"Generated on: {datetime.now().strftime('%d/%m/%Y %H:%M')}")

        # Company info from settings
        c.setFont("Helvetica-Bold", 12)
        c.drawString(2 * cm, height - 4.3 * cm, settings.get("company_name", "Your Company Name"))
        c.setFont("Helvetica", 10)
        c.drawString(2 * cm, height - 4.9 * cm, settings.get("company_address", "Address line 1, Address line 2"))
        c.drawString(2 * cm, height - 5.5 * cm, f"Phone: {settings.get('company_phone', '+91-XXXXXXXXXX')}")

        # Divider
        c.line(2 * cm, height - 6.2 * cm, width - 2 * cm, height - 6.2 * cm)

        # Bill info table (label/value pairs)
        y = height - 7.2 * cm
        left_x = 2 * cm
        label_w = 6.0 * cm
        value_x = left_x + label_w
        row_h = 0.8 * cm

        c.setFont("Helvetica-Bold", 11)
        c.drawString(left_x, y, "Bill Details")
        y -= 0.9 * cm

        c.setFont("Helvetica", 10)
        
        # Format bill data for display
        formatted_data = {}
        for label, value in bill_data.items():
            if label == "Bill Amount" or label == "Commission Amount" or label == "Commission Received Amount":
                try:
                    val = float(str(value).replace(",", "").replace("Rs ", "").strip())
                    formatted_data[label] = f"Rs {val:,.2f}"
                except:
                    formatted_data[label] = str(value)
            elif label == "Commission Percent":
                formatted_data[label] = f"{value}%"
            else:
                formatted_data[label] = str(value)
        
        for label, value in formatted_data.items():
            if y < 3.0 * cm:
                c.showPage()
                y = height - 2.5 * cm
                c.setFont("Helvetica", 10)

            c.setFont("Helvetica-Bold", 10)
            c.drawString(left_x, y, f"{label}:")
            c.setFont("Helvetica", 10)
            c.drawString(value_x, y, str(value))
            y -= row_h

        # Footer
        c.setFont("Helvetica", 9)
        c.drawString(2 * cm, 1.8 * cm, "This is a computer-generated bill.")
        c.save()
    
    def __del__(self):
        """Close database connection"""
        if hasattr(self, 'conn'):
            self.conn.close()


def main():
    root = tk.Tk()
    app = BillingApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
