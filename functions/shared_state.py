from functions.fetch_data import DataImport
from functions.analyse_data import AnalyseData
from functions.export_data import ExportData

data_import = DataImport()
data_analysis = AnalyseData(data_import)
data_export = ExportData(data_analysis=data_analysis)