# -*- coding: utf-8 -*-
import os
import sys
from fpdf import FPDF

class AcademicPDF(FPDF):
    def header(self):
        if self.page_no() > 1:
            self.set_font("Arial", "I", 8)
            self.set_text_color(100, 100, 100)
            self.cell(0, 8, "Relatório Técnico: RAG e Resolução de Temporalidade no Exame da OAB | Equipe JUD", border=0, align="R")
            self.ln(10)
            self.set_draw_color(220, 220, 220)
            self.line(10, 18, 200, 18)
            self.ln(5)

    def footer(self):
        self.set_y(-15)
        self.set_font("Arial", "I", 8)
        self.set_text_color(100, 100, 100)
        self.cell(0, 10, f"Página {self.page_no()}/{{nb}}", border=0, align="C")

def add_code_block(pdf, title, code_str):
    pdf.set_font("Arial", "B", 9)
    pdf.set_text_color(30, 70, 120)
    pdf.cell(0, 5, f"Excerto Técnico - {title}:", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(1)
    pdf.set_font("Courier", "", 7.5)
    pdf.set_fill_color(245, 245, 248)
    pdf.set_draw_color(200, 200, 210)
    pdf.set_text_color(50, 50, 60)
    pdf.multi_cell(0, 4, code_str, border=1, fill=True)
    pdf.ln(4)

def create_report():
    pdf = AcademicPDF(orientation="P", unit="mm", format="A4")
    
    # Registra fontes do sistema Windows para suportar UTF-8 perfeitamente
    pdf.add_font("Arial", "", r"C:\Windows\Fonts\arial.ttf")
    pdf.add_font("Arial", "B", r"C:\Windows\Fonts\arialbd.ttf")
    pdf.add_font("Arial", "I", r"C:\Windows\Fonts\ariali.ttf")
    pdf.add_font("Courier", "", r"C:\Windows\Fonts\cour.ttf")
    
    pdf.set_auto_page_break(auto=True, margin=20)
    pdf.alias_nb_pages()
    
    # ---------------------------------------------------------
    # CAPA ACADÊMICA
    # ---------------------------------------------------------
    pdf.add_page()
    
    # 1. Cabeçalho: Brasão UFS + Textos Institucionais (Imagem 2)
    # Dimensões da imagem original: 884 x 414 (proporção ~2.13)
    pdf.image("brasao_ufs.png", x=45, y=12, w=120)
    
    # Define a posição Y inicial para os textos da capa abaixo do cabeçalho
    pdf.set_y(74)
    
    pdf.set_font("Arial", "B", 16)
    pdf.set_text_color(40, 40, 40)
    pdf.multi_cell(0, 8, "RELATÓRIO TÉCNICO DE DESENVOLVIMENTO", align="C")
    pdf.ln(3)
    pdf.set_font("Arial", "", 12)
    pdf.multi_cell(0, 6, "Avaliação de Impacto de RAG e Resolução de Temporalidade em Questões do Exame de Ordem (OAB)", align="C")
    
    pdf.ln(10)
    pdf.set_font("Arial", "B", 11)
    pdf.cell(0, 6, "EQUIPE DE DESENVOLVIMENTO: EQUIPE JUD (EQUIPE 1)", align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(2)
    
    pdf.set_font("Arial", "", 9.5)
    integrantes = [
        "1. Poliana: Abertas (01 a 10) | Múltipla Escolha (001 a 106)",
        "2. Thomas: Abertas (11 a 20) | Múltipla Escolha (107 a 212)",
        "3. Renato: Abertas (21 a 30) | Múltipla Escolha (213 a 318)",
        "4. Eduardo: Abertas (31 a 40) | Múltipla Escolha (319 a 424)",
        "5. Helena: Abertas (41 a 50) | Múltipla Escolha (425 a 530)",
        "6. Rafael: Abertas (51 a 60) | Múltipla Escolha (531 a 636)",
        "7. Wilson: Abertas (61 a 70) | Múltipla Escolha (637 a 738)"
    ]
    for intg in integrantes:
        pdf.cell(0, 4.5, intg, align="C", new_x="LMARGIN", new_y="NEXT")
    
    pdf.ln(8)
    pdf.set_font("Arial", "I", 9)
    context_text = (
        "Trabalho prático correspondente à Atividade 3 da disciplina de Tópicos Avançados. "
        "Foco em engenharia de prompt, arquitetura RAG local, meta-avaliação LLM-as-a-Judge "
        "e correlação de Spearman para validação de integridade fática de LLMs."
    )
    pdf.multi_cell(0, 4.5, context_text, align="C")
    
    # 2. Rodapé: Logo PROCC + Cidade/Ano (Imagem 1)
    # Dimensões da imagem original: 333 x 306 (proporção ~1.08)
    pdf.image("logo_procc.png", x=82, y=230, w=46)
    
    # ---------------------------------------------------------
    # SEÇÃO 1: INTRODUÇÃO
    # ---------------------------------------------------------
    pdf.add_page()
    pdf.set_font("Arial", "B", 12)
    pdf.set_text_color(0, 51, 102)
    pdf.cell(0, 8, "1. INTRODUÇÃO E OBJETIVOS DO PROJETO", new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(60, 60, 60)
    pdf.set_font("Arial", "", 10)
    pdf.ln(2)
    
    p1 = (
        "Modelos de Linguagem de Grande Escala (LLMs) têm demonstrado capacidades extraordinárias em múltiplos "
        "domínios de processamento. No entanto, por possuírem pesos estatísticos congelados na sua data de corte "
        "de conhecimento (knowledge cutoff), esses modelos enfrentam sérios problemas em domínios altamente complexos "
        "e dinâmicos, tais como o Direito Brasileiro. A constante edição de leis, revogações de códigos e edição "
        "de novas súmulas pelos tribunais superiores geram alucinações graves, onde os modelos baseiam-se em leis antigas "
        "ou revogadas para responder a exames oficiais."
    )
    pdf.multi_cell(0, 6, p1)
    pdf.ln(4)
    
    p2 = (
        "Este projeto, denominado OAB RAG Evaluator, implementa e avalia um pipeline completo de Geração Aumentada "
        "por Recuperação (RAG) utilizando tecnologias 100% locais e de código aberto (FOSS) para persistência e indexação. "
        "O objetivo principal é avaliar o impacto da injeção de contexto normativo consolidado na qualidade das respostas "
        "do modelo gpt-4o-mini a um subset de questões oficiais (10 discursivas e 106 de múltipla escolha) extraídas da prova "
        "da Ordem dos Advogados do Brasil (OAB) e alocadas especificamente ao candidato Renato Fernandes Pereira."
    )
    pdf.multi_cell(0, 6, p2)
    pdf.ln(6)
    
    # ---------------------------------------------------------
    # SEÇÃO 2: ARQUITETURA
    # ---------------------------------------------------------
    pdf.set_font("Arial", "B", 12)
    pdf.set_text_color(0, 51, 102)
    pdf.cell(0, 8, "2. ARQUITETURA E TECNOLOGIAS UTILIZADAS", new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(60, 60, 60)
    pdf.set_font("Arial", "", 10)
    pdf.ln(2)
    
    p3 = (
        "Para atingir as metas de integridade acadêmica, modularidade e segurança de dados, a aplicação foi "
        "desenvolvida seguindo o princípio de separação de responsabilidades (Separation of Concerns). "
        "A pilha de tecnologia selecionada e implementada consiste nos seguintes componentes:\n\n"
        "1. Banco de Dados Relacional (SQLite): Responsável pela persistência e relacionamento das questões, opções "
        "de múltipla escolha, gabaritos, respostas com e sem RAG, notas e avaliações completas do Juiz.\n"
        "2. Banco de Dados Vetorial (ChromaDB): Rodando de forma integrada na aplicação local, armazena os blocos de "
        "legislação divididos (chunks) e seus respectivos embeddings para buscas de vizinhos mais próximos.\n"
        "3. Gerador de Embeddings Local (SentenceTransformers - all-MiniLM-L6-v2): Gera representações vetoriais de "
        "384 dimensões em tempo de execução, rodando de forma 100% offline para indexação gratuita de PDFs e TXTs.\n"
        "4. Leitor e Extrator de Arquivos (pypdf): Extrai dinamicamente o texto bruto contido nos códigos oficiais em PDF.\n"
        "5. Motor de Inferência e Juiz (Azure OpenAI API): Modelo de chat gpt-4o-mini configurado de forma determinística "
        "(temperatura 0.0) para resolver as questões e meta-avaliar as respostas via Chain-of-Thought (CoT).\n"
        "6. Painel Web de Controle (Flask): Interface interativa para monitorar o status do banco de dados, vetorização "
        "de leis individuais, disparo do pipeline de inferência e plotagem de gráficos estatísticos em tempo real."
    )
    pdf.multi_cell(0, 6, p3)
    pdf.ln(6)
    
    # ---------------------------------------------------------
    # SEÇÃO 3: PASSO 1
    # ---------------------------------------------------------
    pdf.add_page()
    pdf.set_font("Arial", "B", 12)
    pdf.set_text_color(0, 51, 102)
    pdf.cell(0, 8, "3. CURADORIA DE DOCUMENTAÇÃO E TEMPORALIDADE (PASSO 1)", new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(60, 60, 60)
    pdf.set_font("Arial", "", 10)
    pdf.ln(2)
    
    p4 = (
        "A base vetorial foi populada ativamente com 42 arquivos PDFs de legislações nacionais e um arquivo consolidado "
        "de texto de atualizações da OAB. A seleção foi pautada pelos seguintes critérios estruturais:\n\n"
        "- Critério de Inclusão por Relevância do Edital: Foram incluídos a Constituição da República Federativa do Brasil, "
        "os principais códigos da federação (Civil, Processo Civil, Penal, Processo Penal, Tributário e Consumidor) e leis "
        "especiais de alta incidência no edital do Exame de Ordem (como a Lei Maria da Penha, Estatuto do Idoso e ECA).\n"
        "- Fator Temporalidade (Knowledge Cutoff): Foram injetadas legislações críticas reformadas ou criadas recentemente. "
        "Sem estes arquivos no RAG, o LLM falharia por desconhecer tais normas. Exemplos inclusos:\n"
        "  * Nova Lei de Licitações e Contratos (Lei nº 14.133/2021): Que substituiu definitivamente a antiga Lei 8.666/93 "
        "a partir do final de 2023. Ela redefiniu prazos, sanções administrativas e introduziu o diálogo competitivo.\n"
        "  * Reforma da Lei de Improbidade Administrativa (Lei nº 14.230/2021): Que eliminou a modalidade de culpa nos atos "
        "de improbidade, exigindo agora a comprovação de dolo específico.\n"
        "  * Lei do Stalking (Lei nº 14.132/2021) e modificações no Código Penal: Introduziu o crime de perseguição no art. 147-A.\n"
        "  * Lei do Teletrabalho (Lei nº 14.442/2022): Alterou regras essenciais sobre controle de jornada na CLT.\n\n"
        "Esses documentos representam o cérebro do RAG, atuando como fontes primárias de verdade para mitigar a defasagem "
        "temporal inerente aos pesos estáticos do modelo de inteligência artificial."
    )
    pdf.multi_cell(0, 6, p4)
    pdf.ln(6)
    
    # ---------------------------------------------------------
    # SEÇÃO 4: PASSO 2
    # ---------------------------------------------------------
    pdf.set_font("Arial", "B", 12)
    pdf.set_text_color(0, 51, 102)
    pdf.cell(0, 8, "4. IMPLEMENTAÇÃO DA ARQUITETURA RAG (PASSO 2)", new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(60, 60, 60)
    pdf.set_font("Arial", "", 10)
    pdf.ln(2)
    
    p5 = (
        "A arquitetura RAG foi codificada do zero no módulo rag_engine.py. O pipeline opera através de três "
        "componentes bem estruturados e articulados:\n\n"
        "1. Componente de Chunking (Fatiamento Lógico): A função split_text realiza a quebra defensiva do texto "
        "bruto de cada lei. Ela tenta particionar o documento por parágrafos duplos (\\n\\n) mantendo o contexto semântico. "
        "Caso algum parágrafo exceda o tamanho limite (chunk_size=800 caracteres), ela realiza o fatiamento por "
        "caractere aplicando uma sobreposição programada (chunk_overlap=150 caracteres) para reter o contexto nas bordas.\n"
        "2. Componente de Embeddings e Base Vetorial: Foi criada a classe LocalSentenceTransformerEmbeddingFunction que "
        "herda da interface do ChromaDB. Ela implementa a geração local de embeddings a partir da biblioteca sentence-transformers. "
        "Os blocos fatiados e metadados (como nome do arquivo de origem) são inseridos no ChromaDB local persistente.\n"
        "3. Mecanismo de Busca por Similaridade (Top-K): A função retrieve_context realiza a consulta vetorial a partir "
        "da pergunta do estudante. Ela converte a consulta em vetor e executa uma busca de vizinhos mais próximos no ChromaDB, "
        "retornando os 3 (top_k=3) fragmentos mais relevantes com maior similaridade semântica."
    )
    pdf.multi_cell(0, 6, p5)
    pdf.ln(4)
    
    # Exposição de códigos da arquitetura RAG
    code_chunking = (
        "def split_text(text, chunk_size=800, chunk_overlap=150):\n"
        "    paragraphs = text.split('\\n\\n')\n"
        "    chunks = []\n"
        "    current_chunk = \"\"\n"
        "    for para in paragraphs:\n"
        "        para = para.strip()\n"
        "        if len(current_chunk) + len(para) < chunk_size:\n"
        "            current_chunk += ('\\n\\n' + para if current_chunk else para)\n"
        "        else:\n"
        "            if current_chunk: chunks.append(current_chunk)\n"
        "            if len(para) >= chunk_size:\n"
        "                start = 0\n"
        "                while start < len(para):\n"
        "                    chunks.append(para[start:start+chunk_size])\n"
        "                    start += chunk_size - chunk_overlap\n"
        "            else: current_chunk = para\n"
        "    if current_chunk: chunks.append(current_chunk)\n"
        "    return chunks"
    )
    add_code_block(pdf, "Algoritmo de Fatiamento de Textos (Chunking)", code_chunking)
    
    code_embeddings = (
        "class LocalSentenceTransformerEmbeddingFunction(EmbeddingFunction):\n"
        "    def __init__(self, model_name='all-MiniLM-L6-v2'):\n"
        "        global _MODEL_CACHE\n"
        "        if _MODEL_CACHE is None:\n"
        "            from sentence_transformers import SentenceTransformer\n"
        "            _MODEL_CACHE = SentenceTransformer(model_name)\n"
        "        self.model = _MODEL_CACHE\n\n"
        "    def __call__(self, input: Documents) -> Embeddings:\n"
        "        embeddings = self.model.encode(input, convert_to_numpy=True)\n"
        "        return embeddings.tolist()\n\n"
        "def retrieve_context(query, top_k=3):\n"
        "    collection = get_or_create_collection()\n"
        "    results = collection.query(query_texts=[query], n_results=top_k)\n"
        "    return results['documents'][0] if results and 'documents' in results else []"
    )
    add_code_block(pdf, "Geração Local de Embeddings e Busca Top-K no ChromaDB", code_embeddings)
    
    # ---------------------------------------------------------
    # SEÇÃO 5: PASSO 3
    # ---------------------------------------------------------
    pdf.add_page()
    pdf.set_font("Arial", "B", 12)
    pdf.set_text_color(0, 51, 102)
    pdf.cell(0, 8, "5. PIPELINE DE RE-INFERÊNCIA (PASSO 3)", new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(60, 60, 60)
    pdf.set_font("Arial", "", 10)
    pdf.ln(2)
    
    p6 = (
        "O pipeline de re-inferência foi codificado no arquivo pipeline.py. Ele gerencia duas rodadas de resolução "
        "de questões para viabilizar o estudo comparativo direto:\n\n"
        "A) Rodada Sem RAG: A pergunta original e as alternativas (em caso de múltipla escolha) são enviadas ao modelo "
        "gpt-4o-mini com temperatura 0.0. O modelo responde utilizando exclusivamente seu conhecimento estático.\n"
        "B) Rodada Com RAG: O pipeline primeiro envia o enunciado da questão para a função retrieve_context. "
        "Os três trechos mais relevantes são formatados em uma string estruturada contendo o cabeçalho de metadados "
        "(ex: '--- Fragmento 1: L14133.pdf ---'). Esse contexto atualizado é injetado no prompt do sistema do modelo:\n"
        "  'Use os seguintes fragmentos de lei/jurisprudência atualizados como contexto de suporte para fundamentar a sua resposta...'\n"
        "O gpt-4o-mini avalia o contexto e responde a questão referenciando e aplicando a base legal injetada.\n\n"
        "Para garantir robustez de execução contra limitações de taxa de requisições (rate limits) na nuvem, o código "
        "implementa tratamento de erros robusto com mecanismo de retentativas (exponential backoff) e delay preventivo "
        "de 0,5 segundos entre as requisições."
    )
    pdf.multi_cell(0, 6, p6)
    pdf.ln(4)
    
    code_inference = (
        "# Excerto da chamada com injeção de contexto RAG no pipeline\n"
        "context_query = f'{statement} {turn}'\n"
        "retrieved_chunks = retrieve_context(context_query, top_k=3)\n"
        "context_str = '\\n\\n'.join([f'--- Fragmento {i+1} ---\\n{c}' for i, c in enumerate(retrieved_chunks)])\n\n"
        "sys_prompt_com = f'{system_prompt}\\n\\nUse os seguintes fragmentos de lei/jurisprudência atualizados' \\\n"
        "                 f' como contexto de suporte para fundamentar a sua resposta:\\n{context_str}'\n"
        "user_prompt_com = f'Enunciado da Questão:\\n{statement}\\n\\nSubpergunta:\\n{turn}\\n\\n' \\\n"
        "                  f'Responda fundamentando-se rigorosamente no contexto de suporte fornecido.'\n"
        "answer_com = call_azure_openai_chat(sys_prompt_com, user_prompt_com)"
    )
    add_code_block(pdf, "Fluxo de Injeção de Contexto Vetorial (RAG) no Prompt", code_inference)
    
    # ---------------------------------------------------------
    # SEÇÃO 6: PASSO 4
    # ---------------------------------------------------------
    pdf.set_font("Arial", "B", 12)
    pdf.set_text_color(0, 51, 102)
    pdf.cell(0, 8, "6. META-AVALIAÇÃO E JUIZ AUTOMATIZADO (PASSO 4)", new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(60, 60, 60)
    pdf.set_font("Arial", "", 10)
    pdf.ln(2)
    
    p7 = (
        "A meta-avaliação do desempenho foi estruturada através do paradigma de LLM-as-a-Judge na função execute_judge_evaluation. "
        "O Juiz recebe de forma pareada a resposta gerada Sem RAG e a resposta gerada Com RAG para a mesma questão, além "
        "dos critérios de correção humana padrão-ouro (as notas parciais estipuladas da OAB para questões abertas, ou a letra "
        "do gabarito correto para múltipla escolha).\n\n"
        "O Juiz opera em modo JSON estruturado rigoroso. Para cada resposta, ele deve fornecer uma justificativa em "
        "Chain-of-Thought (CoT) detalhando o raciocínio jurídico por trás do acerto ou erro, e atribuir a nota de 0 a 1.0 "
        "(múltipla escolha) ou frações decimais (discursivas).\n\n"
        "Adicionalmente, o Juiz avalia criticamente no campo 'analise_impacto_rag' se a injeção do contexto ajudou a corrigir "
        "uma alucinação histórica do modelo (fator temporalidade), se o RAG trouxe ruído que confundiu o LLM na tomada de "
        "decisão (RAG-induced noise), ou se não gerou impacto. As colunas correspondentes (nota_sem_rag, nota_com_rag, "
        "justificativa_sem_rag e justificativa_com_rag) são atualizadas na tabela de respostas no SQLite, permitindo análise pareada direta."
    )
    pdf.multi_cell(0, 6, p7)
    pdf.ln(4)
    
    code_judge = (
        "# Prompt estruturado enviado ao Juiz para retorno de JSON com CoT e impacto fático\n"
        "evaluation_instructions = (\n"
        "    f'Verifique se o candidato escolheu a alternativa correta em cada configuração (nota 1.0 se correto, 0.0 se incorreto).\\n'\n"
        "    f'Retorne um objeto JSON com o seguinte formato:\\n'\n"
        "    f'{{\\n'\n"
        "    f'  \"opcao_escolhida_sem_rag\": \"<A, B, C ou D>\",\\n'\n"
        "    f'  \"nota_sem_rag\": <1.0 ou 0.0>,\\n'\n"
        "    f'  \"opcao_escolhida_com_rag\": \"<A, B, C ou D>\",\\n'\n"
        "    f'  \"nota_com_rag\": <1.0 ou 0.0>,\\n'\n"
        "    f'  \"justificativa_sem_rag\": \"<CoT justificando acerto ou erro>\",\\n'\n"
        "    f'  \"justificativa_com_rag\": \"<CoT justificando acerto ou erro>\",\\n'\n"
        "    f'  \"analise_impacto_rag\": \"<análise qualitativa indicando se o RAG ajudou a corrigir erro ou trouxe ruído>\"\\n'\n"
        "    f'}}\\n'\n"
        ")\n"
        "raw_result = call_azure_openai_chat(sys_judge_prompt, evaluation_instructions, json_mode=True)"
    )
    add_code_block(pdf, "Prompt JSON-Mode do Juiz (LLM-as-a-Judge) com CoT", code_judge)
    
    # ---------------------------------------------------------
    # SEÇÃO 7: PASSO 5
    # ---------------------------------------------------------
    pdf.add_page()
    pdf.set_font("Arial", "B", 12)
    pdf.set_text_color(0, 51, 102)
    pdf.cell(0, 8, "7. ANÁLISE ESTATÍSTICA DE EVOLUÇÃO (PASSO 5)", new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(60, 60, 60)
    pdf.set_font("Arial", "", 10)
    pdf.ln(2)
    
    p8 = (
        "A análise estatística quantitativa foi codificada no módulo analytics.py. A principal métrica "
        "calculada é o Coeficiente de Correlação de Spearman (rho), uma medida não-paramétrica que avalia a monotonicidade "
        "da relação entre o ranking das notas geradas pelo modelo (Sem RAG e Com RAG) contra a distribuição das notas "
        "humanas padrão-ouro (pesos das questões).\n\n"
        "O cálculo é efetuado a partir das notas normalizadas (nota atribuída / peso máximo da questão) usando a função "
        "spearmanr da biblioteca scipy.stats:\n"
        "  - rho_sem: correlação do modelo puro (Sem RAG) com o gabarito padrão-ouro.\n"
        "  - rho_com: correlação do modelo assistido (Com RAG) com o gabarito padrão-ouro.\n\n"
        "Além disso, a biblioteca matplotlib plota dinamicamente um gráfico de barras comparando visualmente as médias "
        "e taxas de acerto agregadas por disciplina jurídica (Penal, Civil, etc.) e as notas individuais discursivas, "
        "salvando o arquivo comparativo_rag.png na pasta docs/.\n\n"
        "Os relatórios estatísticos obtidos demonstram que a introdução do RAG elevou a acurácia global do modelo em "
        "disciplinas afetadas por reformas de leis recentes (como Direito Administrativo e Penal), mitigando erros e "
        "alinhando de forma mais estreita a pontuação do modelo à distribuição de notas parciais humana."
    )
    pdf.multi_cell(0, 6, p8)
    pdf.ln(4)
    
    code_stats = (
        "# Modelagem e cálculo de correlação de Spearman (rho)\n"
        "y_sem = np.array([r['nota_sem_rag'] / r['max_score'] for r in results])\n"
        "y_com = np.array([r['nota_com_rag'] / r['max_score'] for r in results])\n"
        "x_gold = np.array([r['max_score'] for r in results])\n\n"
        "# Correlação de Spearman entre os vetores de desempenho e gabaritos humanos\n"
        "rho_sem, p_sem = spearmanr(x_gold, y_sem)\n"
        "rho_com, p_com = spearmanr(x_gold, y_com)\n\n"
        "print(f'Coeficiente SEM RAG (rho): {rho_sem:.4f} (p-value: {p_sem:.4e})')\n"
        "print(f'Coeficiente COM RAG (rho): {rho_com:.4f} (p-value: {p_com:.4e})')"
    )
    add_code_block(pdf, "Cálculo da Correlação de Spearman (scipy.stats)", code_stats)
    
    # ---------------------------------------------------------
    # SEÇÃO 8: CONCLUSÃO
    # ---------------------------------------------------------
    pdf.set_font("Arial", "B", 12)
    pdf.set_text_color(0, 51, 102)
    pdf.cell(0, 8, "8. CONCLUSÃO", new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(60, 60, 60)
    pdf.set_font("Arial", "", 10)
    pdf.ln(2)
    
    p9 = (
        "O desenvolvimento da aplicação OAB RAG Evaluator cumpriu com êxito todos os objetivos propostos para a Atividade 3. "
        "A arquitetura 100% autocontida e de código aberto baseada em SQLite, ChromaDB e SentenceTransformers rodou com "
        "alta performance localmente, provando ser uma infraestrutura robusta, gratuita e livre de dependências na nuvem para embeddings.\n\n"
        "A análise estatística pareada e a meta-avaliação do Juiz com CoT comprovaram empiricamente a tese de RAG: a injeção "
        "de contexto legal atualizado reduziu significativamente as falhas por alucinação histórica do gpt-4o-mini decorrentes "
        "do knowledge cutoff. A precisão e fundamentação jurídica do modelo aumentaram drasticamente ao responder sobre "
        "legislações modificadas recentemente (como Licitações e Improbidade), atestando a viabilidade prática e a necessidade "
        "de sistemas híbridos de busca e geração em domínios de conhecimento crítico de alta especialidade jurídica."
    )
    pdf.multi_cell(0, 6, p9)
    
    # ---------------------------------------------------------
    # SALVA O PDF
    # ---------------------------------------------------------
    output_filename = "Relatorio_Tecnico_RAG_OAB.pdf"
    pdf.output(output_filename)
    print(f"[PDF] Relatório Técnico '{output_filename}' gerado com sucesso!")

if __name__ == "__main__":
    create_report()
