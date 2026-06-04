import os
import json
import sqlite3
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from scipy.stats import spearmanr
from database import get_connection, DB_PATH

DOCS_DIR = os.path.join(os.path.dirname(__file__), "docs")
PLOT_PATH = os.path.join(DOCS_DIR, "comparativo_rag.png")

def load_results(db_path=DB_PATH):
    """Carrega as notas e os pesos de todas as questões do SQLite."""
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    cursor.execute("""
    SELECT q.question_id, q.tipo, q.category, q.values_json,
           r.nota_sem_rag, r.nota_com_rag
    FROM questoes q
    JOIN respostas_comparativo r ON q.question_id = r.question_id
    """)
    rows = cursor.fetchall()
    conn.close()

    results = []
    for row in rows:
        q_id, tipo, category, values_json, nota_sem, nota_com = row
        
        # Determina o peso máximo (padrão-ouro) da questão
        if tipo == 'multipla_escolha':
            max_score = 1.0
        else:
            values = json.loads(values_json) if values_json else []
            max_score = float(sum(values)) if values else 1.25

        results.append({
            "question_id": q_id,
            "tipo": tipo,
            "category": category,
            "max_score": max_score,
            "nota_sem_rag": float(nota_sem) if nota_sem is not None else 0.0,
            "nota_com_rag": float(nota_com) if nota_com is not None else 0.0
        })

    return results

