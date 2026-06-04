# ADR 001: Uso do SQLite para Banco de Dados Relacional

## Status
Aprovado

## Contexto
Na Atividade 2, a arquitetura original previa o uso do PostgreSQL para armazenar os dados de execução e as avaliações dos modelos. No entanto, em ambientes locais de desenvolvimento e avaliação acadêmica, configurar e manter um servidor PostgreSQL ativo acarreta riscos:
1. Conexão rejeitada por portas ocupadas (ex: porta 5432 ocupada por outra instância).
2. Divergências de permissão de usuário e senha no sistema operacional.
3. Complexidade para gerar e compartilhar o backup de dados (.sql ou .dump) exigido para a entrega do projeto.

## Decisão
Decidimos utilizar o **SQLite** como o banco de dados relacional oficial para a Atividade 3. O banco de dados será persistido em um arquivo local autocontido (`oab_atividade3.db`) na pasta `/Atividade_3`.

## Consequências
*   **Positivas**:
    *   **Zero atrito de instalação**: O SQLite é nativo do Python (módulo `sqlite3`), eliminando a necessidade de instalar drivers ou inicializar serviços externos.
    *   **Portabilidade**: O arquivo `.db` gerado pode ser copiado e inspecionado diretamente no terminal ou em qualquer visualizador de SQLite (como o DBeaver ou o DB Browser for SQLite).
    *   **Facilidade de Entrega**: É trivial gerar um dump SQL legível (`.sql`) usando a linha de comando do SQLite ou scripts em Python para inclusão no repositório GitHub.
*   **Negativas/Riscos**:
    *   **Concorrência Limitada**: O SQLite bloqueia o banco inteiro para escritas simultâneas. Como nosso pipeline de inferência e avaliação rodará de forma sequencial (ou assíncrona controlada por um único processo Python), essa limitação é irrelevante para este caso de uso.
