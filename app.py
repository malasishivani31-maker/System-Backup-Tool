import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext, ttk, simpledialog
import os, zipfile, datetime, logging, threading
import pyzipper  # for encrypted zip

# Logger setup
logger = logging.getLogger()
logger.setLevel(logging.INFO)
log_handler = logging.FileHandler('backup_logs.txt')
log_handler.setFormatter(logging.Formatter('%(asctime)s - %(levelname)s - %(message)s'))
logger.addHandler(log_handler)


class TextHandler(logging.Handler):

    def __init__(self, text_widget):
        super().__init__()
        self.text_widget = text_widget
    def emit(self, record):
        msg = self.format(record)
        def append():
            self.text_widget.configure(state='normal')
            self.text_widget.insert(tk.END, msg + "\n")
            self.text_widget.configure(state='disabled')
            self.text_widget.yview(tk.END)
        self.text_widget.after(0, append)

def ask_password():
    # Custom password prompt using simpledialog
    popup = tk.Toplevel()
    popup.title("Enter Password")
    popup.geometry("400x150")
    popup.grab_set()  # Make it modal

    tk.Label(popup, text="Enter encryption password:", font=("Segoe UI", 12)).pack(pady=10)
    password_var = tk.StringVar()
    entry = tk.Entry(popup, textvariable=password_var, show="*", font=("Segoe UI", 12), width=30)
    entry.pack(pady=5)
    entry.focus()

    result = []

    def on_ok():
        result.append(password_var.get())
        popup.destroy()

    def on_cancel():
        popup.destroy()

    tk.Button(popup, text="OK", width=10, command=on_ok).pack(side='left', padx=40, pady=15)
    tk.Button(popup, text="Cancel", width=10, command=on_cancel).pack(side='right', padx=40, pady=15)

    popup.wait_window()  # Wait for user input
    return result[0] if result else None


def zip_folder_encrypted(src_folder, output_zip, password, progress_callback=None):
    try:
        all_files = []
        for root, _, files in os.walk(src_folder):
            for f in files:
                all_files.append(os.path.join(root, f))
        total = len(all_files)

        with pyzipper.AESZipFile(output_zip, 'w', compression=pyzipper.ZIP_DEFLATED,
                                 encryption=pyzipper.WZ_AES) as zf:
            zf.setpassword(password.encode())
            zf.setencryption(pyzipper.WZ_AES, nbits=256)
            for i, f in enumerate(all_files, 1):
                arcname = os.path.relpath(f, src_folder)
                zf.write(f, arcname)
                if progress_callback:
                    progress_callback(i, total)

        logger.info(f"Encrypted backup: {src_folder} -> {output_zip}")
        return True
    except Exception as e:
        logger.error(f"Encrypted backup error: {e}")
        return False

def restore_encrypted_backup(zip_file, dest_folder, password, progress_callback=None):
    try:
        if not zipfile.is_zipfile(zip_file):
            raise ValueError("Not a valid zip file")

        with pyzipper.AESZipFile(zip_file) as zf:
            zf.setpassword(password.encode())
            members = zf.infolist()
            total = len(members)

            for i, m in enumerate(members, 1):
                zf.extract(m, dest_folder)
                if progress_callback:
                    progress_callback(i, total)

        logger.info(f"Encrypted restore: {zip_file} -> {dest_folder}")
        return True
    except Exception as e:
        logger.error(f"Encrypted restore error: {e}")
        messagebox.showerror("Restore Error", f"An error occurred:\n{e}")
        return False

def zip_folder(src_folder, output_zip, progress_callback=None):
    try:
        all_files = []
        for root, _, files in os.walk(src_folder):
            for f in files:
                all_files.append(os.path.join(root, f))
        total = len(all_files)
        with zipfile.ZipFile(output_zip, 'w', zipfile.ZIP_DEFLATED) as zf:
            for i, f in enumerate(all_files, 1):
                arcname = os.path.relpath(f, src_folder)
                zf.write(f, arcname)
                if progress_callback:
                    progress_callback(i, total)
        logger.info(f"Backup folder: {src_folder} -> {output_zip}")
        return True
    except Exception as e:
        logger.error(f"Backup error: {e}")
        return False

