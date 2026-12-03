from pathlib import Path
import win32com.client


def connect_and_check_session():
  # Step A: Grab the running SAP GUI object from Windows
  sap_gui = win32com.client.GetObject("SAPGUI")
  application = sap_gui.GetScriptingEngine

  if application.Connections.Count == 0:
    raise RuntimeError("No active SAP connection found. Please log in first.")

  connection = application.Connections.Item(0)
  if connection.Sessions.Count == 0:
    raise RuntimeError("No active SAP session found.")

  session = connection.Sessions.Item(0)

  # Check if the session is busy or locked before sending commands
  if session.Busy:
    raise RuntimeError("SAP session is busy or locked. Cannot run script.")

  return session


def export_mb51_result(session, plant: str, export_dir: Path):
  export_dir.mkdir(parents=True, exist_ok=True)

  # Step C: Check bottom status bar for empty results
  status_text = session.findById("wnd[0]/sbar").text.strip().lower()
  if (
      "no goods movements" in status_text
      or "no data" in status_text
      or "no entries" in status_text
  ):
    print(f"[INFO] Empty result for plant {plant}. Skipping export.")
    return None

  # Step D: Export result to Excel file
  file_name = f"mb51_{plant}.xlsx"
  export_path = export_dir / file_name

  session.findById("wnd[0]/mbar/menu[0]/menu[3]/menu[1]").select()
  session.findById("wnd[1]/usr/ctxtDY_PATH").text = str(export_dir)
  session.findById("wnd[1]/usr/ctxtDY_FILENAME").text = file_name
  session.findById("wnd[1]/tbar[0]/btn[11]").press()

  print(f"[INFO] Exported plant {plant} data to {export_path}")
  return export_path


def run_mb51_for_each_plant(
    session, plants: list[str], date_from: str, date_to: str, export_dir: Path
):
  # Step B: Loop through each plant and run MB51
  for plant in plants:
    if session.Busy:
      raise RuntimeError(
          f"SAP session became busy or locked while processing plant {plant}."
      )

    session.findById("wnd[0]/tbar[0]/okcd").text = "/nMB51"
    session.findById("wnd[0]").sendVKey(0)

    session.findById("wnd[0]/usr/ctxtWERKS-LOW").text = plant
    session.findById("wnd[0]/usr/ctxtBUDAT-LOW").text = date_from
    session.findById("wnd[0]/usr/ctxtBUDAT-HIGH").text = date_to

    # Press Execute (F8 = btn[8])
    session.findById("wnd[0]/tbar[1]/btn[8]").press()

    # Check empty result and export
    export_mb51_result(session, plant, export_dir)