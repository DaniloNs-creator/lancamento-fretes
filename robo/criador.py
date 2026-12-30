"""Criação do pedido de frete na transação ME21N, antes do lançamento do CT-e.

Fluxo confirmado com o usuário (SAP PTB2, 1920x1080, maximizado, escala 100%):

  ME21N > tipo FO > Org.compras BR01 / Grp.compradores BR4 / Empresa HBR >
  Fornecedor pelo Match Code (procura pelo CNPJ em "Nº ID fiscal 1") >
  Dados adicionais (Iníc./Fim da validade) >
  item: categoria contábil 2, Material 720.00.275, Qtd. = nº de CT-e, Preço líq. = valor total >
  Centro (planta) BR10 >
  ClassCont.: Conta do Razão 33101001, Centro de custo 102300 >
  Fatura: Cód.imposto (IVA) F4 >
  Fornecimento: tira o flag "EM" (entrada de mercadorias) >
  Preço líquido de novo > Gravar > lê o nº do pedido criado.

Mudam por transportadora apenas CNPJ, quantidade de CT-e e valor total; as datas
de validade vêm por execução; o resto é constante.

Entre cada passo (digitação, Tab, Enter, clique de preenchimento) o robô espera
alguns segundos (PAUSA), para o SAP terminar de carregar a tela e mostrar os
campos antes do próximo passo. Cada passo também salva uma foto (evento "foto"),
para afinar as posições no primeiro teste no SAP real.
"""
from . import visao
from .lancador import Interrompido, TelaInesperada

TRANSACAO = "ME21N"
TIPO_PEDIDO = "FO"            # FO Pedido quadro
ORG_COMPRAS = "BR01"
GRP_COMPRADORES = "BR4"
EMPRESA = "HBR"
CATEGORIA_CC = "2"           # classificação contábil = Centro de custo
MATERIAL = "720.00.275"
CENTRO = "BR10"              # Centro (planta) do item
CONTA_RAZAO = "33101001"
CENTRO_CUSTO = "102300"
IVA = "F4"                   # Cód.imposto na aba Fatura
PAUSA = 2.0                  # espera, em segundos, após cada ação de preenchimento


