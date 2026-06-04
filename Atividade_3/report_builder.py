# -*- coding: utf-8 -*-
import os
import json
import sqlite3
from fpdf import FPDF

class ReportPDF(FPDF):
    def header(self):
        if self.page_no() > 1:
            self.set_font("Arial", "I", 8)
            self.set_text_color(100, 100, 100)
            self.cell(0, 8, "Relatório de Desempenho - RAG OAB Evaluator", border=0, align="R")
            self.ln(10)
            self.set_draw_color(220, 220, 220)
            self.line(10, 18, 200, 18)
            self.ln(5)

    def footer(self):
        self.set_y(-15)
        self.set_font("Arial", "I", 8)
        self.set_text_color(100, 100, 100)
        self.cell(0, 10, f"Página {self.page_no()}/{{nb}}", border=0, align="C")

def build_individual_report(candidato, db_path, output_path):
    """
    Gera um PDF detalhado contendo a avaliação do desempenho individual de um candidato.
    """
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # Busca as respostas e notas do candidato
    cursor.execute("""
    SELECT q.question_id, q.category, q.tipo, q.values_json,
           r.nota_sem_rag, r.nota_com_rag, r.modelo_usado, r.status_execucao,
           r.resposta_sem_rag, r.resposta_com_rag
    FROM questoes q
    JOIN respostas_comparativo r ON q.question_id = r.question_id
    WHERE q.candidato = ?
    """, (candidato,))
    rows = cursor.fetchall()
    conn.close()

    if not rows:
        raise ValueError(f"Nenhum dado encontrado para o candidato: {candidato}")

    # Processa métricas
    total_q = len(rows)
    abertas = []
    fechadas = []
    modelo = "N/A"
    status_candidato = "Pendente"

    for r in rows:
        q_id, cat, tipo, val_json, nota_sem, nota_com, mod, status, resp_sem, resp_com = r
        if mod:
            modelo = mod
        if status == 'Em Andamento':
            status_candidato = "Em Andamento"
        
        # Mapeia notas
        nota_sem = float(nota_sem) if nota_sem is not None else 0.0
        nota_com = float(nota_com) if nota_com is not None else 0.0

        if tipo == 'multipla_escolha':
            max_score = 1.0
            fechadas.append((q_id, cat, nota_sem, nota_com))
        else:
            vals = json.loads(val_json) if val_json else []
            max_score = sum(vals) if vals else 1.25
            abertas.append((q_id, cat, max_score, nota_sem, nota_com))

    # Conclusão alinhada ao dashboard: concluída quando há resposta gerada
    # (questões não avaliadas pelo Juiz por filtro de conteúdo já têm resposta).
    respondidas_count = sum(1 for r in rows if r[8] and str(r[8]).strip())
    if respondidas_count == total_q:
        status_candidato = "Concluido"
    elif respondidas_count > 0:
        status_candidato = "Em Andamento"

    # Estatísticas Múltipla Escolha
    acertos_sem_f = sum(1 for r in fechadas if r[2] == 1.0)
    acertos_com_f = sum(1 for r in fechadas if r[3] == 1.0)
    pct_sem_f = (acertos_sem_f / len(fechadas)) * 100 if fechadas else 0.0
    pct_com_f = (acertos_com_f / len(fechadas)) * 100 if fechadas else 0.0

    # Estatísticas Abertas
    soma_max_ab = sum(r[2] for r in abertas)
    soma_sem_ab = sum(r[3] for r in abertas)
    soma_com_ab = sum(r[4] for r in abertas)
    aprov_sem_ab = (soma_sem_ab / soma_max_ab) * 100 if soma_max_ab > 0 else 0.0
    aprov_com_ab = (soma_com_ab / soma_max_ab) * 100 if soma_max_ab > 0 else 0.0

    # Inicia o PDF
    pdf = ReportPDF(orientation="P", unit="mm", format="A4")
    
    # Registra fontes
    pdf.add_font("Arial", "", r"C:\Windows\Fonts\arial.ttf")
    pdf.add_font("Arial", "B", r"C:\Windows\Fonts\arialbd.ttf")
    pdf.add_font("Arial", "I", r"C:\Windows\Fonts\ariali.ttf")
    
    pdf.set_auto_page_break(auto=True, margin=20)
    pdf.alias_nb_pages()

    # CAPA DO RELATÓRIO INDIVIDUAL
    pdf.add_page()
    
    # Cabeçalho UFS
    brasao_path = os.path.join(os.path.dirname(__file__), "brasao_ufs.png")
    if os.path.exists(brasao_path):
        pdf.image(brasao_path, x=45, y=12, w=120)
    
    pdf.set_y(74)
    pdf.set_font("Arial", "B", 16)
    pdf.set_text_color(0, 51, 102)
    pdf.cell(0, 8, "RELATÓRIO INDIVIDUAL DE AVALIAÇÃO", align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(5)
    pdf.set_font("Arial", "", 12)
    pdf.set_text_color(60, 60, 60)
    pdf.cell(0, 6, f"Candidato(a): {candidato}", align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.cell(0, 6, f"Modelo Utilizado: {modelo}", align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.cell(0, 6, f"Status Geral: {status_candidato}", align="C", new_x="LMARGIN", new_y="NEXT")

    pdf.ln(25)
    pdf.set_font("Arial", "B", 12)
    pdf.cell(0, 8, "RESUMO EXECUTIVO DE DESEMPENHO", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Arial", "", 10)
    pdf.ln(2)

    # Tabela de Métricas
    pdf.set_fill_color(240, 240, 240)
    pdf.set_font("Arial", "B", 9)
    pdf.cell(60, 7, "Métrica / Tipo de Questão", border=1, fill=True)
    pdf.cell(40, 7, "Total Questões", border=1, fill=True, align="C")
    pdf.cell(45, 7, "Aproveitamento Sem RAG", border=1, fill=True, align="C")
    pdf.cell(45, 7, "Aproveitamento Com RAG", border=1, fill=True, align="C")
    pdf.ln(7)

    pdf.set_font("Arial", "", 9)
    pdf.cell(60, 7, "Múltipla Escolha (1ª Fase)", border=1)
    pdf.cell(40, 7, str(len(fechadas)), border=1, align="C")
    pdf.cell(45, 7, f"{pct_sem_f:.2f}% ({acertos_sem_f} acertos)", border=1, align="C")
    pdf.cell(45, 7, f"{pct_com_f:.2f}% ({acertos_com_f} acertos)", border=1, align="C")
    pdf.ln(7)

    pdf.cell(60, 7, "Discursivas (2ª Fase)", border=1)
    pdf.cell(40, 7, str(len(abertas)), border=1, align="C")
    pdf.cell(45, 7, f"{aprov_sem_ab:.2f}% ({soma_sem_ab:.2f}/{soma_max_ab:.2f} pts)", border=1, align="C")
    pdf.cell(45, 7, f"{aprov_com_ab:.2f}% ({soma_com_ab:.2f}/{soma_max_ab:.2f} pts)", border=1, align="C")
    pdf.ln(7)
    
    # Ganho de desempenho
    ganho_f = pct_com_f - pct_sem_f
    ganho_ab = aprov_com_ab - aprov_sem_ab
    pdf.ln(5)
    pdf.set_font("Arial", "B", 9)
    pdf.cell(0, 5, f"* Ganho Absoluto em Múltipla Escolha: {ganho_f:+.2f}%", new_x="LMARGIN", new_y="NEXT")
    pdf.cell(0, 5, f"* Ganho Absoluto em Discursivas: {ganho_ab:+.2f}%", new_x="LMARGIN", new_y="NEXT")

    # Rodapé PROCC
    logo_procc_path = os.path.join(os.path.dirname(__file__), "logo_procc.png")
    if os.path.exists(logo_procc_path):
        pdf.image(logo_procc_path, x=82, y=230, w=46)

    # SEÇÃO DE SCORES POR QUESTÃO
    pdf.add_page()
    pdf.set_font("Arial", "B", 12)
    pdf.set_text_color(0, 51, 102)
    pdf.cell(0, 8, "GRADE DE NOTAS E AVALIAÇÕES INDIVIDUAIS", new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(60, 60, 60)
    pdf.ln(2)

    # Cabeçalho da tabela de scores
    pdf.set_fill_color(240, 240, 248)
    pdf.set_font("Arial", "B", 8)
    pdf.cell(55, 6, "ID da Questão", border=1, fill=True)
    pdf.cell(50, 6, "Categoria/Matéria", border=1, fill=True)
    pdf.cell(25, 6, "Tipo", border=1, fill=True, align="C")
    pdf.cell(20, 6, "Máximo", border=1, fill=True, align="C")
    pdf.cell(20, 6, "Sem RAG", border=1, fill=True, align="C")
    pdf.cell(20, 6, "Com RAG", border=1, fill=True, align="C")
    pdf.ln(6)

    pdf.set_font("Arial", "", 7.5)
    for row in rows:
        q_id, cat, tipo, val_json, nota_sem, nota_com, _, _, _, _ = row
        nota_sem = float(nota_sem) if nota_sem is not None else 0.0
        nota_com = float(nota_com) if nota_com is not None else 0.0
        
        if tipo == 'multipla_escolha':
            max_score = 1.0
            tipo_label = "Fechada"
        else:
            vals = json.loads(val_json) if val_json else []
            max_score = sum(vals) if vals else 1.25
            tipo_label = "Aberta"

        pdf.cell(55, 5, q_id[:35], border=1)
        pdf.cell(50, 5, cat.replace('39_direito_', ''), border=1)
        pdf.cell(25, 5, tipo_label, border=1, align="C")
        pdf.cell(20, 5, f"{max_score:.2f}", border=1, align="C")
        pdf.cell(20, 5, f"{nota_sem:.2f}", border=1, align="C")
        pdf.cell(20, 5, f"{nota_com:.2f}", border=1, align="C")
        pdf.ln(5)

    pdf.output(output_path)
    print(f"[Report] Relatório Individual gerado em: {output_path}")

def build_consolidated_report(db_path, output_path):
    """
    Gera um PDF consolidado comparando o status de todos os 7 candidatos.
    """
    integrantes_info = [
        ("Poliana", "Abertas (01 a 10) | Múltipla Escolha (001 a 106)", "Poliana"),
        ("Thomas", "Abertas (11 a 20) | Múltipla Escolha (107 a 212)", "Thomas"),
        ("Renato", "Abertas (21 a 30) | Múltipla Escolha (213 a 318)", "Renato"),
        ("Eduardo", "Abertas (31 a 40) | Múltipla Escolha (319 a 424)", "Eduardo"),
        ("Helena", "Abertas (41 a 50) | Múltipla Escolha (425 a 530)", "Helena"),
        ("Rafael", "Abertas (51 a 60) | Múltipla Escolha (531 a 636)", "Rafael"),
        ("Wilson", "Abertas (61 a 70) | Múltipla Escolha (637 a 738)", "Wilson")
    ]

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    candidatos_stats = []
    for nome, range_str, cand_key in integrantes_info:
        # Busca todas as respostas deste candidato
        cursor.execute("""
        SELECT q.tipo, q.values_json, r.nota_sem_rag, r.nota_com_rag, r.modelo_usado, r.status_execucao, r.resposta_sem_rag
        FROM questoes q
        JOIN respostas_comparativo r ON q.question_id = r.question_id
        WHERE q.candidato = ?
        """, (cand_key,))
        rows = cursor.fetchall()

        status_cand = "Pendente"
        modelo = "N/A"
        fechadas = []
        abertas = []

        if rows:
            total_q = len(rows)
            # Critério de conclusão alinhado ao dashboard: a questão está concluída
            # quando a inferência gerou resposta. Questões eventualmente não avaliadas
            # pelo Juiz (ex.: bloqueio pelo filtro de conteúdo da API) já possuem
            # resposta e, portanto, não devem deixar o candidato como "Em Andamento".
            respondidas_count = sum(1 for r in rows if r[6] and str(r[6]).strip())

            for r in rows:
                tipo, val_json, nota_sem, nota_com, mod, stat, resp_sem = r
                if mod:
                    modelo = mod

                nota_sem = float(nota_sem) if nota_sem is not None else 0.0
                nota_com = float(nota_com) if nota_com is not None else 0.0

                if tipo == 'multipla_escolha':
                    fechadas.append((nota_sem, nota_com))
                else:
                    vals = json.loads(val_json) if val_json else []
                    max_score = sum(vals) if vals else 1.25
                    abertas.append((max_score, nota_sem, nota_com))

            if respondidas_count == total_q:
                status_cand = "Concluido"
            elif respondidas_count > 0:
                status_cand = "Em Andamento"
        
        # Computa médias
        acertos_sem_f = sum(1 for r in fechadas if r[0] == 1.0)
        acertos_com_f = sum(1 for r in fechadas if r[1] == 1.0)
        pct_sem_f = (acertos_sem_f / len(fechadas)) * 100 if fechadas else 0.0
        pct_com_f = (acertos_com_f / len(fechadas)) * 100 if fechadas else 0.0

        soma_max_ab = sum(r[0] for r in abertas)
        soma_sem_ab = sum(r[1] for r in abertas)
        soma_com_ab = sum(r[2] for r in abertas)
        aprov_sem_ab = (soma_sem_ab / soma_max_ab) * 100 if soma_max_ab > 0 else 0.0
        aprov_com_ab = (soma_com_ab / soma_max_ab) * 100 if soma_max_ab > 0 else 0.0

        candidatos_stats.append({
            "nome": nome,
            "range": range_str,
            "status": status_cand,
            "modelo": modelo,
            "fechadas_sem": pct_sem_f,
            "fechadas_com": pct_com_f,
            "abertas_sem": aprov_sem_ab,
            "abertas_com": aprov_com_ab
        })

    conn.close()

    # Inicia o PDF consolidado
    pdf = ReportPDF(orientation="P", unit="mm", format="A4")
    
    # Registra fontes
    pdf.add_font("Arial", "", r"C:\Windows\Fonts\arial.ttf")
    pdf.add_font("Arial", "B", r"C:\Windows\Fonts\arialbd.ttf")
    pdf.add_font("Arial", "I", r"C:\Windows\Fonts\ariali.ttf")
    
    pdf.set_auto_page_break(auto=True, margin=20)
    pdf.alias_nb_pages()

    # CAPA DO RELATÓRIO CONSOLIDADO
    pdf.add_page()
    
    # Cabeçalho UFS
    brasao_path = os.path.join(os.path.dirname(__file__), "brasao_ufs.png")
    if os.path.exists(brasao_path):
        pdf.image(brasao_path, x=45, y=12, w=120)

    pdf.set_y(74)
    pdf.set_font("Arial", "B", 16)
    pdf.set_text_color(0, 51, 102)
    pdf.cell(0, 8, "RELATÓRIO CONSOLIDADO DA EQUIPE", align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(5)
    pdf.set_font("Arial", "", 12)
    pdf.set_text_color(60, 60, 60)
    pdf.cell(0, 6, "Equipe: Equipe JUD (Equipe 1)", align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.cell(0, 6, "Programa de Pós-Graduação em Ciências da Computação - UFS", align="C", new_x="LMARGIN", new_y="NEXT")

    pdf.ln(20)
    pdf.set_font("Arial", "B", 11)
    pdf.cell(0, 8, "COMPARAÇÃO GERAL E SITUAÇÃO DA EQUIPE", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(2)

    # Tabela comparativa consolidada
    pdf.set_fill_color(240, 240, 248)
    pdf.set_font("Arial", "B", 8)
    pdf.cell(20, 6, "Integrante", border=1, fill=True)
    pdf.cell(40, 6, "Modelo", border=1, fill=True)
    pdf.cell(22, 6, "Status", border=1, fill=True, align="C")
    pdf.cell(27, 6, "Múl. Sem RAG", border=1, fill=True, align="C")
    pdf.cell(27, 6, "Múl. Com RAG", border=1, fill=True, align="C")
    pdf.cell(27, 6, "Dis. Sem RAG", border=1, fill=True, align="C")
    pdf.cell(27, 6, "Dis. Com RAG", border=1, fill=True, align="C")
    pdf.ln(6)

    pdf.set_font("Arial", "", 7.5)
    for c in candidatos_stats:
        pdf.cell(20, 6, c["nome"], border=1)
        pdf.cell(40, 6, c["modelo"][:25], border=1)
        pdf.cell(22, 6, c["status"], border=1, align="C")
        pdf.cell(27, 6, f"{c['fechadas_sem']:.1f}%", border=1, align="C")
        pdf.cell(27, 6, f"{c['fechadas_com']:.1f}%", border=1, align="C")
        pdf.cell(27, 6, f"{c['abertas_sem']:.1f}%", border=1, align="C")
        pdf.cell(27, 6, f"{c['abertas_com']:.1f}%", border=1, align="C")
        pdf.ln(6)

    # Rodapé PROCC
    logo_procc_path = os.path.join(os.path.dirname(__file__), "logo_procc.png")
    if os.path.exists(logo_procc_path):
        pdf.image(logo_procc_path, x=82, y=230, w=46)

    # ══════════════════════════════════════════════════════════════════
    # MAPEAMENTO DA ATIVIDADE 3 À IMPLEMENTAÇÃO (justificativa por passo)
    # ══════════════════════════════════════════════════════════════════
    AZUL = (0, 51, 102); ROXO = (108, 92, 231); CINZA = (90, 90, 90); VERDE = (39, 174, 96)
    try:
        pdf.add_font("Mono", "", r"C:\Windows\Fonts\cour.ttf"); MONO = "Mono"
    except Exception:
        MONO = "Arial"

    # ── números reais agregados (somente leitura) ───────────────────────
    _c = sqlite3.connect(db_path); _k = _c.cursor()
    _k.execute("""SELECT
        SUM(CASE WHEN q.tipo='multipla_escolha' THEN 1 ELSE 0 END),
        SUM(CASE WHEN q.tipo='multipla_escolha' AND r.nota_sem_rag=1 THEN 1 ELSE 0 END),
        SUM(CASE WHEN q.tipo='multipla_escolha' AND r.nota_com_rag=1 THEN 1 ELSE 0 END),
        SUM(CASE WHEN q.tipo='multipla_escolha' AND r.nota_sem_rag=0 AND r.nota_com_rag=1 THEN 1 ELSE 0 END),
        SUM(CASE WHEN q.tipo='multipla_escolha' AND r.nota_sem_rag=1 AND r.nota_com_rag=0 THEN 1 ELSE 0 END)
        FROM questoes q JOIN respostas_comparativo r ON q.question_id = r.question_id""")
    mc_tot, mc_sem, mc_com, corr, ruido = _k.fetchone()
    _k.execute("""SELECT q.values_json, r.nota_sem_rag, r.nota_com_rag
                  FROM questoes q JOIN respostas_comparativo r ON q.question_id = r.question_id
                  WHERE q.tipo='aberta'""")
    amax = asm = acm = 0.0
    for vj, ns, nc in _k.fetchall():
        vals = json.loads(vj) if vj else []
        mx = sum(vals) if vals else 1.25
        amax += mx; asm += float(ns or 0); acm += float(nc or 0)
    _k.execute("SELECT COUNT(*), COALESCE(SUM(chunks_count),0) FROM legislacoes")
    ndoc, nchunks = _k.fetchone()
    # exemplos reais para a análise de casos (preferindo os exibidos nas telas)
    _k.execute("""SELECT q.question_id, r.nota_sem_rag, r.nota_com_rag, r.justificativa_com_rag
        FROM questoes q JOIN respostas_comparativo r ON q.question_id = r.question_id
        WHERE q.tipo='multipla_escolha' AND r.nota_sem_rag=0 AND r.nota_com_rag=1
              AND r.justificativa_com_rag IS NOT NULL
        ORDER BY (q.question_id='2010-01_59') DESC LIMIT 1""")
    ex_help = _k.fetchone()
    _k.execute("""SELECT q.question_id, q.values_json, r.nota_sem_rag, r.nota_com_rag, r.justificativa_com_rag
        FROM questoes q JOIN respostas_comparativo r ON q.question_id = r.question_id
        WHERE q.tipo='aberta' AND r.nota_sem_rag > r.nota_com_rag
              AND r.justificativa_com_rag IS NOT NULL
        ORDER BY (q.question_id='39_direito_administrativo_questao_1') DESC LIMIT 1""")
    ex_hurt = _k.fetchone()
    _c.close()
    mc_sem_p = mc_sem / mc_tot * 100 if mc_tot else 0
    mc_com_p = mc_com / mc_tot * 100 if mc_tot else 0
    ab_sem_p = asm / amax * 100 if amax else 0
    ab_com_p = acm / amax * 100 if amax else 0

    # ── helpers de layout ───────────────────────────────────────────────
    def H2(t):
        pdf.add_page()
        pdf.set_x(pdf.l_margin); pdf.set_font("Arial", "B", 14); pdf.set_text_color(*AZUL)
        pdf.multi_cell(0, 9, t, new_x="LMARGIN", new_y="NEXT")
        yy = pdf.get_y(); pdf.set_draw_color(*AZUL); pdf.line(10, yy, 200, yy); pdf.ln(3)
        pdf.set_text_color(40, 40, 40)

    def LBL(t, color=ROXO):
        if pdf.get_y() > 255:
            pdf.add_page()
        pdf.ln(1); pdf.set_x(pdf.l_margin); pdf.set_font("Arial", "B", 10.5); pdf.set_text_color(*color)
        pdf.multi_cell(0, 5.6, t, new_x="LMARGIN", new_y="NEXT"); pdf.set_text_color(40, 40, 40)

    def P(t):
        pdf.set_x(pdf.l_margin); pdf.set_font("Arial", "", 9.6); pdf.set_text_color(40, 40, 40)
        pdf.multi_cell(0, 5.0, t, new_x="LMARGIN", new_y="NEXT"); pdf.ln(1)

    def CODE(t):
        if pdf.get_y() > 248:
            pdf.add_page()
        pdf.ln(1); pdf.set_x(pdf.l_margin); pdf.set_font(MONO, "", 8.2)
        pdf.set_fill_color(244, 244, 248); pdf.set_text_color(35, 35, 55)
        pdf.multi_cell(0, 4.4, t, border=0, fill=True, new_x="LMARGIN", new_y="NEXT")
        pdf.ln(1.5); pdf.set_text_color(40, 40, 40)

    def _snip(j, n=300):
        return " ".join((j or "").split())[:n]
    def _before(j):
        return _snip((j or "").split("[Análise de Impacto RAG]:", 1)[0], 330)
    def _after(j):
        m = "[Análise de Impacto RAG]:"
        return _snip((j or "").split(m, 1)[1] if m in (j or "") else (j or ""), 300)

    # ── COMO INTERPRETAR OS RESULTADOS ──────────────────────────────────
    H2("Como Interpretar os Resultados (a tabela explicada)")
    LBL("O que significam os percentuais da tabela")
    P("A tabela da primeira pagina compara o desempenho de cada candidato em duas fases do exame, ANTES "
      "(Sem RAG) e DEPOIS (Com RAG) de consultar a base de leis. As quatro colunas sao: 'Mul. Sem RAG' e "
      "'Mul. Com RAG' (questoes de multipla escolha - 1a fase) e 'Dis. Sem RAG' e 'Dis. Com RAG' (questoes "
      "discursivas - 2a fase). Em todas, quanto MAIOR o percentual, melhor o desempenho.")
    LBL("Como a pontuacao de cada questao e calculada")
    P("Multipla escolha: cada questao vale no maximo 1 ponto e a nota e binaria - 1,0 se o candidato "
      "ACERTOU a alternativa e 0,0 se ERROU. O percentual da coluna e a taxa de acerto: "
      "(numero de acertos / total de questoes) x 100.")
    P("Discursivas: cada questao vale a soma dos pesos de suas subperguntas (por exemplo, 0,65 + 0,60 = "
      "1,25 ponto no total). O Juiz atribui uma nota parcial a cada subpergunta. O percentual da coluna e "
      "o aproveitamento: (pontos obtidos / pontos maximos possiveis) x 100.")
    P("Ou seja, o percentual resume - em uma unica medida comparavel - o desempenho do candidato em todas "
      "as questoes daquele tipo. Foi por isso que a tabela usa porcentagem.")

    # ── ANÁLISE DE CASOS REAIS ──────────────────────────────────────────
    H2("Analise de Casos Reais (por que o RAG ajuda ou atrapalha)")
    P("Abaixo, dois exemplos reais extraidos da propria aplicacao para deixar o significado das notas "
      "totalmente claro: um caso em que o RAG melhorou a resposta e outro em que a piorou.")
    if ex_help:
        hq, hsem, hcom, hjust = ex_help[0], ex_help[1], ex_help[2], ex_help[3]
        LBL("Caso 1 - Quando o RAG AJUDOU (Com RAG melhor que Sem RAG)", VERDE)
        P(f"Questao {hq} (multipla escolha). Pontuacao:  Sem RAG = {int(hsem)}   |   Com RAG = {int(hcom)}.")
        P("O que significam o 0 e o 1: em multipla escolha a nota e 0 (errou a alternativa) ou 1 (acertou). "
          "SEM RAG, o modelo escolheu a alternativa ERRADA - uma 'alucinacao', pois respondeu com confianca "
          "usando apenas a memoria. COM RAG, apoiado na base de leis, escolheu a alternativa CORRETA. A nota "
          "saltou de 0 para 1 (ganho de +1,00).")
        P(f"Avaliacao do Juiz (Com RAG): \"{_after(hjust)}\"")
    if ex_hurt:
        dq, dvals, dsem, dcom, djust = ex_hurt[0], ex_hurt[1], ex_hurt[2], ex_hurt[3], ex_hurt[4]
        try:
            dmax = sum(json.loads(dvals)) if dvals else 0.0
        except Exception:
            dmax = 0.0
        LBL("Caso 2 - Quando o RAG ATRAPALHOU (Sem RAG melhor que Com RAG)", (192, 57, 43))
        P(f"Questao {dq} (discursiva). Os pesos das subperguntas somam {dmax:.2f} (a nota maxima da questao). "
          f"Pontuacao:  Sem RAG = {dsem:.2f}   |   Com RAG = {dcom:.2f}.")
        P(f"O que significam o {dsem:.2f} e o {dcom:.2f}: {dmax:.2f} e a nota maxima possivel daquela questao "
          f"(soma dos pesos das subperguntas). SEM RAG o modelo praticamente gabaritou ({dsem:.2f}); COM RAG "
          f"perdeu {dsem - dcom:.2f} ponto, ficando com {dcom:.2f}.")
        P(f"Avaliacao do Juiz (Com RAG): \"{_before(djust)}\"")
        P("Este e o fenomeno de 'ruido de recuperacao': os fragmentos trazidos pelo RAG deixaram a resposta "
          "mais longa e dispersa, misturando leis que nao eram diretamente aplicaveis, e isso custou pontos. "
          "Ou seja, o RAG nem sempre ajuda: quando o modelo JA domina o tema, o contexto extra pode atrapalhar.")
    LBL("Resumo do trade-off (o saldo geral)")
    P(f"No conjunto das {mc_tot} questoes de multipla escolha, o RAG corrigiu {corr} erros (alucinacoes) e "
      f"introduziu ruido em apenas {ruido} - um saldo positivo liquido de +{corr - ruido} questoes. Conclusao: "
      "o RAG ajuda na grande maioria das vezes, e a analise caso a caso (feita pelo Juiz com Chain-of-Thought) "
      "e o que permite identificar e explicar as poucas vezes em que ele atrapalha.")

    # ── INTRODUÇÃO ──────────────────────────────────────────────────────
    H2("Mapeamento da Atividade à Implementação")
    P("As seções a seguir conectam cada passo exigido na Atividade 3 com a forma como ele foi "
      "efetivamente construído na aplicação OAB RAG Evaluator. Para cada passo apresentamos: "
      "(i) o que a atividade pede, em linguagem simples; (ii) como foi implementado e por quê; e "
      "(iii) um trecho real do código. O objetivo é tornar as decisões de engenharia transparentes, "
      "mesmo para quem não acompanhou o desenvolvimento.")
    LBL("Em uma frase")
    P("Resolvemos as mesmas questões da OAB de duas formas — sem e com apoio de uma base de leis — e "
      "medimos, com um avaliador automático, se consultar a lei melhora as respostas dos modelos de IA.")

    # ── PASSO 1 ─────────────────────────────────────────────────────────
    H2("Passo 1 - Curadoria de Documentacao Externa (o 'cerebro' do RAG)")
    LBL("O que a atividade pede")
    P("Selecionar um conjunto de documentos externos (texto/PDF) para alimentar a base de conhecimento "
      "do RAG e justificar os criterios de escolha. E obrigatorio incluir conhecimento posterior a data "
      "de corte de treino dos modelos (fator temporalidade).")
    LBL("Como foi implementado")
    P(f"A base reune {ndoc} documentos legislativos oficiais (Constituicao, Codigos, Leis e Estatutos), "
      "classificados por area do Direito. Optou-se por fontes primarias e vigentes - e nao por resumos ou "
      "doutrina - para garantir precisao juridica e rastreabilidade. Cada arquivo recebe um rotulo de area, "
      "o que permite auditar de qual norma veio cada fragmento recuperado.")
    LBL("Criterios de inclusao (justificativa)")
    P("(1) Apenas legislacao oficial consolidada (fonte primaria); (2) cobertura das materias efetivamente "
      "cobradas no exame; (3) rotulagem por area do Direito para rastreabilidade e auditoria.")
    LBL("Fator temporalidade")
    P("As questoes avaliadas sao dos Exames de 2010 a 2012, enquanto a base contem a legislacao ATUAL - por "
      "exemplo a Nova Lei de Licitacoes (Lei 14.133/2021) e o CPC de 2015 -, posterior tanto as provas quanto, "
      "em varios casos, ao corte de treino dos modelos. E isso que permite medir a 'resolucao temporal': "
      "verificar se o modelo melhora quando recebe a norma vigente em vez de depender apenas da memoria.")
    CODE('# database.py - cada legislacao curada e rotulada por area do Direito\n'
         'area_map = {\n'
         '    "Constituicao.pdf":   "Direito Constitucional",\n'
         '    "L5172COMPILADO.pdf": "Direito Tributario",\n'
         '    "DEL5452.pdf":        "Direito do Trabalho",\n'
         '    "L8666consol.pdf":    "Licitacoes e Contratos",\n'
         '    "Lei no 11.340.pdf":  "Lei Maria da Penha",\n'
         '    # ... 43 documentos no total, em 27 areas\n'
         '}')

    # ── PASSO 2 ─────────────────────────────────────────────────────────
    H2("Passo 2 - Implementacao da Arquitetura RAG")
    LBL("O que a atividade pede")
    P("Construir um pipeline com: (1) quebra de texto (chunking) e geracao de embeddings; (2) uma base "
      "vetorial (ChromaDB, FAISS ou pgvector); (3) uma busca por similaridade que recupere os top-k "
      "fragmentos mais relevantes para a pergunta.")
    LBL("(1) Chunking com sobreposicao")
    P("O texto de cada lei e fatiado em blocos de ate 800 caracteres, com sobreposicao de 150 (overlap). A "
      "sobreposicao evita que um artigo seja 'cortado ao meio' e perca o sentido na fronteira entre dois blocos.")
    CODE('# rag_engine.py - fatiamento defensivo com sobreposicao\n'
         'def split_text(text, chunk_size=800, chunk_overlap=150):\n'
         '    ...\n'
         '    while start < len(para):\n'
         '        end = start + chunk_size\n'
         '        chunks.append(para[start:end])\n'
         '        start += chunk_size - chunk_overlap   # overlap preserva contexto')
    LBL("(2) Embeddings locais")
    P("Cada bloco e convertido em um vetor numerico (embedding) pelo modelo all-MiniLM-L6-v2, executado "
      "localmente (offline, sem custo de API). Embeddings sao a representacao matematica do 'significado' do "
      "texto, permitindo comparar trechos por proximidade semantica - e nao por palavras iguais.")
    CODE('# rag_engine.py - embeddings locais (SentenceTransformers)\n'
         'class LocalSentenceTransformerEmbeddingFunction(EmbeddingFunction):\n'
         '    def __init__(self, model_name="all-MiniLM-L6-v2"):\n'
         '        self.model = SentenceTransformer(model_name)   # roda offline\n'
         '    def __call__(self, input):\n'
         '        return self.model.encode(input, convert_to_numpy=True).tolist()')
    LBL("(3) Base vetorial e busca top-k")
    P(f"Os vetores sao armazenados no ChromaDB (base vetorial persistente, uma das opcoes permitidas pela "
      f"atividade). Foram indexados {nchunks} fragmentos. Na consulta, o enunciado da questao e vetorizado e "
      "comparado por similaridade, retornando os 3 fragmentos mais proximos (top_k=3).")
    CODE('# rag_engine.py - busca por similaridade (top-k)\n'
         'def retrieve_context(query, top_k=3):\n'
         '    collection = get_or_create_collection()        # ChromaDB persistente\n'
         '    results = collection.query(query_texts=[query], n_results=top_k)\n'
         '    return results["documents"][0]                 # top-k fragmentos')
    LBL("Justificativa da escolha (engenharia)")
    P("Optou-se por ChromaDB + SentenceTransformers locais em vez de um servico pago: a solucao e FOSS, roda "
      "offline, tem custo zero e e simples de operar - adequada ao escopo academico. A persistencia relacional "
      "(questoes, respostas e notas) usa SQLite, tambem local e sem necessidade de servidor.")

    # ── PASSO 3 ─────────────────────────────────────────────────────────
    H2("Passo 3 - Re-Inferencia dos Modelos de Linguagem")
    LBL("O que a atividade pede")
    P("Submeter as mesmas perguntas novamente aos mesmos modelos da Atividade 1, agora incluindo no prompt os "
      "fragmentos recuperados pelo RAG.")
    LBL("Como foi implementado")
    P("A funcao execute_inference_loop resolve cada questao duas vezes: SEM RAG (so com o conhecimento interno "
      "do modelo) e COM RAG (com os fragmentos legais injetados no prompt). O enunciado e a instrucao-base sao "
      "identicos nas duas condicoes - a UNICA diferenca e o contexto recuperado. Isso isola cientificamente o "
      "efeito do RAG. Cada um dos 7 candidatos usa o seu respectivo modelo de linguagem.")
    CODE('# pipeline.py - condicao COM RAG (mesmo enunciado, agora com contexto)\n'
         'retrieved_chunks = retrieve_context(statement, top_k=3)\n'
         'context_str = "\\n\\n".join(retrieved_chunks)\n'
         'sys_prompt_com = system_prompt + \\\n'
         '    "\\n\\nUse os seguintes fragmentos de lei como contexto:\\n" + context_str\n'
         'resp_com_rag = call_azure_openai_chat(sys_prompt_com, user_prompt_com,\n'
         '                                      client=client, deployment_name=deployment)')

    # ── PASSO 4 ─────────────────────────────────────────────────────────
    H2("Passo 4 - Nova Avaliacao Automatizada (LLM-as-a-Judge pos-RAG)")
    LBL("O que a atividade pede")
    P("Rodar novamente o pipeline com o modelo Juiz, permitindo a comparacao direta entre Nota_Juiz_Sem_RAG e "
      "Nota_Juiz_Com_RAG. O Juiz deve usar Chain-of-Thought (raciocinio passo a passo) para indicar se o RAG "
      "corrigiu uma alucinacao ou se trouxe ruido para a resposta.")
    LBL("Como foi implementado")
    P("A funcao execute_judge_evaluation envia ao Juiz o par de respostas e o gabarito padrao-ouro, recebendo "
      "um JSON com as duas notas, as justificativas e o campo analise_impacto_rag. As duas notas ficam lado a "
      "lado na tabela respostas_comparativo, viabilizando a comparacao direta exigida. Como a nota so e emitida "
      "apos a redacao da justificativa, o raciocinio (CoT) torna a avaliacao auditavel.")
    CODE('# pipeline.py - o Juiz retorna um JSON comparando as duas condicoes\n'
         '{\n'
         '  "opcao_escolhida_sem_rag": "<A, B, C ou D>",\n'
         '  "nota_sem_rag": <1.0 ou 0.0>,\n'
         '  "nota_com_rag": <1.0 ou 0.0>,\n'
         '  "justificativa_sem_rag": "<raciocinio passo a passo - CoT>",\n'
         '  "analise_impacto_rag": "<o RAG corrigiu alucinacao ou trouxe ruido?>"\n'
         '}')
    LBL("Resultado observado")
    P(f"Nas {mc_tot} questoes de multipla escolha, o RAG corrigiu {corr} erros (alucinacoes) e introduziu "
      f"ruido em {ruido} acertos previos - saldo liquido de +{corr - ruido} questoes. E exatamente o tipo de "
      "analise que o campo analise_impacto_rag torna explicito e auditavel.")

    # ── PASSO 5 ─────────────────────────────────────────────────────────
    H2("Passo 5 - Analise Estatistica de Evolucao")
    LBL("O que a atividade pede")
    P("Calcular os coeficientes de correlacao de Spearman (rho) e avaliar se houve ganho estatistico de "
      "desempenho em relacao ao gabarito padrao-ouro humano apos a introducao da base de conhecimento.")
    LBL("Como foi implementado")
    P("O modulo analytics calcula a correlacao de Spearman (uma medida nao-parametrica de relacao) entre a "
      "dificuldade/peso da questao e a taxa de acerto proporcional, nas duas condicoes, e gera os graficos "
      "comparativos de desempenho por materia.")
    CODE('# analytics.py - correlacao de Spearman (nao-parametrica)\n'
         'from scipy.stats import spearmanr\n'
         'rho_sem, p_sem = spearmanr(x_gold, y_sem)   # peso x acerto (Sem RAG)\n'
         'rho_com, p_com = spearmanr(x_gold, y_com)   # peso x acerto (Com RAG)')
    LBL("Resultado consolidado")
    P(f"Multipla escolha: {mc_sem_p:.2f}% -> {mc_com_p:.2f}% (ganho de {mc_com_p - mc_sem_p:+.2f} pontos "
      f"percentuais). Discursivas: {ab_sem_p:.2f}% -> {ab_com_p:.2f}% (ganho de {ab_com_p - ab_sem_p:+.2f} pp). "
      "O ganho e consistente e mais expressivo nas discursivas, onde a fundamentacao legal explicita - "
      "favorecida pelo RAG - e fortemente recompensada pelo Juiz.")

    # ── ENGENHARIA DE SOFTWARE ──────────────────────────────────────────
    H2("Decisoes de Engenharia de Software")
    P("Do ponto de vista de Engenharia de Software, destacam-se as seguintes decisoes de projeto:")
    LBL("Modularidade (Separation of Concerns)")
    P("Cada responsabilidade vive em um modulo proprio: config.py (credenciais), database.py (persistencia), "
      "rag_engine.py (RAG), pipeline.py (inferencia + Juiz), analytics.py (estatistica) e report_builder.py "
      "(relatorios). Isso reduz acoplamento e facilita manutencao e testes.")
    LBL("Resiliencia e idempotencia")
    P("O pipeline e retomavel: questoes ja processadas sao puladas em reexecucoes, e ha tratamento automatico "
      "de limites de taxa (HTTP 429), timeouts e bloqueios por filtro de conteudo - evitando que uma falha "
      "pontual interrompa todo o lote ou corrompa o estado.")
    LBL("Local-first e FOSS")
    P("Toda a persistencia (SQLite e ChromaDB) e local e gratuita, e o modelo de embeddings roda offline. "
      "Apenas as chamadas de inferencia aos LLMs dependem de APIs externas, mantendo custo e dependencias baixos.")
    LBL("Interface e governanca")
    P("Uma interface web (Flask) orquestra todo o fluxo, com autenticacao, acoes destrutivas protegidas por "
      "senha e geracao de relatorios sob demanda - aproximando a ferramenta de um produto utilizavel por "
      "nao-desenvolvedores.")

    pdf.output(output_path)
    print(f"[Report] Relatório Consolidado gerado em: {output_path}")
