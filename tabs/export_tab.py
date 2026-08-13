import os
import threading
from tkinter import filedialog
import customtkinter
from CTkToolTip import CTkToolTip
from functions.shared_state import data_analysis, data_export
import sys


class ExportTab:
    def __init__(self, parent):
        self.auditor = None
        self.path = None
        self.assets_dir = get_resource_path("assets")
        self.asset_list = os.listdir(self.assets_dir)

        self.frame_export = customtkinter.CTkFrame(parent, fg_color="transparent")
        self.frame_export.grid_columnconfigure((0, 2), weight=1)
        self.frame_export.grid_columnconfigure(1, weight=0)

        # ---------------------------- Titel ------------------------------- #
        title_label = customtkinter.CTkLabel(
            self.frame_export, text="Export",
            font=customtkinter.CTkFont(size=20, weight="bold")
        )
        title_label.grid(row=0, column=0, columnspan=3, padx=20, pady=(20, 4), sticky="w")

        subtitle_label = customtkinter.CTkLabel(
            self.frame_export,
            text="Vor der PDF-Erstellung bitte Ausgabeordner, Logo und Prüfer festlegen.",
            font=customtkinter.CTkFont(size=12), text_color="gray"
        )
        subtitle_label.grid(row=1, column=0, columnspan=3, padx=20, pady=(0, 20), sticky="w")

        # ---------------------------- Karte mit Einstellungen ------------------------------- #
        card = customtkinter.CTkFrame(self.frame_export, corner_radius=10)
        card.grid(row=2, column=0, columnspan=3, padx=20, pady=(0, 20), sticky="ew")
        card.grid_columnconfigure(0, weight=1)
        card.grid_columnconfigure(1, weight=0)

        row1 = customtkinter.CTkFrame(card, fg_color="transparent")
        row1.grid(row=0, column=0, columnspan=2, padx=16, pady=(16, 8), sticky="ew")
        row1.grid_columnconfigure(0, weight=1)
        customtkinter.CTkLabel(row1, text="Ausgabeordner", font=customtkinter.CTkFont(weight="bold")).grid(
            row=0, column=0, sticky="w")
        self.path_status = customtkinter.CTkLabel(row1, text="⚠️  Noch kein Ordner ausgewählt",
                                                   text_color="gray", font=customtkinter.CTkFont(size=11))
        self.path_status.grid(row=1, column=0, sticky="w")
        self.export_path = customtkinter.CTkButton(row1, text="Wählen", width=100)
        self.export_path.grid(row=0, column=1, rowspan=2, padx=(10, 0))
        self.export_path.configure(command=self.export_path_func)
        CTkToolTip(self.export_path, message="Ordner auswählen, in dem die erstellten PDF-Protokolle gespeichert werden")

        row2 = customtkinter.CTkFrame(card, fg_color="transparent")
        row2.grid(row=1, column=0, columnspan=2, padx=16, pady=8, sticky="ew")
        row2.grid_columnconfigure(0, weight=1)
        customtkinter.CTkLabel(row2, text="Logo", font=customtkinter.CTkFont(weight="bold")).grid(
            row=0, column=0, sticky="w")
        customtkinter.CTkLabel(row2, text="Erscheint in der Kopfzeile jedes Protokolls",
                               text_color="gray", font=customtkinter.CTkFont(size=11)).grid(row=1, column=0, sticky="w")
        self.logo_upload = customtkinter.CTkOptionMenu(row2, values=self.asset_list, width=140)
        self.logo_upload.grid(row=0, column=1, rowspan=2, padx=(10, 0))
        CTkToolTip(self.logo_upload, message="Logo auswählen, das in der Kopfzeile jedes Protokolls erscheint")

        row3 = customtkinter.CTkFrame(card, fg_color="transparent")
        row3.grid(row=2, column=0, columnspan=2, padx=16, pady=(8, 16), sticky="ew")
        row3.grid_columnconfigure(0, weight=1)
        customtkinter.CTkLabel(row3, text="Prüfer", font=customtkinter.CTkFont(weight="bold")).grid(
            row=0, column=0, sticky="w")
        self.auditor_status = customtkinter.CTkLabel(row3, text="⚠️  Noch kein Prüfer eingetragen",
                                                      text_color="gray", font=customtkinter.CTkFont(size=11))
        self.auditor_status.grid(row=1, column=0, sticky="w")
        self.auditor_button = customtkinter.CTkButton(row3, text="Eintragen", width=100)
        self.auditor_button.grid(row=0, column=1, rowspan=2, padx=(10, 0))
        self.auditor_button.configure(command=self.open_input_dialog_event)
        CTkToolTip(self.auditor_button, message="Name der Person eintragen, die die Prüfung durchgeführt hat")

        # ---------------------------- PDF erstellen ------------------------------- #
        self.create_pdf_button = customtkinter.CTkButton(
            self.frame_export, text="📄  Protokolle erstellen", height=40,
            font=customtkinter.CTkFont(size=14, weight="bold")
        )
        self.create_pdf_button.grid(row=3, column=0, columnspan=3, padx=20, pady=(0, 10), sticky="ew")
        self.create_pdf_button.configure(command=self.start_create_pdf)
        CTkToolTip(self.create_pdf_button, message="Erstellt für jeden ausgewerteten Logger ein eigenes PDF-Prüfprotokoll")

        # ---------------------------- Fortschritt ------------------------------- #
        self.progress_bar = customtkinter.CTkProgressBar(self.frame_export)
        self.progress_bar.set(0)
        self.progress_bar.grid(row=4, column=0, columnspan=3, padx=20, pady=(0, 4), sticky="ew")

        self.progress_label = customtkinter.CTkLabel(self.frame_export, text="", text_color="gray",
                                                      font=customtkinter.CTkFont(size=11))
        self.progress_label.grid(row=5, column=0, columnspan=3, padx=20, pady=(0, 20), sticky="w")

    # ---------------------------- Events ------------------------------- #
    def show(self):
        self.frame_export.grid(sticky="nsew")

    def hide(self):
        self.frame_export.grid_remove()

    def open_input_dialog_event(self):
        dialog = customtkinter.CTkInputDialog(
            text="Bitte tragen Sie den Namen der Person ein, die die Prüfung durchgeführt hat:",
            title="Prüfer erfassen"
        )
        self.auditor = dialog.get_input()
        if self.auditor:
            self.auditor_status.configure(text=f"✅  {self.auditor}", text_color="#4caf50")
        self.auditor_button.configure(state="disabled")

    def export_path_func(self):
        self.path = filedialog.askdirectory()
        if not self.path:
            return
        self.path_status.configure(text=f"✅  {self.path}", text_color="#4caf50")
        self.export_path.configure(state="disabled")

    def start_create_pdf(self):
        self.create_pdf_button.configure(state="disabled")
        self.progress_bar.set(0)
        thread = threading.Thread(target=self._create_pdf_worker, daemon=True)
        thread.start()

    def _create_pdf_worker(self):
        keys = list(data_analysis.pdf_dict.keys())
        total = len(keys)
        errors = []

        for i, key in enumerate(keys, start=1):
            try:
                data_export.create_pdf(
                    file_name=key,
                    file_path=self.path,
                    document_title=f"{key}_Auswertung",
                    auditor=self.auditor,
                    logo=self.logo_upload.get()
                )
            except Exception as e:
                errors.append((key, str(e)))

            progress = i / total
            self.frame_export.after(0, self._update_progress, progress, i, total, key)

        self.frame_export.after(0, self._finish_progress, errors)

    def _update_progress(self, progress, current, total, key):
        self.progress_bar.set(progress)
        self.progress_label.configure(text=f"Erstelle Protokoll {current}/{total}: {key}")

    def _finish_progress(self, errors):
        total = len(data_analysis.pdf_dict)
        if not errors:
            self.progress_label.configure(text="✅ Alle Protokolle wurden erfolgreich erstellt.", text_color="#4caf50")
        else:
            mistake_text = ", ".join(key for key, _ in errors)
            self.progress_label.configure(
                text=f"⚠️  {len(errors)} von {total} Protokoll(en) fehlgeschlagen: {mistake_text}",
                text_color="#e53935"
            )
            print("Fehler beim PDF-Export:")
            for key, msg in errors:
                print(f"  - {key}: {msg}")
        self.create_pdf_button.configure(state="normal")

def get_resource_path(relative_path):
    if hasattr(sys, '_MEIPASS'):
        base_path = sys._MEIPASS
    else:
        # Im normalen Python-Lauf: von functions/ eine Ebene hoch zum Projekt-Root
        base_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
    return os.path.join(base_path, relative_path)