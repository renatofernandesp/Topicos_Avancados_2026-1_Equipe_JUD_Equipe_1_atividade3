# Especificação Técnica 001: OAB RAG Evaluator

## 1. Executive Summary
Esta especificação detalha a arquitetura do **OAB RAG Evaluator**, uma aplicação modular local em Python desenvolvida para a Atividade 3. Ela permite automatizar o ciclo completo de:
1. Importação de conjuntos de dados em formato Parquet (`Dataset/`) para um banco SQLite local.
2. Ingestão e indexação vetorial de PDFs jurídicos atualizados em um banco ChromaDB.
3. Inferência de respostas para exames da OAB (1ª e 2ª fase) usando a API do Azure OpenAI em duas rodadas: Sem RAG e Com RAG.
4. Avaliação automatizada por *LLM-as-a-Judge* com justificação por *Chain-of-Thought* (CoT).
5. Análise estatística de ganho real de desempenho com coeficiente de Spearman e exportação do dump relacional SQL.

---

## 2. PRD Compliance Checklist
Confirmamos que as seguintes regras imutáveis da Constituição do PRD são estritamente observadas nesta especificação:
-   **Zero Mocked**: Nenhuma resposta, gabarito ou nota será simulada ou "mockada". Todas as chamadas para responder e julgar consultarão os endpoints oficiais da Azure OpenAI.
-   **FOSS & Lock-in**: Uso de bibliotecas de código aberto e gratuitas (`chromadb`, `sentence-transformers`, `sqlite3`, `scipy`, `matplotlib`) para eliminar custos adicionais e problemas de licenciamento.
-   **Orphan Prevention**: Todos os arquivos novos (`config.py`, `database.py`, `rag_engine.py`, `pipeline.py`, `analytics.py`) são integrados nativamente e orquestrados pela interface de linha de comando CLI central do `main.py`.

---

## 3. C4 Architecture

### Level 1: System Context (Contexto do Sistema)
O diagrama abaixo descreve os atores e sistemas externos que interagem com a aplicação:

```mermaid
graph TD
    User([Renato / Estudante]) -->|Executa comandos no terminal| CLI[OAB RAG Evaluator CLI]
    CLI -->|Lê datasets e PDFs| LocalFS[(Sistema de Arquivos Local)]
    CLI -->|Gera logs, gráficos e dump SQL| LocalFS
    CLI -->|Chamadas de inferência e julgamento| AzureOpenAI[Azure OpenAI Service]
```

### Level 2: Container (Containers e Componentes da Aplicação)
O diagrama abaixo detalha a organização interna dos módulos em Python, bem como a persistência local em arquivos:

```mermaid
graph TB
    subgraph OAB RAG Evaluator
        CLI[main.py CLI Interface] -->|Chama funções| Pipeline[pipeline.py Orquestrador]
        Pipeline -->|Valida credenciais| Config[config.py Configurações]
        Pipeline -->|Insere e lê registros| DB[database.py SQLite DB Wrapper]
        Pipeline -->|Consulta contexto vetorial| RAGEngine[rag_engine.py ChromaDB Engine]
        Pipeline -->|Chama APIs de Chat| AzureClient[Azure OpenAI Client]
        Pipeline -->|Calcula métricas e plota| Analytics[analytics.py Gerador de Gráficos]
    end
    Config -->|Carrega chave/endpoints| LocalEnv[.env File]
    DB -->|Lê/Grava no arquivo| SQLite[(oab_atividade3.db)]
    RAGEngine -->|Lê PDFs da pasta| DocsDir[Atividade_3/documentos/]
    RAGEngine -->|Grava e consulta vetores| Chroma[(ChromaDB Store)]
    AzureClient -->|Requisições HTTPS| AzureOpenAIService[Azure OpenAI Cloud Service]
```

---

## 4. Threat Modeling & Security (Modelagem de Ameaças)
*   **Armazenamento de Chaves**: A chave `AZURE_OPENAI_KEY` será mantida estritamente no arquivo `/Atividade_3/.env` (o qual deve ser adicionado ao `.gitignore` para evitar vazamento em repositórios públicos do GitHub).
*   **Limites de Chamadas (RPM/TPM)**: A API do Azure OpenAI possui limites rígidos. O pipeline usará delays de espaçamento (`time.sleep`) e lógica de retentativa adaptativa com `tenacity` para mitigar ataques de negação de serviço indiretos ou estouro de cota.
*   **Sanitização de Entradas**: Toda inserção no SQLite utilizará consultas parametrizadas com placeholders `?` para garantir imunidade absoluta contra SQL Injection.

---

## 5. File Boundary & Contract (Limites e Contratos de Arquivos)

