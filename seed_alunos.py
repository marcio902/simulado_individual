import csv
import os
import secrets
import pandas as pd

from auth import criar_usuario, init_db


def gerar_contas_alunos(
    xlsx_path: str = "storage/uploads/ultimo_simulado.xlsx",
    saida_csv: str = "storage/credenciais_alunos.csv",
) -> None:
    if not os.path.exists(xlsx_path):
        raise FileNotFoundError(f"Planilha não encontrada: {xlsx_path}")

    init_db()
    df = pd.read_excel(xlsx_path, sheet_name="Sheet0")
    df.columns = [str(c).strip() for c in df.columns]

    os.makedirs(os.path.dirname(saida_csv), exist_ok=True)
    linhas = []

    for _, row in df.iterrows():
        roll = str(row.get("Roll No", "")).strip()
        nome_raw = str(row.get("Name", "") or "").strip()
        login = nome_raw if nome_raw else f"matricula_{roll}"

        senha_temp = f"SSA1-{roll}-{secrets.token_hex(2)}"
        criar_usuario(
            nome_login=login,
            senha=senha_temp,
            role="aluno",
            roll_no=roll,
        )

        linhas.append({
            "roll_no": roll,
            "nome_planilha": nome_raw or "(Sem nome na planilha)",
            "login": login.lower(),
            "senha_temporaria": senha_temp,
        })

    with open(saida_csv, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=["roll_no", "nome_planilha", "login", "senha_temporaria"],
        )
        writer.writeheader()
        writer.writerows(linhas)

    print(f"Contas criadas/atualizadas: {len(linhas)}")
    print(f"Ficheiro local gerado: {saida_csv}")


if __name__ == "__main__":
    gerar_contas_alunos()