class Criador:
    def __init__(self, tela, evento, parar=lambda: False, modo_teste=False, tempo=180,
                 pausa=PAUSA):
        self.t = tela
        self.evento = evento
        self.parar = parar
        self.modo_teste = modo_teste
        self.tempo = tempo
        self.pausa = pausa

    # ---------- apoio ----------
    def _checar_parada(self):
        if self.parar():
            raise Interrompido()

    def log(self, msg):
        self.evento("log", msg=msg)

    def _foto(self, nome):
        try:
            self.evento("foto", nome=nome, img=self.t.capturar())
        except Exception:
            pass

    def _pausar(self):
        """Dá tempo do SAP terminar de abrir/carregar a tela ANTES da próxima ação,
        para o campo já existir quando o robô for clicar ou digitar."""
        self.t.dormir(self.pausa)

    def esperar(self, teste, tempo, oque, pode_parar=True):
        fim = self.t.agora() + tempo
        while True:
            if pode_parar:
                self._checar_parada()
            r = teste(self.t.capturar())
            if r is not None and r is not False:
                return r
            if self.t.agora() > fim:
                raise TelaInesperada(f"Esperei {tempo}s e não encontrei: {oque}.")
            self.t.dormir(0.15)

    def esperar_modelo(self, nome, tempo, oque):
        return self.esperar(lambda i: visao.localizar(i, nome), tempo, oque)

    def _digitar(self, x, y, valor):
        """Espera a tela abrir, clica no campo, limpa e digita."""
        self._pausar()                 # espera ANTES: o campo precisa já existir
        self._checar_parada()
        self.t.clicar(x, y)
        self.t.dormir(0.5)
        self.t.teclar("ctrl", "a")
        self.t.escrever(valor)
        self.t.afastar_mouse()

    def _campo(self, valor):
        """Digita no campo que já está em foco (por exemplo, depois de um Tab)."""
        self._pausar()
        self._checar_parada()
        self.t.teclar("ctrl", "a")
        self.t.escrever(valor)
        self.t.afastar_mouse()

    def _tecla(self, *teclas):
        """Espera a tela e então tecla (Enter, Tab, F4...)."""
        self._pausar()
        self._checar_parada()
        self.t.teclar(*teclas)
        self.t.afastar_mouse()

    def _clicar(self, x, y, vezes=1):
        self._pausar()
        self._checar_parada()
        self.t.clicar(x, y, vezes=vezes)
        self.t.afastar_mouse()

    def _clicar_modelo(self, nome, tempo, oque):
        self.esperar_modelo(nome, tempo, oque)   # espera a tela aparecer
        self._pausar()                           # e ainda dá um tempo para carregar
        c = visao.centro(self.t.capturar(), nome)
        if c is None:
            raise TelaInesperada(f"Não achei na tela: {oque}.")
        self.t.clicar(*c)
        self.t.afastar_mouse()

    # ---------- fluxo ----------
    def criar(self, alvo, data_ini_val, data_fim_val):
        """Preenche a ME21N. Sem modo teste, grava e devolve o nº do pedido (10 dígitos);
        em modo teste, para antes de gravar e devolve "" (nada é criado)."""
        self.abrir()
        self.cabecalho(alvo)
        self.fornecedor(alvo)
        self.datas(data_ini_val, data_fim_val)
        self.item(alvo)
        self.classificacao()
        self.fatura()
        self.fornecimento()
        self.preco(alvo)
        if self.modo_teste:
            self.log(f"Modo teste: pedido da {alvo.rotulo} preenchido, não gravei.")
            return ""
        return self.gravar(alvo)

    def abrir(self):
        dx, dy = self.esperar_modelo("comando", 30, "a janela do SAP aberta e maximizada")
        self.t.clicar(130 + dx, 103 + dy)
        self.t.dormir(0.4)
        self.t.escrever("/n" + TRANSACAO)
        self._tecla("enter")
        self.esperar_modelo("me21n", 40, "a tela Criar pedido (ME21N)")
        self._foto("p01_me21n")
        self._digitar(120, 154, TIPO_PEDIDO)        # tipo de pedido FO
        self._tecla("enter")

    def cabecalho(self, alvo):
        if visao.localizar(self.t.capturar(), "lbl_org") is None:
            self._clicar_modelo("tab_org", 20, "a aba Dados organizacionais")
        dx, dy = self.esperar_modelo("lbl_org", 20, "os campos de organização de compras")
        self._digitar(188 + dx, 235 + dy, ORG_COMPRAS)   # Org.compras: clica e digita
        self._tecla("tab")                               # Tab -> Grupo de compradores
        self._campo(GRP_COMPRADORES)
        self._tecla("tab")                               # Tab -> Empresa
        self._campo(EMPRESA)
        self._tecla("enter")
        self._foto("p02_organizacao")

    def fornecedor(self, alvo):
        if not alvo.cnpj:
            raise TelaInesperada("Sem CNPJ não consigo achar o fornecedor no Match Code.")
        self._clicar(545, 154)                       # foca o campo Fornecedor
        self._tecla("f4")                            # F4 abre o Match Code (ajuda de pesquisa do SAP)
        self.esperar_modelo("matchcode", 20, "a janela de busca do fornecedor")
        self._foto("p03_matchcode")
        # O SAP abre o Match Code já com o cursor em "Nº ID fiscal 1" (aba fiscal).
        # Não clico por coordenada (a janela por F4 fica em posição variável):
        # digito no campo já focado, Enter pesquisa e Enter escolhe o único achado.
        self._campo(alvo.cnpj)
        self._tecla("enter")                         # Iniciar pesquisa
        self._foto("p03b_resultado")
        self._tecla("enter")                         # escolhe o fornecedor encontrado
        self.esperar_modelo("me21n", 30, "a volta ao pedido com o fornecedor preenchido")

    def datas(self, data_ini_val, data_fim_val):
        self._clicar_modelo("tab_dados", 20, "a aba Dados adicionais")
        dx, dy = self.esperar_modelo("lbl_inic", 20, "os campos de validade")
        self._digitar(212 + dx, 235 + dy, data_ini_val)
        self._digitar(212 + dx, 262 + dy, data_fim_val)
        self._tecla("enter")
        self._foto("p04_datas")

    def item(self, alvo):
        # Grid do item na aba Dados adicionais (cabeçalho expandido): primeira linha.
        self._digitar(130, 480, CATEGORIA_CC)        # coluna C (classif. contábil = 2)
        self._digitar(360, 480, MATERIAL)            # Material
        self._digitar(735, 480, alvo.quantidade)     # Qtd.pedido
        self._digitar(990, 480, alvo.valor)          # Preço líq. (valor total; o SAP recalcula)
        self._tecla("enter")
        self._foto("p05_item")
        # O SAP pede o Centro (planta) do item; o cursor já fica no campo.
        self._campo(CENTRO)
        self._tecla("enter")
        self._foto("p06_centro")

    def classificacao(self):
        self._clicar_modelo("tab_classcont", 25, "a aba ClassCont. (classificação contábil)")
        dx, dy = self.esperar_modelo("lbl_conta", 20, "os campos da classificação contábil")
        self._digitar(210 + dx, 613 + dy, CONTA_RAZAO)      # Conta do Razão
        self._digitar(210 + dx, 667 + dy, CENTRO_CUSTO)     # Centro custo
        self._tecla("enter")
        self._foto("p07_classcont")

    def fatura(self):
        self._clicar_modelo("tab_fatura", 25, "a aba Fatura")
        dx, dy = self.esperar_modelo("lbl_imposto", 20, "o campo Cód.imposto (IVA)")
        self._digitar(595 + dx, 748 + dy, IVA)
        self._tecla("enter")
        self._foto("p08_fatura")

    def fornecimento(self):
        self._clicar_modelo("tab_fornec", 25, "a aba Fornecimento")
        dx, dy = self.esperar_modelo("tab_fornec", 10, "a aba Fornecimento aberta")
        self._clicar(716 + dx, 558 + dy)             # desmarca o "EM" (entrada de mercadorias)
        self._foto("p09_fornecimento")

    def preco(self, alvo):
        # Cabeçalho recolhido nesta altura: grid do item na linha de cima.
        self._digitar(615, 237, alvo.valor)          # Preço líq. de novo
        self._tecla("enter")
        self._foto("p10_preco")

    def gravar(self, alvo):
        self._tecla("ctrl", "s")                     # Gravar (espera a tela antes)
        try:
            numero = self.esperar(visao.numero_pedido_criado, self.tempo,
                                  "a confirmação do pedido criado", pode_parar=False)
        except TelaInesperada:
            self._foto("erro_sem_numero")
            raise TelaInesperada(
                f"Gravei o pedido da {alvo.rotulo}, mas não consegui ler o número na "
                "barra de status. Confira no SAP antes de seguir.")
        self._foto("p11_criado")
        self.log(f"Pedido {numero} criado para {alvo.rotulo}.")
        return numero
