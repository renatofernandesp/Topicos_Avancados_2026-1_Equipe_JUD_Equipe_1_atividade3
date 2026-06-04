# -*- coding: utf-8 -*-
"""
Gera o Relatório de Metodologia & Dataset (PDF) a partir dos dados reais do projeto.
NÃO altera nenhum código, pipeline ou dado. Apenas lê o banco e produz o documento.

Saída: docs/Relatorio_Metodologia_Dataset.pdf
"""
import os
import sqlite3
from fpdf import FPDF

BASE = os.path.dirname(__file__)
DB = os.path.join(BASE, "oab_atividade3.db")
DOCS = os.path.join(BASE, "docs")
os.makedirs(DOCS, exist_ok=True)

AZUL = (0, 51, 102)
ROXO = (108, 92, 231)
CINZA = (90, 90, 90)
VERDE = (39, 174, 96)


# ---------------------------------------------------------------- dados reais
def coletar():
    conn = sqlite3.connect(DB)
    cur = conn.cursor()
    d = {}
    cur.execute("SELECT COUNT(*) FROM questoes WHERE tipo='multipla_escolha'")
    d["mc"] = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM questoes WHERE tipo='aberta'")
    d["ab"] = cur.fetchone()[0]
    # por candidato
    ordem = ["Poliana", "Thomas", "Renato", "Eduardo", "Helena", "Rafael", "Wilson"]
    d["cand"] = []
    for c in ordem:
        cur.execute("SELECT COUNT(*) FROM questoes WHERE candidato=? AND tipo='aberta'", (c,))
        ab = cur.fetchone()[0]
        cur.execute("SELECT COUNT(*) FROM questoes WHERE candidato=? AND tipo='multipla_escolha'", (c,))
        mc = cur.fetchone()[0]
        cur.execute("""SELECT r.modelo_usado FROM respostas_comparativo r
                       JOIN questoes q ON q.question_id=r.question_id
                       WHERE q.candidato=? AND r.modelo_usado IS NOT NULL LIMIT 1""", (c,))
        row = cur.fetchone()
        d["cand"].append({"nome": c, "ab": ab, "mc": mc, "modelo": row[0] if row else "N/A"})
    # edições
    import re
    cur.execute("SELECT question_id FROM questoes WHERE tipo='multipla_escolha'")
    ed = {}
    for (qid,) in cur.fetchall():
        m = re.match(r"(\d{4}-\d{2})", qid)
        k = m.group(1) if m else qid.split("_")[0]
        ed[k] = ed.get(k, 0) + 1
    d["edicoes"] = sorted(ed.items())
    # gabarito
    cur.execute("SELECT answer_key, COUNT(*) FROM questoes WHERE tipo='multipla_escolha' GROUP BY answer_key ORDER BY answer_key")
    d["gab"] = cur.fetchall()
    # areas discursivas
    cur.execute("SELECT DISTINCT category FROM questoes WHERE tipo='aberta'")
    d["areas_ab"] = sorted({c[0].split("_", 1)[1] if "_" in c[0] else c[0] for c in cur.fetchall()})
    conn.close()
    return d


# ---------------------------------------------------------------- helpers PDF
class PDF(FPDF):
    def header(self):
        if self.page_no() > 1:
            self.set_font("Arial", "I", 8)
            self.set_text_color(*CINZA)
            self.cell(0, 8, "Relatório de Metodologia & Dataset - OAB RAG Evaluator", align="R")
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
    if pdf.get_y() > 245:
        pdf.add_page()
    pdf.set_x(pdf.l_margin)
    pdf.set_font("Arial", "B", 13)
    pdf.set_text_color(*AZUL)
    pdf.cell(0, 9, txt, new_x="LMARGIN", new_y="NEXT")
    pdf.set_draw_color(*AZUL)
    y = pdf.get_y()
    pdf.line(10, y, 200, y)
    pdf.ln(3)
    pdf.set_text_color(40, 40, 40)