def restore_backup(zip_file, dest_folder, progress_callback=None):
    try:
        if not zipfile.is_zipfile(zip_file):
            raise ValueError("Not a valid zip file")
        with zipfile.ZipFile(zip_file, 'r') as zf:
            members = zf.infolist()
            total = len(members)
            for i, m in enumerate(members, 1):
                zf.extract(m, dest_folder)
                if progress_callback:
                    progress_callback(i, total)
        logger.info(f"Restore: {zip_file} -> {dest_folder}")
        return True
    except Exception as e:
        logger.error(f"Restore error: {e}")
        messagebox.showerror("Restore Error", f"An error occurred:\n{e}")
        return False
class Tooltip:
    def __init__(self, widget, text):
        self.widget = widget
        self.text = text
        self.tip = None
        widget.bind("<Enter>", self.show_tip)
        widget.bind("<Leave>", self.hide_tip)
    def show_tip(self, event=None):
        if self.tip or not self.text:
            return
        x = self.widget.winfo_rootx() + 20
        y = self.widget.winfo_rooty() + self.widget.winfo_height() + 10
        self.tip = tw = tk.Toplevel(self.widget)
        tw.wm_overrideredirect(True)
        tw.wm_geometry(f"+{x}+{y}")
        label = tk.Label(tw, text=self.text, bg="#ffffe0", relief="solid", borderwidth=1,
                         font=("Segoe UI", 9))
        label.pack(ipadx=5, ipady=3)
    def hide_tip(self, event=None):
        if self.tip:
            self.tip.destroy()
            self.tip = None

