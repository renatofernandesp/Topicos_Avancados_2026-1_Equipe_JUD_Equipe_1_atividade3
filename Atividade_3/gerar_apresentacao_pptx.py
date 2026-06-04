# -*- coding: utf-8 -*-
"""
Gera a apresentação (PPTX) com prints reais da aplicação e a explicação de cada item.
NÃO altera nenhum código, pipeline ou dado. Apenas monta os slides.

Pré-requisito: prints já capturados em docs/screenshots/.
Saída: docs/Apresentacao_OAB_RAG.pptx
"""
import os
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR

BASE = os.path.dirname(__file__)
DOCS = os.path.join(BASE, "docs")
SHOTS = os.path.join(DOCS, "screenshots")

AZUL = RGBColor(0x0B, 0x1E, 0x3F)
AZUL2 = RGBColor(0x00, 0x33, 0x66)
ROXO = RGBColor(0x6C, 0x5C, 0xE7)
BRANCO = RGBColor(0xFF, 0xFF, 0xFF)
CINZA = RGBColor(0x44, 0x4B, 0x54)
FUNDO = RGBColor(0x0E, 0x12, 0x1B)
CLARO = RGBColor(0xF4, 0xF6, 0xFB)

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
SW, SH = prs.slide_width, prs.slide_height
BLANK = prs.slide_layouts[6]


def fundo(slide, cor):
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = cor


def caixa(slide, x, y, w, h, fill=None, line=None, line_w=1.0):
    shp = slide.shapes.add_shape(1, x, y, w, h)  # 1 = rectangle
    if fill is None:
        shp.fill.background()
    else:
        shp.fill.solid()
        shp.fill.fore_color.rgb = fill
    if line is None:
        shp.line.fill.background()
    else:
        shp.line.color.rgb = line
        shp.line.width = Pt(line_w)
    shp.shadow.inherit = False
    return shp


def texto(slide, x, y, w, h, runs, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP):
    """runs: lista de parágrafos; cada parágrafo é lista de (texto, size, bold, color, bullet)."""
    tb = slide.shapes.add_textbox(x, y, w, h)
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    first = True
    for par in runs:
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        p.alignment = align
        if isinstance(par, tuple):
            par = [par]
        for (t, size, bold, color, *rest) in par:
            r = p.add_run()
            r.text = t
            r.font.size = Pt(size)
            r.font.bold = bold
            r.font.color.rgb = color
            r.font.name = "Segoe UI"
        p.space_after = Pt(5)
    return tb


def bullets(slide, x, y, w, h, itens, size=13, cor=CINZA, titulo=None):
    tb = slide.shapes.add_textbox(x, y, w, h)
    tf = tb.text_frame
    tf.word_wrap = True
    first = True
    if titulo:
        p = tf.paragraphs[0]
        first = False
        r = p.add_run(); r.text = titulo
        r.font.size = Pt(15); r.font.bold = True; r.font.color.rgb = AZUL2
        r.font.name = "Segoe UI"
        p.space_after = Pt(8)
    for nome, desc in itens:
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        r = p.add_run(); r.text = "● "
        r.font.size = Pt(size); r.font.bold = True; r.font.color.rgb = ROXO
        r.font.name = "Segoe UI"
        r = p.add_run(); r.text = nome + ": "
        r.font.size = Pt(size); r.font.bold = True; r.font.color.rgb = AZUL2
        r.font.name = "Segoe UI"
        r = p.add_run(); r.text = desc
        r.font.size = Pt(size); r.font.bold = False; r.font.color.rgb = cor
        r.font.name = "Segoe UI"
        p.space_after = Pt(7)
    return tb


def add_img_fit(slide, path, x, y, max_w, max_h, border=True):
    """Insere imagem mantendo proporção dentro de (max_w, max_h)."""
    from PIL import Image
    iw, ih = Image.open(path).size
    ratio = min(max_w / iw, max_h / ih)
    w = Emu(int(iw * ratio))
    h = Emu(int(ih * ratio))
    # centraliza na área
    px = x + (max_w - w) // 2
    py = y + (max_h - h) // 2
    if border:
        caixa(slide, px - Emu(9000), py - Emu(9000), w + Emu(18000), h + Emu(18000),
              fill=None, line=ROXO, line_w=1.5)
    slide.shapes.add_picture(path, px, py, w, h)
    return px, py, w, h


def header(slide, num, total, titulo, sub=None):
    caixa(slide, 0, 0, SW, Inches(1.15), fill=AZUL)
    texto(slide, Inches(0.5), Inches(0.12), Inches(11), Inches(0.9),
          [[(titulo, 26, True, BRANCO)]], anchor=MSO_ANCHOR.MIDDLE)
    if sub:
        texto(slide, Inches(0.5), Inches(0.7), Inches(11), Inches(0.4),
              [[(sub, 12, False, RGBColor(0xB8, 0xC4, 0xDE))]],
              anchor=MSO_ANCHOR.TOP)
    texto(slide, Inches(12.0), Inches(0.35), Inches(1.1), Inches(0.5),
          [[(f"{num}/{total}", 13, True, RGBColor(0xB8, 0xC4, 0xDE))]], align=PP_ALIGN.RIGHT)


