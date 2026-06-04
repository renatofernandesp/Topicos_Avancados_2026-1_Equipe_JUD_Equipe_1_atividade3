import os
import sys
import argparse
from database import init_database, import_renato_subset, export_database_dump
from rag_engine import ingest_documents
from pipeline import execute_inference_loop, execute_judge_evaluation
from analytics import run_statistical_analysis

def print_banner():
    banner = """
  ╔═════════════════════════════════════════════════════════════════╗
  ║                 OAB RAG EVALUATOR - ATIVIDADE 3                 ║
  ║         Avaliação de Recuperação Avançada & Temporalidade       ║
  ║                   Desenvolvido para: RENATO                     ║
  ╚═════════════════════════════════════════════════════════════════╝
    """
    print(banner)

def main():
    print_banner()

    parser = argparse.ArgumentParser(
        description="OAB RAG Evaluator CLI - Ferramenta de testes de temporalidade e impacto RAG para o exame da OAB."
    )
    
    parser.add_argument(
        "--setup",
        action="store_true",
        help="Inicializa o banco de dados SQLite e importa o subset alocado ao Renato (116 questões)."
    )
    parser.add_argument(
        "--ingest",
        action="store_true",
        help="Varre a pasta /documentos/ e ingere os PDFs/TXTs no ChromaDB local."
    )
    parser.add_argument(
        "--run-eval",
        action="store_true",
        help="Executa a inferência das respostas (com/sem RAG) e a avaliação do Juiz usando Azure OpenAI."
    )
    parser.add_argument(
        "--stats",
        action="store_true",
        help="Calcula coeficientes de correlação de Spearman e plota os gráficos comparativos."
    )
    parser.add_argument(
        "--export-dump",
        action="store_true",
        help="Gera o backup/dump SQL do banco de dados SQLite."
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Limita o número de questões processadas (utilitário útil para testes e depuração rápida)."
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="Executa sequencialmente todas as etapas do pipeline (Setup -> Ingest -> Eval -> Stats -> Export)."
    )

    args = parser.parse_args()

    # Se nenhum argumento for fornecido, imprime o help
    if len(sys.argv) == 1:
        parser.print_help()
        sys.exit(0)

    # Execução das opções individuais ou sequencial (--all)
    if args.all or args.setup:
        print("\n>>> Fase 1: Inicializando SQLite e Importando Datasets...")
        init_database()
        import_renato_subset()

    if args.all or args.ingest:
        print("\n>>> Fase 2: Indexando Documentos no ChromaDB...")
        ingest_documents()

    if args.all or args.run_eval:
        print("\n>>> Fase 3: Iniciando loops de inferência com Azure OpenAI...")
        # Executa inferências de respostas
        execute_inference_loop(limit_questions=args.limit)
        # Executa meta-avaliações do Juiz
        execute_judge_evaluation(limit_questions=args.limit)

    if args.all or args.stats:
        print("\n>>> Fase 4: Rodando análises estatísticas e plotting...")
        run_statistical_analysis()

    if args.all or args.export_dump:
        print("\n>>> Fase 5: Exportando dump do SQLite...")
        export_database_dump()

    print("\n[CLI] Processamento finalizado.")

if __name__ == "__main__":
    main()