def run_statistical_analysis(db_path=DB_PATH, plot_path=PLOT_PATH):
    """Calcula estatísticas de desempenho, correlação de Spearman e gera gráficos."""
    results = load_results(db_path)
    if not results:
        print("[Analytics] Erro: Nenhum dado de resultado encontrado para análise.")
        return

    # Separa por tipo de questão
    abertas = [r for r in results if r['tipo'] == 'aberta']
    fechadas = [r for r in results if r['tipo'] == 'multipla_escolha']

    print("\n==================================================")
    print("        RELATÓRIO ESTATÍSTICO DE EVOLUÇÃO (RAG)   ")
    print("==================================================")

    # 1. Estatísticas Gerais das Questões Fechadas (Múltipla Escolha)
    if fechadas:
        acertos_sem = sum(1 for r in fechadas if r['nota_sem_rag'] == 1.0)
        acertos_com = sum(1 for r in fechadas if r['nota_com_rag'] == 1.0)
        taxa_sem = (acertos_sem / len(fechadas)) * 100
        taxa_com = (acertos_com / len(fechadas)) * 100
        ganho = taxa_com - taxa_sem
        print(f"\n[Múltipla Escolha - 1ª Fase] ({len(fechadas)} questões):")
        print(f"  - Acertos SEM RAG: {acertos_sem} ({taxa_sem:.2f}%)")
        print(f"  - Acertos COM RAG: {acertos_com} ({taxa_com:.2f}%)")
        print(f"  - Ganho Absoluto de Desempenho: {ganho:+.2f}%")

    # 2. Estatísticas Gerais das Questões Abertas (Discursivas)
    if abertas:
        soma_max = sum(r['max_score'] for r in abertas)
        soma_sem = sum(r['nota_sem_rag'] for r in abertas)
        soma_com = sum(r['nota_com_rag'] for r in abertas)
        aprov_sem = (soma_sem / soma_max) * 100
        aprov_com = (soma_com / soma_max) * 100
        ganho_abertas = aprov_com - aprov_sem
        print(f"\n[Discursivas - 2ª Fase] ({len(abertas)} questões - Máximo Total: {soma_max:.2f}):")
        print(f"  - Pontuação SEM RAG: {soma_sem:.2f} ({aprov_sem:.2f}%)")
        print(f"  - Pontuação COM RAG: {soma_com:.2f} ({aprov_com:.2f}%)")
        print(f"  - Ganho Absoluto de Aproveitamento: {ganho_abertas:+.2f}%")

    # 3. Análise de Correlação de Spearman (ρ)
    # Para evitar NaNs de vetores constantes, calculamos a correlação unificada
    # de pontuação proporcional (nota obtida / nota máxima) com e sem RAG.
    y_sem = np.array([r['nota_sem_rag'] / r['max_score'] for r in results])
    y_com = np.array([r['nota_com_rag'] / r['max_score'] for r in results])
    x_gold = np.array([r['max_score'] for r in results])

    # Correlação entre o gabarito padrão-ouro (pesos das questões) e as notas obtidas
    rho_sem, p_sem = spearmanr(x_gold, y_sem)
    rho_com, p_com = spearmanr(x_gold, y_com)

    print("\n[Coeficientes de Correlação de Spearman (rho)]:")
    print("  (Correlação entre o Peso da Questão e a Taxa de Acerto Proporcional)")
    print(f"  - Coeficiente SEM RAG (rho): {rho_sem:.4f} (p-value: {p_sem:.4e})")
    print(f"  - Coeficiente COM RAG (rho): {rho_com:.4f} (p-value: {p_com:.4e})")
    
    if not np.isnan(rho_com) and not np.isnan(rho_sem):
        dif_rho = rho_com - rho_sem
        print(f"  - Evolução da Correlação: {dif_rho:+.4f}")
    else:
        print("  - Nota: Variabilidade de pontuação insuficiente para calcular rho diretamente nos subsets individuais.")

    # 4. Análise por Categorias/Matérias
    categories = {}
    for r in results:
        cat = r['category']
        if cat not in categories:
            categories[cat] = {"count": 0, "sem": 0.0, "com": 0.0, "max": 0.0}
        categories[cat]["count"] += 1
        categories[cat]["sem"] += r['nota_sem_rag']
        categories[cat]["com"] += r['nota_com_rag']
        categories[cat]["max"] += r['max_score']

    print("\n[Desempenho por Categoria/Matéria]:")
    print(f"{'Matéria':<25} | {'Questões':<8} | {'Média Sem RAG (%)':<18} | {'Média Com RAG (%)':<18}")
    print("-" * 75)
    for cat, val in categories.items():
        media_sem = (val["sem"] / val["max"]) * 100
        media_com = (val["com"] / val["max"]) * 100
        print(f"{cat:<25} | {val['count']:<8} | {media_sem:>16.2f}% | {media_com:>16.2f}%")

    # 5. Geração de Gráficos e Visualização de Evolução
    print("\n[Visualização] Plotando gráficos de evolução comparativos...")
    os.makedirs(os.path.dirname(plot_path), exist_ok=True)
    
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6))

    # Gráfico 1: Comparação de Acertos Múltipla Escolha
    if fechadas:
        categories_fechadas = {}
        for r in fechadas:
            cat = r['category']
            if cat not in categories_fechadas:
                categories_fechadas[cat] = {"sem": 0, "com": 0, "total": 0}
            categories_fechadas[cat]["total"] += 1
            if r['nota_sem_rag'] == 1.0:
                categories_fechadas[cat]["sem"] += 1
            if r['nota_com_rag'] == 1.0:
                categories_fechadas[cat]["com"] += 1

        labels = list(categories_fechadas.keys())
        sem_vals = [ (v["sem"]/v["total"])*100 for v in categories_fechadas.values() ]
        com_vals = [ (v["com"]/v["total"])*100 for v in categories_fechadas.values() ]

        x = np.arange(len(labels))
        width = 0.35

        ax1.bar(x - width/2, sem_vals, width, label='Sem RAG', color='#e74c3c')
        ax1.bar(x + width/2, com_vals, width, label='Com RAG', color='#2ecc71')
        ax1.set_ylabel('Taxa de Acerto (%)')
        ax1.set_title('Múltipla Escolha - Aproveitamento por Matéria')
        ax1.set_xticks(x)
        ax1.set_xticklabels(labels, rotation=45, ha="right")
        ax1.legend()
        ax1.grid(axis='y', linestyle='--', alpha=0.7)

    # Gráfico 2: Comparação de Aproveitamento Abertas (Discursivas)
    if abertas:
        labels_abertas = [r['question_id'].replace('39_direito_', '')[:25] for r in abertas]
        sem_abertas = [r['nota_sem_rag'] for r in abertas]
        com_abertas = [r['nota_com_rag'] for r in abertas]

        x_ab = np.arange(len(labels_abertas))
        width_ab = 0.35

        ax2.bar(x_ab - width_ab/2, sem_abertas, width_ab, label='Sem RAG', color='#e74c3c')
        ax2.bar(x_ab + width_ab/2, com_abertas, width_ab, label='Com RAG', color='#2ecc71')
        ax2.set_ylabel('Nota Atribuída pelo Juiz')
        ax2.set_title('Questões Discursivas - Comparativo de Nota Individual')
        ax2.set_xticks(x_ab)
        ax2.set_xticklabels(labels_abertas, rotation=45, ha="right")
        ax2.legend()
        ax2.grid(axis='y', linestyle='--', alpha=0.7)

    plt.tight_layout()
    plt.savefig(plot_path, dpi=300)
    plt.close()
    print(f"[Visualização] Gráfico comparativo salvo com sucesso em: {plot_path}")
    print("==================================================\n")

if __name__ == "__main__":
    # Teste rápido de analytics
    run_statistical_analysis()
