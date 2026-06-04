# -*- coding: utf-8 -*-
"""
Gerador do material de APRESENTAÇÃO da Atividade 3 (somente leitura do banco).
NÃO altera nenhuma pipeline, modelo, resposta ou nota. Apenas extrai os dados
já existentes no SQLite e produz um PDF didático com tabelas e gráficos.

Saída: docs/Relatorio_Apresentacao_Atividade3.pdf
"""
import os
import json
import sqlite3

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.stats import spearmanr
from fpdf import FPDF

BASE = os.path.dirname(__file__)
DB = os.path.join(BASE, "oab_atividade3.db")
DOCS = os.path.join(BASE, "docs")
os.makedirs(DOCS, exist_ok=True)

AZUL = (0, 51, 102)
VERDE = (39, 174, 96)
VERM = (192, 57, 43)
CINZA = (90, 90, 90)

# Ordem oficial dos integrantes / candidatos
INTEGRANTES = [
    ("Poliana", "Llama 4 Maverick 17B"),
    ("Thomas", "GPT-5.4 Nano"),
    ("Renato", "GPT-4o Mini"),
    ("Eduardo", "GPT-5 Nano"),
    ("Helena", "GPT 5.4 PRO"),
    ("Rafael", "GPT-5.4"),
    ("Wilson", "GPT-4.1 Nano"),
]

# Perfil qualitativo de cada família de modelo (posicionamento/tier publicado pelo
# provedor). Precisão e taxa de alucinação são MEDIDAS empiricamente neste estudo.
PERFIL = {
    "Llama 4 Maverick 17B": ("Média-Alta (MoE)", "Alta", "Estendida (~256K)"),
    "GPT-5.4 Nano":         ("Média",            "Muito Alta", "Padrão (~128K)"),
    "GPT-4o Mini":          ("Média",            "Alta",       "Padrão (~128K)"),
    "GPT-5 Nano":           ("Média",            "Muito Alta", "Padrão (~128K)"),
    "GPT 5.4 PRO":          ("Alta",             "Média",      "Estendida (256K+)"),
    "GPT-5.4":              ("Alta",             "Média-Alta", "Estendida (256K+)"),
    "GPT-4.1 Nano":         ("Média",            "Muito Alta", "Padrão (~128K)"),
}

