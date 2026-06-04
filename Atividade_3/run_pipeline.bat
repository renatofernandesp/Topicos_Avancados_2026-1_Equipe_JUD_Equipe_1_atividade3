@echo off
title OAB RAG Evaluator - Servidor Local
color 0A
cls
echo.
echo  +=================================================================+
echo  ^|              OAB RAG EVALUATOR - WEB APP                       ^|
echo  ^|           Iniciando servidor local na porta 5000...            ^|
echo  +=================================================================+
echo.
echo  [INFO] Aguarde, o navegador abrira automaticamente...
echo  [INFO] Caso nao abra, acesse: http://localhost:5000
echo.
echo  Para ENCERRAR o servidor, pressione CTRL+C nesta janela.
echo  ----------------------------------------------------------------
echo.
python run_pipeline.py
echo.
echo  [AVISO] O servidor foi encerrado ou ocorreu um erro.
pause
