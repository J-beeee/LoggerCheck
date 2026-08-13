import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Image, Spacer, Paragraph
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import mm
import os
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.enums import TA_LEFT
from PIL import Image as PILImage
import tempfile
import sys

class ExportData:
    def __init__(self, data_analysis):
        self.temp_files = []
        self.analysis = data_analysis
        self.header_QM = [
            ['QM-LOS 06', 'Messprotokoll - Kalibrierung Infrarot-Thermometer', 'VLÜ-06-FOB-504-LOSVs04'],
            ['Erstellt am: 09.08.2026', 'Geprüft am: None', 'Freigabe am: None'],
            ['gez. SGL LMÜ Dr. Zinke', 'QMB gez. Senger/Dr. Zinke', 'ATA gez. DVM Senger'],
        ]
        self.page_width = letter
        self.page_height = letter
        self.DEVICE_ACCURACY = {
            "logger": 1.5,
            "reference": 0.3,
        }
        self.usable_width = (self.page_width[0] - 40)
        self.header_col_widths = [161, 250, 161]
        base_styles = getSampleStyleSheet()
        self.title_style = ParagraphStyle(
            'DocumentTitle',
            parent=base_styles['Title'],
            fontName='Helvetica-Bold',
            fontSize=18,
            leading=22,
            textColor=colors.HexColor('#1a1a1a'),
            spaceAfter=4,
            alignment=TA_LEFT,
        )
        self.label_style = ParagraphStyle(
            'LabelText',
            parent=base_styles['Normal'],
            fontName='Helvetica',
            fontSize=10,
            leading=14,
            textColor=colors.HexColor('#333333'),
            spaceAfter=4,
        )

    def _scaled_image(self, path, max_width, max_height):
        with PILImage.open(path) as img:
            orig_width, orig_height = img.size
        ratio = min(max_width / orig_width, max_height / orig_height)
        return Image(path, width=orig_width * ratio, height=orig_height * ratio)

    def create_pdf(self, file_name, document_title, auditor, file_path, logo):
        full_path = os.path.join(file_path, f"{file_name}.pdf")

        pdf = SimpleDocTemplate(
            filename=full_path,
            pagesize=letter,
            topMargin=10,
            leftMargin=20,
            rightMargin=20,
            bottomMargin=20
        )
        elems = []

        # ---------------------------- QM_HEADER ------------------------------- #
        header_qm = Table(self.header_QM, colWidths=self.header_col_widths)
        header_qm_style = TableStyle([
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTSIZE', (0, 0), (-1, -1), 8),
            ('BOX', (0, 0), (-1, -1), 2, colors.black),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#666666')),
        ])
        header_qm.setStyle(header_qm_style)
        elems.append(header_qm)
        elems.append(Spacer(1, 14))

        # ---------------------------- HEADER (Titel + Logo) ------------------------------- #
        logo_path = get_resource_path(os.path.join("assets", logo))
        logo_image = self._scaled_image(logo_path, max_width=35 * mm, max_height=25 * mm)

        header_row = Table(
            [[Paragraph("Messprotokoll – Kalibrierung", self.title_style), logo_image]],
            colWidths=[self.usable_width - 40 * mm, 40 * mm]
        )
        header_row_style = TableStyle([
            ('VALIGN', (0, 0), (0, 0), 'MIDDLE'),
            ('VALIGN', (1, 0), (-1, -1), 'MIDDLE'),
            ('ALIGN', (1, 0), (1, 0), 'RIGHT'),
        ])
        header_row.setStyle(header_row_style)
        elems.append(header_row)
        elems.append(Spacer(1, 4))


        rule = Table([['']], colWidths=[self.usable_width], rowHeights=[1])
        rule.setStyle(TableStyle([('LINEBELOW', (0, 0), (-1, -1), 1, colors.HexColor('#1a1a1a'))]))
        elems.append(rule)
        elems.append(Spacer(1, 12))

        # ---------------------------- STATS ------------------------------- #
        elems.append(Paragraph(f"<b>Prüfer:</b> {auditor}", self.label_style))
        elems.append(Paragraph(
            f"<b>Zeitraum:</b> {self.analysis.pdf_dict[file_name]['pruefzeit_start']} – "
            f"{self.analysis.pdf_dict[file_name]['pruefzeit_end']}",
            self.label_style
        ))

        device_table = self._build_device_table(
            referenz_nr=self.analysis.pdf_dict[file_name]["referenz_device_nr"],
            referenz_typ='testo 826-T2',
            referenz_messbereich='-50 bis +300 °C',
            referenz_genauigkeit=self.DEVICE_ACCURACY["reference"],
            referenz_aufloesung='0.1°C',
            logger_nr=self.analysis.pdf_dict[file_name]["logger_device_nr"],
            logger_typ='ebro TFX 422',
            logger_messbereich='-50°C bis +200°C',
            logger_genauigkeit=self.DEVICE_ACCURACY["logger"],
            logger_aufloesung='0.1°C'
        )
        elems.append(device_table)
        elems.append(Spacer(1, 12))




    # ---------------------------- MEASURING ------------------------------- #
        measure_table = self.build_measure_table(self.analysis.pdf_dict[file_name]["measure_points"])
        elems.append(measure_table)
        elems.append(Spacer(1, 12))

