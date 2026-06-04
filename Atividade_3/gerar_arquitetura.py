# -*- coding: utf-8 -*-
"""
Desenha o diagrama de arquitetura completo do OAB RAG Evaluator.
NÃO altera nenhum código, pipeline ou dado. Apenas gera uma imagem.

Saída: docs/Arquitetura_OAB_RAG.png  (+ versão PDF)
"""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

BASE = os.path.dirname(__file__)
DOCS = os.path.join(BASE, "docs")
os.makedirs(DOCS, exist_ok=True)

# Paleta
C_USER = "#6c5ce7"
C_FRONT = "#3742fa"
C_BACK = "#0984e3"
C_CORE = "#00b894"
C_DATA = "#e17055"
C_EXT = "#d63031"
C_BG = "#f4f6fb"
TXT = "#1e272e"


def box(ax, x, y, w, h, titulo, linhas, cor, title_size=11, body_size=8.4, fc=None):
    """Desenha uma caixa com título colorido e linhas de texto."""
    fc = fc or "#ffffff"
    p = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.15,rounding_size=0.5",
                       linewidth=1.8, edgecolor=cor, facecolor=fc, zorder=2)
    ax.add_patch(p)
    # faixa de título
    ax.add_patch(FancyBboxPatch((x, y + h - 1.5), w, 1.5,
                 boxstyle="round,pad=0.02,rounding_size=0.3",
                 linewidth=0, facecolor=cor, zorder=3, alpha=0.92))
    ax.text(x + w / 2, y + h - 0.75, titulo, ha="center", va="center",
            color="white", fontsize=title_size, fontweight="bold", zorder=4)
    if linhas:
        ax.text(x + 0.45, y + h - 2.2, "\n".join(linhas), ha="left", va="top",
                color=TXT, fontsize=body_size, zorder=4, linespacing=1.45)


def arrow(ax, p1, p2, cor="#57606f", style="-|>", lw=1.8, ls="-", rad=0.0):
    a = FancyArrowPatch(p1, p2, arrowstyle=style, mutation_scale=14,
                        linewidth=lw, color=cor, linestyle=ls,
                        connectionstyle=f"arc3,rad={rad}", zorder=1)
    ax.add_patch(a)


def label(ax, x, y, txt, cor="#2d3436", size=7.6, rot=0):
    ax.text(x, y, txt, ha="center", va="center", fontsize=size, color=cor,
            style="italic", rotation=rot,
            bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.85), zorder=5)


