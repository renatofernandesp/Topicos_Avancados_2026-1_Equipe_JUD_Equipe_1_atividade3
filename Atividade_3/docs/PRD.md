# Documento de Requisitos do Produto (PRD) - OAB RAG Evaluator (Atividade 3)

## 1. A Constituição (Regras Imutáveis)

*   **Tecnologias de Backend**:
    *   **Linguagem**: Python 3.12+
    *   **Orquestração de Banco Relacional**: SQLite local (arquivo `.db`). O banco de dados deve ser preenchido de forma a permitir comparação direta das notas e exportado como um dump `.sql` limpo para a entrega.
    *   **Banco Vetorial**: ChromaDB local (em arquivo/memória).
    *   **Embeddings**: Embeddings locais e eficientes (ex: `sentence-transformers/all-MiniLM-L6-v2`) rodando offline em Python para evitar dependência externa, custos ou latência na indexação.
*   **Integração LLM**:
    *   Uso estrito da API do **Azure OpenAI** configurada via variáveis de ambiente contidas em um arquivo `.env` local (`AZURE_OPENAI_KEY`, `AZURE_OPENAI_ENDPOINT`, etc.).
    *   Modelo de chat padrão: `gpt-4o-mini` (deployment fornecido).
*   **Subconjunto de Dados Alocado (Renato)**:
    *   **Questões Abertas (Discursivas)**: Índices de linha `20 a 29` (10 questões) do arquivo `Dataset/oab-bench.parquet`.
    *   **Questões de Múltipla Escolha**: Índices de linha `212 a 317` (106 questões) do arquivo `Dataset/oab_exams.parquet`.
*   **Rigor do Juiz (LLM-as-a-Judge)**:
    *   O avaliador automatizado deve rodar no Azure OpenAI e justificar cada pontuação usando *Chain-of-Thought* (CoT) detalhado.
    *   A nota final do Juiz deve ser salva no SQLite sob duas colunas comparativas: `Nota_Juiz_Sem_RAG` e `Nota_Juiz_Com_RAG`.
*   **Segurança e Confiabilidade**:
    *   Tratamento defensivo de erros da API do Azure OpenAI (limites de taxa - *rate limits* e falhas de conexão) com mecanismos de retentativa (*exponential backoff*).
    *   Suporte completo a caracteres em Português (UTF-8) no terminal e nos arquivos de log/dump.

---

## 2. Visão Geral e Problema

### Descrição
Modelos de linguagem de grande escala (LLMs) possuem pesos estáticos congelados na data de seu corte de conhecimento (*knowledge cutoff*). Em domínios altamente especializados e dinâmicos como o Direito Brasileiro (com constantes atualizações de leis, novos códigos e súmulas dos tribunais superiores), esses modelos cometem alucinações fáticas graves. 

O projeto **OAB RAG Evaluator** visa criar uma ferramenta modular em Python para:
1. Ingerir documentos de atualização jurídica em um banco vetorial local (ChromaDB).
2. Resolver um subconjunto específico de exames da OAB (Renato) de duas maneiras: **Sem RAG** (apenas conhecimento estático) e **Com RAG** (injetando fragmentos contextuais atualizados).
3. Avaliar as respostas geradas utilizando um Juiz automatizado com *Chain-of-Thought*.
4. Mensurar estatisticamente o impacto fático e temporal (através do coeficiente de correlação de Spearman) em relação ao padrão-ouro humano.

### Público-Alvo
Renato e seu grupo acadêmico para fins de submissão e apresentação da **Atividade 3** da disciplina.

---

## 3. Métricas de Sucesso e Appetite

### Métricas de Sucesso
*   **Eficácia Técnica**: Ingestão de PDFs e recuperação de fragmentos no ChromaDB rodando localmente sem falhas.
*   **Cobertura do Pipeline**: Execução de ponta a ponta (inferência Sem/Com RAG + meta-avaliação do Juiz) para todas as 116 questões do Renato.
*   **Precisão Estatística**: Geração automatizada do coeficiente de Spearman ($\rho$) no console e de gráficos comparativos salvos como imagem (`png`).
*   **Persistência**: Gravação de todos os dados gerados em SQLite e sucesso na exportação do dump `.sql` correspondente.

### Apetite (Prazo e Esforço)
*   **Appetite**: 1 semana de desenvolvimento focado. Design 100% modular, sem complexidades desnecessárias (YAGNI), priorizando a simplicidade e a portabilidade do SQLite e do ChromaDB locais.

---

## 4. Fora de Escopo e Pontos de Risco (Shape Up)