# ---------------------------- MATPLOTLIB PICTURE  ------------------------------- #

        plot_path = self.create_temperature_plot(logger_df=self.analysis.pdf_dict[file_name]['logger_df'],
                                                 referenz_df=self.analysis.pdf_dict[file_name]['referenz_df'],
                                                 measure_points=self.analysis.pdf_dict[file_name]['measure_points']
                                                 )
        self.temp_files.append(plot_path)
        plot_image = self._scaled_image(plot_path, max_width=self.usable_width, max_height=90 * mm)
        elems.append(plot_image)
        elems.append(Spacer(1, 12))

# ---------------------------- EVALUATION  ------------------------------- #

        data = self.analysis.pdf_dict[file_name]
        evaluation_elems = self.build_evaluation(
            sum_squared_errors=data["sum_squared_errors"],
            mean_deviation=data["mean_deviation"],
            differences=data["differences"]
        )
        elems.extend(evaluation_elems)

        pdf.build(elems)
# ---------------------------- CLEAN TEMP ------------------------------- #
        for path in self.temp_files:
            try:
                os.remove(path)
            except OSError:
                pass

# ---------------------------- STATS FUNCTIONS ------------------------------- #
    def _build_device_table(self, referenz_nr, referenz_typ, referenz_messbereich, referenz_genauigkeit,
                            referenz_aufloesung,
                            logger_nr, logger_typ, logger_messbereich, logger_genauigkeit, logger_aufloesung):
        label_bold = ParagraphStyle('DeviceLabel', fontName='Helvetica-Bold', fontSize=9, leading=12)

        def cell(label, value):
            return Paragraph(f"<b>{label}:</b> {value}", label_bold)

        kriterium_150 = logger_genauigkeit * 1.5
        kriterium_200 = logger_genauigkeit * 2.0

        data = [
            [cell("Referenzgeräte-Nr.", referenz_nr), cell("Prüfgerät-Nr.", logger_nr)],
            [cell("Typ", referenz_typ), cell("Typ", logger_typ)],
            [cell("Messbereich", referenz_messbereich), cell("Messbereich", logger_messbereich)],
            [cell("Genauigkeit", referenz_genauigkeit),
             cell("Genauigkeit", f"{logger_genauigkeit} | 150%= {kriterium_150:.2f}°C | 200%= {kriterium_200:.2f}°C")],
            [cell("Auflösung", referenz_aufloesung),cell("Auflösung", logger_aufloesung)],
        ]

        table = Table(data, colWidths=[self.usable_width / 2, self.usable_width / 2])
        table.setStyle(TableStyle([
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('LEFTPADDING', (0, 0), (-1, -1), 4),
            ('TOPPADDING', (0, 0), (-1, -1), 3),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
            ('LINEBELOW', (0, 0), (-1, -2), 0.5, colors.HexColor('#cccccc')),
        ]))
        return table