class BackupApp:
    def __init__(self, root):
        self.root = root
        root.title("Smart Backup Tool - Enhanced")
        root.geometry("1020x800")
        root.resizable(True, True)
        self.backup_history = []

        # Colors & fonts
        self.dark_theme = {
            'bg_main': "#2C2F33", 'bg_frame': "#99AAB5", 'btn_backup_bg': "#FAA61A",
            'btn_restore_bg': "#1ABC9C", 'text_color': "#FFFFFF"
        }
        self.light_theme = {
            'bg_main': "#F0F0F0", 'bg_frame': "#FFFFFF", 'btn_backup_bg': "#F4A261",
            'btn_restore_bg': "#2A9D8F", 'text_color': "#333333"
        }
        self.theme = self.dark_theme

        self.status_text = tk.StringVar(value="Status: Ready")
        self.backup_history = []
        self.source_folder = ""
        self.selected_files = []
        self.destination_folder = ""
        self.zip_file = ""
        self.restore_folder = ""

        self.build_main_frame()

    def update_colors(self):
        c = self.theme
        self.root.configure(bg=c['bg_main'])
        if hasattr(self, 'main_frame'):
            self.main_frame.configure(bg=c['bg_frame'])
            for w in self.main_frame.winfo_children():
                try: w.configure(bg=c['bg_frame'], fg=c['text_color'])
                except: pass
            self.status_label.configure(fg=c['text_color'])
        if hasattr(self, 'backup_frame'):
            self.backup_frame.configure(bg=c['bg_frame'])
        if hasattr(self, 'restore_frame'):
            self.restore_frame.configure(bg=c['bg_frame'])

    def toggle_theme(self):
        self.theme = self.light_theme if self.theme == self.dark_theme else self.dark_theme
        self.update_colors()

    def build_main_frame(self):
        self.clear_frames()
        c = self.theme
        f = tk.Frame(self.root, bg=c['bg_frame'], bd=5, relief="ridge")
        f.place(relx=0.5, rely=0.5, anchor='center', width=1300, height=680)
        self.main_frame = f
        tk.Label(f, text="\U0001F6E1 Smart Backup Tool",
             font=("Segoe UI", 30, "bold"), fg=c['text_color'], bg=c['bg_frame']).pack(pady=(40, 20))

    # ✅ Create a sub-frame for horizontal button layout
        btn_row = tk.Frame(f, bg=c['bg_frame'])
        btn_row.pack(pady=20)

        b1 = tk.Button(btn_row, text="BACKUP IT", width=20, height=3,
                   bg=c['btn_backup_bg'], fg="black", font=("Segoe UI", 14, "bold"),
                   relief="raised", bd=4, command=self.build_backup_frame, cursor='hand2')
        b1.grid(row=0, column=0, padx=15)
        Tooltip(b1, "Go to Backup Panel")

        b2 = tk.Button(btn_row, text="RESTORE :)", width=20, height=3,
                   bg=c['btn_restore_bg'], fg="black", font=("Segoe UI", 14, "bold"),
                   relief="raised", bd=4, command=self.build_restore_frame, cursor='hand2')
        b2.grid(row=0, column=1, padx=15)
        Tooltip(b2, "Go to Restore Panel")

        b3 = tk.Button(btn_row, text="SCHEDULE BACKUP", width=20, height=3,
                   bg="#F9C74F", fg="black", font=("Segoe UI", 14, "bold"),
                   relief="raised", bd=4, command=self.build_schedule_frame, cursor='hand2')
        b3.grid(row=0, column=2, padx=15)
        Tooltip(b3, "Schedule backups automatically")

        tbtn = tk.Button(f, text="Toggle Light/Dark Theme", bg=c['bg_main'], fg=c['text_color'],
                         font=("Segoe UI", 12), relief="ridge", command=self.toggle_theme)
        tbtn.pack(pady=5)
        Tooltip(tbtn, "Toggle Theme")

        tk.Label(f, text="Recent Backups:", font=("Segoe UI", 14, "bold"),
                 fg=c['text_color'], bg=c['bg_frame']).pack(pady=5)
        self.recent_list = tk.Listbox(f, height=6, width=60, font=("Segoe UI", 11))
        self.recent_list.pack()

        rb = tk.Button(f, text="Restore Selected Backup",
                      bg="#1ABC9C", fg="black", font=("Segoe UI", 12, "bold"),
                       command=self.quick_restore_selected)
        rb.pack(pady=10)
        Tooltip(rb, "Restore the selected backup from list")

        self.status_label = tk.Label(f, textvariable=self.status_text,
                                     font=("Segoe UI", 13, "italic"),
                                     fg="#99AAB5" if self.theme == self.dark_theme else "#333333",
                                     bg=c['bg_frame'])
        self.status_label.pack(side='bottom', pady=10)

        self.update_backup_history_list()

    def update_backup_history_list(self):
        self.recent_list.delete(0, tk.END)
        for fname, dt in reversed(self.backup_history[-10:]):
            self.recent_list.insert(tk.END, f"{dt.strftime('%Y-%m-%d %H:%M:%S')} - {fname}")


    def quick_restore_selected(self):
        sel = self.recent_list.curselection()
        if not sel:
            messagebox.showwarning("Select Backup", "Please select a backup to restore.")
            return
        fname = self.backup_history[-(sel[0]+1)][0]
        if not os.path.exists(fname):
            messagebox.showerror("File missing", "Backup file not found.")
            return
        self.zip_file = fname
        self.build_restore_frame()
        self.choose_restore_folder(autoselect=True)

    def build_backup_frame(self):
        self.clear_frames()
        c = self.theme
        f = tk.Frame(self.root, bg=c['bg_frame'], bd=4, relief="groove")
        f.place(relx=0.5, rely=0.5, anchor='center', width=1200, height=660)
        self.backup_frame = f

        self.source_folder = ""
        self.destination_folder = ""
        self.selected_files = []

        tk.Label(f, text="\U0001F4E6 Backup Panel", font=("Segoe UI", 22, "bold"),
             fg=c['text_color'], bg=c['bg_frame']).grid(row=0, column=0, columnspan=3, pady=40,padx=20)

        tk.Button(f, text="Select Folder to Backup", width=30,
                  command=self.choose_folder ,font=("Segoe UI", 13, "bold")).grid(row=1, column=0, padx=20, pady=10)
        tk.Button(f, text="Select Files to Backup", width=30,
              command=self.choose_files,font=("Segoe UI", 13, "bold")).grid(row=1, column=1, padx=20, pady=10)
        tk.Button(f, text="Select Destination Folder", width=30,
              command=self.choose_destination,font=("Segoe UI", 13, "bold")).grid(row=1, column=2, padx=20, pady=10)

        tk.Button(f, text="Backup Now", bg=c['btn_backup_bg'], fg="black", font=("Segoe UI", 14, "bold"),
              width=65, command=self.perform_backup).grid(row=2, column=0, columnspan=3, pady=40, padx=10)

        self.progress = ttk.Progressbar(f, orient='horizontal', length=700, mode='determinate')
        self.progress.grid(row=3, column=0, columnspan=3, pady=10, padx=10)

        self.status_box = scrolledtext.ScrolledText(f, height=12,width=100,font=("Consolas", 12),
                                                bg="#DCDCDC", fg="black", state='disabled')
        self.status_box.grid(row=4, column=0, columnspan=3, padx=15, pady=14)

    # Remove old TextHandler if exists
        for handler in logger.handlers[:]:
            if isinstance(handler, TextHandler):
                logger.removeHandler(handler)

        self.text_handler = TextHandler(self.status_box)
        self.text_handler.setFormatter(logging.Formatter('%(asctime)s - %(levelname)s - %(message)s'))
        logger.addHandler(self.text_handler)

        self.create_nav_buttons(self.build_main_frame)

    def build_restore_frame(self):
        self.clear_frames()
        c = self.theme
        f = tk.Frame(self.root, bg=c['bg_frame'], bd=4, relief="groove")
        f.place(relx=0.5, rely=0.5, anchor='center', width=1100, height=650)
        self.restore_frame = f

        self.zip_file = ""
        self.restore_folder = ""

        tk.Label(f, text="\U0001F5C2 Restore Panel", font=("Segoe UI", 22, "bold"),
             fg=c['text_color'], bg=c['bg_frame']).grid(row=0, column=0, columnspan=3, pady=30)

        tk.Button(f, text="Select ZIP File", width=30, bg=c['btn_restore_bg'], fg="black",
              command=self.choose_zip_file,font=("Segoe UI", 13, "bold")).grid(row=1, column=0, padx=40, pady=16)
        tk.Button(f, text="Select Folder to Restore Into", width=30,bg=c['btn_restore_bg'], fg="black",
              command=lambda: self.choose_restore_folder() ,font=("Segoe UI", 13, "bold")).grid(row=1, column=1, padx=10, pady=16)
        tk.Button(f, text="Restore Now", width=50, bg=c['btn_restore_bg'], fg="black",
              font=("Segoe UI", 16, "bold"),
              command=self.perform_restore).grid(row=2, column=0, columnspan=2, pady=20)

        self.progress = ttk.Progressbar(f, orient='horizontal', length=400, mode='determinate')
        self.progress.grid(row=3, column=0, columnspan=2, pady=10)

        self.status_box = scrolledtext.ScrolledText(f, height=10, width=100, font=("Consolas", 14),
                                                bg="#D0F0F0", fg="black", state='disabled')
        self.status_box.grid(row=4, column=0, columnspan=2, padx=25, pady=12)

    # Remove old TextHandler if exists
        for handler in logger.handlers[:]:
            if isinstance(handler, TextHandler):
                logger.removeHandler(handler)

        self.text_handler = TextHandler(self.status_box)
        self.text_handler.setFormatter(logging.Formatter('%(asctime)s - %(levelname)s - %(message)s'))
        logger.addHandler(self.text_handler)

        self.create_nav_buttons(self.build_main_frame)

    def build_schedule_frame(self):
        self.clear_frames()
        c = self.theme
        f = tk.Frame(self.root, bg=c['bg_frame'], bd=4, relief="groove")
        f.place(relx=0.5, rely=0.5, anchor='center', width=1200, height=650)

        tk.Label(f, text="🕒 Schedule Backup", font=("Segoe UI", 22, "bold"),
                 fg=c['text_color'], bg=c['bg_frame'] ).pack(pady=20)

        tk.Button(f, text="Select Folder to Schedule",  font=("Segoe UI", 14,"bold"),width=30,height=1,
              command=self.choose_folder).pack(pady=10)
        tk.Button(f, text="Select Destination", width=30,height=1, font=("Segoe UI", 14,"bold"),
                  command=self.choose_destination).pack(pady=10)

        tk.Label(f, text="Enter Interval in Minutes:",width=30,height=1, font=("Segoe UI", 14),
                 bg=c['bg_frame'], fg=c['text_color']).pack(pady=10)
        self.interval_entry = tk.Entry(f, font=("Segoe UI", 12))
        self.interval_entry.pack(pady=5)

        tk.Button(f, text="Start Scheduled Backup", width=30,
                  bg="#F9C74F", font=("Segoe UI", 16, "bold"),
                  command=self.start_scheduled_backup).pack(pady=20)

        self.create_nav_buttons(self.build_main_frame)

    # Common helpers for file dialogs
    def choose_folder(self):
        folder = filedialog.askdirectory()
        if folder:
            self.source_folder = folder
            self.selected_files = []
            self.status_text.set(f"Selected folder: {folder}")
            logger.info(f"Folder selected: {folder}")

    def choose_files(self):
        files = filedialog.askopenfilenames()
        if files:
            self.selected_files = list(files)
            self.source_folder = ""
            self.status_text.set(f"Selected {len(files)} files for backup.")
            logger.info(f"Files selected: {self.selected_files}")

    def choose_destination(self):
        folder = filedialog.askdirectory()
        if folder:
            self.destination_folder = folder
            self.status_text.set(f"Backup destination: {folder}")
            logger.info(f"Backup destination selected: {folder}")

    def choose_zip_file(self):
        f = filedialog.askopenfilename(filetypes=[("ZIP Files", "*.zip")])
        if f:
            self.zip_file = f
            self.status_text.set(f"Selected ZIP: {f}")
            logger.info(f"ZIP selected for restore: {f}")

    def choose_restore_folder(self, autoselect=False):
        folder = filedialog.askdirectory()
        if folder:
            self.restore_folder = folder
            self.status_text.set(f"Restore into: {folder}")
            logger.info(f"Restore destination selected: {folder}")
        elif autoselect:
            self.status_text.set("Restore folder selection canceled.")

    # Backup/Restore threading
    def perform_backup(self):
        if not self.destination_folder:
            messagebox.showwarning("Input Error", "Select a destination folder.")
            return
        if not self.source_folder and not self.selected_files:
            messagebox.showwarning("Input Error", "Select a folder or files to backup.")
            return

    # ✅ Ask password before launching thread
        password = ask_password()
        if not password:
            self.status_text.set("❌ Backup canceled (no password)")
            return

        self.password = password  # Store password in instance

        timestamp = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        if self.source_folder:
            base = os.path.basename(os.path.normpath(self.source_folder))
            self.output_zip = os.path.join(self.destination_folder, f"{base}backup{timestamp}.zip")
        else:
            self.output_zip = os.path.join(self.destination_folder, f"file_backup_{timestamp}.zip")

        self.status_text.set("Status: Creating backup...")
        self.progress['value'] = 0
        threading.Thread(target=self.backup_thread, daemon=True).start()

    def backup_thread(self):
     
        def progress(current, total): self.progress['value'] = int((current / total) * 100)

        password = self.password  # Use previously collected password
        success = False

        if self.source_folder:
            success = zip_folder_encrypted(self.source_folder, self.output_zip, password, progress)
        else:
            try:
                with pyzipper.AESZipFile(self.output_zip, 'w', compression=pyzipper.ZIP_DEFLATED,
                                     encryption=pyzipper.WZ_AES) as zf:
                    zf.setpassword(password.encode())
                    zf.setencryption(pyzipper.WZ_AES, nbits=256)
                    total = len(self.selected_files)
                    for i, file in enumerate(self.selected_files, 1):
                        zf.write(file, os.path.basename(file))
                        progress(i, total)
                logger.info(f"Encrypted files backed up: {self.output_zip}")
                success = True
            except Exception as e:
                logger.error(f"Encrypted file backup error: {e}")

        if success:
            self.status_text.set(f"✅ Encrypted backup completed: {self.output_zip}")
            self.backup_history.append((self.output_zip, datetime.datetime.now()))
            self.update_backup_history_list()
            if hasattr(self, "status_box"):
                self.status_box.configure(state='normal')
                self.status_box.insert(tk.END, f"Encrypted backup successful: {self.output_zip}\n")
                self.status_box.see(tk.END)
                self.status_box.configure(state='disabled')
        else:
            self.status_text.set("❌ Backup failed")
            if hasattr(self, "status_box"):
                self.status_box.configure(state='normal')
                self.status_box.insert(tk.END, "Error during encrypted backup.\n")
                self.status_box.see(tk.END)
                self.status_box.configure(state='disabled')
        self.progress['value'] = 0

    def perform_restore(self):
        if not self.zip_file or not self.restore_folder:
            messagebox.showwarning("Input Error", "Select ZIP file and restore folder.")
            return
        self.status_text.set("Status: Restoring backup...")
        self.progress['value'] = 0
        threading.Thread(target=self.restore_thread, daemon=True).start()


    def restore_thread(self):
        def progress(current, total): self.progress['value'] = int((current / total) * 100)
        password = ask_password()
        if not password:
            self.status_text.set("❌ Restore canceled (no password)")
            return

        success = restore_encrypted_backup(self.zip_file, self.restore_folder, password, progress)

        if success:
            self.status_text.set(f"✅ Restore completed to: {self.restore_folder}")
            if hasattr(self, "status_box"):
                self.status_box.configure(state='normal')
                self.status_box.insert(tk.END, f"Restored to: {self.restore_folder}\n")
                self.status_box.see(tk.END)
                self.status_box.configure(state='disabled')
        else:
            self.status_text.set("❌ Restore failed")
            if hasattr(self, "status_box"):
                self.status_box.configure(state='normal')
                self.status_box.insert(tk.END, "Error during restore.\n")
                self.status_box.see(tk.END)
                self.status_box.configure(state='disabled')
        self.progress['value'] = 0
    def start_scheduled_backup(self):
        interval = self.interval_entry.get()
        try:
            mins = int(interval)
            if not self.source_folder or not self.destination_folder:
                messagebox.showwarning("Missing Info", "Select source and destination folders.")
                return
            password = ask_password()
            if not password:
                self.status_text.set("❌ Scheduling canceled (no password)")
                return
            messagebox.showinfo("Scheduled", f"Backups will be created every {mins} minutes.")
            self.status_text.set(f"⏳ Scheduled backup started every {mins} minutes")
            threading.Thread(target=self.scheduled_backup_loop, args=(mins, password), daemon=True).start()
        except ValueError:
            messagebox.showerror("Invalid Input", "Enter a valid number for minutes.")

    def scheduled_backup_loop(self, interval_minutes, password):
        while True:
            timestamp = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
            base = os.path.basename(os.path.normpath(self.source_folder))
            zip_name = os.path.join(self.destination_folder, f"{base}_scheduled_{timestamp}.zip")
            success = zip_folder_encrypted(self.source_folder, zip_name, password)
            if success:
                logger.info(f"Scheduled backup done: {zip_name}")
                self.backup_history.append((zip_name, datetime.datetime.now()))
                self.update_backup_history_list()
            else:
                logger.error("Scheduled backup failed.")
            time.sleep(interval_minutes * 60)


    # Navigation buttons
    def create_nav_buttons(self, back_command):
        bar = tk.Frame(self.root, bg="#23272A", height=35)
        bar.pack(side="top", fill="x")
        for txt, cmd, side in [("Back", back_command, "left"),
                              ("Min", self.root.iconify, "left"),
                              ("Max", lambda: self.root.state('zoomed'), "left"),
                              ("Close", self.root.destroy, "right")]:
            btn = tk.Button(bar, text=txt, command=cmd, bg="#FAA61A" if txt != "Close" else "#E74C3C",
                            fg="black" if txt != "Close" else "white", font=("Segoe UI", 10, "bold"),
                            relief="flat", cursor="hand2", activebackground="#e5940d" if txt != "Close" else "#c0392b")
            btn.pack(side=side, padx=5, pady=5)
            Tooltip(btn, f"{txt} window")

    def clear_frames(self):
        for w in self.root.winfo_children():
            if isinstance(w, tk.Frame):
                w.destroy()    # The rest of the methods like update_colors, toggle_theme, build_main_frame, build_backup_frame, 
  
if __name__ == "__main__":
    root = tk.Tk()
    app = BackupApp(root)
    root.mainloop()