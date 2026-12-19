from pathlib import Path
import pandas as pd
from data_tool.core import Config, clean, load_folder, run, to_number


def test_to_number():
    assert to_number(pd.Series(["₹1,200", "$3.5", "", "abc"])).tolist()[:2] == [1200, 3.5]


def test_end_to_end(tmp_path):
    inp = tmp_path / "in"; inp.mkdir()
    pd.DataFrame({"Region ": ["North", "North ", "South", "North"], "Amount": ["₹100", "200", "50", "₹100"],
                  "Order Date": ["01/02/2026", "2026-02-03", "bad", "01/02/2026"]}).to_csv(inp / "a.csv", index=False)
    (inp / "notes.txt").write_text("ignore")
    cfg = Config(inp, tmp_path / "out", group_by=["Region"], sum_columns=["Amount"], date_columns=["Order Date"])
    report = run(cfg)
    assert report and report.exists()
    summ = pd.read_excel(report, sheet_name="Summary")
    assert summ.set_index("region")["amount"].to_dict() == {"North": 300, "South": 50}
    data = pd.read_excel(report, sheet_name="Clean data")
    assert len(data) == 3  # one exact duplicate removed after trimming


def test_empty_folder(tmp_path):
    (tmp_path / "in").mkdir()
    assert run(Config(tmp_path / "in", tmp_path / "out")) is None