# ---------------------------- MEASURING FUNCTIONS ------------------------------- #

    def build_measure_table(self, measure_points):
        header = ["#", "Zeit", "Referenz (°C)", "Prüfgerät (°C)", "Abweichung (°C)"]
        rows = [header]

        for i, (index, row) in enumerate(measure_points.iterrows(), start=1):
            diff = abs(row["logger_temp"] - row["ref_temp"])
            rows.append([
                str(i),
                str(row["time"]),
                f"{row['ref_temp']:.2f}",
                f"{row['logger_temp']:.2f}",
                f"{diff:.2f}",
            ])

        table = Table(rows, colWidths=[
            0.08 * self.usable_width,
            0.32 * self.usable_width,
            0.20 * self.usable_width,
            0.20 * self.usable_width,
            0.20 * self.usable_width,
        ])
        table.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 8),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#e8e8e8')),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#999999')),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f5f5f5')]),
        ]))
        return table

# ---------------------------- MATPLOTLIB PICTURE FUNCTIONS ------------------------------- #
    def create_temperature_plot(self, logger_df, referenz_df, measure_points):
        fig, ax = plt.subplots(figsize=(9, 3.5))
        ax.plot(logger_df["time"], logger_df["logger_temp"], label="Prüfgerät")
        ax.plot(referenz_df["time"], referenz_df["ref_temp"], label="Referenzgerät")
        ax.plot(measure_points["time"], measure_points["logger_temp"], label="Measurement",
                linestyle='', marker='o', color='red', markersize=6)
        min_temp = min(logger_df["logger_temp"].tolist())
        min_temp = min_temp - 1.5
        max_temp = max(logger_df["logger_temp"].tolist())
        max_temp = max_temp + 1.5
        ax.set_ylim(ymin=min_temp, ymax=max_temp)
        ax.set_xlabel("Zeit")
        ax.set_ylabel("Temperatur (°C)")
        ax.legend(loc="upper left")
        ax.xaxis.set_major_locator(mdates.HourLocator(interval=1))
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M"))

        tmp_file = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
        fig.savefig(tmp_file.name, dpi=150, bbox_inches="tight")
        plt.close(fig)
        return tmp_file.name

