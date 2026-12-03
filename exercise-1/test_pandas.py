from pathlib import Path
import pandas as pd


def find_mismatches(
    sap_df: pd.DataFrame,
    master_df: pd.DataFrame,
    sap_col: str = "Material",
    master_col: str = "Article",
) -> pd.DataFrame:
  # Clean strings so spaces or number/text differences don't cause false mismatches
  sap_clean = sap_df.copy()
  sap_clean[sap_col] = sap_clean[sap_col].astype(str).str.strip()

  master_articles = set(
      master_df[master_col].dropna().astype(str).str.strip()
  )

  # Keep rows where SAP Material is NOT (~) inside the Master list
  mismatches = sap_clean[~sap_clean[sap_col].isin(master_articles)].copy()
  mismatches["Status"] = "Missing in Master File"
  return mismatches


if __name__ == "__main__":
  # 1. Create small sample data (pretending one came from MB51 and one is Master)
  sample_sap = pd.DataFrame({
      "Material": ["ART-101", "ART-102", "ART-999", " ART-103 "],
      "Plant": ["1000", "1000", "2000", "2000"],
      "Qty": [10, 5, 25, 12],
  })

  sample_master = pd.DataFrame({
      "Article": ["ART-101", "ART-102", "ART-103", "ART-104"],
      "Description": ["Item 1", "Item 2", "Item 3", "Item 4"],
  })

  # 2. Save sample input files so you can see how reading Excel works
  sap_input_path = Path("sample_mb51_export.xlsx")
  master_input_path = Path("sample_master_articles.xlsx")
  report_output_path = Path("mismatch_report.xlsx")

  sample_sap.to_excel(sap_input_path, index=False)
  sample_master.to_excel(master_input_path, index=False)

  # 3. Read them back from Excel and compare
  read_sap = pd.read_excel(sap_input_path)
  read_master = pd.read_excel(master_input_path)

  mismatches_df = find_mismatches(read_sap, read_master)
  mismatches_df.to_excel(report_output_path, index=False)

  print("Mismatches found:")
  print(mismatches_df)
  print(f"\nSaved report to: {report_output_path.resolve()}")