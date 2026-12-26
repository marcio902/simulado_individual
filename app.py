import os
import pandas as pd
import plotly.express as px
import streamlit as st

from auth import autenticar, criar_usuario, init_db
from parser import carregar_evalbee

st.set_page_config(
    page_title="Análise de Resultados — Simulado SSA1",
    layout="wide",
    initial_sidebar_state="expanded",
)
init_db()

admin_pwd = os.getenv("ADMIN_PASSWORD")
if admin_pwd:
    criar_usuario("professor", admin_pwd, role="professor")

if "user" not in st.session_state:
    st.session_state.user = None

if not st.session_state.user:
    st.title("Acesso — Análise de Simulados SSA1")
    st.caption("Entre com o seu nome/utilizador e palavra-passe para consultar o boletim.")
    with st.form("login"):
        nome = st.text_input("Nome completo (ou utilizador)")
        senha = st.text_input("Palavra-passe", type="password")
        entrar = st.form_submit_button("Entrar", width="stretch")
    if entrar:
        user = autenticar(nome, senha)
        if user:
            st.session_state.user = user
            st.rerun()
        else:
            st.error("Nome ou palavra-passe inválidos.")
    st.stop()

user = st.session_state.user

with st.sidebar:
    st.markdown("### Sessão ativa")
    st.write(f"**{user['nome_login']}** · `{user['role']}`")
    if st.button("Terminar sessão", width="stretch"):
        st.session_state.user = None
        st.rerun()
    st.divider()

os.makedirs("storage/uploads", exist_ok=True)
xlsx_path = "storage/uploads/ultimo_simulado.xlsx"
meta_upload_path = "storage/uploads/questoes_meta.csv"

if user["role"] == "professor":
    with st.sidebar:
        st.markdown("### Importação de dados")
        xlsx_file = st.file_uploader("Planilha Evalbee (.xlsx)", type=["xlsx"])
        meta_file = st.file_uploader("Metadados das questões (CSV)", type=["csv"])
        if xlsx_file:
            with open(xlsx_path, "wb") as f:
                f.write(xlsx_file.getbuffer())
            st.success("Planilha guardada.")
        if meta_file:
            with open(meta_upload_path, "wb") as f:
                f.write(meta_file.getbuffer())
            st.success("Metadados guardados.")

meta_path = (
    meta_upload_path
    if os.path.exists(meta_upload_path)
    else ("data/questoes_meta.csv" if os.path.exists("data/questoes_meta.csv") else None)
)

if not os.path.exists(xlsx_path):
    st.info("Professor: anexe a planilha do Evalbee na barra lateral para gerar a análise.")
    st.stop()

resumo_df, detalhe_df = carregar_evalbee(xlsx_path, meta_path)