| Arquivo | Responsabilidade Técnica | Entradas Principais | Saídas/Efeitos Principais |
|---|---|---|---|
| `/Atividade_3/config.py` | Configuração central e conexões. | Variáveis de ambiente (`.env`). | Instância do cliente `AzureOpenAI` e deployment strings. |
| `/Atividade_3/database.py` | Camada de dados relacional. | Parquets de entrada (`oab_exams.parquet`, `oab-bench.parquet`). | Persistência das tabelas no SQLite e exportação do arquivo `.sql`. |
| `/Atividade_3/rag_engine.py` | Banco vetorial e motor de busca. | Arquivos PDF/Texto em `/documentos`. | Criação da coleção no ChromaDB e retorno de fragmentos relevantes. |
| `/Atividade_3/pipeline.py` | Orquestração de inferência e meta-avaliação. | Questões da OAB (SQLite). | Geração e gravação das notas de respostas com/sem RAG no SQLite. |
| `/Atividade_3/analytics.py` | Estatística e visualização de evolução fática. | Registros de notas (SQLite). | Coeficiente Spearman impresso no console e arquivo `comparativo_rag.png`. |
| `/Atividade_3/main.py` | Ponto de entrada CLI principal. | Argumentos de terminal (sys.argv). | Execução coordenada das fases do projeto. |

---

## 6. Actionable Execution Plan (Plano de Ação)

*   **Fase 1: Preparação do Ambiente e Ingestão de Dados (Dia 1)**:
    *   Criar o arquivo `config.py` carregando o `.env`.
    *   Criar o arquivo `database.py` com o esquema SQLite das tabelas `questoes`, `respostas` e `analises`.
    *   Importar o subset alocado de Renato (10 discursivas e 106 fechadas) para o SQLite.
*   **Fase 2: Arquitetura RAG Local (Dia 2)**:
    *   Desenvolver `rag_engine.py` usando `pypdf` para extrair texto de PDFs e `sentence-transformers` com `chromadb` para a base de conhecimento vetorial local.
*   **Fase 3: Loop de Inferência e Meta-Avaliação (Dias 3 e 4)**:
    *   Desenvolver `pipeline.py` para rodar os loops de respostas (Sem RAG e Com RAG).
    *   Implementar a rotina de meta-avaliação (Juiz) gravando notas e Chain-of-Thought (CoT) no banco.
*   **Fase 4: Análise de Correlação e Entregáveis (Dia 5)**:
    *   Desenvolver `analytics.py` para calcular Spearman e plotar gráficos.
    *   Criar o comando de exportação do dump SQLite para `.sql` em `database.py`.

---

## 7. Integration Map (Mapa de Integração) ⚡

Abaixo está o mapeamento detalhado de como os novos componentes são integrados e invocados pelo orchestrator CLI central (`main.py`):

| Novo Componente | Arquivo | Chamado Por (Ponto de Integração) | Condição de Disparo / Trigger | Teste de Verificação Associado |
|---|---|---|---|---|
| `init_database()` | `database.py` | `main.py` na inicialização | CLI comando `--setup` | `test_db_initialization` |
| `import_renato_subset()` | `database.py` | `main.py` após inicialização | CLI comando `--setup` | `test_parquet_import` |
| `ingest_documents()` | `rag_engine.py` | `main.py` na preparação do RAG | CLI comando `--ingest` | `test_chromadb_population` |
| `retrieve_context()` | `rag_engine.py` | `pipeline.py:execute_evaluation_loop()` | Se modalidade for "Com RAG" | `test_context_retrieval` |
| `execute_inference()` | `pipeline.py` | `main.py` no processamento central | CLI comando `--run-eval` | `test_inference_execution` |
| `execute_judge_evaluation()` | `pipeline.py` | `main.py` na meta-avaliação | CLI comando `--run-eval` | `test_judge_evaluation` |
| `run_statistical_analysis()` | `analytics.py` | `main.py` na geração de relatórios | CLI comando `--stats` | `test_spearman_calculation` |
| `export_database_dump()` | `database.py` | `main.py` no fechamento | CLI comando `--export-dump` | `test_sql_dump_generation` |

---

## 8. Full-Stack Wiring Checklist (Filtro de Pré-Aprovação)

- [x] Cada método público novo possui uma entrada mapeada no Mapa de Integração.
- [x] Todos os pontos de integração apontam para componentes executados em produção por `main.py`.
- [x] O Roadmap inclui tarefas claras de modificação e fiação de `main.py`.
- [x] Não há parâmetros com valores `None`/vazios por padrão que desativem funções críticas em silêncio.
- [x] Especificamos testes de integração que validam todo o ciclo de ponta a ponta (de SQLite/ChromaDB até Spearman).

---

## 9. Architecture Decision Records (ADRs Relacionadas)
*   [ADR 001: Uso do SQLite para Banco de Dados Relacional](../adr/001-use-sqlite-for-relational-db.md)
*   [ADR 002: Uso do ChromaDB com Embeddings locais Sentence-Transformers](../adr/002-use-chromadb-with-local-sentence-transformers.md)