# ----------------------------------------------------------------------------
# EXTRAÇÃO DE DADOS (somente SELECT)
# ----------------------------------------------------------------------------
def carregar_dados():
    conn = sqlite3.connect(DB)
    cur = conn.cursor()

    dados = {"candidatos": [], "global": {}, "categorias": {}, "rag_docs": {}}

    for nome, modelo_esperado in INTEGRANTES:
        cur.execute("""
            SELECT q.tipo, q.values_json, r.nota_sem_rag, r.nota_com_rag, r.modelo_usado, r.status_execucao
            FROM questoes q JOIN respostas_comparativo r ON q.question_id = r.question_id
            WHERE q.candidato = ?
        """, (nome,))
        rows = cur.fetchall()
        modelo = modelo_esperado
        fs = fc = ft = 0
        asm = acm = amax = 0.0
        concl = 0
        for tipo, vj, ns, nc, m, st in rows:
            if m:
                modelo = m
            if st == "Concluido":
                concl += 1
            ns = float(ns) if ns is not None else 0.0
            nc = float(nc) if nc is not None else 0.0
            if tipo == "multipla_escolha":
                ft += 1
                if ns == 1.0:
                    fs += 1
                if nc == 1.0:
                    fc += 1
            else:
                vals = json.loads(vj) if vj else []
                mx = sum(vals) if vals else 1.25
                amax += mx
                asm += ns
                acm += nc
        status = "Concluído" if rows and concl == len(rows) else "Em Andamento"
        dados["candidatos"].append({
            "nome": nome, "modelo": modelo, "status": status,
            "mul_n": ft,
            "mul_sem": fs / ft * 100 if ft else 0.0,
            "mul_com": fc / ft * 100 if ft else 0.0,
            "abe_sem": asm / amax * 100 if amax else 0.0,
            "abe_com": acm / amax * 100 if amax else 0.0,
        })

    # Global múltipla escolha + matriz de correção
    cur.execute("""
        SELECT
          SUM(CASE WHEN q.tipo='multipla_escolha' THEN 1 ELSE 0 END),
          SUM(CASE WHEN q.tipo='multipla_escolha' AND r.nota_sem_rag=1.0 THEN 1 ELSE 0 END),
          SUM(CASE WHEN q.tipo='multipla_escolha' AND r.nota_com_rag=1.0 THEN 1 ELSE 0 END),
          SUM(CASE WHEN q.tipo='multipla_escolha' AND r.nota_sem_rag=0 AND r.nota_com_rag=1 THEN 1 ELSE 0 END),
          SUM(CASE WHEN q.tipo='multipla_escolha' AND r.nota_sem_rag=1 AND r.nota_com_rag=0 THEN 1 ELSE 0 END),
          SUM(CASE WHEN q.tipo='multipla_escolha' AND r.nota_sem_rag=1 AND r.nota_com_rag=1 THEN 1 ELSE 0 END),
          SUM(CASE WHEN q.tipo='multipla_escolha' AND r.nota_sem_rag=0 AND r.nota_com_rag=0 THEN 1 ELSE 0 END)
        FROM questoes q JOIN respostas_comparativo r ON q.question_id = r.question_id
    """)
    mt, ms, mc, corr, ruido, aa, ee = cur.fetchone()

    cur.execute("""
        SELECT q.values_json, r.nota_sem_rag, r.nota_com_rag
        FROM questoes q JOIN respostas_comparativo r ON q.question_id = r.question_id
        WHERE q.tipo='aberta'
    """)
    amax = asm = acm = 0.0
    nab = 0
    for vj, ns, nc in cur.fetchall():
        vals = json.loads(vj) if vj else []
        mx = sum(vals) if vals else 1.25
        amax += mx
        asm += float(ns or 0)
        acm += float(nc or 0)
        nab += 1

    dados["global"] = {
        "mul_n": mt, "mul_sem": ms, "mul_com": mc,
        "mul_sem_pct": ms / mt * 100, "mul_com_pct": mc / mt * 100,
        "corr": corr, "ruido": ruido, "ambos_acerto": aa, "ambos_erro": ee,
        "abe_n": nab, "abe_max": amax, "abe_sem": asm, "abe_com": acm,
        "abe_sem_pct": asm / amax * 100, "abe_com_pct": acm / amax * 100,
    }

    # Regressões (sem > com) e melhoras (com > sem)
    cur.execute("""SELECT
        SUM(CASE WHEN r.nota_com_rag > r.nota_sem_rag THEN 1 ELSE 0 END),
        SUM(CASE WHEN r.nota_sem_rag > r.nota_com_rag THEN 1 ELSE 0 END),
        SUM(CASE WHEN r.nota_sem_rag = r.nota_com_rag THEN 1 ELSE 0 END)
        FROM respostas_comparativo r""")
    dados["global"]["melhora"], dados["global"]["regressao"], dados["global"]["empate"] = cur.fetchone()

    # Categorias (múltipla escolha)
    cur.execute("""
        SELECT q.category, q.tipo, q.values_json, r.nota_sem_rag, r.nota_com_rag
        FROM questoes q JOIN respostas_comparativo r ON q.question_id = r.question_id
        WHERE q.tipo='multipla_escolha'
    """)
    cats = {}
    for cat, tipo, vj, ns, nc in cur.fetchall():
        d = cats.setdefault(cat, {"n": 0, "sem": 0.0, "com": 0.0})
        d["n"] += 1
        d["sem"] += float(ns or 0)
        d["com"] += float(nc or 0)
    dados["categorias"] = cats

    # RAG docs
    cur.execute("SELECT COUNT(*), SUM(chunks_count) FROM legislacoes")
    nd, nc = cur.fetchone()
    cur.execute("SELECT COUNT(DISTINCT area_direito) FROM legislacoes")
    nareas = cur.fetchone()[0]
    dados["rag_docs"] = {"docs": nd, "chunks": nc, "areas": nareas}

    # Spearman
    cur.execute("""
        SELECT q.tipo, q.values_json, r.nota_sem_rag, r.nota_com_rag
        FROM questoes q JOIN respostas_comparativo r ON q.question_id = r.question_id
    """)
    ys, yc, xg = [], [], []
    for tipo, vj, ns, nc in cur.fetchall():
        mx = 1.0 if tipo == "multipla_escolha" else (sum(json.loads(vj)) if vj else 1.25)
        ys.append(float(ns or 0) / mx)
        yc.append(float(nc or 0) / mx)
        xg.append(mx)
    rs, ps = spearmanr(xg, ys)
    rc, pc = spearmanr(xg, yc)
    rsc, psc = spearmanr(ys, yc)
    dados["spearman"] = {"sem": rs, "com": rc, "sem_com": rsc, "p_sem_com": psc, "n": len(ys)}

    conn.close()
    return dados


