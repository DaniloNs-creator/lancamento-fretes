# Lançamento de Fretes no SAP

Painel Streamlit + robô PyAutoGUI que lança CT-e na transação `ZHBRMM_CTE_MONITOR`.

## Usar
1. No computador onde o SAP abre, com Python instalado, dê dois cliques em `iniciar.bat`.
2. Cadastre as transportadoras: BR ou CNPJ, pedido e item.
3. Deixe o SAP logado, clique em **Iniciar** e traga a janela do SAP maximizada para a frente.
4. Não use mouse nem teclado. Para interromper na hora, leve o mouse ao canto superior esquerdo.

Comece pelo **modo teste** e depois rode com **Máximo de CT-e = 1**.

## Requisitos de tela
1920x1080, escala do Windows em 100%, SAP em português, com o tema e as colunas do vídeo.
Se algo mudar, o robô para com "não encontrei…" e guarda a tela em `dados/execucoes`.

## O que ele faz
- Exclui os verdes (`@08@`), ordena do maior para o menor e desce a barra até o último CT-e.
- Só abre bolinha vermelha.
- CT-e com 1 linha de pedido: preenche e clica em Continuar.
- CT-e com 2 linhas ou mais, ou já com outro pedido: não mexe, marca "Corrigir manual" e segue.
- Confere número, chave, pedido e item antes de clicar em Continuar.
- Tenta cada CT-e uma vez. Só marca "Lançado" com as 5 etapas verdes.

## Testes
`python -m pytest tests` (precisa de `tests/quadros`, telas reais que não vão para o Git).
