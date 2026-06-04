# -*- coding: utf-8 -*-
"""
Gera um MANUAL em PDF descrevendo cada funcionalidade da ferramenta OAB RAG Evaluator.
NÃO altera nenhum código, pipeline, modelo ou dado. Apenas produz documentação.

Saída: docs/Manual_da_Ferramenta_OAB_RAG.pdf
"""
import os
from fpdf import FPDF

BASE = os.path.dirname(__file__)
DOCS = os.path.join(BASE, "docs")
os.makedirs(DOCS, exist_ok=True)

AZUL = (0, 51, 102)
ROXO = (108, 92, 231)
CINZA = (90, 90, 90)
VERDE = (39, 174, 96)


class PDF(FPDF):
    def header(self):
        if self.page_no() > 1:
            self.set_font("Arial", "I", 8)
            self.set_text_color(*CINZA)
            self.cell(0, 8, "Manual da Ferramenta - OAB RAG Evaluator (Atividade 3)", align="R")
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


def feature(pdf, nome, local, descricao, rota=None):
    """Bloco padronizado de uma funcionalidade."""
    if pdf.get_y() > 250:
        pdf.add_page()
    pdf.set_x(pdf.l_margin)
    # nome
    pdf.set_font("Arial", "B", 10.5)
    pdf.set_text_color(*ROXO)
    pdf.multi_cell(0, 5.6, nome, new_x="LMARGIN", new_y="NEXT")
    # local
    pdf.set_font("Arial", "I", 8.5)
    pdf.set_text_color(*CINZA)
    pdf.multi_cell(0, 4.6, f"Onde: {local}", new_x="LMARGIN", new_y="NEXT")
    # descricao
    pdf.set_font("Arial", "", 9.6)
    pdf.set_text_color(40, 40, 40)
    pdf.multi_cell(0, 5.0, descricao, new_x="LMARGIN", new_y="NEXT")
    # rota
    if rota:
        pdf.set_font("Arial", "I", 8.3)
        pdf.set_text_color(*VERDE)
        pdf.multi_cell(0, 4.4, f"Backend: {rota}", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(2.5)
    pdf.set_text_color(40, 40, 40)


def texto(pdf, txt):
    pdf.set_x(pdf.l_margin)
    pdf.set_font("Arial", "", 9.6)
    pdf.set_text_color(40, 40, 40)
    pdf.multi_cell(0, 5.0, txt, new_x="LMARGIN", new_y="NEXT")
    pdf.ln(1.5)


def construir():
    pdf = PDF(orientation="P", unit="mm", format="A4")
    pdf.add_font("Arial", "", r"C:\Windows\Fonts\arial.ttf")
    pdf.add_font("Arial", "B", r"C:\Windows\Fonts\arialbd.ttf")
    pdf.add_font("Arial", "I", r"C:\Windows\Fonts\ariali.ttf")
    pdf.set_auto_page_break(auto=True, margin=18)
    pdf.alias_nb_pages()

    # -------- CAPA --------
    pdf.add_page()
    brasao = os.path.join(BASE, "brasao_ufs.png")
    if os.path.exists(brasao):
        pdf.image(brasao, x=45, y=16, w=120)
    pdf.set_y(80)
    pdf.set_font("Arial", "B", 20)
    pdf.set_text_color(*AZUL)
    pdf.multi_cell(0, 10, "Manual da Ferramenta\nOAB RAG Evaluator", align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(3)
    pdf.set_font("Arial", "", 12)
    pdf.set_text_color(60, 60, 60)
    pdf.cell(0, 7, "Documentação Funcional - Atividade 3", align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.cell(0, 7, "Equipe JUD - PROCC / Universidade Federal de Sergipe", align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(10)

    pdf.set_font("Arial", "B", 10)
    pdf.set_fill_color(*AZUL)
    pdf.set_text_color(255, 255, 255)
    pdf.cell(0, 7, "  SOBRE A FERRAMENTA", new_x="LMARGIN", new_y="NEXT", fill=True)
    pdf.set_text_color(40, 40, 40)
    pdf.set_font("Arial", "", 10)
    pdf.multi_cell(0, 5.6,
        "O OAB RAG Evaluator é uma aplicação web (Flask) que avalia empiricamente o impacto da técnica RAG "
        "(Retrieval-Augmented Generation) na resolução de questões do Exame da OAB. A ferramenta resolve cada "
        "questão em duas configurações (Sem RAG e Com RAG), corrige automaticamente as respostas com um modelo "
        "Juiz (LLM-as-a-Judge) e consolida os resultados em dashboards e relatórios. Este manual descreve cada "
        "funcionalidade da interface e sua função técnica.",
        new_x="LMARGIN", new_y="NEXT")
    logo = os.path.join(BASE, "logo_procc.png")
    if os.path.exists(logo):
        pdf.image(logo, x=82, y=250, w=46)

    # -------- 0. ACESSO --------
    pdf.add_page()
    titulo(pdf, "1. Acesso e Autenticação")
    feature(pdf, "Login de Administrador",
        "Tela inicial /login",
        "Toda a aplicação é protegida por sessão. O acesso exige usuário e senha de administrador; sem login, "
        "qualquer rota redireciona para a tela de entrada e as chamadas de API retornam erro 401. Há um botão "
        "para mostrar/ocultar a senha digitada.",
        "POST /login | login_required protege todas as rotas")
    feature(pdf, "Sair (Logout)",
        "Menu lateral, botão vermelho 'Sair (Logout)'",
        "Encerra a sessão atual do administrador e retorna à tela de login, impedindo acesso não autorizado ao "
        "painel.",
        "GET /logout")

    # -------- 2. DASHBOARD --------
    titulo(pdf, "2. Dashboard (Visão Geral)")
    texto(pdf,
        "Tela principal exibida após o login. Reúne os indicadores globais do estudo, o painel de candidatos e "
        "os gráficos comparativos de desempenho.")
    feature(pdf, "Card 'Aproveitamento Múltipla Escolha'",
        "Dashboard, primeiro card de métricas",
        "Mostra a taxa de acerto das questões fechadas (1ª fase) em duas colunas: SEM RAG e COM RAG. Permite ver "
        "rapidamente o ganho percentual obtido com a injeção de contexto legal.",
        "GET /api/stats")
    feature(pdf, "Card 'Aproveitamento Questões Abertas'",
        "Dashboard, segundo card de métricas",
        "Exibe o aproveitamento das questões discursivas (2ª fase), comparando a pontuação Sem RAG e Com RAG em "
        "relação à nota máxima do espelho de correção.",
        "GET /api/stats")
    feature(pdf, "Card 'Total de Questões Avaliadas'",
        "Dashboard, terceiro card",
        "Apresenta o total de questões processadas, com a divisão entre questões fechadas (múltipla escolha) e "
        "abertas (discursivas).",
        "GET /api/stats")
    feature(pdf, "Gráfico 'Desempenho Comparativo por Matéria Jurídica'",
        "Dashboard, seção inferior",
        "Gráfico de barras Sem RAG vs Com RAG agrupado por matéria do Direito, permitindo identificar em quais "
        "áreas o RAG mais contribuiu (ex.: Administrativo, Tributário) ou trouxe ruído.",
        "GET /api/stats (campo categories)")
    feature(pdf, "Tabela 'Detalhamento por Matéria'",
        "Dashboard, painel lateral ao gráfico",
        "Lista cada matéria com o número de questões e as taxas Sem RAG, Com RAG e o ganho percentual (delta), "
        "destacado em verde quando positivo.",
        "GET /api/stats (campo categories)")

    # -------- 3. PAINEL DE CANDIDATOS --------
    pdf.add_page()
    titulo(pdf, "3. Painel de Candidatos & Relatórios Individuais")
    texto(pdf,
        "Cada um dos 7 integrantes possui um card com seu subconjunto de questões, o modelo (LLM) utilizado, o "
        "status de execução e três ações rápidas.")
    feature(pdf, "Cartão do Candidato (Status e Modelo)",
        "Dashboard, grade de cards",
        "Mostra a faixa de questões atribuídas (abertas e múltipla escolha), o Status (Pendente, Em Andamento ou "
        "Concluído) e o Modelo de LLM usado naquele subconjunto.",
        "GET /api/questions")
    feature(pdf, "Botão 'Rodar Pipeline' (play)",
        "Card do candidato, primeiro ícone",
        "Abre o modal de execução para rodar a inferência + avaliação somente daquele candidato. Útil para "
        "processar ou retomar um integrante específico sem afetar os demais.",
        "abre modal -> POST /api/run-eval")
    feature(pdf, "Botão 'Excluir Avaliações' (lixeira)",
        "Card do candidato, segundo ícone",
        "Remove as respostas e notas apenas daquele candidato, retornando-o ao estado Pendente. Exige confirmação. "
        "Não afeta os resultados dos outros integrantes.",
        "POST /api/delete-results (candidato específico)")
    feature(pdf, "Botão 'Baixar Relatório PDF' (individual)",
        "Card do candidato, terceiro ícone",
        "Gera e baixa um relatório individual em PDF com o resumo executivo de desempenho e a grade de notas por "
        "questão (Sem RAG x Com RAG). Habilitado quando o candidato possui resultados.",
        "GET /api/reports/pdf?candidato=<nome>")

    # -------- 4. QUESTOES --------
    titulo(pdf, "4. Aba 'Questões' (Explorador)")
    feature(pdf, "Explorador de Questões da OAB",
        "Menu lateral -> Questões",
        "Lista todas as questões do banco com busca por enunciado ou ID. Permite inspecionar individualmente cada "
        "questão e suas respostas geradas.",
        "GET /api/questions")
    feature(pdf, "Campo de busca",
        "Aba Questões, topo",
        "Filtro em tempo real por palavra-chave do enunciado ou pelo identificador da questão.",
        "filtro no cliente sobre /api/questions")
    feature(pdf, "Painel de Detalhe da Questão",
        "Aba Questões, ao selecionar um item",
        "Exibe o enunciado completo, alternativas/subperguntas, gabarito, as respostas Sem RAG e Com RAG, as notas "
        "e as justificativas do Juiz. Possui navegação para a questão anterior/próxima.",
        "GET /api/questions")

    # -------- 5. VETORIZACAO --------
    pdf.add_page()
    titulo(pdf, "5. Aba 'Vetorização' (Base de Conhecimento RAG)")
    feature(pdf, "Painéis de Totais (Documentos / Chunks / Tamanho)",
        "Menu lateral -> Vetorização",
        "Indicadores da base de conhecimento: total de legislações indexadas, total de chunks (fragmentos) "
        "vetorizados e o tamanho agregado dos arquivos.",
        "GET /api/legislacoes")
    feature(pdf, "Lista de Leis & Status de Embeddings",
        "Aba Vetorização, tabela principal",
        "Relaciona cada legislação (Constituição, Códigos, Leis, Estatutos) com sua área do Direito, número de "
        "chunks e o status de vetorização (Vetorizado / Não Vetorizado). Inclui busca por lei ou matéria.",
        "GET /api/legislacoes")
    feature(pdf, "Indexar legislação individual",
        "Aba Vetorização, ação por documento",
        "Permite (re)vetorizar um documento específico no ChromaDB sem reprocessar toda a base, sincronizando seu "
        "status no banco.",
        "POST /api/ingest-single")

    # -------- 6. MODELOS --------
    titulo(pdf, "6. Aba 'Modelos' (Configuração de LLMs)")
    feature(pdf, "Catálogo de Modelos",
        "Menu lateral -> Modelos",
        "Lista todos os modelos de linguagem cadastrados (OpenAI/Azure, Groq, Gemini, Anthropic, Llama etc.) com "
        "seu status. Possui busca por nome de modelo.",
        "GET /api/modelos")
    feature(pdf, "Configurar Modelo (API Key, Endpoint, Deployment)",
        "Aba Modelos, ao abrir um modelo",
        "Formulário para informar a credencial (API Key), o endpoint (api_base) e o nome do deployment de cada "
        "modelo. Ao salvar, a ferramenta executa um teste de conexão real e marca o modelo como UP (ativo) ou "
        "DOWN (indisponível). Suporta automaticamente Azure OpenAI, Azure AI Services, Anthropic e APIs "
        "compatíveis com OpenAI.",
        "POST /api/modelos/config (validação dinâmica UP/DOWN)")

    # -------- 7. ACOES DE CONTROLE --------
    pdf.add_page()
    titulo(pdf, "7. Ações de Controle (Menu Lateral)")
    texto(pdf, "Conjunto de operações administrativas do pipeline, disponíveis na barra lateral esquerda.")
    feature(pdf, "Inicializar Banco",
        "Menu lateral -> Ações de Controle",
        "Cria/zera a estrutura do banco SQLite (tabelas de questões, respostas, modelos e legislações) e importa o "
        "subconjunto de questões da equipe. É o primeiro passo da configuração.",
        "POST /api/setup")
    feature(pdf, "Indexar RAG (Chroma)",
        "Menu lateral -> Ações de Controle",
        "Varre a pasta de documentos, extrai o texto das legislações, aplica o fatiamento (chunking) e gera os "
        "embeddings, populando a base vetorial ChromaDB usada na recuperação de contexto.",
        "POST /api/ingest")
    feature(pdf, "Rodar Pipeline RAG",
        "Menu lateral -> Ações de Controle (botão em destaque)",
        "Dispara o pipeline completo (inferência Sem/Com RAG + avaliação do Juiz) em segundo plano. Pode ser "
        "executado para todos os candidatos ou filtrado, com barra de progresso em tempo real.",
        "POST /api/run-eval | GET /api/status-eval")
    feature(pdf, "Exportar SQL Backup",
        "Menu lateral -> Ações de Controle",
        "Gera um arquivo de dump SQL com todo o conteúdo do banco, permitindo backup e portabilidade dos "
        "resultados.",
        "POST /api/export-dump")
    feature(pdf, "Excluir Resultados",
        "Menu lateral -> Ações de Controle (botão vermelho)",
        "Limpa as respostas e notas do banco. Por ser uma ação destrutiva, é protegida por confirmação com senha "
        "de administrador (modal 'Ação Restrita').",
        "POST /api/delete-results")
    feature(pdf, "Relatório Consolidado",
        "Menu lateral -> Ações de Controle (botão verde)",
        "Gera e baixa um PDF consolidado comparando o status e o desempenho de todos os 7 candidatos em uma única "
        "tabela (múltipla escolha e discursivas, Sem RAG x Com RAG).",
        "GET /api/reports/pdf (sem candidato)")

    # -------- 8. EXECUCAO DO PIPELINE --------
    titulo(pdf, "8. Modal de Execução do Pipeline")
    feature(pdf, "Rodar Pipeline RAG (modal)",
        "Aberto pelo botão play do candidato ou pela ação de controle",
        "Janela de confirmação da execução. Oferece o campo 'Limite de Questões', que permite rodar apenas N "
        "questões para um teste rápido antes de processar o lote completo. A execução ocorre em uma thread de "
        "segundo plano e não bloqueia a interface.",
        "POST /api/run-eval (parâmetros candidato, model_id, limit)")
    feature(pdf, "Indicador de Progresso",
        "Overlay durante a execução",
        "Mostra o andamento do pipeline (questão atual / total) e mensagens de status, incluindo avisos amigáveis "
        "de limite de tokens (rate limit) quando aplicável.",
        "GET /api/status-eval (polling)")

    # -------- 9. RELATORIOS --------
    titulo(pdf, "9. Relatórios em PDF")
    feature(pdf, "Relatório Individual",
        "Botão PDF no card de cada candidato",
        "PDF com capa institucional, resumo executivo (aproveitamento por tipo de questão e ganho do RAG) e a "
        "grade detalhada de notas por questão.",
        "GET /api/reports/pdf?candidato=<nome>")
    feature(pdf, "Relatório Consolidado",
        "Ação de Controle 'Relatório Consolidado'",
        "PDF comparativo de toda a equipe, com a tabela de status e desempenho dos 7 integrantes lado a lado.",
        "GET /api/reports/pdf")

    # -------- 10. REFERENCIA TECNICA / API --------
    pdf.add_page()
    titulo(pdf, "10. Referência Técnica - Endpoints da API")
    texto(pdf,
        "Resumo das rotas que sustentam a interface. Todas exigem sessão autenticada (login_required).")

    rotas = [
        ("POST", "/login", "Autenticação do administrador"),
        ("GET", "/logout", "Encerra a sessão"),
        ("GET", "/", "Dashboard principal"),
        ("GET", "/api/questions", "Lista questões, respostas, notas e status"),
        ("GET", "/api/stats", "Estatísticas agregadas e por matéria"),
        ("POST", "/api/setup", "Inicializa o banco e importa as questões"),
        ("GET", "/api/legislacoes", "Status e metadados da base vetorial"),
        ("POST", "/api/ingest", "Indexa toda a base no ChromaDB"),
        ("POST", "/api/ingest-single", "Indexa um documento específico"),
        ("POST", "/api/run-eval", "Dispara o pipeline (inferência + Juiz)"),
        ("GET", "/api/status-eval", "Progresso da execução em andamento"),
        ("POST", "/api/delete-results", "Exclui respostas/notas (com confirmação)"),
        ("POST", "/api/export-dump", "Exporta backup SQL do banco"),
        ("GET", "/api/reports/pdf", "Gera relatório individual ou consolidado"),
        ("GET", "/api/modelos", "Lista os modelos de LLM cadastrados"),
        ("POST", "/api/modelos/config", "Configura e valida (UP/DOWN) um modelo"),
        ("POST", "/api/respostas/upload", "Carga em lote de respostas (TXT/JSON/JSONL)"),
    ]
    pdf.set_font("Arial", "B", 8.4)
    pdf.set_fill_color(*AZUL)
    pdf.set_text_color(255, 255, 255)
    pdf.cell(18, 7, "Método", border=1, align="C", fill=True)
    pdf.cell(58, 7, "Rota", border=1, align="C", fill=True)
    pdf.cell(114, 7, "Função", border=1, align="C", fill=True)
    pdf.ln(7)
    pdf.set_text_color(40, 40, 40)
    pdf.set_font("Arial", "", 8.2)
    for i, (met, rota, desc) in enumerate(rotas):
        fill = (245, 245, 250) if i % 2 == 0 else (255, 255, 255)
        pdf.set_fill_color(*fill)
        pdf.cell(18, 6, met, border=1, align="C", fill=True)
        pdf.cell(58, 6, rota, border=1, fill=True)
        pdf.cell(114, 6, desc, border=1, fill=True)
        pdf.ln(6)

    pdf.ln(4)
    texto(pdf,
        "Observação: o pipeline é resiliente e idempotente - reexecuções retomam de onde pararam, pulando "
        "questões já respondidas/avaliadas, e tratam automaticamente limites de taxa (429), timeouts e bloqueios "
        "por filtro de conteúdo.")

    out = os.path.join(DOCS, "Manual_da_Ferramenta_OAB_RAG.pdf")
    pdf.output(out)
    return out


if __name__ == "__main__":
    caminho = construir()
    print("Manual gerado em:", caminho)
