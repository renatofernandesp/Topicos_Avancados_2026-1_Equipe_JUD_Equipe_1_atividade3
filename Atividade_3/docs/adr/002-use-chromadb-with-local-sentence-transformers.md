# ADR 002: Uso do ChromaDB com Embeddings locais Sentence-Transformers

## Status
Aprovado

## Contexto
O pipeline de RAG (Passo 2 da atividade) exige uma base vetorial local e um modelo de embeddings para converter os fragmentos de texto dos documentos jurídicos em vetores.
1. O uso de APIs baseadas na nuvem para embeddings (como Azure OpenAI `text-embedding-3-small`) introduz custos recorrentes de API por volume de tokens, necessita de conexão constante com a internet para indexação e consome cota de requisições por minuto (RPM), concorrendo com as requisições de geração do Chat.
2. A instalação de banco vetoriais robustos como o pgvector exige extensões complexas no PostgreSQL que nem sempre são compatíveis nativamente em máquinas Windows sem compilação prévia.

## Decisão
Decidimos utilizar o **ChromaDB** como base vetorial local operando em arquivos locais e a biblioteca Python **Sentence-Transformers** (com o modelo leve de alta performance `all-MiniLM-L6-v2`) rodando localmente na CPU/GPU do host para a geração dos embeddings vetoriais.

## Consequências
*   **Positivas**:
    *   **Gratuidade Total**: Zero custos de API para a fase de ingestão de documentos jurídicos.
    *   **Independência de Rede**: A indexação e a busca por similaridade são executadas de forma 100% offline e instantânea.
    *   **Instalação Simples**: Tanto o `chromadb` quanto o `sentence-transformers` são bibliotecas Python instaláveis diretamente via `pip` e gerenciadas no código.
    *   **Compatibilidade Nativa**: ChromaDB roda perfeitamente no ecossistema Python local em Windows.
*   **Negativas/Riscos**:
    *   **Tamanho das dependências**: A instalação do `sentence-transformers` e `torch` (necessário para rodar o modelo) pode ocupar cerca de 1GB a 2GB de espaço em disco no ambiente virtual (`venv`). O host do usuário possui capacidade de armazenamento de sobra para essa finalidade.
