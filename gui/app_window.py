import customtkinter as ctk
import os
from queue import Empty, SimpleQueue
from threading import Thread
from tkinter import filedialog

from logic.batch import compress_batch
from logic.file_manager import format_size, calculate_savings

class PyCompressorApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.selected_files = []
        self.worker_events = SimpleQueue()
        self.running = False

        # --- WINDOW SETUP ---
        self.title("PyCompressor")
        self.geometry("800x600")
        self.minsize(660, 510)
        ctk.set_appearance_mode("System")
        ctk.set_default_color_theme("blue")

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # ================= ZONE 1: IMPORT =================
        self.frame_import = ctk.CTkFrame(self)
        self.frame_import.grid(row=0, column=0, sticky="nsew", padx=20, pady=(20, 10))
        self.frame_import.grid_columnconfigure(0, weight=1)
        self.frame_import.grid_rowconfigure(2, weight=1)

        self.label_import = ctk.CTkLabel(self.frame_import, text="PyCompressor", font=("Arial", 24, "bold"))
        self.label_import.grid(row=0, column=0, pady=(13, 2))
        ctk.CTkLabel(self.frame_import, text="JPEG, PNG and PDF").grid(row=1, column=0)

        self.scroll_files = ctk.CTkScrollableFrame(self.frame_import, label_text="List empty")
        self.scroll_files.grid(row=2, column=0, sticky="nsew", padx=10, pady=10)

        self.button_add_file = ctk.CTkButton(self.frame_import, text="+ Add Files", width=200, command=self.open_file_dialog)
        self.button_add_file.grid(row=3, column=0, pady=(0, 10))

        # ================= ZONE 2: SETTINGS =================
        self.frame_settings = ctk.CTkFrame(self)
        self.frame_settings.grid(row=1, column=0, sticky="ew", padx=20, pady=10)

        # Quality Label (Updates dynamically now)
        self.label_quality = ctk.CTkLabel(self.frame_settings, text="Quality Level: 80%")
        self.label_quality.grid(row=0, column=0, padx=20, pady=20)

        # Slider with 'command' to update the label
        self.slider_quality = ctk.CTkSlider(
            self.frame_settings,
            from_=10, to=100,
            number_of_steps=90,
            width=300,
            command=self.update_quality_label # <--- FIX 1: Updates label on drag
        )
        self.slider_quality.set(80)
        self.slider_quality.grid(row=0, column=1, padx=10, pady=20, sticky="ew")

        self.frame_settings.grid_columnconfigure(1, weight=1)

        self.check_resize = ctk.CTkCheckBox(self.frame_settings, text="Resize to HD (1920px)")
        self.check_resize.grid(row=0, column=2, padx=20, pady=20)

        # ================= ZONE 3: ACTIONS =================
        self.frame_actions = ctk.CTkFrame(self, fg_color="transparent")
        self.frame_actions.grid(row=2, column=0, sticky="ew", padx=20, pady=20)

        self.progress_bar = ctk.CTkProgressBar(self.frame_actions)
        self.progress_bar.set(0)
        self.progress_bar.pack(fill="x", pady=(0,10))

        self.button_compress = ctk.CTkButton(
            self.frame_actions,
            text="START COMPRESSION",
            height=50,
            font=("Arial", 16, "bold"),
            command=self.start_compression_thread
        )
        self.button_compress.pack(fill="x")

        self.label_status = ctk.CTkLabel(self.frame_actions, text="Ready", text_color="gray")
        self.label_status.pack(pady=5)


    # ================= FUNCTIONS =================

    def update_quality_label(self, value):
        """Updates the label text when the slider moves."""
        val_int = int(value)
        self.label_quality.configure(text=f"Quality Level: {val_int}%")

    def open_file_dialog(self):
        filepaths = filedialog.askopenfilenames(
            title="Select files",
            filetypes=[("Images and PDF", ("*.jpg", "*.jpeg", "*.png", "*.pdf")), ("All files", "*")],
        )
        self.selected_files = list(dict.fromkeys([*self.selected_files, *filepaths]))
        self.update_file_list_ui()

    def remove_file(self, path):
        if not self.running:
            self.selected_files.remove(path)
            self.update_file_list_ui()

    def update_file_list_ui(self, outputs=()):
        for widget in self.scroll_files.winfo_children():
            widget.destroy()

        rows = [(path, False) for path in self.selected_files]
        rows.extend((path, True) for path in outputs)
        for path, compressed in rows:
            filename = os.path.basename(path)
            extension = os.path.splitext(filename)[1].upper().lstrip(".")
            row = ctk.CTkFrame(self.scroll_files)
            row.pack(fill="x", pady=3, padx=4)
            ctk.CTkLabel(row, text=extension, width=48).pack(side="left", padx=5, pady=5)
            ctk.CTkLabel(row, text=filename, anchor="w").pack(side="left", fill="x", expand=True, padx=4)
            if compressed:
                ctk.CTkLabel(row, text="Saved to disk", text_color=("#276143", "#84d7a4")).pack(side="right", padx=10)
            else:
                ctk.CTkButton(row, text="Remove", width=70, height=28, fg_color="transparent",
                              text_color=("#243543", "#dce9f3"),
                              command=lambda selected=path: self.remove_file(selected)).pack(side="right", padx=6)

        count = len(self.selected_files)
        heading = "Batch results" if outputs else f"{count} files selected" if count else "List empty"
        self.scroll_files.configure(label_text=heading)
        self.label_status.configure(text=f"{count} file(s) ready" if count else "Ready", text_color="gray")

    def start_compression_thread(self):
        if self.running:
            return
        if not self.selected_files:
            self.label_status.configure(text="No files selected", text_color="#ff6d6d")
            return

        self.running = True
        files = tuple(self.selected_files)
        quality = int(self.slider_quality.get())
        max_width = 1920 if self.check_resize.get() else None
        self.set_processing(True)
        self.progress_bar.set(0)
        self.label_status.configure(text="Processing…", text_color="gray")

        def worker():
            try:
                result = compress_batch(files, quality, max_width, self.report_progress)
                self.worker_events.put(("completed", result))
            except Exception:
                self.worker_events.put(("error", None))

        Thread(target=worker, daemon=True).start()
        self.after(30, self.poll_worker)

    def report_progress(self, done, total):
        self.worker_events.put(("progress", (done, total)))

    def set_processing(self, running):
        state = "disabled" if running else "normal"
        for control in (self.button_add_file, self.slider_quality, self.check_resize, self.button_compress):
            control.configure(state=state)
        self.button_compress.configure(text="Processing…" if running else "START COMPRESSION")

    def poll_worker(self):
        while True:
            try:
                event, value = self.worker_events.get_nowait()
            except Empty:
                self.after(30, self.poll_worker)
                return
            if event == "progress":
                done, total = value
                self.progress_bar.set(done / total)
                self.label_status.configure(text=f"Processed {done} of {total}")
                continue

            self.running = False
            self.set_processing(False)
            if event == "error":
                self.label_status.configure(text="Compression stopped. Check the selected files.", text_color="#ff6d6d")
            else:
                self.show_result(value)
            return

    def show_result(self, result):
        self.selected_files = list(map(str, result.failures))
        self.update_file_list_ui(outputs=result.outputs)

        successful = result.total - len(result.failures)
        message = f"Done · {successful}/{result.total} files"
        if successful:
            delta = result.original_bytes - result.compressed_bytes
            size_label = format_size(abs(delta) / (1024 * 1024))
            percent = abs(calculate_savings(result.original_bytes, result.compressed_bytes))
            change = "Saved" if delta >= 0 else "Larger output"
            message += f" · {change}: {size_label} ({percent:g}%)"
        if result.failures:
            message += " · Unprocessed files kept in the list"
        self.label_status.configure(text=message, text_color="#ffbf72" if result.failures else "#6dc991")