def desenhar():
    fig, ax = plt.subplots(figsize=(18, 12))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis("off")
    fig.patch.set_facecolor(C_BG)
    ax.set_facecolor(C_BG)

    # Título
    ax.text(50, 97.5, "Arquitetura - OAB RAG Evaluator (Atividade 3)",
            ha="center", va="center", fontsize=21, fontweight="bold", color=TXT)
    ax.text(50, 94.3, "Avaliação de Impacto de RAG e Resolução Temporal em Exames da OAB  |  Equipe JUD - PROCC/UFS",
            ha="center", va="center", fontsize=11, color="#636e72")

    # =============== CAMADA 1: USUÁRIO + FRONTEND ===============
    box(ax, 2, 74, 18, 14, "Usuário / Navegador", [
        "Administrador autenticado",
        "(sessão Flask + login)",
        "",
        "Interface SPA renderizada",
        "no browser",
    ], C_USER, fc="#efeaff")

    box(ax, 2, 50, 18, 20, "Frontend (Web UI)", [
        "templates/index.html",
        "static/js/main.js",
        "static/css/style.css",
        "",
        "Abas:",
        "- Dashboard (métricas + gráficos)",
        "- Questões (explorador)",
        "- Vetorização (base RAG)",
        "- Modelos (config LLMs)",
        "",
        "Ações: Inicializar, Indexar,",
        "Rodar Pipeline, Exportar,",
        "Excluir, Relatórios PDF",
    ], C_FRONT, fc="#eaf0ff")

    # =============== CAMADA 2: BACKEND FLASK ===============
    box(ax, 25, 50, 21, 38, "Backend - Flask (app.py)", [
        "Autenticação: login_required",
        "(sessão + senha admin)",
        "",
        "17 rotas REST /api/*:",
        "- /api/setup  - /api/ingest",
        "- /api/run-eval (thread async)",
        "- /api/status-eval (progresso)",
        "- /api/stats  - /api/questions",
        "- /api/legislacoes",
        "- /api/modelos[/config]",
        "- /api/reports/pdf",
        "- /api/delete-results",
        "- /api/export-dump",
        "",
        "Estado: EVAL_STATUS (global)",
        "Execução em segundo plano:",
        "threading.Thread (daemon)",
    ], C_BACK, fc="#e7f3ff", title_size=11.5)

    # =============== CAMADA 3: MÓDULOS CORE ===============
    box(ax, 50, 71.5, 23, 16.5, "pipeline.py  (Orquestração)", [
        "execute_inference_loop()",
        "  -> resposta Sem RAG + Com RAG",
        "execute_judge_evaluation()",
        "  -> LLM-as-a-Judge (notas)",
        "call_azure_openai_chat()",
        "  -> retry, rate-limit 429, timeout,",
        "     content_filter, multi-provedor",
        "get_client_for_model()",
    ], C_CORE, fc="#e6fbf4")

    box(ax, 50, 53.5, 23, 16, "rag_engine.py  (RAG)", [
        "Embeddings: all-MiniLM-L6-v2",
        "(SentenceTransformers, local, 384d)",
        "split_text(): chunk 800 / overlap 150",
        "ingest_documents() -> ChromaDB",
        "retrieve_context(query, top_k=3)",
        "  -> busca semântica (cosseno)",
    ], C_CORE, fc="#e6fbf4")

    box(ax, 50, 38.5, 11, 13.5, "database.py", [
        "SQLite",
        "init / import",
        "export dump",
        "get_connection",
        "reset_results",
    ], C_CORE, fc="#e6fbf4", body_size=8)

    box(ax, 62, 38.5, 11, 13.5, "config.py", [
        ".env",
        "Azure client",
        "deployment",
        "do Juiz",
        "(gpt-4o-mini)",
    ], C_CORE, fc="#e6fbf4", body_size=8)

    box(ax, 50, 24, 11, 13, "analytics.py", [
        "Estatísticas",
        "Spearman",
        "matplotlib",
        "gráficos",
    ], C_CORE, fc="#e6fbf4", body_size=8)

    box(ax, 62, 24, 11, 13, "report_builder", [
        "PDF FPDF",
        "individual",
        "consolidado",
    ], C_CORE, fc="#e6fbf4", body_size=8)

    # =============== CAMADA 4: DADOS + EXTERNOS ===============
    box(ax, 77, 71, 21, 17, "SQLite - oab_atividade3.db", [
        "Tabelas:",
        "- questoes (enunciado, gabarito)",
        "- respostas_comparativo",
        "  (Sem/Com RAG, notas, status)",
        "- modelos (credenciais LLM)",
        "- legislacoes (chunks/status)",
    ], C_DATA, fc="#fdeee7")

    box(ax, 77, 53, 21, 15, "ChromaDB  (Vector Store)", [
        "chroma_db/ (persistente)",
        "Coleção: oab_legal_kb",
        "10.589 chunks vetorizados",
        "43 legislações | 27 áreas",
        "metadados: source, chunk_index",
    ], C_DATA, fc="#fdeee7")

    box(ax, 77, 39, 21, 12, "documentos/ (Corpus)", [
        "Legislação oficial (PDF/TXT):",
        "Constituição, Códigos, Leis,",
        "Estatutos -> extração (pypdf)",
    ], C_DATA, fc="#fdeee7")

    box(ax, 77, 21, 21, 15.5, "Provedores LLM (APIs externas)", [
        "Azure OpenAI / Azure AI Services",
        "OpenAI-compatible | Groq",
        "Google Gemini | Anthropic",
        "",
        "Modelos: GPT-5.4 / 5.4 PRO / Nano,",
        "GPT-4o/4.1 Mini, Llama 4 Maverick",
    ], C_EXT, fc="#fdeaea")

    # =============== SETAS PRINCIPAIS ===============
    # user <-> frontend
    arrow(ax, (11, 74), (11, 70.2), C_USER, lw=2.2)
    arrow(ax, (11.8, 70.2), (11.8, 73.8), C_USER, lw=2.2)
    # frontend <-> backend
    arrow(ax, (20, 62), (25, 62), "#2d3436", lw=2.2)
    arrow(ax, (25, 58), (20, 58), "#2d3436", lw=2.2)
    label(ax, 22.5, 65, "HTTP / JSON", size=7.4)

    # backend -> core modules
    arrow(ax, (46, 79), (50, 79), "#2d3436", rad=0.0)        # pipeline
    arrow(ax, (46, 61), (50, 61), "#2d3436")                  # rag
    arrow(ax, (46, 55), (50, 45), "#2d3436", rad=-0.1)        # database
    arrow(ax, (46, 52), (62, 44.5), "#2d3436", rad=-0.15)     # config
    arrow(ax, (46, 53), (55, 37), "#2d3436", rad=-0.15)       # analytics
    arrow(ax, (46, 51), (66, 37), "#2d3436", rad=-0.2)        # report

    # pipeline -> rag (usa contexto)
    arrow(ax, (61.5, 71.5), (61.5, 69.5), C_CORE, lw=2.0)
    label(ax, 66.5, 70.4, "Com RAG: contexto", size=6.9, cor=C_CORE)

    # pipeline -> external LLM
    arrow(ax, (73, 76), (77, 30), C_EXT, lw=2.0, rad=-0.25)
    label(ax, 77.5, 47, "inferência + Juiz", size=7.0, cor=C_EXT, rot=-66)

    # rag -> chromadb
    arrow(ax, (73, 61), (77, 60.5), C_DATA, lw=2.0)
    label(ax, 75, 63, "index/query", size=6.8, cor=C_DATA)
    # rag -> documentos
    arrow(ax, (73, 56), (77, 45), C_DATA, lw=1.8, rad=-0.15)

    # database <-> sqlite
    arrow(ax, (61, 45), (77, 74), C_DATA, lw=1.8, rad=0.25)
    label(ax, 71, 60, "CRUD", size=6.8, cor=C_DATA)
    # pipeline -> sqlite (grava respostas/notas)
    arrow(ax, (73, 83), (77, 80), C_DATA, lw=1.8)
    label(ax, 75.2, 84, "grava respostas/notas", size=6.6, cor=C_DATA)
    # config -> external
    arrow(ax, (73, 41), (77, 28), C_EXT, lw=1.6, rad=-0.1)

    # =============== FAIXA INFERIOR: FLUXO DE EXECUÇÃO ===============
    ax.text(50, 17.3, "Fluxo de Execução do Pipeline (por questão)", ha="center",
            fontsize=13, fontweight="bold", color=TXT)

    fy = 6.5
    fh = 8.5
    fw = 14.5
    passos = [
        ("1. Questão", ["Lê do SQLite", "(enunciado +", "alternativas)"], C_BACK),
        ("2. Sem RAG", ["LLM responde", "só com memória", "paramétrica"], C_CORE),
        ("3. Recuperação", ["Embedding da query", "-> ChromaDB top-3", "fragmentos legais"], C_DATA),
        ("4. Com RAG", ["Prompt aumentado", "com contexto ->", "LLM fundamenta"], C_CORE),
        ("5. Juiz", ["LLM-as-a-Judge", "compara e atribui", "nota + CoT (JSON)"], C_EXT),
        ("6. Persistência", ["Grava notas e", "status no SQLite", "-> Analytics/PDF"], C_DATA),
    ]
    xs = 2
    gap = (100 - 4 - fw) / (len(passos) - 1)
    centers = []
    for i, (t, ls, cor) in enumerate(passos):
        x = xs + i * gap
        box(ax, x, fy, fw, fh, t, ls, cor, title_size=9.5, body_size=7.6,
            fc="#ffffff")
        centers.append(x + fw)
        if i < len(passos) - 1:
            arrow(ax, (x + fw, fy + fh / 2), (x + gap, fy + fh / 2), "#2d3436", lw=2.0)

    # legenda de cores
    leg = [("Usuário", C_USER), ("Frontend", C_FRONT), ("Backend", C_BACK),
           ("Core/Módulos", C_CORE), ("Dados", C_DATA), ("LLM externo", C_EXT)]
    lx = 3
    for nome, cor in leg:
        ax.add_patch(FancyBboxPatch((lx, 0.6, ), 2.0, 2.0,
                     boxstyle="round,pad=0.05", facecolor=cor, edgecolor="none"))
        ax.text(lx + 2.6, 1.6, nome, va="center", fontsize=8.2, color=TXT)
        lx += 16

    plt.tight_layout()
    png = os.path.join(DOCS, "Arquitetura_OAB_RAG.png")
    plt.savefig(png, dpi=200, facecolor=C_BG, bbox_inches="tight")
    pdf = os.path.join(DOCS, "Arquitetura_OAB_RAG.pdf")
    plt.savefig(pdf, facecolor=C_BG, bbox_inches="tight")
    plt.close()
    return png, pdf


if __name__ == "__main__":
    png, pdf = desenhar()
    print("Imagem gerada em:", png)
    print("PDF gerado em:", pdf)
