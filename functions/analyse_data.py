from random import sample
import pandas as pd
class AnalyseData:
    def __init__(self, dataimport):
        self.pdf_dict = {}
        self.diff_threshold = 10
        self.dataimport = dataimport
        self.referenz_data = self.dataimport.referenz_data
        self.logger_data = self.dataimport.logger_data
        self.split_logger_data = {}
        self.invalid_logger_data = {}
        self.found_mistakes = []
        self.min_data_points = 200
        self.referenz_data_match = {}
        self.match = {}
        self.merge_dict = {}

    def split_logger_data_func(self, output_area, button):
        n_splits = 0
        if not self.logger_data:
            output_area.insert("end", "\n⚠️  Es wurden keine Daten importiert.\n")
            return

        output_area.insert("end", "\n" + "─" * 50 + "\n")
        output_area.insert("end", "🔍 Prüfe Logger-Daten auf Temperatursprünge...\n\n")

        for sheet_name in list(self.logger_data.keys()):
            base_temp = self.logger_data[sheet_name].iloc[0:5, 1].mean()
            row = 0
            for temp in self.logger_data[sheet_name].values.tolist():
                diff = abs(base_temp - temp[1])
                if diff > self.diff_threshold:
                    n_splits += 1
                    new_name_2 = f"{sheet_name}_split_2"
                    new_name_1 = f"{sheet_name}_split_1"
                    self.split_logger_data[new_name_2] = self.logger_data[sheet_name].iloc[
                        row + 50:]
                    self.logger_data[new_name_1] = self.logger_data[sheet_name].iloc[0:max(0, row - 50):]
                    self.dataimport.logger_device_info[new_name_1] = self.dataimport.logger_device_info[sheet_name]
                    self.dataimport.logger_device_info[new_name_2] = self.dataimport.logger_device_info[sheet_name]
                    self.dataimport.logger_data_raw[new_name_1] = self.dataimport.logger_data_raw[sheet_name]
                    self.dataimport.logger_data_raw[new_name_2] = self.dataimport.logger_data_raw[sheet_name]
                    output_area.insert(
                        "end",
                        f"✂️  Sheet {sheet_name}: Aufgeteilt in '{new_name_1}' und '{new_name_2}' "
                        f"(Δ{self.diff_threshold}°C überschritten – vermutlich Wechsel zwischen "
                        f"Kühl- und Tiefkühlbereich, Zuordnung noch offen)\n"
                    )
                    del self.logger_data[sheet_name]
                    break
                row += 1

        self.logger_data.update(self.split_logger_data)
        output_area.insert("end", "\n" + "─" * 50 + "\n")
        if n_splits == 0:
            output_area.insert("end", "✅ Keine Trennung nötig – Daten sind bereit für die Analyse.\n")
        else:
            output_area.insert("end", f"✅ {n_splits} Sheet(s) wurden aufgeteilt.\n")
        button.configure(state="disabled")

    def data_quality_check(self, output_area):
        self.invalid_logger_data = {}
        for sheet_name in list(self.logger_data.keys()):
            df = self.logger_data[sheet_name]
            self.found_mistakes = []
            output_area.insert("end",
                               f"\n🔍 Prüfe Sheet: '{sheet_name}' ({df.shape[0]} Zeilen, {df.shape[1]} Spalten)\n")

 #  ---------------------------- Column count – expecting exactly 2 columns (B: datetime, C: temperature)------------------------------- #
            output_area.insert("end", "  → Prüfe Spaltenanzahl...\n")
            if df.shape[1] != 2:
                self.found_mistakes.append(
                    f"'{sheet_name}': Unerwartete Spaltenanzahl ({df.shape[1]} statt 2). "
                    f"Bitte prüfen Sie, ob Spalte B das Datum und Spalte C die Temperatur enthält."
                )

#  ----------------------------  Empty cells / missing values ------------------------------- #
            output_area.insert("end", "  → Prüfe auf leere Zellen...\n")
            if df.isnull().values.any():
                self.found_mistakes.append(
                    f"'{sheet_name}': Die Daten enthalten leere Zellen. Bitte überprüfen Sie die Quelldatei auf Vollständigkeit."
                )

#  ---------------------------- Data types – column 0 must be parseable as datetime, column 1 must be numeric (temperature)------------------------------- #
            output_area.insert("end", "  → Prüfe Datumsformat in Spalte B...\n")
            if not df.empty:
                date = df.iloc[:, 0]
                try:
                    pd.to_datetime(date, format="%d.%m.%Y %H:%M:%S")
                except ValueError:
                    self.found_mistakes.append(
                        f"'{sheet_name}': Spalte B konnte nicht als gültiges Datumsformat (TT.MM.JJJJ HH:MM:SS) erkannt werden."
                    )

