import os
from tkinter import filedialog
import pandas as pd



class DataImport:
    def __init__(self):
        self.selected_path = None
        self.import_counter = 0
        self.found_items = 0
        self.logger_name = None
        self.logger_data = {}
        self.referenz_data = {}
        self.split_logger_data = {}
        self.logger_device_info = {}
        self.referenz_device_info = {}
        self.logger_data_raw = {}
        self.referenz_data_raw = {}


    def import_logger(self, output_area,button):
        self.import_counter_logger = 0
        self.found_items_logger = 0
        self.selected_path = filedialog.askdirectory()
        if not self.selected_path:
            return
        output_area.insert("end", f"\n📂 Quellpfad: {self.selected_path}\n")
        output_area.insert("end", "─" * 50 + "\n\n")
        for file in os.listdir(self.selected_path):
            self.found_items_logger += 1
            if file.endswith(".xlsx") | (file.endswith(".xls")):
                self.import_counter_logger += 1

                first_rows = pd.read_excel(
                    self.selected_path + "/" + file,usecols="A",nrows=6, header=None)
                self.logger_name = first_rows.iloc[0, 0].split(" ", 1)[1]
                self.logger_data_raw[self.logger_name] = pd.read_excel(
                    self.selected_path + "/" + file, header=None)
                self.logger_data[self.logger_name] = pd.read_excel(
                    self.selected_path + "/" + file,usecols="B:C",skiprows=49, header=None, names=["time", "logger_temp"])
                self.logger_device_info[self.logger_name] = first_rows.iloc[5, 0]
                output_area.insert("end", f"📄 Logger: {file}\n")
        output_area.insert("end", "\n" + "─" * 50 + "\n")
        output_area.insert("end", "✅ Import abgeschlossen\n\n")
        output_area.insert("end", f"Dateien gescannt:   {self.found_items_logger}\n")
        output_area.insert("end", f"Dateien importiert: {self.import_counter_logger}\n")
        button.configure(state="disabled")
        output_area.see("end")




    def import_referenz(self, output_area,button):
        self.import_counter_referenz = 0
        self.found_items_referenz = 0
        self.selected_path = filedialog.askdirectory()
        if not self.selected_path:
            return
        output_area.insert("end", f"\n📂 Quellpfad: {self.selected_path}\n")
        output_area.insert("end", "─" * 50 + "\n\n")
        for file in os.listdir(self.selected_path):
            self.found_items_referenz += 1
            if file.endswith(".xlsx") | (file.endswith(".xls")):
                first_rows = pd.read_excel(
                    self.selected_path + "/" + file, usecols="A", nrows=6, header=None)
                self.referenz_data_raw[file] = pd.read_excel(
                    self.selected_path + "/" + file, header=None)
                self.referenz_data[file] = pd.read_excel(
                    self.selected_path + "/" + file,usecols="B:C",skiprows=49, header=None ,names=["time", "ref_temp"])
                self.import_counter_referenz += 1
                self.referenz_device_info[file] = first_rows.iloc[5, 0]
                output_area.insert("end", f"📄 Referenz: {file}\n")
        output_area.insert("end", "\n" + "─" * 50 + "\n")
        output_area.insert("end", "✅ Import abgeschlossen\n\n")
        output_area.insert("end", f"Dateien gescannt:   {self.found_items_referenz}\n")
        output_area.insert("end", f"Dateien importiert: {self.import_counter_referenz}\n")
        button.configure(state="disabled")
        output_area.see("end")


