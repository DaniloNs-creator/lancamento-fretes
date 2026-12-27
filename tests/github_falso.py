"""API de issues do GitHub em memória."""
import copy
import threading


class GitHubFalso:
    def __init__(self):
        self.issues, self.trava, self.chamadas, self.falhar = [], threading.RLock(), 0, 0

    def __call__(self, metodo, caminho, dados=None):
        from robo.fila import ErroFila
        with self.trava:
            self.chamadas += 1
            if self.falhar:
                self.falhar -= 1
                raise ErroFila("Sem conexão com o GitHub.")
            rota, _, q = caminho.partition("?")
            p = rota.strip("/").split("/")
            if metodo == "POST" and len(p) == 1:
                self.issues.append({"number": len(self.issues) + 1, "state": "open", "comments": 0, **dados})
                r = self.issues[-1]
            elif metodo == "GET" and len(p) == 1:
                r = [i for i in self.issues if f"state={i['state']}" in q]
                r = r[::-1] if "direction=desc" in q else r
            else:
                r = self.issues[int(p[1]) - 1]
                if metodo == "PATCH":
                    r.update(dados)
                elif metodo == "POST":
                    r["comments"] += 1
            return copy.deepcopy(r)