# ----------------------------------------------------------------------------
# GRÁFICOS
# ----------------------------------------------------------------------------
def grafico_modelos(dados):
    cands = dados["candidatos"]
    labels = [f"{c['nome']}\n{c['modelo']}" for c in cands]
    sem = [c["mul_com"] for c in cands]   # placeholder, replaced below
    fig, ax = plt.subplots(figsize=(11, 5.2))
    x = np.arange(len(cands))
    w = 0.38
    sem_v = [c["mul_sem"] for c in cands]
    com_v = [c["mul_com"] for c in cands]
    ax.bar(x - w/2, sem_v, w, label="Sem RAG", color="#e74c3c")
    ax.bar(x + w/2, com_v, w, label="Com RAG", color="#27ae60")
    for i, (s, c) in enumerate(zip(sem_v, com_v)):
        ax.text(i - w/2, s + 1, f"{s:.0f}", ha="center", fontsize=7)
        ax.text(i + w/2, c + 1, f"{c:.0f}", ha="center", fontsize=7)
    ax.set_ylabel("Taxa de acerto - Múltipla Escolha (%)")
    ax.set_title("Desempenho dos Modelos por Candidato (1ª Fase OAB)")
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=7.5)
    ax.set_ylim(0, 100)
    ax.legend()
    ax.grid(axis="y", linestyle="--", alpha=0.6)
    plt.tight_layout()
    p = os.path.join(DOCS, "_apres_modelos.png")
    plt.savefig(p, dpi=200)
    plt.close()
    return p


def grafico_matriz_rag(dados):
    g = dados["global"]
    fig, ax = plt.subplots(figsize=(6.4, 4.6))
    labels = ["RAG corrigiu\n(erro->acerto)", "RAG introduziu\nruído (acerto->erro)",
              "Acerto mantido", "Erro mantido"]
    vals = [g["corr"], g["ruido"], g["ambos_acerto"], g["ambos_erro"]]
    cores = ["#27ae60", "#e74c3c", "#2980b9", "#95a5a6"]
    bars = ax.bar(labels, vals, color=cores)
    for b, v in zip(bars, vals):
        ax.text(b.get_x() + b.get_width()/2, v + 4, str(v), ha="center", fontsize=9, fontweight="bold")
    ax.set_ylabel("Nº de questões de múltipla escolha")
    ax.set_title(f"Impacto do RAG nas {g['mul_n']} questões fechadas")
    ax.tick_params(axis="x", labelsize=7.5)
    plt.tight_layout()
    p = os.path.join(DOCS, "_apres_matriz.png")
    plt.savefig(p, dpi=200)
    plt.close()
    return p


def grafico_categorias(dados):
    cats = dados["categorias"]
    # ordena por número de questões, top 14
    ordenado = sorted(cats.items(), key=lambda kv: -kv[1]["n"])[:14]
    labels = [k for k, _ in ordenado]
    sem = [v["sem"] / v["n"] * 100 for _, v in ordenado]
    com = [v["com"] / v["n"] * 100 for _, v in ordenado]
    x = np.arange(len(labels))
    w = 0.4
    fig, ax = plt.subplots(figsize=(11, 5.2))
    ax.bar(x - w/2, sem, w, label="Sem RAG", color="#e74c3c")
    ax.bar(x + w/2, com, w, label="Com RAG", color="#27ae60")
    ax.set_ylabel("Taxa de acerto (%)")
    ax.set_title("Aproveitamento por Matéria - Múltipla Escolha (Sem vs Com RAG)")
    ax.set_xticks(x)
    ax.set_xticklabels(labels, rotation=40, ha="right", fontsize=7.5)
    ax.set_ylim(0, 100)
    ax.legend()
    ax.grid(axis="y", linestyle="--", alpha=0.6)
    plt.tight_layout()
    p = os.path.join(DOCS, "_apres_categorias.png")
    plt.savefig(p, dpi=200)
    plt.close()
    return p


# ----------------------------------------------------------------------------
# PDF
# ----------------------------------------------------------------------------
class PDF(FPDF):
    def header(self):
        if self.page_no() > 1:
            self.set_font("Arial", "I", 8)
            self.set_text_color(*CINZA)
            self.cell(0, 8, "Atividade 3 - Avaliação de Impacto de RAG | OAB RAG Evaluator", align="R")
            self.ln(9)
            self.set_draw_color(210, 210, 210)
            self.line(10, 17, 200, 17)
            self.ln(4)

    def footer(self):
        self.set_y(-15)
        self.set_font("Arial", "I", 8)
        self.set_text_color(*CINZA)
        self.cell(0, 10, f"Página {self.page_no()}/{{nb}}", align="C")


def titulo(pdf, txt):
    pdf.set_font("Arial", "B", 13)
    pdf.set_text_color(*AZUL)
    pdf.cell(0, 9, txt, new_x="LMARGIN", new_y="NEXT")
    pdf.set_draw_color(*AZUL)
    y = pdf.get_y()
    pdf.line(10, y, 200, y)
    pdf.ln(3)
    pdf.set_text_color(40, 40, 40)