# ---------------------------- EVALUATION FUNCTIONS ------------------------------- #

    def build_evaluation(self, differences, sum_squared_errors, mean_deviation, bemerkung="", massnahme=""):
        logger_genauigkeit = self.DEVICE_ACCURACY["logger"]
        label_bold = ParagraphStyle('EvalLabel', fontName='Helvetica-Bold', fontSize=9, leading=13)
        normal = ParagraphStyle('EvalNormal', fontName='Helvetica', fontSize=9, leading=13)
        small_italic = ParagraphStyle('EvalFootnote', fontName='Helvetica-Oblique', fontSize=7, leading=10,
                                      textColor=colors.HexColor('#555555'))
        result_style = ParagraphStyle('EvalResult', fontName='Helvetica-Bold', fontSize=9, leading=13,
                                      textColor=colors.white, alignment=1)

        kriterium_150 = logger_genauigkeit * 1.5
        kriterium_200 = logger_genauigkeit * 2.0

        anzahl_ueber_200 = sum(1 for d in differences if d > kriterium_200)
        anzahl_ueber_150 = sum(1 for d in differences if d > kriterium_150)
        kriterium_1_ok = (anzahl_ueber_200 == 0) and (anzahl_ueber_150 <= 1)
        kriterium_2_ok = mean_deviation <= kriterium_150

        gruen = colors.HexColor('#4caf50')
        rot = colors.HexColor('#e53935')

        elems = []

        sum_formula_path = self.render_formula_image(r"\sum_{i=1}^{n} (P_i - R_i)^2", fontsize=13)
        self.temp_files.append(sum_formula_path)
        mean_formula_path = self.render_formula_image(
            r"\Delta\overline{T}_p = \sqrt{\frac{1}{n-1}\sum_{i=1}^{n}(P_i - R_i)^2}", fontsize=13)
        self.temp_files.append(mean_formula_path)

        sum_formula_img = self._scaled_image(sum_formula_path, max_width=60 * mm, max_height=15 * mm)
        mean_formula_img = self._scaled_image(mean_formula_path, max_width=80 * mm, max_height=18 * mm)

        stats_data = [
            [Paragraph("Summe der Fehlerquadrate", label_bold), sum_formula_img,
             Paragraph(f"{sum_squared_errors:.4f}", normal)],
            [Paragraph("Abweichung der Prüfwerte von den Referenzwerten", label_bold), mean_formula_img,
             Paragraph(f"{mean_deviation:.4f} °C", normal)],
        ]
        stats_table = Table(stats_data,
                            colWidths=[self.usable_width * 0.35, self.usable_width * 0.4, self.usable_width * 0.25])
        stats_table.setStyle(TableStyle([
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('ALIGN', (2, 0), (2, -1), 'RIGHT'),
            ('LINEBELOW', (0, 0), (-1, -1), 0.5, colors.HexColor('#cccccc')),
            ('TOPPADDING', (0, 0), (-1, -1), 6),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ]))
        elems.append(stats_table)
        elems.append(Spacer(1, 8))

        def result_cell(ok):
            return Paragraph("✓ Bestanden" if ok else "✗ Nicht bestanden", result_style)

        kriterium_data = [
            [Paragraph(f"<b>Kriterium 1:</b> Keine Messung darf die 200%-Grenze der Genauigkeitsangabe "
                       f"({kriterium_200:.2f}°C) überschreiten, und höchstens eine Messung darf zwischen "
                       f"150% und 200% ({kriterium_150:.2f}–{kriterium_200:.2f}°C) liegen", normal),
             result_cell(kriterium_1_ok)],
            [Paragraph(f"<b>Kriterium 2:</b> mittlere Abweichung¹ darf 150% der Genauigkeitsangabe "
                       f"({kriterium_150:.2f}°C) nicht überschreiten", normal),
             result_cell(kriterium_2_ok)],
        ]
        kriterium_table = Table(kriterium_data, colWidths=[self.usable_width * 0.78, self.usable_width * 0.22])
        kriterium_table.setStyle(TableStyle([
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#cccccc')),
            ('BACKGROUND', (1, 0), (1, 0), gruen if kriterium_1_ok else rot),
            ('BACKGROUND', (1, 1), (1, 1), gruen if kriterium_2_ok else rot),
            ('TOPPADDING', (0, 0), (-1, -1), 6),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ]))
        elems.append(kriterium_table)
        elems.append(Spacer(1, 4))
        elems.append(Paragraph(
            "¹* Mittlere Abweichung der Prüfwerte von den Referenzwerten: "
            "ΔT̄p = √(Summe der Fehlerquadrate / (Anzahl der Messungen n − 1))",
            small_italic
        ))
        elems.append(Spacer(1, 14))
        elems.append(Paragraph(f"<b>Bemerkung:</b> {bemerkung}", label_bold))
        elems.append(Spacer(1, 32))
        elems.append(Paragraph(f"<b>Maßnahme:</b> {massnahme}", label_bold))

        return elems

    def render_formula_image(self, latex_str, fontsize=14):
        fig = plt.figure(figsize=(0.01, 0.01))
        text = fig.text(0, 0, f"${latex_str}$", fontsize=fontsize)
        fig.canvas.draw()
        bbox = text.get_window_extent()
        width, height = bbox.width / fig.dpi, bbox.height / fig.dpi
        fig.set_size_inches(width + 0.1, height + 0.1)
        text.set_position((0.02, 0.05))

        tmp_file = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
        fig.savefig(tmp_file.name, dpi=200, transparent=True, bbox_inches='tight', pad_inches=0.02)
        plt.close(fig)
        return tmp_file.name



def get_resource_path(relative_path):
    if hasattr(sys, '_MEIPASS'):
        base_path = sys._MEIPASS
    else:
        base_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
    return os.path.join(base_path, relative_path)