# Registro de Decisões de Design (Decision Log) - Atividade 3

Este documento registra as decisões críticas tomadas durante a fase de planejamento e brainstorming do projeto OAB RAG Evaluator.

---

## 1. Provedor de API de Linguagem (LLM)
*   **Decisão**: Utilizar a API do **Azure OpenAI** (deployment `gpt-4o-mini`).
*   **Alternativas Consideradas**: OpenAI API padrão, Anthropic Claude API, Modelos locais via Ollama (Llama 3).
*   **Motivo da Escolha**: O usuário possui credenciais corporativas/acadêmicas ativas e estáveis na Azure OpenAI com acesso ao `gpt-4o-mini`, o qual oferece custos baixíssimos, alto limite de taxa (RPM) e latência reduzida.

---

## 2. Banco de Dados Relacional
*   **Decisão**: Utilizar **SQLite** local (`oab_atividade3.db`).
*   **Alternativas Consideradas**: PostgreSQL tradicional.
*   **Motivo da Escolha**: Evita complexidades operacionais de instalação, configuração de usuários/senhas e problemas de concorrência de portas no Windows local do usuário. Simplifica drasticamente a geração do arquivo de dump `.sql` exigido para a entrega acadêmica.

---

## 3. Banco de Dados Vetorial
*   **Decisão**: Utilizar **ChromaDB** local.
*   **Alternativas Consideradas**: pgvector acoplado ao PostgreSQL, FAISS.
*   **Motivo da Escolha**: O ChromaDB é extremamente leve, autocontido, opera em arquivo local, integra de forma nativa com Python e é amplamente documentado para pipelines de RAG local.

---

## 4. Geração de Vetores (Embeddings)
*   **Decisão**: Utilizar embeddings locais via biblioteca Python **Sentence-Transformers** (modelo `all-MiniLM-L6-v2`).
*   **Alternativas Consideradas**: API Azure OpenAI Embeddings.
*   **Motivo da Escolha**: Indexar centenas de fragmentos em APIs de nuvem pode gerar custos de tokens e atingir limites de rate limiting. Os embeddings locais rodam na máquina local de forma 100% gratuita, instantânea e offline.

---

## 5. Estilo Arquitetural
*   **Decisão**: **Aplicação Modular CLI** (Abordagem A).
*   **Alternativas Consideradas**: Script monolítico único (`pipeline_oab.py`).
*   **Motivo da Escolha**: A abordagem modular (dividida em arquivos `config.py`, `database.py`, `rag_engine.py`, `pipeline.py`, `analytics.py` e `main.py`) garante separação clara de responsabilidades, facilita o isolamento de bugs, simplifica os testes unitários e reflete alto rigor de engenharia de software no repositório final.
