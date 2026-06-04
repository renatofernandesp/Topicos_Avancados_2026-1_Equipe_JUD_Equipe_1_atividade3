import os
import unittest
import sqlite3
import json
from database import init_database, import_renato_subset, clean_for_json
from rag_engine import split_text
from analytics import load_results, run_statistical_analysis

class TestOABEvaluator(unittest.TestCase):
    def setUp(self):
        self.test_db = "test_oab_eval.db"
        self.test_db_path = os.path.join(os.path.dirname(__file__), self.test_db)
        # Limpa qualquer resquício anterior
        if os.path.exists(self.test_db_path):
            os.remove(self.test_db_path)

    def tearDown(self):
        # Limpa arquivo temporário
        if os.path.exists(self.test_db_path):
            os.remove(self.test_db_path)

    def test_database_initialization(self):
        """Valida a criação do banco SQLite e suas tabelas."""
        init_database(self.test_db_path)
        self.assertTrue(os.path.exists(self.test_db_path))

        conn = sqlite3.connect(self.test_db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = [t[0] for t in cursor.fetchall()]
        conn.close()

        self.assertIn("questoes", tables)
        self.assertIn("respostas_comparativo", tables)
        self.assertIn("legislacoes", tables)

    def test_text_splitting_overlap(self):
        """Valida que o fatiador de texto mantém limites corretos e sobreposição."""
        text = "Parágrafo muito longo com informações de teste. " * 30
        chunks = split_text(text, chunk_size=300, chunk_overlap=50)
        self.assertTrue(len(chunks) > 1)
        for chunk in chunks:
            self.assertTrue(len(chunk) <= 350) # limite com tolerância

    def test_clean_for_json(self):
        """Valida o utilitário de conversão de tipos NumPy para JSON."""
        import numpy as np
        data = {
            "int_val": np.int64(42),
            "float_val": np.float32(3.14),
            "arr_val": np.array([1, 2, 3])
        }
        cleaned = clean_for_json(data)
        self.assertEqual(cleaned["int_val"], 42)
        self.assertAlmostEqual(cleaned["float_val"], 3.14, places=2)
        self.assertEqual(cleaned["arr_val"], [1, 2, 3])
        
        # Garante que serializa sem erros
        json_str = json.dumps(cleaned)
        self.assertTrue(isinstance(json_str, str))

    def test_analytics_and_spearman(self):
        """Valida que o script de estatísticas calcula coeficientes sem crashar."""
        init_database(self.test_db_path)
        
        # Insere dados de mock no SQLite de teste
        conn = sqlite3.connect(self.test_db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
        INSERT INTO questoes (question_id, category, statement, turns_json, values_json, choices_json, answer_key, tipo, system_prompt, candidato)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, ("test_q1", "CIVIL", "Statement 1", None, None, '{"text":["A","B"],"label":["A","B"]}', "A", "multipla_escolha", "Prompt", "Renato"))
        
        cursor.execute("""
        INSERT INTO questoes (question_id, category, statement, turns_json, values_json, choices_json, answer_key, tipo, system_prompt, candidato)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, ("test_q2", "CIVIL", "Statement 2", '["Sub1"]', '[1.25]', None, None, "aberta", "Prompt", "Renato"))

        cursor.execute("""
        INSERT INTO respostas_comparativo (question_id, resposta_sem_rag, resposta_com_rag, nota_sem_rag, justificativa_sem_rag, nota_com_rag, justificativa_com_rag)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """, ("test_q1", "Resp Sem", "Resp Com", 0.0, "CoT", 1.0, "CoT"))

        cursor.execute("""
        INSERT INTO respostas_comparativo (question_id, resposta_sem_rag, resposta_com_rag, nota_sem_rag, justificativa_sem_rag, nota_com_rag, justificativa_com_rag)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """, ("test_q2", "Resp Sem", "Resp Com", 0.5, "CoT", 1.25, "CoT"))

        conn.commit()
        conn.close()

        # Roda o carregador de resultados
        results = load_results(self.test_db_path)
        self.assertEqual(len(results), 2)

        # Roda o calculador de Spearman e plotting
        test_plot = os.path.join(os.path.dirname(__file__), "test_comparativo.png")
        if os.path.exists(test_plot):
            os.remove(test_plot)

        run_statistical_analysis(db_path=self.test_db_path, plot_path=test_plot)
        self.assertTrue(os.path.exists(test_plot))
        os.remove(test_plot)

    def test_reset_results(self):
        """Valida que a limpeza de resultados funciona corretamente."""
        init_database(self.test_db_path)
        conn = sqlite3.connect(self.test_db_path)
        cursor = conn.cursor()
        
        # Insere questões de dois candidatos
        cursor.execute("""
        INSERT INTO questoes (question_id, category, statement, turns_json, values_json, choices_json, answer_key, tipo, system_prompt, candidato)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, ("q_poliana", "CIVIL", "Statement Poliana", None, None, None, "A", "multipla_escolha", "Prompt", "Poliana"))
        
        cursor.execute("""
        INSERT INTO questoes (question_id, category, statement, turns_json, values_json, choices_json, answer_key, tipo, system_prompt, candidato)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, ("q_thomas", "CIVIL", "Statement Thomas", None, None, None, "A", "multipla_escolha", "Prompt", "Thomas"))
        
        # Insere avaliações
        cursor.execute("""
        INSERT INTO respostas_comparativo (question_id, resposta_sem_rag, resposta_com_rag, nota_sem_rag, nota_com_rag, status_execucao, modelo_usado)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """, ("q_poliana", "Resp Sem", "Resp Com", 1.0, 1.0, "Concluido", "GPT-4"))
        
        cursor.execute("""
        INSERT INTO respostas_comparativo (question_id, resposta_sem_rag, resposta_com_rag, nota_sem_rag, nota_com_rag, status_execucao, modelo_usado)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """, ("q_thomas", "Resp Sem", "Resp Com", 1.0, 1.0, "Concluido", "GPT-4"))
        
        conn.commit()
        conn.close()
        
        from database import reset_results
        
        # Reseta apenas o Thomas
        reset_results(candidato="Thomas", db_path=self.test_db_path)
        
        conn = sqlite3.connect(self.test_db_path)
        cursor = conn.cursor()
        
        cursor.execute("SELECT status_execucao, modelo_usado FROM respostas_comparativo WHERE question_id='q_thomas'")
        thomas_row = cursor.fetchone()
        self.assertEqual(thomas_row[0], "Pendente")
        self.assertIsNone(thomas_row[1])
        
        cursor.execute("SELECT status_execucao, modelo_usado FROM respostas_comparativo WHERE question_id='q_poliana'")
        poliana_row = cursor.fetchone()
        self.assertEqual(poliana_row[0], "Concluido")
        self.assertEqual(poliana_row[1], "GPT-4")
        
        # Reseta todos
        reset_results(candidato=None, db_path=self.test_db_path)
        cursor.execute("SELECT status_execucao, modelo_usado FROM respostas_comparativo WHERE question_id='q_poliana'")
        poliana_row2 = cursor.fetchone()
        self.assertEqual(poliana_row2[0], "Pendente")
        self.assertIsNone(poliana_row2[1])
        
        conn.close()

if __name__ == "__main__":
    unittest.main()
