import customtkinter
from functions.shared_state import data_import


class ImportTab:
    def __init__(self ,parent):
        self.data_import = data_import
        self.frame = customtkinter.CTkFrame(parent, fg_color="transparent")
        # ---------------------------- configure grid layout ------------------------------- #
        self.frame.grid_rowconfigure((0,1),weight=0)
        self.frame.grid_rowconfigure((2), weight=1)
        self.frame.grid_columnconfigure(0,weight=1)

        # ---------------------------- TEXTBOX ------------------------------- #
        self.textbox = customtkinter.CTkTextbox(self.frame)
        self.textbox.grid(row=0, column=0, rowspan=3, padx=(20, 0), pady=(20, 20), sticky="nsew")
        # ---------------------------- Button ------------------------------- #
        self.button_upload_data_logger = customtkinter.CTkButton(self.frame, text="Upload Temperatur Logger")
        self.button_upload_data_logger.grid(row=0, column=1, padx=20, pady=(20, 10), sticky="nwe")
        self.button_upload_data_logger.configure(command=lambda: self.data_import.import_logger(output_area=self.textbox, button=self.button_upload_data_logger))
        self.button_upload_data_control = customtkinter.CTkButton(self.frame, text="Upload Referenz Logger")
        self.button_upload_data_control.grid(row=1, column=1, padx=20, pady=(10, 10), sticky="nwe")
        self.button_upload_data_control.configure(command=lambda: self.data_import.import_referenz(self.textbox, self.button_upload_data_control))

# ---------------------------- Events ------------------------------- #

    def show(self):
        self.frame.grid(sticky="nsew")
    def hide(self):
        self.frame.grid_remove()



