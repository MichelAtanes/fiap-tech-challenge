Plano de Testes — scripts e verificações
Unit tests (pytest)

test_clean_qtd.py:

verificar clean_qtd com inputs: "4.410.990.450", "4410990450", "4,410,990.450", "".

test_feature_engineering.py:

gerar DataFrame sintético e validar saída de feature_engineering (shape e colunas esperadas).

`test_predict_local