# Análise de Simulados SSA1 (Evalbee + Streamlit)

Aplicação local em Python e Streamlit para processar planilhas exportadas pelo Evalbee (`.xlsx`), cruzar metadados de questões e disponibilizar boletins individuais (aluno) e visão coletiva (professor) com autenticação em SQLite (PBKDF2-HMAC-SHA256).

## Estrutura principal
- `app.py`: interface e painéis (professor e aluno)
- `parser.py`: normalização da planilha Evalbee e cruzamento com metadados
- `auth.py`: gestão de utilizadores e *hashes* em SQLite (`storage/simulados.db`)
- `seed_alunos.py`: criação em lote de contas de alunos a partir do `.xlsx`
- `dados/questoes_meta.csv` (ou `data/questoes_meta.csv`, conforme o caminho configurado): mapeamento de `questao`, `materia`, `assunto` e `dificuldade` (`F`/`M`/`D`)

## Execução local
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
$env:ADMIN_PASSWORD="defina-uma-senha-segura"
streamlit run app.py
