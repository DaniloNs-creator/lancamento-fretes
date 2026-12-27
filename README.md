# Lançamento de Fretes no SAP

Painel web em Streamlit + robô PyAutoGUI que lança CT-e na transação `ZHBRMM_CTE_MONITOR`.

Quem usa só abre o link, preenche e clica em **Iniciar**. Não baixa nada.
O robô roda em um único computador, onde o SAP fica aberto.

    navegador -> Streamlit Cloud -> issues de um repositório privado <- robô no computador do SAP

## Preparar (uma vez)
1. No GitHub, crie um *fine-grained token* com acesso só ao repositório privado da fila e
   permissão **Issues: Read and write**.
2. No Streamlit Cloud, em *Settings > Secrets*:

       fila_repo = "usuario/repositorio-privado"
       fila_token = "..."

   Opcional: `senha = "..."` para exigir senha. Sem ela, quem tiver o link consegue lançar.
3. No computador do SAP, com Python instalado, copie esta pasta, abra `robo.bat` e cole o token.
   Ele fica no Gerenciador de Credenciais do Windows. Para trocar: `robo.bat --token`.

## No dia a dia
Deixe `robo.bat` aberto, o SAP logado, maximizado e a tela desbloqueada. O robô busca a versão
nova deste repositório sempre que é aberto. Para interromper na hora, leve o mouse ao canto
superior esquerdo. Comece pelo **modo teste** e depois rode com **Máximo de CT-e = 1**.

Sem o site: `iniciar.bat` abre o mesmo painel direto no computador do SAP.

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

Para ver o site com tudo simulado: `streamlit run tests/demo_nuvem.py`.