st.markdown(
    """
    <style>
    .kpi-box {
        padding: 0.95rem 1.05rem;
        border-radius: 12px;
        border: 1px solid #e5e7eb;
        background: #f8fafc;
        min-height: 102px;
    }
    .kpi-label {
        font-size: 0.8rem;
        color: #475569;
        margin-bottom: 0.3rem;
        white-space: nowrap;
    }
    .kpi-value {
        font-size: 1.55rem;
        font-weight: 700;
        color: #0f172a;
        line-height: 1.15;
        word-break: normal;
        overflow-wrap: normal;
    }
    .kpi-value--nome {
        font-size: 1.2rem;
        line-height: 1.25;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

st.title("Análise de Resultados — Simulado SSA1")
st.caption("Visão coletiva de referência e desempenho individual por área, dificuldade e questão.")

if user["role"] == "professor":
    nomes_limpos = resumo_df["Name"].fillna("").str.strip().tolist()
    aluno_sel = st.selectbox("Selecionar aluno para o boletim individual", nomes_limpos)
    linha_aluno = resumo_df[resumo_df["Name"].fillna("").str.strip() == aluno_sel].iloc[0]
else:
    roll_user = str(user.get("roll_no") or "").strip()
    mask = (
        resumo_df["Roll No"].astype(str).str.strip() == roll_user
        if roll_user
        else pd.Series(False, index=resumo_df.index)
    )
    if not mask.any():
        mask = resumo_df["Name"].fillna("").str.strip().str.lower() == user["nome_login"]
    if not mask.any():
        st.warning("O seu resultado ainda não foi associado a este simulado.")
        st.stop()
    linha_aluno = resumo_df[mask].iloc[0]
    aluno_sel = str(linha_aluno.get("Name") or "").strip() or f"Matrícula {linha_aluno['Roll No']}"

total_q = len(detalhe_df["questao"].unique()) if "questao" in detalhe_df.columns else 46
acertos_aluno = int(linha_aluno.get("Correct Answers", linha_aluno.get("Total Marks", 0)))
erros_aluno = int(linha_aluno.get("Incorrect Answers", 0))
brancos_aluno = int(linha_aluno.get("Not attempted", 0))
rank_raw = str(linha_aluno.get("Rank", "-")).strip().rstrip("º")
rank_txt = f"{rank_raw}º" if rank_raw and rank_raw != "-" else "-"
media_turma = float(resumo_df["Total Marks"].mean())

c1, c2, c3, c4, c5 = st.columns([1.6, 1, 1.1, 0.9, 1])
cards = [
    (c1, "Aluno / Registo", aluno_sel, "kpi-value kpi-value--nome"),
    (c2, "Acertos", f"{acertos_aluno} / {total_q}", "kpi-value"),
    (c3, "Erros / Em branco", f"{erros_aluno} / {brancos_aluno}", "kpi-value"),
    (c4, "Posição", rank_txt, "kpi-value"),
    (c5, "Média da turma", f"{media_turma:.1f}", "kpi-value"),
]
for col, label, val, cls in cards:
    with col:
        st.markdown(
            f'<div class="kpi-box"><div class="kpi-label">{label}</div><div class="{cls}">{val}</div></div>',
            unsafe_allow_html=True,
        )

st.divider()

materias = ["Matemática", "Linguagens", "Física", "Biologia", "Química"]
presentes = [m for m in materias if m in resumo_df.columns]
sub_df = detalhe_df[detalhe_df["roll_no"] == str(linha_aluno["Roll No"]).strip()].copy()

col_g1, col_g2 = st.columns([1.35, 1])

with col_g1:
    if presentes:
        comp_rows = []
        for m in presentes:
            comp_rows.append({"Matéria": m, "Pontuação": float(linha_aluno.get(m, 0)), "Série": "Aluno"})
            comp_rows.append({"Matéria": m, "Pontuação": float(resumo_df[m].mean()), "Série": "Média da turma"})
        comp_df = pd.DataFrame(comp_rows)
        fig = px.bar(
            comp_df,
            x="Matéria",
            y="Pontuação",
            color="Série",
            barmode="group",
            title="Acertos por Matéria — Aluno vs. Turma",
        )
        fig.update_layout(margin=dict(t=72, b=24, l=10, r=10))
        st.plotly_chart(fig, width="stretch")

with col_g2:
    status_counts = sub_df["status"].value_counts().reset_index()
    status_counts.columns = ["Estado", "Quantidade"]
    fig_pie = px.pie(
        status_counts,
        names="Estado",
        values="Quantidade",
        hole=0.55,
        title="Distribuição das Questões",
    )
    fig_pie.update_layout(margin=dict(t=72, b=24, l=10, r=10))
    st.plotly_chart(fig_pie, width="stretch")

tem_meta = {"materia", "dificuldade"}.issubset(sub_df.columns) and sub_df["dificuldade"].notna().any()
if tem_meta:
    st.subheader("Desempenho por Dificuldade e Matéria")
    dif_df = (
        sub_df.dropna(subset=["dificuldade"])
        .groupby(["materia", "dificuldade", "status"])
        .size()
        .reset_index(name="qtd")
    )
    fig_dif = px.bar(
        dif_df,
        x="materia",
        y="qtd",
        color="status",
        facet_col="dificuldade",
        barmode="stack",
        title="Questões por Dificuldade (F / M / D)",
    )
    fig_dif.update_layout(margin=dict(t=76, b=24, l=10, r=10))
    st.plotly_chart(fig_dif, width="stretch")

    if "assunto" in sub_df.columns and sub_df["assunto"].notna().any():
        st.subheader("Resumo por Assunto")
        assunto_tbl = (
            sub_df.groupby(["materia", "assunto", "status"])
            .size()
            .unstack(fill_value=0)
            .reset_index()
        )
        st.dataframe(assunto_tbl, width="stretch", hide_index=True)
else:
    st.info(
        "Para ver os gráficos de **Dificuldade (F/M/D)** e **Assunto** como no boletim de exemplo, "
        "carregue na barra lateral um CSV com as colunas `questao,materia,assunto,dificuldade`."
    )

if user["role"] == "professor":
    st.subheader("Visão coletiva da turma (apenas professor)")
    cols_turma = [c for c in ["Rank", "Roll No", "Name", "Total Marks", *presentes, "Not attempted"] if c in resumo_df.columns]
    st.dataframe(resumo_df[cols_turma], width="stretch", hide_index=True)

st.subheader("Detalhamento questão por questão")
cols_det = [c for c in ["questao", "materia", "assunto", "dificuldade", "resposta", "gabarito", "status", "pontos"] if c in sub_df.columns]
st.dataframe(sub_df[cols_det], width="stretch", hide_index=True)