def subtit(pdf, txt):
    if pdf.get_y() > 255:
        pdf.add_page()
    pdf.ln(1)
    pdf.set_x(pdf.l_margin)
    pdf.set_font("Arial", "B", 10.5)
    pdf.set_text_color(*ROXO)
    pdf.multi_cell(0, 6, txt, new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(40, 40, 40)


def corpo(pdf, txt):
    pdf.set_x(pdf.l_margin)
    pdf.set_font("Arial", "", 9.7)
    pdf.set_text_color(40, 40, 40)
    pdf.multi_cell(0, 5.0, txt, new_x="LMARGIN", new_y="NEXT")
    pdf.ln(1)


def codigo(pdf, txt):
    """Bloco de prompt/código em caixa cinza."""
    pdf.set_x(pdf.l_margin)
    pdf.set_font("Arial", "I", 8.6)
    pdf.set_fill_color(243, 244, 248)
    pdf.set_text_color(40, 40, 60)
    pdf.multi_cell(0, 4.6, txt, border=0, fill=True, new_x="LMARGIN", new_y="NEXT")
    pdf.ln(1.5)
    pdf.set_text_color(40, 40, 40)


# ---------------------------------------------------------------- construção
def construir(d):
    pdf = PDF(orientation="P", unit="mm", format="A4")
    pdf.add_font("Arial", "", r"C:\Windows\Fonts\arial.ttf")
    pdf.add_font("Arial", "B", r"C:\Windows\Fonts\arialbd.ttf")
    pdf.add_font("Arial", "I", r"C:\Windows\Fonts\ariali.ttf")
    pdf.set_auto_page_break(auto=True, margin=18)
    pdf.alias_nb_pages()

    # CAPA
    pdf.add_page()
    brasao = os.path.join(BASE, "brasao_ufs.png")
    if os.path.exists(brasao):
        pdf.image(brasao, x=45, y=16, w=120)
    pdf.set_y(82)
    pdf.set_font("Arial", "B", 19)
    pdf.set_text_color(*AZUL)
    pdf.multi_cell(0, 9, "Relatório de Metodologia & Dataset", align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(3)
    pdf.set_font("Arial", "", 12)
    pdf.set_text_color(60, 60, 60)
    pdf.cell(0, 7, "Avaliação de Impacto de RAG em Exames da OAB - Atividade 3", align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.cell(0, 7, "Equipe JUD - PROCC / Universidade Federal de Sergipe", align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(8)
    pdf.set_font("Arial", "B", 10)
    pdf.set_fill_color(*AZUL)
    pdf.set_text_color(255, 255, 255)
    pdf.cell(0, 7, "  ESCOPO DESTE DOCUMENTO", new_x="LMARGIN", new_y="NEXT", fill=True)
    pdf.set_text_color(40, 40, 40)
    pdf.set_font("Arial", "", 10)
    pdf.multi_cell(0, 5.6,
        "Este relatório documenta o desenho experimental do estudo: a proveniência das "
        f"{d['mc']+d['ab']} questões, a divisão por candidato, a engenharia de prompts, os critérios da "
        "meta-avaliação automatizada (Juiz) e as limitações e trabalhos futuros.",
        new_x="LMARGIN", new_y="NEXT")
    logo = os.path.join(BASE, "logo_procc.png")
    if os.path.exists(logo):
        pdf.image(logo, x=82, y=250, w=46)

    # 1. PROVENIÊNCIA
    pdf.add_page()
    titulo(pdf, "1. Proveniência das Questões")
    corpo(pdf,
        f"O corpus de avaliação contém {d['mc']+d['ab']} questões oficiais do Exame de Ordem da OAB, organizado "
        "pela FGV, carregadas de dois conjuntos de dados em formato Parquet (pasta Dataset/):")
    subtit(pdf, "1.1. Questões de Múltipla Escolha (1ª Fase) - oab_exams.parquet")
    corpo(pdf,
        f"Total: {d['mc']} questões objetivas. Cada registro contém: id, question_type (matéria), question "
        "(enunciado), choices (alternativas A-D) e answerKey (gabarito padrão-ouro). As questões provêm de "
        f"{len(d['edicoes'])} edições do exame:")
    edtxt = "   " + "   ".join(f"{k}: {v}" for k, v in d["edicoes"])
    corpo(pdf, edtxt)
    gabtxt = "Distribuição do gabarito (padrão-ouro):  " + "   ".join(f"{k} = {v}" for k, v in d["gab"])
    corpo(pdf, gabtxt + ".  A distribuição equilibrada entre as alternativas indica um conjunto balanceado.")
    subtit(pdf, "1.2. Questões Discursivas (2ª Fase) - oab-bench.parquet")
    corpo(pdf,
        f"Total: {d['ab']} questões discursivas e peças prático-profissionais. Cada registro contém: "
        "question_id, category, statement (caso/enunciado), turns (subperguntas), values (pesos decimais de "
        "cada subpergunta, somando a nota total da questão) e system (prompt-base oficial da 2ª fase). "
        "As questões pertencem aos Exames 39 e 40 da OAB, cobrindo as áreas:")
    corpo(pdf, "   " + ", ".join(a.replace("direito_", "").replace("_", " ") for a in d["areas_ab"]) + ".")
    subtit(pdf, "1.3. Base de Conhecimento (RAG)")
    corpo(pdf,
        "Independentemente das questões, a base de recuperação foi construída a partir de 43 documentos "
        "legislativos oficiais vigentes (Constituição, Códigos, Leis e Estatutos), em 27 áreas do Direito, "
        "fragmentados em 10.589 chunks. Essa base permite estudar a 'resolução temporal': fornecer ao modelo a "
        "legislação atual para questões de exames de 2010-2012.")

    # 2. DIVISÃO POR CANDIDATO
    pdf.add_page()
    titulo(pdf, "2. Divisão por Candidato")
    corpo(pdf,
        "As questões foram particionadas sequencialmente entre os 7 integrantes da equipe, cada um associado a "
        "um modelo de LLM distinto. A tabela apresenta a divisão real registrada no banco de dados.")
    # tabela
    headers = ["Candidato", "Modelo (LLM)", "Discursivas", "Múltipla Escolha", "Total"]
    widths = [28, 56, 30, 38, 24]
    pdf.set_font("Arial", "B", 8.6)
    pdf.set_fill_color(*AZUL)
    pdf.set_text_color(255, 255, 255)
    for h, w in zip(headers, widths):
        pdf.cell(w, 7, h, border=1, align="C", fill=True)
    pdf.ln(7)
    pdf.set_text_color(40, 40, 40)
    pdf.set_font("Arial", "", 8.4)
    tot_ab = tot_mc = 0
    for i, c in enumerate(d["cand"]):
        tot_ab += c["ab"]; tot_mc += c["mc"]
        fill = (245, 245, 250) if i % 2 == 0 else (255, 255, 255)
        pdf.set_fill_color(*fill)
        pdf.cell(widths[0], 6.5, c["nome"], border=1, fill=True)
        pdf.cell(widths[1], 6.5, c["modelo"], border=1, fill=True)
        pdf.cell(widths[2], 6.5, str(c["ab"]), border=1, align="C", fill=True)
        pdf.cell(widths[3], 6.5, str(c["mc"]), border=1, align="C", fill=True)
        pdf.cell(widths[4], 6.5, str(c["ab"] + c["mc"]), border=1, align="C", fill=True)
        pdf.ln(6.5)
    pdf.set_font("Arial", "B", 8.4)
    pdf.set_fill_color(225, 230, 240)
    pdf.cell(widths[0] + widths[1], 6.5, "TOTAL", border=1, align="R", fill=True)
    pdf.cell(widths[2], 6.5, str(tot_ab), border=1, align="C", fill=True)
    pdf.cell(widths[3], 6.5, str(tot_mc), border=1, align="C", fill=True)
    pdf.cell(widths[4], 6.5, str(tot_ab + tot_mc), border=1, align="C", fill=True)
    pdf.ln(9)
    corpo(pdf,
        "Cada candidato recebeu 10 questões discursivas e 106 de múltipla escolha (Wilson recebeu 102, por ser "
        "o último bloco do conjunto de 738). Importante: como cada modelo respondeu a um subconjunto diferente "
        "de questões, a comparação direta entre modelos é influenciada pela dificuldade relativa de cada bloco "
        "(ver Seção 5 - Limitações).")

    # 3. ENGENHARIA DE PROMPTS
    pdf.add_page()
    titulo(pdf, "3. Engenharia de Prompts")
    corpo(pdf,
        "Cada questão é submetida em duas condições controladas - SEM RAG e COM RAG - mantendo o mesmo enunciado "
        "e a mesma instrução-base, variando apenas a presença do contexto legal recuperado. A temperatura é "
        "fixada em 0.0 (determinismo); modelos que não a suportam usam fallback automático para 1.0.")
    subtit(pdf, "3.1. Prompt de Sistema (papel)")
    corpo(pdf, "Múltipla escolha (1ª fase):")
    codigo(pdf,
        "Você é um bacharel em direito que está realizando a primeira fase da prova da Ordem dos Advogados do "
        "Brasil (OAB), organizada pela FGV. Responda à questão de múltipla escolha assinalando a alternativa "
        "correta.")
    corpo(pdf, "Discursivas (2ª fase): prompt oficial do dataset, instruindo a elaborar peça processual e "
               "responder às questões fundamentando-se na legislação e jurisprudência pertinentes.")
    subtit(pdf, "3.2. Condição SEM RAG")
    corpo(pdf, "O modelo responde usando apenas seu conhecimento paramétrico. Exemplo (múltipla escolha):")
    codigo(pdf,
        "Enunciado da Questão:\n{statement}\n\nAlternativas:\n{A..D}\n\nResponda assinalando apenas a "
        "alternativa correta (A, B, C ou D) e justifique brevemente sua escolha.")
    subtit(pdf, "3.3. Condição COM RAG")
    corpo(pdf,
        "Antes da inferência, o enunciado é convertido em embedding e usado para recuperar os top_k=3 "
        "fragmentos legais mais similares no ChromaDB. Esses fragmentos são injetados no prompt de sistema "
        "como contexto de suporte:")
    codigo(pdf,
        "[system] {papel} + 'Use os seguintes fragmentos de lei/jurisprudência atualizados como contexto de "
        "suporte para fundamentar a sua resposta:' + {fragmento 1..3}\n"
        "[user]   Enunciado + Alternativas + 'Responda ... fundamentando-se no contexto de suporte.'")
    corpo(pdf,
        "Nas discursivas, o mesmo procedimento é aplicado por subpergunta, concatenando enunciado + pedido como "
        "consulta de recuperação. Essa simetria garante que a ÚNICA diferença entre as condições seja o "
        "contexto recuperado, isolando o efeito do RAG.")

    # 4. CRITÉRIOS DO JUIZ
    pdf.add_page()
    titulo(pdf, "4. Critérios da Meta-Avaliação (LLM-as-a-Judge)")
    corpo(pdf,
        "A correção é automatizada por um modelo Juiz (deployment estável padrão, gpt-4o-mini), operando em "
        "modo JSON determinístico. O Juiz recebe o par de respostas (Sem RAG e Com RAG) e o gabarito/espelho, e "
        "atua sob o papel:")
    codigo(pdf,
        "Você é um renomado Professor e Membro da Banca Examinadora da Ordem dos Advogados do Brasil (OAB). "
        "Sua tarefa é avaliar respostas dadas sob duas configurações: SEM RAG e COM RAG. Você deve ser rigoroso "
        "e retornar uma análise estruturada estritamente em formato JSON.")
    subtit(pdf, "4.1. Múltipla Escolha")
    corpo(pdf,
        "Nota binária por configuração: 1.0 se a alternativa escolhida coincide com o gabarito padrão-ouro, 0.0 "
        "caso contrário. O JSON retornado inclui a opção escolhida, a nota e a justificativa (CoT) para cada "
        "condição, além do campo analise_impacto_rag.")
    subtit(pdf, "4.2. Discursivas")
    corpo(pdf,
        "Pontuação por subpergunta, respeitando o teto (peso) de cada item; a nota total é a soma das "
        "subperguntas, limitada ao máximo da questão (espelho de correção da 2ª fase). O JSON inclui as notas "
        "totais Sem/Com RAG, as justificativas detalhadas e a análise de impacto do RAG.")
    subtit(pdf, "4.3. Campo de Análise de Impacto e CoT")
    corpo(pdf,
        "Em todas as questões, o Juiz preenche analise_impacto_rag, indicando se o RAG corrigiu uma alucinação "
        "ou introduziu ruído. Como a nota só é emitida após a redação da justificativa, o raciocínio "
        "(Chain-of-Thought) torna a avaliação auditável.")
    subtit(pdf, "4.4. Tratamento de exceções")
    corpo(pdf,
        "Respostas bloqueadas pelo filtro de conteúdo recebem nota 0.0 com justificativa explícita; avaliações "
        "já realizadas não são refeitas (idempotência/retomada), e o status evolui para 'Concluído' ao final.")

    # 5. LIMITAÇÕES
    pdf.add_page()
    titulo(pdf, "5. Limitações")
    corpo(pdf,
        "1. Comparação entre modelos confundida pela partição: cada modelo respondeu a um subconjunto distinto "
        "de questões; diferenças de desempenho refletem tanto o modelo quanto a dificuldade do bloco.\n\n"
        "2. Juiz automatizado: o uso de um LLM (gpt-4o-mini) como avaliador pode introduzir vieses, "
        "especialmente nas discursivas, onde a pontuação é subjetiva; não houve validação humana sistemática.\n\n"
        "3. Recuperação sem filtragem: o top_k é fixo em 3, sem reranking nem limiar de similaridade - "
        "fragmentos irrelevantes podem ser injetados (ruído de recuperação observado nas regressões).\n\n"
        "4. Embeddings genéricos: all-MiniLM-L6-v2 não é especializado em português jurídico, o que pode "
        "reduzir a precisão semântica em terminologia técnica.\n\n"
        "5. Fragmentação por tamanho: o chunking de 800 caracteres pode dividir artigos no meio, prejudicando a "
        "recuperação do dispositivo completo.\n\n"
        "6. Comportamento de modelos: alguns modelos (ex.: GPT-5.4) produziram respostas Com RAG muito curtas "
        "em parte das questões objetivas, afetando o aproveitamento aparente.\n\n"
        "7. Filtro de conteúdo: questões sensíveis (ex.: Direito Penal) podem ser bloqueadas pela moderação da "
        "API, sendo pontuadas como 0.0.\n\n"
        "8. Cobertura temporal do dataset: as questões abrangem 8 edições (2010-2012); resultados podem não "
        "generalizar para exames mais recentes.")

    # 6. TRABALHOS FUTUROS
    titulo(pdf, "6. Trabalhos Futuros")
    corpo(pdf,
        "1. Reranking e filtragem: aplicar um cross-encoder de reordenação e um limiar de similaridade para "
        "descartar fragmentos irrelevantes antes da injeção no prompt.\n\n"
        "2. Embeddings jurídicos em português: avaliar modelos de embedding especializados em linguagem "
        "jurídica/PT-BR para melhorar a recuperação.\n\n"
        "3. Mesmo conjunto para todos os modelos: rodar todos os LLMs sobre o conjunto completo de questões, "
        "eliminando o fator de confusão da partição e permitindo comparação justa.\n\n"
        "4. Avaliação multi-juiz e validação humana: usar um ensemble de juízes (ou um modelo mais forte) e "
        "amostragem com correção humana para calibrar as notas das discursivas.\n\n"
        "5. Chunking semântico: segmentar por artigo/dispositivo legal em vez de por número de caracteres.\n\n"
        "6. Métricas de fidelidade: medir a atribuição/citação verificável (o modelo realmente usou o "
        "fragmento recuperado?) e a taxa de alucinação de forma direta.\n\n"
        "7. Expansão do dataset: incorporar exames recentes e ampliar a base legislativa para reforçar o estudo "
        "de resolução temporal.")

    out = os.path.join(DOCS, "Relatorio_Metodologia_Dataset.pdf")
    pdf.output(out)
    return out


if __name__ == "__main__":
    d = coletar()
    caminho = construir(d)
    print("PDF gerado em:", caminho)