#  ---------------------------- Temperature plausibility range (-40 to +40 °C)------------------------------- #
            output_area.insert("end", "  → Prüfe Temperaturbereich (-40°C bis +40°C)...\n")
            if df.iloc[:, 1].max() > 40 or df.iloc[:, 1].min() < -40:
                self.found_mistakes.append(
                    f"'{sheet_name}': Temperaturwerte liegen außerhalb des plausiblen Bereichs (-40°C bis +40°C)."
                )

#  ---------------------------- Duplicate timestamps------------------------------- #
            output_area.insert("end", "  → Prüfe auf doppelte Zeitstempel...\n")
            if not len(df.iloc[:, 0].unique()) == len(df.iloc[:, 0]):
                self.found_mistakes.append(
                    f"'{sheet_name}': Es wurden doppelte Zeitstempel gefunden."
                )

#  ---------------------------- Timestamps in chronological order ------------------------------- #
            output_area.insert("end", "  → Prüfe zeitliche Reihenfolge...\n")
            if not df.empty:
                time = pd.to_datetime(df.iloc[:, 0], format="%d.%m.%Y %H:%M:%S")
                if not time.is_monotonic_increasing:
                    self.found_mistakes.append(
                        f"'{sheet_name}': Die Zeitstempel sind nicht chronologisch sortiert."
                    )
#  ---------------------------- Minimum number of data points required  ------------------------------- #
            output_area.insert("end", "  → Prüfe Mindestanzahl an Datenpunkten...\n")
            if len(df.iloc[:, 0]) < self.min_data_points:
                self.found_mistakes.append(
                    f"'{sheet_name}': Zu wenige Datenpunkte ({len(df.iloc[:, 0])} von mindestens {self.min_data_points} erwartet)."
                )

 #  ---------------------------- Move invalid sheets to a separate dict, excluded from further processing ------------------------------- #
            if self.found_mistakes:
                output_area.insert("end",
                                   f"  ❌ {len(self.found_mistakes)} Problem(e) gefunden – Sheet wird aussortiert.\n")
                for mistake in self.found_mistakes:
                    output_area.insert("end", f"      • {mistake}\n")
                self.invalid_logger_data[sheet_name] = {"data": df, "errors": self.found_mistakes}
                del self.logger_data[sheet_name]
            else:
                output_area.insert("end", "  ✅ Alle Prüfungen bestanden.\n")
        output_area.see("end")

    def match_logger_data(self, output_area, number_of_compares, measure_gab):
        self.match = {}
        if not self.logger_data:
            output_area.insert("end",
                               "\n⚠️  Es wurden keine Daten importiert oder aufbereitet. Bitte zuerst Daten importieren und aufbereiten.\n")
            return
        self.logger_data_match = {
            item: [self.logger_data[item].iloc[0, 0], self.logger_data[item].iloc[0, 1]]
            for item in self.logger_data
        }
        self.referenz_data_match = {
            item: [self.referenz_data[item].iloc[0, 0], self.referenz_data[item].iloc[0, 1]]
            for item in self.referenz_data
        }

        output_area.insert("end", "\n" + "─" * 50 + "\n")
        output_area.insert("end", "🔗 Ordne Logger den Referenzgeräten zu...\n\n")

        for ref_item in self.referenz_data_match:
            ref_date = self.referenz_data_match[ref_item][0]
            ref_date = pd.to_datetime(ref_date, format="%d.%m.%Y %H:%M:%S")
            ref_temp = self.referenz_data_match[ref_item][1]

            for logger_item in self.logger_data_match:
                logger_date = self.logger_data_match[logger_item][0]
                logger_date = pd.to_datetime(logger_date, format="%d.%m.%Y %H:%M:%S")
                logger_temp = self.logger_data_match[logger_item][1]

# ----------------------------  Match if start time (hour-level) and temperature sign (above/below 0°C) both agree ------------------------------- #
                if (abs(ref_date - logger_date) < pd.Timedelta(60, "m")) and ((ref_temp > 0) == (logger_temp > 0)):
                    self.match.setdefault(ref_item, []).append(logger_item)

