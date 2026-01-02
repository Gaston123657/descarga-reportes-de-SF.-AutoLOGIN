import os
from tkinter import Tk, filedialog
import pandas as pd
from simple_salesforce import Salesforce

def pick_folder() -> str:
    root = Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    return filedialog.askdirectory(title="Elegí carpeta destino")

def flatten_report_to_df(report_json: dict) -> pd.DataFrame:
    # Columnas de detalle del reporte
    detail_cols = report_json["reportMetadata"]["detailColumns"]

    # Labels “lindos” para columnas
    col_info = report_json.get("reportExtendedMetadata", {}).get("detailColumnInfo", {})
    headers = [col_info.get(c, {}).get("label", c) for c in detail_cols]

    # Filas de detalle (Tabular/Summary)
    fact = report_json["factMap"].get("T!T", {})
    rows = fact.get("rows", [])

    data = []
    for r in rows:
        cells = r.get("dataCells", [])
        vals = []
        for c in cells:
            # preferir value; si viene None, usar label
            v = c.get("value", None)
            if v is None:
                v = c.get("label", "")
            vals.append(v)
        data.append(vals)

    return pd.DataFrame(data, columns=headers)

def main():
    # Credenciales por env vars
    sf_user = os.getenv("SF_USERNAME")
    sf_pass = os.getenv("SF_PASSWORD")
    sf_token = os.getenv("SF_SECURITY_TOKEN")

    if not all([sf_user, sf_pass, sf_token]):
        raise RuntimeError("Faltan env vars: SF_USERNAME, SF_PASSWORD, SF_SECURITY_TOKEN")

    report_id = input("ID del reporte Salesforce: ").strip()
    if not report_id:
        raise RuntimeError("No ingresaste report_id")

    fmt = input("Formato de salida (csv/xlsx): ").strip().lower()
    if fmt not in ("csv", "xlsx"):
        raise RuntimeError("Formato inválido. Usá csv o xlsx.")

    out_dir = pick_folder()
    if not out_dir:
        print("Cancelado.")
        return

    out_name = input("Nombre de archivo (sin extensión): ").strip() or f"reporte_{report_id}"
    out_path = os.path.join(out_dir, f"{out_name}.{fmt}")

    # Conectar
    sf = Salesforce(username=sf_user, password=sf_pass, security_token=sf_token)

    # Descargar reporte con detalles
    report = sf.restful(f"analytics/reports/{report_id}?includeDetails=true")

    # Pasar a DataFrame (solo detalles)
    df = flatten_report_to_df(report)
    def split_amount_ccy(x):
     if isinstance(x, dict) and "amount" in x:
        return x["amount"], x.get("currency")
        return x, None

    for col in df.columns:
     if df[col].apply(lambda v: isinstance(v, dict)).any():
        df[[col, f"{col}_CCY"]] = df[col].apply(split_amount_ccy).tolist()

     # Guardar
    if fmt == "csv":
        df.to_csv(out_path, index=False, encoding="utf-8-sig")
    else:
        df.to_excel(out_path, index=False)

    print("OK ->", out_path)
    print("Filas:", len(df), "| Columnas:", len(df.columns))

if __name__ == "__main__":
    main()
