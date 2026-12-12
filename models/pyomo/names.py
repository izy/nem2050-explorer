"""Variable and constraint names in GAMS's form, e.g. ElecEnergyProd(USCBlack,NQ,1).

Pyomo's LP writer (symbolic labels) writes ElecEnergyProd(USCBlack_NQ_1) for variables and
c_u_ConMaxElecTx(NQ_CQ_7)_ (c_l_, c_e_) for constraints. SEM's set elements contain no "_".
The same function is in scripts/compare_lp.py.
"""
import re

PYOMO_ROW = re.compile(r"^c_[ule]_(.*)_$")


def gams_name(name: str) -> str:
    m = PYOMO_ROW.match(name)
    if m:
        name = m.group(1)
    if "(" in name and name.endswith(")"):
        head, _, rest = name.partition("(")
        name = f"{head}({rest[:-1].replace('_', ',')})"
    return name