# ---------------------------- Output per reference: matched loggers or "none found" ------------------------------- #
            if ref_item in self.match:
                output_area.insert("end",
                                   f"✅ '{ref_item}' ({ref_date}, {'Kühl' if ref_temp > 0 else 'TK'}) → {len(self.match[ref_item])} Logger zugeordnet:\n")
                for logger_item in self.match[ref_item]:
                    l_date = self.logger_data_match[logger_item][0]
                    l_temp = self.logger_data_match[logger_item][1]
                    output_area.insert("end", f"      • {logger_item} ({l_date}, {'Kühl' if l_temp > 0 else 'TK'})\n")
            else:
                output_area.insert("end",
                                   f"⚠️  '{ref_item}' ({ref_date}, {'Kühl' if ref_temp > 0 else 'TK'}) → Keine passenden Logger gefunden.\n")

        # ---------------------------- unmachted loggers ------------------------------- #
        matched_loggers = {logger_item for logger_list in self.match.values() for logger_item in logger_list}
        unmatched_loggers = set(self.logger_data_match.keys()) - matched_loggers

        output_area.insert("end", "\n" + "─" * 50 + "\n")
        if unmatched_loggers:
            output_area.insert("end", f"⚠️  {len(unmatched_loggers)} Logger ohne passende Referenz:\n")
            for logger_item in unmatched_loggers:
                l_date = self.logger_data_match[logger_item][0]
                l_temp = self.logger_data_match[logger_item][1]
                output_area.insert("end", f"      • {logger_item} ({l_date}, {'Kühl' if l_temp > 0 else 'TK'})\n")
        else:
            output_area.insert("end", "✅ Alle Logger konnten einer Referenz zugeordnet werden.\n")
        self.compare_matched_loggers(output_area , number_of_compares= number_of_compares, measure_gab= measure_gab)

    def compare_matched_loggers(self, output_area, number_of_compares, measure_gab):
        for ref_item in self.match:
            self.referenz_data[ref_item]["time"] = pd.to_datetime(self.referenz_data[ref_item]["time"], format="%d.%m.%Y %H:%M:%S").dt.floor("min")
            for i in  range(len(self.match[ref_item])):
                self.logger_data[self.match[ref_item][i]]["time"] = pd.to_datetime(self.logger_data[self.match[ref_item][i]]["time"], format="%d.%m.%Y %H:%M:%S").dt.floor("min")
                merge = pd.merge(self.referenz_data[ref_item],
                                 self.logger_data[self.match[ref_item][i]],
                                 how="inner",
                                 on="time", )
                self.merge_dict.setdefault(self.match[ref_item][i], merge)
        for logger_item in self.merge_dict:
            diff = []
            number_of_data = len(self.merge_dict[logger_item])
            if measure_gab == "Gleichmaessig":
                new_measure_gab = number_of_data // int(number_of_compares)
                measure_points = self.merge_dict[logger_item].iloc[::new_measure_gab][:int(number_of_compares)]
                for index, row in measure_points.iterrows():
                    diff.append(abs(row["logger_temp"] - row["ref_temp"]))
                self.creating_pdf_dict(diff=diff, name_logger=logger_item, measure_points=measure_points)
            else:
                random_indices = sample(range(number_of_data), k=int(number_of_compares))
                measure_points = self.merge_dict[logger_item].iloc[random_indices]
                for idx in random_indices:
                    row = self.merge_dict[logger_item].iloc[idx]
                    diff.append(abs(row["logger_temp"] - row["ref_temp"]))
                self.creating_pdf_dict(diff=diff, name_logger=logger_item, measure_points=measure_points)
        output_area.insert("end", "\n" + "─" * 50 + "\n")
        output_area.insert("end", "✅ Analyse und Auswertung abgeschlossen.\n")
        output_area.insert("end", "➡️  Bitte wechseln Sie zum Reiter 'Export', um die Ergebnisse zu exportieren.\n")
        output_area.see("end")

    def creating_pdf_dict(self, diff, name_logger, measure_points):
        ref_item = next(key for key, loggers in self.match.items() if name_logger in loggers)
        start = self.dataimport.logger_data[name_logger].iloc[0, 0]
        end = self.dataimport.logger_data[name_logger].iloc[-1, 0]
        sum_squared_errors = sum(d ** 2 for d in diff)
        n = len(diff)
        mean_deviation = (sum_squared_errors / (n - 1)) ** 0.5
        self.pdf_dict[name_logger] = {
            "logger_name": name_logger,
            "logger_device_nr": self.dataimport.logger_device_info[name_logger],
            "referenz_name": ref_item,
            "referenz_device_nr": self.dataimport.referenz_device_info[ref_item],
            "pruefzeit_start": start,
            "pruefzeit_end": end,

            "logger_df": self.logger_data[name_logger],
            "referenz_df": self.referenz_data[ref_item],

            "measure_points": measure_points,
            "differences": diff,
            "sum_squared_errors": sum_squared_errors,
            "max_diff": max(diff),
            "mean_deviation": mean_deviation,
        }