### Fora de Escopo
*   Migração ou dependência de servidores remotos ou bancos locais como PostgreSQL e pgvector.
*   Consultas a APIs de busca web em tempo de execução (o RAG deve ser estritamente baseado nos documentos estáticos fornecidos pelo usuário).
*   Interface gráfica web (Vue, React, Streamlit, etc.) ou APIs HTTP (FastAPI, Flask) - a interação será feita estritamente via terminal/CLI.
*   Execução de pipelines em questões fora do subconjunto alocado ao Renato.
*   OCR avançado de PDFs escaneados que não possuam texto nativo.

### Pontos de Risco (Rabbit Holes a Evitar)
*   **Custos de API**: Fazer centenas de requisições de embeddings de nuvem pode gerar custos elevados. **Solução**: Usar embeddings locais (ex: `sentence-transformers`) para indexar o ChromaDB gratuitamente e sem limite de cota.
*   **Rate Limits da Azure**: Submeter 116 questões rapidamente pode acionar bloqueios de limite de requisições por minuto (RPM) da Azure OpenAI. **Solução**: Implementar um breve delay adaptativo e tentativas automáticas (*backoff*) nas chamadas de inferência.

---

## 5. Amazon PR/FAQ

### Q1: Como as opções e gabaritos estruturados do dataset Parquet serão convertidos e armazenados no SQLite?
**R1**: O dataset `oab_exams.parquet` armazena as escolhas como um dicionário (`choices` contendo textos e labels). No SQLite, manteremos um esquema pragmático de tabelas. O enunciado e as opções em formato de texto estruturado serão inseridos para a visualização, enquanto as notas e respostas do modelo serão salvas em uma tabela de execuções. A simplicidade será nossa prioridade.

### Q2: Como o cálculo do coeficiente de correlação de Spearman funciona para questões de múltipla escolha?
**R2**: Para múltipla escolha, o acerto é binário: `1.0` se a escolha do modelo for idêntica ao `answerKey` (padrão-ouro) e `0.0` se errada. O Spearman será calculado comparando o vetor binário de acertos da máquina (Sem RAG e Com RAG) com o gabarito humano padrão-ouro (que assume acerto $1.0$ para todas as questões válidas do dataset). Para questões discursivas (abertas), a comparação se dará entre a nota decimal dada pelo Juiz (0.0 a 1.0) e as notas parciais estipuladas em `values` no benchmark.

### Q3: O RAG pode piorar as respostas do modelo (inserir ruído)?
**R3**: Sim. Isso é chamado de *RAG-induced noise* (ruído gerado pelo RAG). Se o recuperador trouxer trechos irrelevantes ou de leis não relacionadas devido a termos homônimos, o modelo pode se confundir. É por isso que o modelo Juiz avaliará explicitamente no campo *Chain-of-Thought* se a recuperação de dados de fato ajudou a mitigar alucinações ou se induziu a erro.

---

## 6. Fases de Implementação e Roadmap

### Fase 1: Fundação, SQLite e Banco Vetorial (Must Have)
*   Criação das tabelas no SQLite local (`oab_atividade3.db`).
*   Script de importação do subset alocado de Renato (10 abertas, 106 fechadas) para o SQLite.
*   Estrutura da pasta `/documentos/` e script de parser (extração de texto de arquivos PDFs/texto).
*   Inicialização e população automática do ChromaDB local.

### Fase 2: Pipeline de Inferência (Must Have)
*   Desenvolvimento do buscador por similaridade no ChromaDB (*retriever*) trazendo os $top-k$ fragmentos mais relevantes.
*   Implementação do loop de inferência via Azure OpenAI (`gpt-4o-mini`) rodando em duas rodadas:
    1.  **Rodada 1 (Sem RAG)**: Enviar apenas a pergunta ao modelo.
    2.  **Rodada 2 (Com RAG)**: Enviar a pergunta injetando o contexto recuperado do ChromaDB no prompt de sistema/usuário.
*   Persistência de todas as respostas temporárias geradas no SQLite.

### Fase 3: Meta-Avaliação e Juiz (Must Have)
*   Criação de prompts robustos de avaliação para o Juiz (`gpt-4o-mini`), diferenciando questões discursivas (nota decimal proporcional baseada nos critérios de `values`) de múltipla escolha (certo/errado).
*   Execução do loop do Juiz para avaliar e contrastar os resultados, gravando `Nota_Juiz_Sem_RAG`, `Nota_Juiz_Com_RAG` e `Justificativa_Juiz_CoT` no SQLite.

### Fase 4: Análise Estatística, Gráficos e Dump (Must Have / Should Have)
*   Script para carregar as notas, computar o coeficiente de correlação de Spearman ($\rho$) e demonstrar ganhos e perdas estatísticas pós-RAG.
*   Geração automatizada de gráficos comparativos (ex: distribuição de acertos, comparação de médias de notas) usando `matplotlib`.
*   Script utilitário para gerar o dump `.sql` do SQLite contendo todos os dados finais para submissão no GitHub.