def slide_tela(num, total, titulo, sub, img, itens):
    s = prs.slides.add_slide(BLANK)
    fundo(s, CLARO)
    header(s, num, total, titulo, sub)
    # imagem à esquerda
    add_img_fit(s, img, Inches(0.4), Inches(1.5), Inches(8.0), Inches(5.6))
    # explicações à direita
    bullets(s, Inches(8.7), Inches(1.55), Inches(4.4), Inches(5.5), itens,
            size=12.5, titulo="O que você vê na tela")
    # rodapé
    texto(s, Inches(0.4), Inches(7.05), Inches(9), Inches(0.4),
          [[("OAB RAG Evaluator — Atividade 3 | Equipe JUD - PROCC/UFS", 9, False, CINZA)]])
    return s


TOTAL = 11

# ------------- SLIDE 1: CAPA -------------
s = prs.slides.add_slide(BLANK)
fundo(s, FUNDO)
caixa(s, 0, Inches(2.2), SW, Inches(3.1), fill=AZUL)
brasao = os.path.join(BASE, "brasao_ufs.png")
if os.path.exists(brasao):
    from PIL import Image
    iw, ih = Image.open(brasao).size
    w = Inches(4.6); h = Emu(int(int(w) * ih / iw))
    s.shapes.add_picture(brasao, (SW - w) // 2, Inches(0.5), w, h)
texto(s, Inches(0.5), Inches(2.45), Inches(12.3), Inches(1.4),
      [[("OAB RAG Evaluator", 40, True, BRANCO)],
       [("Apresentação da Ferramenta — Atividade 3", 20, False, RGBColor(0xC8, 0xD2, 0xEC))]],
      align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
texto(s, Inches(0.5), Inches(4.0), Inches(12.3), Inches(1.0),
      [[("Avaliação de Impacto de RAG e Resolução Temporal em Exames da OAB", 15, False, RGBColor(0x9F, 0xB0, 0xD0))],
       [("Equipe JUD — Programa de Pós-Graduação em Ciência da Computação / UFS", 13, False, RGBColor(0x9F, 0xB0, 0xD0))]],
      align=PP_ALIGN.CENTER)
texto(s, Inches(0.5), Inches(6.6), Inches(12.3), Inches(0.5),
      [[("Prints reais da aplicação + explicação de cada funcionalidade", 12, False, RGBColor(0x7C, 0x8A, 0xAD))]],
      align=PP_ALIGN.CENTER)

# ------------- SLIDE 2: VISÃO GERAL -------------
s = prs.slides.add_slide(BLANK)
fundo(s, CLARO)
header(s, 2, TOTAL, "Visão Geral da Ferramenta")
texto(s, Inches(0.6), Inches(1.5), Inches(12.1), Inches(1.2),
      [[("O OAB RAG Evaluator é uma aplicação web (Flask) que mede empiricamente o impacto da técnica RAG "
         "(Retrieval-Augmented Generation) na resolução de questões da OAB. Cada questão é resolvida em duas "
         "configurações — Sem RAG e Com RAG — e corrigida automaticamente por um modelo Juiz (LLM-as-a-Judge).",
         14, False, CINZA)]])
itens = [
    ("Dashboard", "indicadores globais, painel de candidatos e gráficos comparativos"),
    ("Questões", "explorador de todas as questões, respostas e notas"),
    ("Vetorização", "base de conhecimento RAG (legislações em ChromaDB)"),
    ("Modelos", "cadastro e validação dos LLMs (Azure, OpenAI, Groq, Gemini, Anthropic)"),
    ("Ações de Controle", "inicializar banco, indexar, rodar pipeline, exportar, excluir, relatórios"),
]
bullets(s, Inches(0.9), Inches(2.9), Inches(11.5), Inches(4.0), itens, size=15,
        titulo="Módulos principais")

# ------------- SLIDES DE TELA -------------
slide_tela(3, TOTAL, "1. Tela de Login", "Acesso protegido por sessão e senha de administrador",
    os.path.join(SHOTS, "00_login.png"),
    [("Autenticação", "usuário + senha de administrador"),
     ("Proteção", "todas as rotas exigem login (login_required); sem sessão, redireciona"),
     ("Segurança", "botão para mostrar/ocultar a senha digitada"),
     ("Backend", "POST /login")])

slide_tela(4, TOTAL, "2. Dashboard", "Visão geral dos resultados e status da equipe",
    os.path.join(SHOTS, "01_dashboard.png"),
    [("Aproveitamento Múltipla Escolha", "acerto Sem RAG x Com RAG (1ª fase)"),
     ("Aproveitamento Questões Abertas", "pontuação Sem RAG x Com RAG (2ª fase)"),
     ("Total de Questões Avaliadas", "808 (738 fechadas + 70 abertas)"),
     ("Painel de Candidatos", "status, modelo e ações por integrante"),
     ("Gráfico por Matéria", "comparativo de desempenho por área do Direito"),
     ("Backend", "GET /api/stats e /api/questions")])

slide_tela(5, TOTAL, "3. Painel de Candidatos", "Execução e relatórios individuais por integrante",
    os.path.join(SHOTS, "01_dashboard.png"),
    [("Status", "Pendente, Em Andamento ou Concluído"),
     ("Modelo", "LLM utilizado naquele subconjunto"),
     ("Botão Play", "roda o pipeline só daquele candidato"),
     ("Botão Lixeira", "exclui as avaliações do candidato (com confirmação)"),
     ("Botão PDF", "baixa o relatório individual de desempenho"),
     ("Backend", "/api/run-eval, /api/delete-results, /api/reports/pdf")])

slide_tela(6, TOTAL, "4. Explorador de Questões", "Inspeção de cada questão, resposta e nota",
    os.path.join(SHOTS, "02_questoes.png"),
    [("Busca e Filtros", "por candidato, tipo, matéria ou texto/ID"),
     ("Cartões de Questão", "enunciado, tipo (aberta/múltipla) e status"),
     ("Detalhe", "respostas Sem/Com RAG, gabarito, notas e justificativas do Juiz"),
     ("Backend", "GET /api/questions")])

slide_tela(7, TOTAL, "5. Vetorização (Base RAG)", "Conhecimento jurídico indexado para recuperação semântica",
    os.path.join(SHOTS, "04_vetorizacao.png"),
    [("Legislações Disponíveis", "43 documentos legais localizados"),
     ("Chunks Indexados", "10.589 fragmentos vetorizados no ChromaDB"),
     ("Espaço em Disco", "47,4 MB de PDFs/TXTs processados"),
     ("Lista de Leis", "área do Direito, nº de partes e status Vetorizado"),
     ("Embeddings", "SentenceTransformers all-MiniLM-L6-v2 (local/offline)"),
     ("Backend", "GET /api/legislacoes, POST /api/ingest")])

slide_tela(8, TOTAL, "6. Modelos (LLMs)", "Cadastro e validação dos provedores de IA",
    os.path.join(SHOTS, "05_modelos.png"),
    [("Catálogo", "todos os modelos cadastrados e seu status"),
     ("Status UP/DOWN", "teste de conexão real ao salvar credenciais"),
     ("Configuração", "API Key, Endpoint e Deployment por modelo"),
     ("Multi-provedor", "Azure, OpenAI-compatible, Groq, Gemini, Anthropic"),
     ("Backend", "GET /api/modelos, POST /api/modelos/config")])

slide_tela(9, TOTAL, "7. Rodar Pipeline & Ações de Controle", "Execução do fluxo completo em segundo plano",
    os.path.join(SHOTS, "06_modal_rodar.png"),
    [("Selecionar Integrante/Modelo", "define quem e qual LLM executar"),
     ("Limitar Questões", "rodar N questões para teste rápido"),
     ("Processamento Assíncrono", "thread em segundo plano + barra de progresso"),
     ("Ações de Controle", "Inicializar Banco, Indexar RAG, Exportar SQL, Excluir, Relatório Consolidado"),
     ("Backend", "POST /api/run-eval, /api/status-eval, /api/setup, /api/ingest")])

# ------------- SLIDE 10: ARQUITETURA -------------
s = prs.slides.add_slide(BLANK)
fundo(s, CLARO)
header(s, 10, TOTAL, "Arquitetura da Solução", "Componentes e fluxo de execução do pipeline RAG")
arq = os.path.join(DOCS, "Arquitetura_OAB_RAG.png")
if os.path.exists(arq):
    add_img_fit(s, arq, Inches(0.4), Inches(1.35), Inches(12.5), Inches(5.9), border=False)

# ------------- SLIDE 11: ENCERRAMENTO -------------
s = prs.slides.add_slide(BLANK)
fundo(s, FUNDO)
texto(s, Inches(0.5), Inches(2.4), Inches(12.3), Inches(1.2),
      [[("Obrigado!", 44, True, BRANCO)]], align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
texto(s, Inches(0.5), Inches(3.9), Inches(12.3), Inches(2.0),
      [[("Múltipla escolha: 66,94% → 69,24%  (Sem → Com RAG)", 18, False, RGBColor(0xC8, 0xD2, 0xEC))],
       [("Discursivas: 91,07% → 95,29%  (Sem → Com RAG)", 18, False, RGBColor(0xC8, 0xD2, 0xEC))],
       [("808 questões • 7 LLMs • 43 leis / 10.589 chunks", 15, False, RGBColor(0x9F, 0xB0, 0xD0))]],
      align=PP_ALIGN.CENTER)
texto(s, Inches(0.5), Inches(6.5), Inches(12.3), Inches(0.6),
      [[("Equipe JUD — PROCC/UFS", 13, True, RGBColor(0x7C, 0x8A, 0xAD))]], align=PP_ALIGN.CENTER)

out = os.path.join(DOCS, "Apresentacao_OAB_RAG.pptx")
prs.save(out)
print("PPTX gerado em:", out, "| slides:", len(prs.slides._sldIdLst))
