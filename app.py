"""Lançador de CT-e: gera um script do SAP GUI (sem instalar nada no computador).

O app só monta o arquivo .vbs. Quem clica no SAP é o próprio Windows / SAP GUI,
na sessão que o usuário já deixou aberta. Nenhuma senha é pedida ou gravada.
"""
import csv
import io
import re

import streamlit as st

# O script é ASCII puro (sem acentos) para abrir igual em qualquer Windows.
VBS = r'''' Lancador de CT-e - ZHBRMM_CTE_MONITOR
' MODO: DIAG (so leitura) | TESTE (1 CT-e) | LOTE
Const MODO = "@@MODO@@"
Const PEDIDO = "@@PEDIDO@@"
Const LINHA = "@@LINHA@@"
Const LISTA = "@@LISTA@@"
Const PAUSA_A_CADA = @@PAUSA@@
Const TEMPO_MAX = @@TEMPO@@

Const T_CTE = "CT-e Number|Numero CT-e|N. CT-e"
Const T_STATUS = "Status"
Const T_CHAVE = "44 Carac Access key|Access Key|Chave de acesso"
Const T_VENC = "Due Date|Vencimento"
Const T_FATURA = "Inv. Doc. No.|Invoice Document|Inv. Doc"
Const T_PEDIDO = "Order Number|Purchase Order|Pedido"
Const T_ITEM = "Item|Item Number|Item No.|Linha"
Const T_CONTINUAR = "Continue|Continue Process|Continuar"
Const T_ATUALIZAR = "Refresh|Atualizar"

Dim gArq, gErro
Principal

Sub Principal()
    Dim motor, ses
    gArq = NovoArquivo()
    Set motor = PegarMotor()
    If motor Is Nothing Then
        MsgBox "Nao consegui acessar o SAP." & vbCrLf & vbCrLf & _
            "Confira se o SAP esta aberto e se o SAP GUI Scripting esta liberado.", 16, "CT-e"
        Exit Sub
    End If
    If MODO = "DIAG" Then
        Diagnostico motor
        MsgBox "Diagnostico pronto. Nada foi alterado no SAP." & vbCrLf & vbCrLf & gArq, 64, "CT-e"
        Exit Sub
    End If
    Set ses = AcharSessao(motor)
    If ses Is Nothing Then
        MsgBox gErro, 16, "CT-e"
        Exit Sub
    End If
    Lancar ses
End Sub

Sub Lancar(ses)
    Dim g, cCte, cChave, cStatus, cFat, cVenc, r, n, i, num, ch, resp, res
    Dim nums(), chaves(), ok, alvo, pedidos, p, achou
    Set g = GradeCom(ses.ActiveWindow, T_CTE)
    cCte = Coluna(g, T_CTE): cChave = Coluna(g, T_CHAVE): cStatus = Coluna(g, T_STATUS)
    cFat = Coluna(g, T_FATURA): cVenc = Coluna(g, T_VENC)
    If cChave = "" Or cStatus = "" Or cFat = "" Or cVenc = "" Then
        MsgBox "Nao reconheci todas as colunas do monitor. Rode o diagnostico.", 16, "CT-e"
        Exit Sub
    End If
    Gravar "data_hora;cte;chave;pedido;item;resultado;doc_fatura;mensagem"
    n = 0
    For r = 0 To g.RowCount - 1
        num = SemZeros(Celula(g, r, cCte)): ch = Celula(g, r, cChave)
        If num <> "" And Len(ch) = 44 And NaLista(num) Then
            If Concluido(g, r, cStatus, cFat) Then
                Registrar num, ch, "JA LANCADO", Celula(g, r, cFat), "Pulado"
            ElseIf Vazio(Celula(g, r, cVenc)) Then
                Registrar num, ch, "SEM VENCIMENTO", "", "Pulado: replique o vencimento antes"
            Else
                ReDim Preserve nums(n): ReDim Preserve chaves(n)
                nums(n) = num: chaves(n) = ch: n = n + 1
            End If
        End If
    Next
    If LISTA <> "" Then
        pedidos = Split(LISTA, ",")
        For Each p In pedidos
            achou = False
            For r = 0 To g.RowCount - 1
                If SemZeros(Celula(g, r, cCte)) = p Then achou = True: Exit For
            Next
            If Not achou Then Registrar p, "", "NAO ENCONTRADO", "", "Nao esta na lista do monitor"
        Next
    End If
    If n = 0 Then
        MsgBox "Nenhum CT-e pendente para lancar." & vbCrLf & vbCrLf & gArq, 64, "CT-e"
        Exit Sub
    End If
    alvo = n
    If MODO = "TESTE" Then alvo = 1
    resp = MsgBox("Lancar " & alvo & " de " & n & " CT-e pendente(s)?" & vbCrLf & vbCrLf & _
        "Pedido: " & PEDIDO & vbCrLf & "Linha: " & LINHA & vbCrLf & _
        "Primeiro CT-e: " & nums(0) & vbCrLf & vbCrLf & _
        "Nao use o SAP enquanto o script roda.", 4 + 32 + 256, "CT-e")
    If resp <> 6 Then Exit Sub
    ok = 0
    For i = 0 To alvo - 1
        res = Tentar(ses, nums(i), chaves(i))
        If Not res Then
            MsgBox "Parei no CT-e " & nums(i) & "." & vbCrLf & vbCrLf & gErro & vbCrLf & vbCrLf & _
                "Lancados nesta rodada: " & ok & vbCrLf & "Log: " & gArq, 48, "CT-e"
            Exit Sub
        End If
        ok = ok + 1
        If PAUSA_A_CADA > 0 And i < alvo - 1 Then
            If ok Mod PAUSA_A_CADA = 0 Then
                If MsgBox(ok & " de " & alvo & " lancados. Continuar?", 4 + 32, "CT-e") <> 6 Then Exit Sub
            End If
        End If
    Next
    MsgBox "Concluido: " & ok & " CT-e lancado(s)." & vbCrLf & vbCrLf & "Log: " & gArq, 64, "CT-e"
End Sub

Function Tentar(ses, num, ch)
    Dim txt
    Tentar = False
    On Error Resume Next
    Tentar = LancarUm(ses, num, ch)
    If Err.Number <> 0 Then
        txt = "Erro do SAP: " & Err.Description & " (" & Err.Number & ")"
        Err.Clear
        Tentar = False
        Falha num, ch, txt
    End If
End Function

Function LancarUm(ses, num, ch)
    Dim g, r, jan, d, cPed, cItem, cFat, atual, idJan, doc, msg
    LancarUm = False: gErro = "": doc = ""
    Set g = GradeCom(ses.ActiveWindow, T_CTE)
    If g Is Nothing Then Falha num, ch, "Monitor de CT-e nao esta na tela": Exit Function
    r = LinhaDaChave(g, ch)
    If r < 0 Then Falha num, ch, "CT-e sumiu da lista": Exit Function

    ' 1) clicar no numero do CT-e
    g.setCurrentCell r, Coluna(g, T_CTE)
    g.clickCurrentCell
    If Not EsperarJanela(ses) Then Falha num, ch, "A tela de detalhes nao abriu": Exit Function
    Set jan = ses.ActiveWindow
    idJan = jan.Id
    If Not TemTexto(jan, ch) Then Falha num, ch, "A janela aberta nao e a deste CT-e": Exit Function
    Set d = GradeCom(jan, T_PEDIDO)
    If d Is Nothing Then Falha num, ch, "Nao achei o campo do pedido": Exit Function
    If d.RowCount <> 1 Then Falha num, ch, "Detalhe com " & d.RowCount & " linhas (esperado: 1)": Exit Function
    cPed = Coluna(d, T_PEDIDO): cItem = Coluna(d, T_ITEM): cFat = Coluna(d, T_FATURA)
    If cPed = "" Or cItem = "" Then Falha num, ch, "Nao achei as colunas de pedido e linha": Exit Function
    atual = SemZeros(Celula(d, 0, cPed))
    If atual <> "" And atual <> SemZeros(PEDIDO) Then Falha num, ch, "Ja existe outro pedido: " & atual: Exit Function

    ' 2) pedido e linha
    d.modifyCell 0, cPed, PEDIDO
    d.modifyCell 0, cItem, LINHA
    d.triggerModified
    Aguardar ses
    Set d = GradeCom(ses.ActiveWindow, T_PEDIDO)
    If d Is Nothing Then Falha num, ch, "Tela inesperada apos preencher: " & ses.ActiveWindow.Text: Exit Function
    If SemZeros(Celula(d, 0, cPed)) <> SemZeros(PEDIDO) Or SemZeros(Celula(d, 0, cItem)) <> SemZeros(LINHA) Then
        Falha num, ch, "O SAP nao aceitou o pedido ou a linha": Exit Function
    End If

    ' 3) Continue e esperar
    If Not Apertar(d, T_CONTINUAR) Then Falha num, ch, "Nao achei o botao Continue": Exit Function
    If Not Aguardar(ses) Then Falha num, ch, "O SAP passou do tempo maximo": Exit Function
    msg = Rodape(ses)
    Set jan = ses.ActiveWindow
    If jan.Type = "GuiModalWindow" Then
        If jan.Id <> idJan Then Falha num, ch, "Janela inesperada: " & jan.Text: Exit Function
        Set d = GradeCom(jan, T_PEDIDO)
        If Not d Is Nothing Then
            If cFat <> "" And d.RowCount > 0 Then doc = Celula(d, 0, cFat)
        End If
        jan.sendVKey 12
        Aguardar ses
    End If
    If ses.ActiveWindow.Type = "GuiModalWindow" Then
        Falha num, ch, "Janela inesperada: " & ses.ActiveWindow.Text: Exit Function
    End If

    ' 4) so conta como lancado se o monitor confirmar
    If Not Confirmado(ses, ch, doc) Then
        Set g = GradeCom(ses.ActiveWindow, T_CTE)
        If Not g Is Nothing Then
            Apertar g, T_ATUALIZAR
            Aguardar ses
        End If
        If Not Confirmado(ses, ch, doc) Then
            Falha num, ch, "O CT-e nao ficou verde. " & msg: Exit Function
        End If
    End If
    Registrar num, ch, "LANCADO", doc, msg
    LancarUm = True
End Function

Function Confirmado(ses, ch, doc)
    Dim g, r
    Confirmado = False
    Set g = GradeCom(ses.ActiveWindow, T_CTE)
    If g Is Nothing Then Exit Function
    r = LinhaDaChave(g, ch)
    If r < 0 Then Exit Function
    If Vazio(doc) Then doc = Celula(g, r, Coluna(g, T_FATURA))
    Confirmado = Concluido(g, r, Coluna(g, T_STATUS), Coluna(g, T_FATURA))
End Function

Function Concluido(g, r, cStatus, cFat)
    Dim s
    s = UCase(Celula(g, r, cStatus))
    Concluido = (InStr(s, "@08") > 0) Or (InStr(s, "@5B") > 0) Or (Not Vazio(Celula(g, r, cFat)))
End Function

Sub Falha(num, ch, texto)
    gErro = texto
    Registrar num, ch, "PAROU", "", texto
End Sub

' ---------- leitura da tela ----------
Function PegarMotor()
    Dim s
    Set PegarMotor = Nothing
    On Error Resume Next
    Set s = GetObject("SAPGUI")
    If Err.Number = 0 Then Set PegarMotor = s.GetScriptingEngine
    If Err.Number <> 0 Then Set PegarMotor = Nothing
End Function

Function AcharSessao(motor)
    Dim con, s, g, n
    Set AcharSessao = Nothing
    n = 0
    For Each con In motor.Children
        For Each s In con.Children
            Set g = GradeCom(s.ActiveWindow, T_CTE)
            If Not g Is Nothing Then
                Set AcharSessao = s
                n = n + 1
            End If
        Next
    Next
    If n = 0 Then
        gErro = "Deixe aberta a lista do monitor de CT-e (sem janelas por cima) e rode de novo."
    ElseIf n > 1 Then
        Set AcharSessao = Nothing
        gErro = "Ha mais de um monitor de CT-e aberto. Deixe apenas um."
    End If
End Function

Sub Grades(no, dic)
    Dim f, filhos
    On Error Resume Next
    If no.Type = "GuiShell" Then
        If no.SubType = "GridView" Then dic.Add dic.Count, no
    End If
    Err.Clear
    If no.ContainerType Then
        For Each f In no.Children
            Grades f, dic
        Next
    End If
End Sub

Function GradeCom(jan, titulos)
    Dim dic, k
    Set GradeCom = Nothing
    Set dic = CreateObject("Scripting.Dictionary")
    Grades jan, dic
    For Each k In dic.Keys
        If Coluna(dic(k), titulos) <> "" Then
            Set GradeCom = dic(k)
            Exit Function
        End If
    Next
End Function

Function TitulosDe(g, c)
    Dim t, s
    On Error Resume Next
    s = "|" & g.GetDisplayedColumnTitle(c)
    For Each t In g.GetColumnTitles(c)
        s = s & "|" & t
    Next
    TitulosDe = LCase(s) & "|"
End Function

Function Coluna(g, titulos)
    Dim c, a, passo, t
    Coluna = ""
    For passo = 1 To 2
        For Each a In Split(LCase(titulos), "|")
            For Each c In g.ColumnOrder
                t = TitulosDe(g, c)
                If passo = 1 Then t = InStr(t, "|" & a & "|") Else t = InStr(t, "|" & a)
                If t > 0 Then
                    Coluna = c
                    Exit Function
                End If
            Next
        Next
    Next
End Function

Function Celula(g, r, c)
    Celula = ""
    If c = "" Then Exit Function
    On Error Resume Next
    Celula = Trim(g.GetCellValue(r, c))
    If Err.Number <> 0 Then
        Err.Clear
        g.firstVisibleRow = r
        Celula = Trim(g.GetCellValue(r, c))
    End If
End Function

Function LinhaDaChave(g, ch)
    Dim r, c
    LinhaDaChave = -1
    c = Coluna(g, T_CHAVE)
    For r = 0 To g.RowCount - 1
        If Celula(g, r, c) = ch Then
            LinhaDaChave = r
            Exit Function
        End If
    Next
End Function

Function TemTexto(no, alvo)
    Dim f
    TemTexto = False
    On Error Resume Next
    If Trim(no.Text) = alvo Then
        If Err.Number = 0 Then TemTexto = True: Exit Function
    End If
    Err.Clear
    If no.ContainerType Then
        For Each f In no.Children
            If TemTexto(f, alvo) Then TemTexto = True: Exit Function
        Next
    End If
End Function

Function Apertar(g, textos)
    Dim i, a, t
    Apertar = False
    For i = 0 To g.ToolbarButtonCount - 1
        t = "|" & LCase(Trim(g.GetToolbarButtonText(i))) & "|" & LCase(Trim(g.GetToolbarButtonTooltip(i))) & "|"
        For Each a In Split(LCase(textos), "|")
            If InStr(t, "|" & a & "|") > 0 Then
                g.pressToolbarButton g.GetToolbarButtonId(i)
                Apertar = True
                Exit Function
            End If
        Next
    Next
End Function

Function Rodape(ses)
    Dim b
    Rodape = ""
    On Error Resume Next
    Set b = ses.findById("wnd[0]/sbar")
    Rodape = Trim(b.Text)
End Function

' ---------- espera ----------
Function Aguardar(ses)
    Dim t
    t = Now
    Pausa 300
    Do While ses.Busy
        If DateDiff("s", t, Now) > TEMPO_MAX Then
            Aguardar = False
            Exit Function
        End If
        Pausa 200
    Loop
    Aguardar = True
End Function

Function EsperarJanela(ses)
    Dim t
    t = Now
    EsperarJanela = False
    Do
        If Not Aguardar(ses) Then Exit Function
        If ses.ActiveWindow.Type = "GuiModalWindow" Then
            EsperarJanela = True
            Exit Function
        End If
    Loop While DateDiff("s", t, Now) < 10
End Function

Sub Pausa(ms)
    Dim t
    On Error Resume Next
    WScript.Sleep ms
    If Err.Number <> 0 Then
        ' rodando dentro do SAP GUI, onde WScript nao existe
        t = Timer
        Do While Timer - t < ms / 1000 And Timer >= t
        Loop
    End If
End Sub

' ---------- textos e log ----------
Function SemZeros(v)
    v = Trim(v)
    Do While Left(v, 1) = "0"
        v = Mid(v, 2)
    Loop
    SemZeros = v
End Function

Function Vazio(v)
    Dim s
    s = SemZeros(Replace(Replace(v, ".", ""), "/", ""))
    Vazio = (s = "")
End Function

Function NaLista(num)
    NaLista = (LISTA = "") Or (InStr("," & LISTA & ",", "," & num & ",") > 0)
End Function

Function Dois(n)
    Dois = Right("0" & n, 2)
End Function

Function Carimbo()
    Dim d
    d = Now
    Carimbo = Year(d) & "-" & Dois(Month(d)) & "-" & Dois(Day(d)) & " " & Dois(Hour(d)) & ":" & Dois(Minute(d)) & ":" & Dois(Second(d))
End Function

Function NovoArquivo()
    Dim nome, pasta
    nome = "log_cte_"
    If MODO = "DIAG" Then nome = "diagnostico_cte_"
    pasta = CreateObject("WScript.Shell").SpecialFolders("Desktop")
    NovoArquivo = pasta & "\" & nome & Replace(Replace(Replace(Carimbo(), "-", ""), ":", ""), " ", "_") & ".csv"
    If MODO = "DIAG" Then NovoArquivo = Replace(NovoArquivo, ".csv", ".txt")
End Function

Sub Gravar(txt)
    Dim f
    Set f = CreateObject("Scripting.FileSystemObject").OpenTextFile(gArq, 8, True)
    f.WriteLine txt
    f.Close
End Sub

Sub Registrar(num, ch, resultado, doc, msg)
    Gravar Carimbo() & ";" & num & ";" & ch & ";" & PEDIDO & ";" & LINHA & ";" & resultado & ";" & doc & ";" & Replace(Replace(msg, ";", ","), vbCrLf, " ")
End Sub

' ---------- diagnostico (so leitura) ----------
Sub Diagnostico(motor)
    Dim con, s, w, dic, k, g, c, i
    On Error Resume Next
    Gravar "DIAGNOSTICO " & Carimbo()
    For Each con In motor.Children
        For Each s In con.Children
            Gravar "SESSAO " & s.Id & " | transacao " & s.Info.Transaction & " | idioma " & s.Info.Language
            If InStr(UCase(s.Info.Transaction), "CTE") > 0 Then
                For Each w In s.Children
                    Gravar "  JANELA " & w.Id & " | " & w.Type & " | " & w.Text
                    Set dic = CreateObject("Scripting.Dictionary")
                    Grades w, dic
                    For Each k In dic.Keys
                        Set g = dic(k)
                        Gravar "    GRADE " & g.Id & " | linhas " & g.RowCount
                        For Each c In g.ColumnOrder
                            Gravar "      COLUNA " & c & " | " & TitulosDe(g, c) & " | linha 1: " & Celula(g, 0, c)
                        Next
                        For i = 0 To g.ToolbarButtonCount - 1
                            Gravar "      BOTAO " & g.GetToolbarButtonId(i) & " | " & g.GetToolbarButtonText(i) & " | " & g.GetToolbarButtonTooltip(i)
                        Next
                    Next
                Next
            End If
        Next
    Next
End Sub
'''


