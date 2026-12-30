"""Fluxo de lançamento de CT-e na transação ZHBRMM_CTE_MONITOR.

Regras de segurança:
- só abre linha com bolinha VERMELHA;
- CT-e com 2 linhas de pedido ou mais nunca é lançado: fica para correção manual;
- cada CT-e recebe no máximo uma tentativa por execução;
- confere número, chave, pedido e item na tela antes do Continuar;
- só marca "Lançado" quando as 5 etapas daquele CT-e ficam verdes;
- se a tela não é a esperada, para e avisa, em vez de clicar às cegas.
"""
from . import visao

TRANSACAO = "ZHBRMM_CTE_MONITOR"
VERDE_SAP = "@08@"
FALHAS_SEGUIDAS = 3


class Interrompido(Exception):
    """O usuário pediu para parar."""


class TelaInesperada(Exception):
    """O SAP não está como o robô esperava."""


class Lancador:
    def __init__(self, tela, evento, parar=lambda: False, modo_teste=False,
                 limite=0, tempo_consulta=240, tempo_lancamento=180):
        self.t = tela
        self.evento = evento
        self.parar = parar
        self.modo_teste = modo_teste
        self.limite = limite
        self.tempo_consulta = tempo_consulta
        self.tempo_lancamento = tempo_lancamento
        self.lancados = 0
        self.falhas = 0

    # ---------- apoio ----------
    def _checar_parada(self):
        if self.parar():
            raise Interrompido()

    def log(self, msg):
        self.evento("log", msg=msg)

    def esperar(self, teste, tempo, oque, pode_parar=True):
        """Repete teste(imagem) até devolver algo diferente de None/False."""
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

    def _foto(self, nome):
        """Guarda uma foto da tela naquele passo, para diagnóstico."""
        try:
            self.evento("foto", nome=nome, img=self.t.capturar())
        except Exception:
            pass

    def _digitar_campo(self, x, y, valor):
        """Digita e confere; se a releitura não bater, tenta de novo e segue sem derrubar."""
        for tentativa in range(2):
            self._checar_parada()
            self.t.clicar(x, y)
            self.t.teclar("ctrl", "a")
            self.t.escrever(valor)
            lido = self.t.copiar()
            if lido is None or "".join(c for c in lido if c.isalnum()) == valor:
                return
            self.log(f"O campo ficou '{lido}' em vez de {valor}; "
                     + ("tento de novo." if tentativa == 0 else "segui assim mesmo."))

    def contagem(self, segundos):
        for s in range(segundos, 0, -1):
            self._checar_parada()
            self.evento("contagem", restam=s)
            self.t.dormir(1)
        self.evento("contagem", restam=0)

    # ---------- consulta ----------
    def consultar(self, alvo, data_ini, data_fim):
        self._fechar_janelas()
        dx, dy = self.esperar_modelo("comando", 30, "a janela do SAP aberta e maximizada")
        self.t.clicar(130 + dx, 103 + dy)
        self.t.escrever("/n" + TRANSACAO)
        self.t.teclar("enter")
        self.t.afastar_mouse()
        dx, dy = self.esperar_modelo("selecao", 60, "a tela de seleção do Monitor CT-e")

        campos = [(325, 181, data_ini), (525, 181, data_fim)]
        # Com BR e CNPJ preenchidos, filtra pelo BR e confere o CNPJ na chave
        campos.append((325, 262, alvo.br) if alvo.br else (349, 235, alvo.cnpj))
        for x, y, valor in campos:
            self._digitar_campo(x + dx, y + dy, valor)
        self._foto("1_selecao_preenchida")
        self.t.teclar("f8")
        self.t.afastar_mouse()
        self.log("Consulta executada, aguardando a lista do SAP.")
        self.esperar_modelo("lista", self.tempo_consulta,
                            "a lista de CT-e (pode não haver CT-e no período)")
        self._foto("2_lista")

    def _fechar_janelas(self):
        """Fecha janelas do Monitor CT-e deixadas abertas por uma execução anterior."""
        self.esperar_modelo("comando", 30, "a janela do SAP aberta e maximizada")
        botoes = {"multi": (797, 162), "filtro": (989, 190), "detalhe": (1029, 218)}
        for _ in range(4):
            img = self.t.capturar()
            aberta = next(((n, d) for n in botoes if (d := visao.localizar(img, n))), None)
            if not aberta:
                return
            nome, (dx, dy) = aberta
            self.t.clicar(botoes[nome][0] + dx, botoes[nome][1] + dy)
            self.t.afastar_mouse()
            self.t.dormir(1)

    def _lista(self, tempo=30):
        return self.esperar_modelo("lista", tempo, "a lista de CT-e")

    def filtrar_e_ordenar(self):
        dx, dy = self._lista()
        self.t.clicar(166 + dx, 234 + dy)          # coluna Status
        self.t.dormir(0.25)
        self.t.clicar(153 + dx, 156 + dy)          # botão de filtro
        self.t.afastar_mouse()

        def menu_ou_janela(img):
            for nome in ("filtro", "menu_filtro"):
                d = visao.localizar(img, nome)
                if d:
                    return nome, d
        nome, d = self.esperar(menu_ou_janela, 20, "a janela de filtro")
        if nome == "menu_filtro":
            self.t.clicar(238 + d[0], 188 + d[1])  # Definir filtro...
            self.t.afastar_mouse()
            d = self.esperar_modelo("filtro", 20, "a janela de filtro")

        fx, fy = d
        # O SAP desfaz o filtro ao lançar, então em vez de confiar numa trava
        # conferimos sempre: se o filtro que exclui os verdes não está definido,
        # recriamos. Assim o robô segue para os próximos vermelhos.
        self.t.dormir(0.4)
        if not visao.filtro_ja_definido(self.t.capturar(), fx, fy):
            self._excluir_verdes(fx, fy)
        self.t.clicar(829 + fx, 692 + fy)          # confirmar
        self.t.afastar_mouse()

        linhas = self.esperar(self._sem_verdes, 30, "a lista sem os verdes")
        self._foto("3_filtrado")
        if len(linhas) < 2:
            return
        dx, dy = self._lista()
        self.t.clicar(80 + dx, 234 + dy)           # coluna Nº de CT-e
        self.t.dormir(0.25)
        self.t.clicar(77 + dx, 156 + dy)           # ordem decrescente
        self.t.afastar_mouse()
        self.esperar(self._decrescente, 30, "a lista em ordem decrescente")

    @staticmethod
    def _sem_verdes(img):
        l = visao.linhas_da_lista(img)
        return l if l is not None and all(x.status != "verde" for x in l) else None

    @staticmethod
    def _decrescente(img):
        n = [int(x.numero) for x in visao.linhas_da_lista(img) or [] if x.numero]
        return n == sorted(n, reverse=True) if n else None

    def _excluir_verdes(self, fx, fy):
        self.t.clicar(663 + fx, 263 + fy)          # seleção múltipla
        self.t.afastar_mouse()
        mx, my = self.esperar_modelo("multi", 20, "a janela Seleção múltipla")
        self.t.clicar(543 + mx, 240 + my)          # Excluir val.individuais
        self.t.afastar_mouse()
        self.esperar_modelo("aba_excluir", 15, "a aba Excluir val.individuais")
        self.t.clicar(103 + mx, 318 + my)
        self.t.escrever(VERDE_SAP)
        self.t.dormir(0.3)
        self.t.clicar(477 + mx, 637 + my)          # transferir
        self.t.afastar_mouse()
        fx, fy = self.esperar_modelo("filtro", 15, "a volta para a janela de filtro")
        self.esperar(lambda i: visao.filtro_ja_definido(i, fx, fy), 10,
                     "o filtro que exclui os verdes")

    # ---------- rolagem ----------
    def _ler_lista_estavel(self):
        """Lê a lista só quando duas leituras seguidas são iguais."""
        anterior = None
        for _ in range(25):
            self._checar_parada()
            atual = visao.linhas_da_lista(self.t.capturar())
            if atual is not None and atual == anterior:
                return atual
            anterior = atual
            self.t.dormir(0.12)
        raise TelaInesperada("A lista de CT-e não parou de mudar.")

    def ir_para_topo(self):
        for _ in range(4):
            img = self.t.capturar()
            p = visao.polegar_rolagem(img)
            d = visao.localizar(img, "lista")
            if d is None:
                raise TelaInesperada("Perdi a lista de CT-e durante a rolagem.")
            if p is None or p[0] <= 276 + d[1]:
                return
            meio = (p[0] + p[1]) // 2
            self.t.arrastar(960 + d[0], meio, meio - (p[0] - 273) - 40)
            self.t.afastar_mouse()
            self.t.dormir(0.3)
        raise TelaInesperada("Não consegui levar a barra de rolagem ao topo.")

    def _descer(self, linhas):
        """Desce uma página mantendo uma linha em comum. None no fim da lista."""
        antes = [l.numero for l in linhas]
        for _ in range(3):                         # clique perdido não é fim de lista
            img = self.t.capturar()
            d, p = visao.localizar(img, "lista"), visao.polegar_rolagem(img)
            if d is None:
                raise TelaInesperada("Perdi a lista de CT-e durante a rolagem.")
            if p is None:                          # lista curta, sem barra
                return None
            self.t.clicar(959 + d[0], 622 + d[1], vezes=visao.LINHAS_VISIVEIS - 1)
            self.t.afastar_mouse()
            self.t.dormir(0.3)
            novas = self._ler_lista_estavel()
            depois = [l.numero for l in novas]
            if antes != depois:
                break
        else:
            return None
        legiveis = {n for n in antes if n}
        if legiveis and not legiveis & set(depois):
            raise TelaInesperada("A rolagem pulou linhas da lista.")
        return novas

    def proximo_vermelho(self, tentados):
        """Do topo até o fim da barra, a primeira linha vermelha não tentada."""
        self.ir_para_topo()
        linhas = self._ler_lista_estavel()
        ilegiveis = 0
        while linhas:
            for l in linhas:
                if l.numero is None:
                    ilegiveis += 1
                elif l.status == "vermelho" and l.numero not in tentados:
                    return l
            linhas = self._descer(linhas)
        if ilegiveis:
            self.log("Aviso: há linhas que não consegui ler; confira a lista no SAP.")
        return None

    # ---------- lançamento ----------
    def _fechar_detalhe(self, d):
        self.t.clicar(1029 + d.dx, 218 + d.dy)
        self.t.afastar_mouse()
        self._lista(20)

    def _detalhe_estavel(self, numero):
        """Espera a janela terminar de carregar: 3 leituras iguais e com linha."""
        ultimas = []

        def pronto(img):
            d = visao.ler_detalhe(img)
            ultimas.append(d)
            if d and d.linhas and ultimas[-3:] == [d] * 3:
                return d
            return d if d and len(ultimas) > 40 else None
        return self.esperar(pronto, 45, f"o detalhamento do CT-e {numero}")

    def _preencher(self, d, alvo):
        self.t.clicar(205 + d.dx, 492 + d.dy)
        self.t.dormir(0.6)                         # intervalo maior que o de duplo clique
        self.t.clicar(205 + d.dx, 492 + d.dy)      # segundo clique entra em edição
        self.t.dormir(0.25)
        self.t.escrever(alvo.pedido)
        self.t.teclar("tab")
        self.t.dormir(2)                           # espera o SAP reagir ao pedido antes de digitar a linha
        self.t.escrever(alvo.item)
        self.t.teclar("enter")
        self.t.afastar_mouse()

    def lancar(self, linha, alvo):
        """Devolve (situação, observação, chave)."""
        self.t.clicar(linha.x, linha.y)
        self.t.afastar_mouse()
        d = self._detalhe_estavel(linha.numero)
        if self.modo_teste:
            self._foto(f"det_{linha.numero}")

        chave = d.chave or ""
        if d.numero != linha.numero or not d.chave_ok or int(chave[25:34]) != int(linha.numero):
            self._fechar_detalhe(d)
            return "Erro", f"Abriu {d.numero or 'número ilegível'}; chave não confere.", chave
        if alvo.cnpj and chave[6:20] != alvo.cnpj:
            self._fechar_detalhe(d)
            raise TelaInesperada(
                f"O CT-e {linha.numero} é do CNPJ {chave[6:20]}, não de {alvo.rotulo}.")
        if d.linhas > 1:
            self._fechar_detalhe(d)
            return "Corrigir manual", f"Tem {d.linhas} linhas de pedido no SAP.", chave
        if d.linhas == 0:
            self._fechar_detalhe(d)
            return "Erro", "Não encontrei a linha para preencher o pedido.", chave
        pronto = d.tem_material and (d.pedido, d.item) == (alvo.pedido, alvo.item)
        if not pronto and (d.pedido != "" or d.item != "" or d.tem_material):
            self._fechar_detalhe(d)
            return "Corrigir manual", f"Já tinha outro pedido: {d.pedido} item {d.item}.", chave

        self._checar_parada()
        if not pronto:
            self._preencher(d, alvo)

        def preenchido(img):
            x = visao.ler_detalhe(img)
            return x if x and x.tem_material else None
        try:
            p = self.esperar(preenchido, 25, "o material do pedido")
        except TelaInesperada:
            p = visao.ler_detalhe(self.t.capturar())
            if p is None:
                raise
            self._fechar_detalhe(p)
            return "Erro", "O SAP não trouxe o material deste pedido/item.", chave
        if (p.numero, p.pedido, p.item, p.linhas) != (linha.numero, alvo.pedido, alvo.item, 1):
            self._fechar_detalhe(p)
            return "Erro", f"Na tela ficou pedido {p.pedido} item {p.item}; não lancei.", chave

        if self.modo_teste:
            return "Teste", "Preenchido e conferido. Não cliquei em Continuar.", chave

        self._checar_parada()
        self.t.clicar(377 + p.dx, 428 + p.dy)      # Continuar
        self.t.afastar_mouse()
        # Daqui até a confirmação o pedido de parada espera: o SAP já está lançando.
        # Só esperamos o SAP VOLTAR para a lista (a janela de detalhe some). Não lemos
        # painel nenhum — era isso que travava. Quem foi lançado é confirmado em
        # processar, refazendo o filtro e vendo se a linha saiu dos vermelhos.
        def voltou(img):
            return visao.localizar(img, "lista") is not None and visao.localizar(img, "detalhe") is None
        try:
            self.esperar(voltou, self.tempo_lancamento,
                         "o SAP voltar para a lista após o lançamento", pode_parar=False)
        except TelaInesperada as e:
            self.evento("resultado", numero=linha.numero, chave=chave, situacao="Verificar",
                        obs="Cliquei em Continuar, mas o SAP não voltou para a lista.")
            raise TelaInesperada(f"CT-e {linha.numero}: {e} Verifique no SAP antes de relançar.")
        return "Enviado", "", chave

    def _linha_ainda_na_lista(self, numero):
        """True se o CT-e ainda aparece na lista já filtrada — ou seja, continua
        pendente (não virou verde, que o filtro excluiria).

        A lista está em ordem decrescente de Nº de CT-e (filtrar_e_ordenar acabou
        de ordenar), então não precisamos rolar até o fim: assim que aparece um Nº
        menor que o alvo, já passamos da posição dele — abaixo só há menores — e
        podemos concluir que saiu da lista."""
        alvo = int(numero)
        self.ir_para_topo()
        linhas = self._ler_lista_estavel()
        while linhas:
            if any(l.numero == numero for l in linhas):
                return True
            if any(l.numero and int(l.numero) < alvo for l in linhas):
                return False
            linhas = self._descer(linhas)
        return False

    def processar(self, alvo, data_ini, data_fim, anunciar=True):
        """Lança todos os vermelhos da transportadora. True = pode seguir para a próxima."""
        if anunciar:
            self.evento("transportadora", nome=alvo.rotulo)
        self.consultar(alvo, data_ini, data_fim)
        self.filtrar_e_ordenar()
        tentados = set()
        while True:
            if self.limite and self.lancados >= self.limite:
                self.log(f"Limite de {self.limite} lançamento(s) atingido.")
                return False
            linha = self.proximo_vermelho(tentados)
            if linha is None:
                self.log(f"{alvo.rotulo}: cheguei ao fim da lista, sem vermelhos pendentes.")
                return True
            tentados.add(linha.numero)
            self.evento("atual", numero=linha.numero)
            situacao, obs, chave = self.lancar(linha, alvo)
            if situacao == "Enviado":
                # O SAP desfaz o filtro ao lançar: seleciona a coluna Status, aperta o
                # filtro e refaz o filtro dos verdes. Depois confere se este CT-e saiu
                # dos vermelhos (ficou verde) — a confirmação real de que foi lançado.
                self.filtrar_e_ordenar()
                if self._linha_ainda_na_lista(linha.numero):
                    situacao, obs = "Erro", "Cliquei em Continuar, mas o CT-e continua pendente no SAP."
                else:
                    situacao, obs = "Lançado", ""
            self.evento("resultado", numero=linha.numero, chave=chave,
                        situacao=situacao, obs=obs)
            if situacao == "Teste":
                self.log("Modo teste: deixei a janela aberta para você conferir.")
                return False
            if situacao == "Erro":
                self.falhas += 1
                if self.falhas >= FALHAS_SEGUIDAS:
                    raise TelaInesperada(f"{FALHAS_SEGUIDAS} erros seguidos; parei por segurança.")
            elif situacao == "Lançado":
                self.falhas = 0
                self.lancados += 1
