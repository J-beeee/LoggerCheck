

import customtkinter
from functions.shared_state import data_analysis
from CTkTable import CTkTable
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib.dates as mdates
from CTkToolTip import CTkToolTip

class AnalyseTab:
    def __init__(self, parent):
        self.data_analysis = data_analysis
        self.frame_analyse = customtkinter.CTkFrame(parent, fg_color="transparent")
        # configure grid layout
        self.frame_analyse.grid_rowconfigure((0, 1,), weight=0)
        self.frame_analyse.grid_rowconfigure(2, weight=1)
        self.frame_analyse.grid_rowconfigure((9), weight=1)
        self.frame_analyse.grid_columnconfigure(0, weight=1)

        # create textbox_log
        self.textbox_analyse = customtkinter.CTkTextbox(self.frame_analyse)
        self.textbox_analyse.grid(row=0, column=0, rowspan=3, columnspan=2, padx=(20, 0), pady=(20, 20), sticky="nsew")
        # create textbox_preview
        self.scroll_container = customtkinter.CTkScrollableFrame(self.frame_analyse)
        self.scroll_container.grid(row=3, column=0, rowspan=9, columnspan=1, padx=(20, 0), pady=(0, 20), sticky="nsew")

        # create button
        self.button_split_data = customtkinter.CTkButton(self.frame_analyse, text="Daten aufbereiten")
        self.button_split_data.grid(row=0, column=2, padx=20, pady=(20, 10), sticky="nwe")
        self.button_split_data.configure(
            command= self.on_split_clicked)
        self.button_analyse = customtkinter.CTkButton(self.frame_analyse, text="Daten analysieren" ,state="disabled")
        self.button_analyse.grid(row=1, column=2, padx=20, pady=(10, 10), sticky="nwe")
        self.button_analyse.configure(
            command=self.on_analyse_clicked)

        self.button_preview = customtkinter.CTkOptionMenu(self.frame_analyse, dynamic_resizing=False,
                                                          values=["Vorschau"], state="disabled")
        self.button_preview.grid(row=3, column=1, padx=20, pady=(10, 10), sticky="nwe")


        self.plot_preview = customtkinter.CTkOptionMenu(self.frame_analyse, dynamic_resizing=False,
                                                          values=["Plot Vorschau"], state="disabled")
        self.plot_preview.grid(row=4, column=1, padx=20, pady=(10, 10), sticky="nwe")


        self.number_of_compares = customtkinter.CTkOptionMenu(self.frame_analyse, dynamic_resizing=False,
                                                              values=["10", "15", "20"])
        self.number_of_compares.grid(row=3, column=2, padx=20, pady=(10, 10), sticky="nwe")
        CTkToolTip(self.number_of_compares,
                   message="Anzahl der Messpunkte, die pro Logger mit der Referenz verglichen werden")

        self.measure_gab = customtkinter.CTkOptionMenu(self.frame_analyse, dynamic_resizing=False,
                                                       values=["Gleichmaessig", "Zufaellig"])
        self.measure_gab.grid(row=4, column=2, padx=20, pady=(10, 10), sticky="nwe")
        CTkToolTip(self.measure_gab,
                   message="Legt fest, ob die Vergleichspunkte gleichmäßig verteilt oder zufällig ausgewählt werden")


    # ---------------------------- Events ------------------------------- #

    def show(self):
        self.frame_analyse.grid(sticky="nsew")
    def hide(self):
        self.frame_analyse.grid_remove()

    def on_analyse_clicked(self):
        self.data_analysis.match_logger_data(output_area=self.textbox_analyse, number_of_compares= self.number_of_compares.get(), measure_gab= self.measure_gab.get())
        if not self.data_analysis.logger_data == {}:
            self.button_analyse.configure(state="disabled")

    def on_split_clicked(self):
        self.data_analysis.data_quality_check(output_area=self.textbox_analyse)
        self.data_analysis.split_logger_data_func(output_area=self.textbox_analyse, button=self.button_split_data)
        if not self.data_analysis.logger_data == {}:
            self.button_preview.configure(values=list(self.data_analysis.logger_data.keys()), state="normal", command=self.print_preview )
            self.plot_preview.configure(values=list(self.data_analysis.logger_data.keys()), state="normal", command=self.plot_to_scroll_container )
            self.button_analyse.configure(state="normal")
            self.textbox_analyse.see("end")

    def print_preview(self, choice):
        self.data_list = self.data_analysis.logger_data[choice].values.tolist()
        df = self.data_analysis.logger_data[choice]

        header = ["#", "Zeit", "Temperatur"]

        rows = [[i + 1] + row for i, row in enumerate(df.values.tolist())]
        self.data_list = [header] + rows

        self.row = len(self.data_list)
        self.column = len(self.data_list[0])

        if hasattr(self, "table_preview"):
            self.table_preview.destroy()
        if hasattr(self, "canvas"):
            self.canvas.get_tk_widget().destroy()

        self.table_preview = CTkTable(self.scroll_container, row=self.row, column=self.column, values=self.data_list)
        self.table_preview.grid(row=0, column=0, padx=(20, 0), pady=(0, 20), sticky="nsew")

    def plot_to_scroll_container(self, choice):
        if hasattr(self, "table_preview"):
            self.table_preview.destroy()
        if hasattr(self, "canvas"):
            self.canvas.get_tk_widget().destroy()
        fig, ax = plt.subplots(figsize=(5, 3), layout='constrained')
        temperature = self.data_analysis.logger_data[choice].iloc[:, 1].tolist()
        time = self.data_analysis.logger_data[choice].iloc[:, 0]
        time = [pd.to_datetime(time_data, format="%d.%m.%Y %H:%M:%S") for time_data in time]

        ax.plot(time, temperature, label="Temperature")
        min_temp = min(temperature)
        min_temp = min_temp - 1.0
        max_temp = max(temperature)
        max_temp = max_temp + 1.0
        ax.set_ylim(ymin=min_temp, ymax=max_temp)
        ax.set_xlabel("Zeit")
        ax.set_ylabel("Temperatur" )
        ax.set_title("Temperaturverlauf")
        ax.legend(loc="upper left")
        ax.xaxis.set_major_locator(mdates.HourLocator(interval=1))
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M"))

        self.canvas = FigureCanvasTkAgg(fig, master=self.scroll_container)
        self.canvas.draw()
        self.canvas.get_tk_widget().grid(row=0, column=0, padx=(0, 0), pady=(0, 0), sticky="nsew")