def gerar(modo, pedido="", linha="", lista=(), pausa=10, tempo=180):
    """Monta o .vbs. Só entram dígitos nos campos vindos da tela."""
    for v in (pedido, linha, *lista):
        if v and not re.fullmatch(r"[0-9]+", v):
            raise ValueError("Use apenas números.")
    txt = VBS
    for k, v in {"MODO": modo, "PEDIDO": pedido, "LINHA": linha, "LISTA": ",".join(lista),
                 "PAUSA": int(pausa), "TEMPO": int(tempo)}.items():
        txt = txt.replace(f"@@{k}@@", str(v))
    return txt.replace("\r\n", "\n").replace("\n", "\r\n").encode("ascii")


def ler_lista(texto):
    """Aceita números separados por linha, espaço, vírgula ou ponto e vírgula."""
    itens = [t for t in re.split(r"[\s,;]+", texto.strip()) if t]
    ruins = [t for t in itens if not re.fullmatch(r"[0-9]{1,9}", t)]
    bons = list(dict.fromkeys(t.lstrip("0") for t in itens if t not in ruins))
    return [b for b in bons if b], ruins


def main():
    st.set_page_config(page_title="Lançador de CT-e", page_icon="🚚")
    st.title("Lançador de CT-e")
    st.caption("Clica no CT-e, informa pedido e linha, aperta Continue, espera e vai para o próximo.")

    aba2, aba3, aba1 = st.tabs(["Lançar", "Conferir log", "Deu erro?"])

    with aba1:
        st.write("Se o script parar ou não reconhecer a tela, rode o diagnóstico. Ele só lê, não altera nada.")
        st.markdown(
            "1. No SAP, abra o monitor e clique em um CT-e, deixando a janela **CT-e Details** aberta.\n"
            "2. Baixe o arquivo e dê dois cliques nele.\n"
            "3. O resultado aparece na área de trabalho, como `diagnostico_cte_...txt`."
        )
        st.download_button("Baixar diagnóstico", gerar("DIAG"), "diagnostico_cte.vbs", "text/plain")

    with aba2:
        c1, c2 = st.columns(2)
        pedido = c1.text_input("Pedido", placeholder="10 dígitos", max_chars=10).strip()
        linha = c2.text_input("Linha", value="10", max_chars=5).strip()
        quais = st.radio("Quais CT-e?", ["Todos os pendentes na tela", "Só os que eu informar"])
        lista, ruins = [], []
        if quais.startswith("Só"):
            lista, ruins = ler_lista(st.text_area("Números dos CT-e", placeholder="Um por linha"))
            st.caption(f"{len(lista)} CT-e informado(s)")
            if ruins:
                st.error("Não reconheci: " + ", ".join(ruins[:5]))
        modo = st.radio("Modo", ["Teste: só 1 CT-e", "Lote: todos os selecionados"])
        with st.expander("Ajustes"):
            pausa = st.number_input("Perguntar se continua a cada quantos CT-e (0 = nunca)", 0, 500, 10)
            tempo = st.number_input("Tempo máximo por CT-e, em segundos", 30, 900, 180)

        erros = []
        if not re.fullmatch(r"[0-9]{10}", pedido):
            erros.append("Informe o pedido com 10 dígitos.")
        if not re.fullmatch(r"[0-9]{1,5}", linha) or not linha.strip("0"):
            erros.append("Informe a linha do pedido.")
        if quais.startswith("Só") and (not lista or ruins):
            erros.append("Revise a lista de CT-e.")
        if erros:
            st.info(" ".join(erros))
        else:
            teste = modo.startswith("Teste")
            st.download_button(
                "Baixar teste" if teste else "Baixar lote",
                gerar("TESTE" if teste else "LOTE", pedido, linha, lista, pausa, tempo),
                f"lancar_cte_{'teste' if teste else 'lote'}_{pedido}.vbs", "text/plain", type="primary")
            st.markdown(
                "Deixe a lista do monitor aberta, com o vencimento já replicado e o *Continue* em massa já feito. "
                "Feche a janela de detalhes, dê dois cliques no arquivo e confirme."
            )

    with aba3:
        arq = st.file_uploader("Log gerado na área de trabalho", type="csv")
        if arq:
            linhas = list(csv.DictReader(io.StringIO(arq.getvalue().decode("cp1252", "replace")), delimiter=";"))
            if not linhas or "resultado" not in linhas[0]:
                st.error("Este arquivo não parece ser um log do lançador.")
            else:
                feitos = sum(l["resultado"] == "LANCADO" for l in linhas)
                antes = sum(l["resultado"] == "JA LANCADO" for l in linhas)
                a, b, c = st.columns(3)
                a.metric("Lançados", feitos)
                b.metric("Já estavam lançados", antes)
                c.metric("Para verificar", len(linhas) - feitos - antes)
                st.dataframe(linhas, hide_index=True)


if __name__ == "__main__":
    main()