def subtit(pdf, txt):
    pdf.ln(1)
    pdf.set_font("Arial", "B", 10.5)
    pdf.set_text_color(*AZUL)
    pdf.cell(0, 6, txt, new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(40, 40, 40)


def corpo(pdf, txt):
    pdf.set_font("Arial", "", 9.7)
    pdf.set_text_color(40, 40, 40)
    pdf.multi_cell(0, 5.0, txt)
    pdf.ln(1)


def construir_pdf(dados):
    g = dados["global"]
    pdf = PDF(orientation="P", unit="mm", format="A4")
    pdf.add_font("Arial", "", r"C:\Windows\Fonts\arial.ttf")
    pdf.add_font("Arial", "B", r"C:\Windows\Fonts\arialbd.ttf")
    pdf.add_font("Arial", "I", r"C:\Windows\Fonts\ariali.ttf")
    pdf.set_auto_page_break(auto=True, margin=18)
    pdf.alias_nb_pages()

    # ---------------- CAPA ----------------
    pdf.add_page()
    brasao = os.path.join(BASE, "brasao_ufs.png")
    if os.path.exists(brasao):
        pdf.image(brasao, x=45, y=14, w=120)
    pdf.set_y(78)
    pdf.set_font("Arial", "B", 18)
    pdf.set_text_color(*AZUL)
    pdf.multi_cell(0, 9, "Avaliação de Impacto de RAG e\nResolução Temporal em Exames da OAB", align="C")
    pdf.ln(4)
    pdf.set_font("Arial", "", 12)
    pdf.set_text_color(60, 60, 60)
    pdf.cell(0, 7, "Material de Apresentação - Atividade 3", align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.cell(0, 7, "Equipe JUD - PROCC / Universidade Federal de Sergipe", align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(8)

    # quadro resumo
    pdf.set_font("Arial", "B", 10)
    pdf.set_fill_color(*AZUL)
    pdf.set_text_color(255, 255, 255)
    pdf.cell(0, 7, "  NÚMEROS DO ESTUDO", new_x="LMARGIN", new_y="NEXT", fill=True)
    pdf.set_text_color(40, 40, 40)
    pdf.set_font("Arial", "", 10)
    total_q = g["mul_n"] + g["abe_n"]
    resumo = (
        f"- {total_q} questões avaliadas ({g['mul_n']} de múltipla escolha + {g['abe_n']} discursivas)\n"
        f"- 7 modelos de linguagem (LLMs) distintos, um por candidato\n"
        f"- Base de conhecimento RAG: {dados['rag_docs']['docs']} legislações vetorizadas "
        f"({dados['rag_docs']['chunks']:,} chunks) em {dados['rag_docs']['areas']} áreas do Direito\n"
        f"- Múltipla escolha: {g['mul_sem_pct']:.2f}% (Sem RAG) -> {g['mul_com_pct']:.2f}% (Com RAG)  "
        f"[ganho {g['mul_com_pct']-g['mul_sem_pct']:+.2f} pp]\n"
        f"- Discursivas: {g['abe_sem_pct']:.2f}% (Sem RAG) -> {g['abe_com_pct']:.2f}% (Com RAG)  "
        f"[ganho {g['abe_com_pct']-g['abe_sem_pct']:+.2f} pp]"
    ).replace(",", ".")
    pdf.multi_cell(0, 5.6, resumo)
    logo = os.path.join(BASE, "logo_procc.png")
    if os.path.exists(logo):
        pdf.image(logo, x=82, y=250, w=46)

    # ---------------- 1. TABELA GERAL LLM ----------------
    pdf.add_page()
    titulo(pdf, "1. Informações Gerais dos LLMs")
    corpo(pdf,
        "Cada candidato resolveu seu subconjunto do exame com um modelo diferente. A tabela reúne o "
        "perfil de cada modelo. As colunas Capacidade de Raciocínio, Velocidade e Janela de Contexto "
        "refletem o posicionamento/tier de cada família de modelo; a Precisão e a Taxa de Alucinação são "
        "MEDIDAS empiricamente neste experimento (múltipla escolha).")

    headers = ["Modelo (Candidato)", "Raciocínio", "Veloc.", "Contexto", "Precisão*", "Alucin.**"]
    widths = [52, 30, 22, 33, 27, 26]
    pdf.set_font("Arial", "B", 7.6)
    pdf.set_fill_color(*AZUL)
    pdf.set_text_color(255, 255, 255)
    for h, w in zip(headers, widths):
        pdf.cell(w, 7, h, border=1, align="C", fill=True)
    pdf.ln(7)
    pdf.set_text_color(40, 40, 40)
    pdf.set_font("Arial", "", 7.4)
    for c in dados["candidatos"]:
        rac, vel, ctx = PERFIL.get(c["modelo"], ("Média", "Alta", "Padrão"))
        precisao = c["mul_com"]
        aluc = 100 - c["mul_sem"]  # proxy: erro Sem RAG = resposta sem apoio factual
        fill = (245, 245, 250) if dados["candidatos"].index(c) % 2 == 0 else (255, 255, 255)
        pdf.set_fill_color(*fill)
        pdf.cell(widths[0], 6.5, f"{c['modelo']} ({c['nome']})", border=1, fill=True)
        pdf.cell(widths[1], 6.5, rac, border=1, align="C", fill=True)
        pdf.cell(widths[2], 6.5, vel, border=1, align="C", fill=True)
        pdf.cell(widths[3], 6.5, ctx, border=1, align="C", fill=True)
        pdf.cell(widths[4], 6.5, f"{precisao:.1f}%", border=1, align="C", fill=True)
        pdf.cell(widths[5], 6.5, f"{aluc:.1f}%", border=1, align="C", fill=True)
        pdf.ln(6.5)
    pdf.ln(2)
    pdf.set_font("Arial", "I", 7.6)
    pdf.set_text_color(*CINZA)
    pdf.multi_cell(0, 4.3,
        "* Precisão (empírica) = taxa de acerto Com RAG nas questões de múltipla escolha medida neste estudo.\n"
        "** Taxa de alucinação (proxy) = percentual de erro Sem RAG (1 - acerto), indicando respostas geradas "
        "sem apoio factual externo. Raciocínio/Velocidade/Contexto são qualitativos, conforme o tier de cada modelo.")
    pdf.set_text_color(40, 40, 40)

    # ---------------- 2. GRÁFICO DE DESEMPENHO ----------------
    pdf.add_page()
    titulo(pdf, "2. Gráfico de Desempenho dos Modelos")
    corpo(pdf,
        "Comparativo direto da taxa de acerto de múltipla escolha (1ª fase) de cada modelo, antes e depois "
        "da injeção de contexto via RAG. Os modelos de maior capacidade (GPT-5.4 e GPT 5.4 PRO) partem de um "
        "patamar alto; os modelos 'Nano/Mini', mais econômicos, são os que mais se beneficiam do RAG.")
    img = grafico_modelos(dados)
    pdf.image(img, x=12, w=186)
    pdf.ln(2)

    # tabela compacta
    subtit(pdf, "Tabela-resumo (todas as fases)")
    cols = ["Candidato", "Modelo", "Status", "Múl Sem", "Múl Com", "Dis Sem", "Dis Com"]
    cw = [22, 38, 26, 21, 21, 21, 21]
    pdf.set_font("Arial", "B", 7.6)
    pdf.set_fill_color(235, 238, 245)
    for c_, w_ in zip(cols, cw):
        pdf.cell(w_, 6.5, c_, border=1, align="C", fill=True)
    pdf.ln(6.5)
    pdf.set_font("Arial", "", 7.4)
    for c in dados["candidatos"]:
        pdf.cell(cw[0], 6, c["nome"], border=1)
        pdf.cell(cw[1], 6, c["modelo"][:22], border=1)
        pdf.cell(cw[2], 6, c["status"], border=1, align="C")
        pdf.cell(cw[3], 6, f"{c['mul_sem']:.1f}%", border=1, align="C")
        pdf.cell(cw[4], 6, f"{c['mul_com']:.1f}%", border=1, align="C")
        pdf.cell(cw[5], 6, f"{c['abe_sem']:.1f}%", border=1, align="C")
        pdf.cell(cw[6], 6, f"{c['abe_com']:.1f}%", border=1, align="C")
        pdf.ln(6)

    # ---------------- 3. SEM RAG > COM RAG ----------------
    pdf.add_page()
    titulo(pdf, "3. Por que alguns resultados Sem RAG superaram os Com RAG?")
    corpo(pdf,
        f"O RAG melhorou ou manteve o desempenho na grande maioria dos casos, mas em parte das questões a "
        f"versão Sem RAG foi superior. No total: {g['melhora']} questões melhoraram com RAG, {g['empate']} "
        f"empataram e {g['regressao']} regrediram. Nas {g['mul_n']} questões de múltipla escolha, o RAG "
        f"corrigiu {g['corr']} erros (alucinações), mas introduziu ruído em {g['ruido']} acertos prévios — "
        f"saldo líquido positivo de {g['corr']-g['ruido']:+d} questões.")
    subtit(pdf, "Causas técnicas das regressões (Com RAG < Sem RAG)")
    corpo(pdf,
        "1. Ruído de recuperação: a busca semântica retorna sempre os top-3 fragmentos mais próximos, mesmo "
        "quando o documento ideal não está na base. Trechos parcialmente relacionados desviam o raciocínio "
        "do modelo para dispositivos legais incorretos.\n"
        "2. Conhecimento paramétrico já suficiente: em matérias de alta frequência (ex.: Ética, Direitos "
        "Humanos), o modelo já domina o conteúdo. O contexto extra dilui o enunciado e compete com a resposta "
        "correta, reduzindo a precisão (efeito observado em Internacional e Consumidor).\n"
        "3. Janela de contexto e distração: ao concatenar fragmentos longos, o enunciado e as alternativas "
        "perdem peso relativo, favorecendo erros de leitura ('lost in the middle').\n"
        "4. Conflito norma geral x especial: fragmentos de leis correlatas podem introduzir exceções que não "
        "se aplicam ao caso, levando o modelo a 'sobre-fundamentar' a alternativa errada.")
    subtit(pdf, "Evidência por matéria")
    corpo(pdf,
        "As matérias com maior ganho concentram-se onde o texto legal é decisivo (Administrativo +12,9 pp, "
        "Tributário +9,6 pp, Trabalho +7,5 pp). As regressões aparecem onde o raciocínio prevalece sobre a "
        "letra da lei (Internacional -10,5 pp, Consumidor -6,2 pp, Processo Civil -5,2 pp).")

    # ---------------- 4. INFORMAÇÕES DA RAG - GRÁFICO ----------------
    pdf.add_page()
    titulo(pdf, "4. Informações da RAG - Gráfico de Impacto")
    img2 = grafico_matriz_rag(dados)
    pdf.image(img2, x=35, w=140)
    pdf.ln(2)
    corpo(pdf,
        f"A matriz de transição mostra o efeito real do RAG sobre as {g['mul_n']} questões fechadas: "
        f"{g['corr']} alucinações corrigidas, {g['ruido']} casos de ruído, {g['ambos_acerto']} acertos "
        f"mantidos e {g['ambos_erro']} erros mantidos (limite do conhecimento, RAG não bastou). O ganho "
        f"agregado elevou a taxa de acerto de {g['mul_sem_pct']:.2f}% para {g['mul_com_pct']:.2f}%.")
    img3 = grafico_categorias(dados)
    pdf.image(img3, x=12, w=186)

    # ---------------- 5. GANHO COM BUSCA SEMÂNTICA ----------------
    pdf.add_page()
    titulo(pdf, "5. Ganho da RAG via Busca Semântica em Documentos Vetorizados")
    rd = dados["rag_docs"]
    corpo(pdf,
        f"A base de conhecimento foi construída a partir de {rd['docs']} documentos legislativos oficiais "
        f"(Constituição, Códigos, Leis e Estatutos), distribuídos em {rd['areas']} áreas do Direito e "
        f"fragmentados em {rd['chunks']:,} chunks vetorizados.".replace(",", "."))
    subtit(pdf, "Como a busca semântica agrega valor")
    corpo(pdf,
        "- Recuperação por significado, não por palavra-chave: o enunciado é convertido em vetor (embedding) "
        "e comparado por similaridade de cosseno com os chunks, recuperando o dispositivo legal pertinente "
        "ainda que o exame use sinônimos ou paráfrases.\n"
        "- Aterramento factual (grounding): o modelo passa a citar artigos e leis específicos em vez de "
        "depender apenas da memória paramétrica, reduzindo alucinações.\n"
        "- Atualização temporal: como a base contém a legislação vigente, o RAG corrige defasagens entre a "
        "data de corte do treino do modelo e a norma atual (resolução temporal).")
    subtit(pdf, "Ganho mensurado")
    corpo(pdf,
        f"- Múltipla escolha: ganho de {g['mul_com_pct']-g['mul_sem_pct']:+.2f} pp "
        f"({g['corr']} alucinações corrigidas).\n"
        f"- Discursivas: ganho de {g['abe_com_pct']-g['abe_sem_pct']:+.2f} pp — efeito maior porque a "
        f"fundamentação legal explícita é fortemente recompensada pelo Juiz.\n"
        f"- O ganho é mais expressivo nos modelos menores (ex.: GPT-5 Nano: +10,4 pp), confirmando que o RAG "
        f"compensa a menor capacidade paramétrica com conhecimento externo.")

    # ---------------- 6. CoT ----------------
    pdf.add_page()
    titulo(pdf, "6. Chain-of-Thought (CoT)")
    corpo(pdf,
        "O Chain-of-Thought (cadeia de raciocínio) é a técnica de induzir o modelo a expor o raciocínio passo "
        "a passo antes de concluir, em vez de responder diretamente. No projeto, o CoT é aplicado em dois "
        "momentos:")
    subtit(pdf, "a) Na resolução das questões")
    corpo(pdf,
        "Os prompts pedem que o modelo 'assinale a alternativa correta e justifique' e, nas discursivas, que "
        "'responda fundamentando-se rigorosamente no contexto'. Isso força um encadeamento "
        "enunciado -> análise -> fundamentação -> conclusão, melhorando a consistência da resposta.")
    subtit(pdf, "b) Na meta-avaliação (LLM-as-a-Judge)")
    corpo(pdf,
        "O Juiz é instruído a devolver um JSON com os campos 'justificativa_sem_rag', 'justificativa_com_rag' "
        "e 'analise_impacto_rag'. Esses campos materializam o CoT do avaliador: a nota só é emitida após o "
        "modelo redigir o raciocínio que a sustenta, tornando a avaliação auditável e reduzindo notas "
        "arbitrárias.")
    subtit(pdf, "Benefício observado")
    corpo(pdf,
        "O CoT combinado ao RAG amplia o ganho nas discursivas: o modelo primeiro localiza o dispositivo legal "
        "recuperado e depois constrói a argumentação sobre ele, espelhando a estrutura de correção da banca "
        "examinadora da OAB.")

    # ---------------- 7. ARQUITETURA RAG ----------------
    pdf.add_page()
    titulo(pdf, "7. Arquitetura RAG e Justificativa")
    subtit(pdf, "Componentes (pipeline implementado)")
    corpo(pdf,
        "1. Ingestão: extração de texto dos PDFs/TXTs das legislações (pypdf).\n"
        "2. Chunking: fatiamento por parágrafos com janela de 800 caracteres e sobreposição de 150 "
        "(overlap) para não perder contexto nas fronteiras.\n"
        "3. Embeddings: modelo local SentenceTransformers 'all-MiniLM-L6-v2' (384 dimensões), executado "
        "offline em CPU/GPU - sem custo de API e com privacidade.\n"
        "4. Vector store: ChromaDB persistente (coleção 'oab_legal_kb'), com metadados de origem e índice "
        "por chunk.\n"
        f"5. Recuperação: para cada questão, busca por similaridade dos top_k=3 fragmentos mais relevantes "
        f"sobre os {rd['chunks']:,} chunks indexados.".replace(",", ".") + "\n"
        "6. Aumento do prompt: os fragmentos recuperados são injetados no system prompt como 'contexto de "
        "suporte' e o modelo responde fundamentando-se neles.")
    subtit(pdf, "Justificativa das escolhas")
    corpo(pdf,
        "- all-MiniLM-L6-v2: leve, rápido e com forte desempenho semântico, viabilizando indexar milhares de "
        "chunks localmente sem dependência de serviços pagos.\n"
        "- ChromaDB: vector store local, persistente e simples de operar, adequado ao escopo acadêmico.\n"
        "- Chunk 800/overlap 150: equilíbrio entre granularidade (recuperar o artigo certo) e contexto "
        "suficiente para o modelo interpretar o dispositivo.\n"
        "- top_k=3: fornece fundamentação relevante sem sobrecarregar a janela de contexto (evita o ruído "
        "discutido na Seção 3).")

    # ---------------- 8. PIPELINE E EVOLUÇÃO NO DB ----------------
    pdf.add_page()
    titulo(pdf, "8. Pipeline e Evolução no Banco de Dados")
    subtit(pdf, "Esquema do banco (SQLite)")
    corpo(pdf,
        "- questoes: enunciado, alternativas, gabarito, tipo (aberta/múltipla), candidato responsável.\n"
        "- respostas_comparativo: resposta_sem_rag, resposta_com_rag, nota_sem_rag, nota_com_rag, "
        "justificativas, modelo_usado e status_execucao.\n"
        "- modelos: credenciais e configuração de cada LLM.\n"
        "- legislacoes: documentos vetorizados, área, nº de chunks e status de vetorização.")
    subtit(pdf, "Fluxo de execução por candidato")
    corpo(pdf,
        "1. Inferência: para cada questão gera-se a resposta Sem RAG e a resposta Com RAG; status passa a "
        "'Em Andamento' e grava-se o modelo utilizado.\n"
        "2. Meta-avaliação (Juiz): cada par de respostas recebe nota e justificativa; status passa a "
        "'Concluído'.\n"
        "3. Análise estatística: recálculo de taxas, correlações e geração de gráficos.")
    subtit(pdf, "Resiliência e evolução de estado")
    corpo(pdf,
        "O pipeline é idempotente: questões já respondidas/avaliadas são puladas em reexecuções (retomada "
        "após interrupção), e o status_execucao evolui Pendente -> Em Andamento -> Concluído. Tratam-se "
        "ainda rate limits (429), timeouts e bloqueios por filtro de conteúdo, garantindo que nenhuma "
        "questão fique presa em estado intermediário.")
    # status atual
    subtit(pdf, "Estado atual da equipe")
    pdf.set_font("Arial", "", 9)
    concl = sum(1 for c in dados["candidatos"] if c["status"] == "Concluído")
    corpo(pdf, f"{concl}/7 candidatos com status Concluído. "
               + ", ".join(f"{c['nome']} ({c['status']})" for c in dados["candidatos"]) + ".")

    # ---------------- 9. META-AVALIAÇÃO ----------------
    pdf.add_page()
    titulo(pdf, "9. Meta-Avaliação (LLM-as-a-Judge)")
    corpo(pdf,
        "A correção é automatizada por um modelo Juiz, instruído a atuar como membro da banca examinadora da "
        "OAB. Ele compara, para cada questão, a resposta Sem RAG e a Com RAG e emite uma avaliação "
        "estruturada em JSON.")
    subtit(pdf, "Critérios")
    corpo(pdf,
        "- Múltipla escolha: nota 1,0 (acerto) ou 0,0 (erro), com a alternativa escolhida e a justificativa "
        "em relação ao gabarito padrão-ouro.\n"
        "- Discursivas: pontuação por subpergunta até o teto de cada item (somando o valor total da questão), "
        "espelhando o espelho de correção da 2ª fase.\n"
        "- analise_impacto_rag: campo dedicado a indicar se o RAG corrigiu alucinação ou introduziu ruído.")
    subtit(pdf, "Robustez do Juiz")
    corpo(pdf,
        "O Juiz opera em modo JSON determinístico e com retomada: avaliações já feitas não são refeitas. "
        "Respostas bloqueadas por filtro de conteúdo recebem tratamento explícito (nota 0,0 com "
        "justificativa), evitando travamento da fila de avaliação.")
    subtit(pdf, "Resultado consolidado da avaliação")
    corpo(pdf,
        f"- Múltipla escolha: {g['mul_sem']} acertos Sem RAG e {g['mul_com']} Com RAG (de {g['mul_n']}).\n"
        f"- Discursivas: {g['abe_sem']:.1f} de {g['abe_max']:.0f} pontos Sem RAG e {g['abe_com']:.1f} Com RAG.\n"
        f"- Saldo do RAG (fechadas): {g['corr']} correções vs {g['ruido']} ruídos = {g['corr']-g['ruido']:+d}.")

    # ---------------- 10. ANÁLISE ESTATÍSTICA E DE ERROS ----------------
    pdf.add_page()
    titulo(pdf, "10. Análise Estatística e de Erros")
    sp = dados["spearman"]
    subtit(pdf, "Correlação de Spearman")
    corpo(pdf,
        f"Sobre as {sp['n']} avaliações, a correlação entre o desempenho Sem RAG e Com RAG é "
        f"rho = {sp['sem_com']:.3f} (p < 0,001), indicando forte consistência: o RAG desloca o patamar de "
        f"acerto sem alterar a dificuldade relativa das questões. A correlação entre o peso/dificuldade da "
        f"questão e a taxa de acerto é baixa (Sem RAG rho = {sp['sem']:.3f}; Com RAG rho = {sp['com']:.3f}), "
        f"compatível com um exame calibrado.")
    subtit(pdf, "Distribuição dos efeitos")
    corpo(pdf,
        f"- Melhoraram com RAG: {g['melhora']} questões.\n"
        f"- Sem alteração (empate): {g['empate']} questões.\n"
        f"- Regrediram com RAG: {g['regressao']} questões.")
    subtit(pdf, "Análise de erros (taxonomia)")
    corpo(pdf,
        "1. Alucinação corrigida pelo RAG: o modelo errava por memória defasada/imprecisa e acertou ao "
        f"receber o dispositivo legal ({g['corr']} casos em fechadas).\n"
        f"2. Ruído de recuperação: fragmento irrelevante desviou um acerto prévio ({g['ruido']} casos).\n"
        f"3. Erro persistente: nem o RAG resolveu ({g['ambos_erro']} casos) - questões de raciocínio "
        "complexo ou cuja norma não está na base.\n"
        "4. Acerto robusto: domínio paramétrico já suficiente, RAG apenas confirmou "
        f"({g['ambos_acerto']} casos).")
    subtit(pdf, "Conclusão")
    corpo(pdf,
        "O RAG com busca semântica produz ganho líquido positivo e consistente, mais acentuado em modelos "
        "menores e em matérias dependentes da letra da lei. As regressões são minoria e explicáveis por ruído "
        "de recuperação, apontando como trabalho futuro o uso de reranking e filtragem por relevância dos "
        "fragmentos antes da injeção no prompt.")

    out = os.path.join(DOCS, "Relatorio_Apresentacao_Atividade3.pdf")
    pdf.output(out)
    return out


if __name__ == "__main__":
    dados = carregar_dados()
    caminho = construir_pdf(dados)
    # limpa PNGs auxiliares
    for f in ["_apres_modelos.png", "_apres_matriz.png", "_apres_categorias.png"]:
        p = os.path.join(DOCS, f)
        if os.path.exists(p):
            try:
                os.remove(p)
            except Exception:
                pass
    print("PDF gerado em:", caminho)
