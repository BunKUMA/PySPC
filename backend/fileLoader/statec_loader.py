from typing import Dict, List, Tuple
from .base import StatecLayout, StatecParser
import pandas as pd
import csv



LAYOUTS: Dict[str, StatecLayout] = {
    "DC":   StatecLayout(slice(0, 17), slice(19, 28), 4,3, slice(29, None), 7, "DC"),
    "EAS":  StatecLayout(slice(0, 17), slice(19, 25), 4,3, slice(24, None), 11, "EAS"),
    "DVDS": StatecLayout(slice(0, 17), slice(18, 28), 3,3, slice(29, None), 11, "DVDS"),
    "RG":   StatecLayout(slice(0, 16), slice(18, 23), 4,3, slice(22, None), 7, "RG"),
}


class DcStatecParser(StatecParser):
    layout = LAYOUTS["DC"]

class EasStatecParser(StatecParser):
    layout = LAYOUTS["EAS"]

class DvdsStatecParser(StatecParser):
    layout = LAYOUTS["DVDS"]

class RgStatecParser(StatecParser):
    layout = LAYOUTS["RG"]


PARSERS = [DcStatecParser, EasStatecParser, DvdsStatecParser, RgStatecParser]

def load_statec_csv(path: str) -> Tuple[str, pd.DataFrame, pd.DataFrame]:
    with open(path, newline='') as f:
        raw = [row for row in csv.reader(f)]
    for P in PARSERS:
        if P.match(raw):
            info, spec, data = P.parse(raw)
            return P.layout.marker_prefix, info,spec, data
    raise ValueError(f"未知 STATEC 格式：{path}")



# dc_statec_path = r'C:\Users\Administrator\Documents\workspace\tool\test-process-DataPlot\database\dc\STATEC\ST1_DC-5F248A1200UPC-TO-252-2L-GG-V1_DC-MUR8120GG_PW2025050871-2538005-FT_P_001_20250513024801.csv'
# eas_statec_path = r'C:\Users\Administrator\Documents\workspace\tool\test-process-DataPlot\database\eas\EAS-STATEC\ST1_EAS-BLP02N06-T-TOLL-V1.0_EAS-BLP02N06-T_PW202506012E-MHL5198HP1-FT_P_001_20250608070326.csv'
# dvds_statec_path = r'C:\Users\Administrator\Documents\workspace\tool\test-process-DataPlot\database\dvds\DVDS-STATEC\ST1_DVDS-BLP02N08-TOLL-1L-V1.3_DVDS-PW018N08TS_PW20250319A3-A079140-FT_P_001_20250412085606.csv'
# rg_statec_path = r"C:\Users\Administrator\Documents\workspace\tool\test-process-DataPlot\database\rg\RG-STATEC\ST1_RG-ASC650D043TFD-TOLL-2L-V1_P_001_20250616134254.csv"

# paths = [dc_statec_path, eas_statec_path, dvds_statec_path,  rg_statec_path]

# for idx, path in enumerate(paths):
#     tag, info, spec, data = load_statec_csv(path)
#     # data.to_csv(f'./output_data_{idx}.csv', index=False) 
#     print(data)
