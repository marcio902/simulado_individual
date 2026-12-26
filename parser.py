import re
import pandas as pd


DISC_MAP = {
    "SIMULADO III-Matemática": "Matemática",
    "SIMULADO III-Linguagens": "Linguagens",
    "SIMULADO III-Física": "Física",
    "SIMULADO III-Biologia": "Biologia",
    "SIMULADO III-Química": "Química",
}


def carregar_evalbee(
    xlsx_path: str,
    meta_csv_path: str | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    xls = pd.ExcelFile(xlsx_path)
    sheet_name = "Sheet0" if "Sheet0" in xls.sheet_names else xls.sheet_names[0]

    df = pd.read_excel(xlsx_path, sheet_name=sheet_name)
    df.columns = [str(c).strip() for c in df.columns]

    rename_disc = {k: v for k, v in DISC_MAP.items() if k in df.columns}
    df = df.rename(columns=rename_disc)

    q_nums = sorted({
        int(m.group(1))
        for c in df.columns
        if (m := re.match(r"^Q\s+(\d+)\s+Options$", c))
    })

    meta_df = None
    if meta_csv_path:
        meta_df = pd.read_csv(meta_csv_path)
        meta_df["questao"] = meta_df["questao"].astype(int)

    registros = []
    for _, row in df.iterrows():
        roll = str(row.get("Roll No", "")).strip()
        nome = str(row.get("Name", "")).strip() or f"Matrícula {roll}"
        for q in q_nums:
            opt = row.get(f"Q {q} Options")
            key = row.get(f"Q {q} Key")
            marks = row.get(f"Q {q} Marks", 0)
            status = (
                "Em branco"
                if pd.isna(opt)
                else ("Certa" if float(marks) > 0 else "Errada")
            )
            registros.append({
                "roll_no": roll,
                "nome": nome,
                "questao": q,
                "resposta": "" if pd.isna(opt) else str(opt).strip(),
                "gabarito": "" if pd.isna(key) else str(key).strip(),
                "status": status,
                "pontos": 0.0 if pd.isna(marks) else float(marks),
            })

    detalhe_df = pd.DataFrame(registros)
    if meta_df is not None:
        detalhe_df = detalhe_df.merge(meta_df, on="questao", how="left")

    return df, detalhe_df
