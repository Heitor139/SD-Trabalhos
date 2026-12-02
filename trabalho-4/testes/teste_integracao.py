import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
JAR = ROOT / "servidor/target/notificacoes-api.jar"


def verificar(pasta):
    with socket.socket() as socket_local:
        socket_local.bind(("127.0.0.1", 0))
        porta = socket_local.getsockname()[1]
    base = f"http://127.0.0.1:{porta}"
    env = {**os.environ, "VOTACAO_API": base, "PYTHONUTF8": "1"}
    log = pasta / "servidor.log"

    def pedido(metodo, rota, corpo=None, status=200):
        dados = None if corpo is None else json.dumps(corpo).encode("utf-8")
        requisicao = Request(base + rota, data=dados, method=metodo,
                             headers={"Content-Type": "application/json"})
        try:
            with urlopen(requisicao, timeout=5) as resposta:
                codigo, conteudo = resposta.status, resposta.read()
        except HTTPError as erro:
            codigo, conteudo = erro.code, erro.read()
        assert codigo == status, (rota, codigo, conteudo)
        return json.loads(conteudo) if conteudo else None

    def iniciar():
        with log.open("ab") as saida:
            processo = subprocess.Popen([
                "java", f"-Dservidor.porta={porta}", f"-Dservidor.estado={pasta / 'estado.bin'}",
                "-jar", str(JAR),
            ], stdout=saida, stderr=subprocess.STDOUT)
        try:
            limite = time.monotonic() + 35
            while processo.poll() is None and time.monotonic() < limite:
                try:
                    if pedido("GET", "/saude") == {"status": "ok"}:
                        return processo
                except (URLError, TimeoutError):
                    time.sleep(0.1)
            raise AssertionError(log.read_text(encoding="utf-8", errors="replace"))
        except BaseException:
            parar(processo)
            raise

    def parar(processo):
        if processo.poll() is None:
            processo.terminate()
        processo.wait(timeout=10)

    def confirmar(cliente, votacao):
        return pedido("POST", "/confirmacoes", {"clienteId": cliente, "votacaoId": votacao})["id"]

    def publicar(tipo, topico, categoria, texto):
        return pedido("POST", "/publicacoes", {
            "tipoTopico": tipo, "nomeTopico": topico, "categoria": categoria, "texto": texto,
        })["destinatarios"]

    python = [sys.executable, str(ROOT / "clientes/python/assinante.py")]
    node = ["node", str(ROOT / "clientes/javascript/publicar.mjs")]

    def consultar(identificador):
        return pedido("POST", f"/assinaturas/{identificador}/consultas")

    servidor = iniciar()
    try:
        catalogo = {}
        arquivo = ROOT / "servidor/dados/candidatos.txt"
        for linha in arquivo.read_text(encoding="utf-8").splitlines():
            if linha.strip():
                votacao, numero, nome, partido = (campo.strip() for campo in linha.split(";"))
                catalogo.setdefault(votacao, []).append({"numero": numero, "nome": nome, "partido": partido})

        def candidatos(cliente):
            return pedido("GET", "/candidatos?clienteId=" + cliente)

        ana = confirmar("ana", "turma")
        assert confirmar("ana", "turma") == ana
        caio = confirmar("caio", "turma")
        bia = confirmar("bia", "diretoria")
        grupo = pedido("POST", "/assinaturas", {"clienteId": "ana", "nomeTopico": "turma"})["id"]

        assert candidatos("ana") == [{"votacaoId": "turma", "candidatos": catalogo["turma"]}]
        assert candidatos("bia") == [{"votacaoId": "diretoria", "candidatos": catalogo["diretoria"]}]
        pedido("POST", "/assinaturas", {"clienteId": "somente-grupo", "nomeTopico": "diretoria"})
        assert candidatos("somente-grupo") == []

        assert publicar("VOTACAO", "turma", "ALERTA", "Aviso da turma") == 2
        assert publicar("VOTACAO", "diretoria", "ALERTA", "Aviso da diretoria") == 1
        assert publicar("NOTIFICACAO", "turma", "NOTIFICACAO", "Aviso do grupo") == 1

        confirmar("ana", "diretoria")
        assert candidatos("ana") == [
            {"votacaoId": nome, "candidatos": catalogo[nome]} for nome in ("diretoria", "turma")
        ]

        for nome, programa in (("Python", python), ("JavaScript", node)):
            topico = f"teste-sessao-{nome}"
            saida = pasta / f"cliente-{nome}.log"
            with saida.open("wb") as log_cliente:
                sessao = subprocess.Popen(programa, env=env, stdin=subprocess.PIPE,
                                          stdout=log_cliente, stderr=subprocess.STDOUT,
                                          text=True, encoding="utf-8")
            try:
                sessao.stdin.write(f"candidatos bia\nconfirmar demo {topico}\ncandidatos\n")
                sessao.stdin.flush()
                limite = time.monotonic() + 15
                while f"Votação: {topico}".encode("utf-8") not in saida.read_bytes():
                    if time.monotonic() >= limite:
                        raise AssertionError(saida.read_text(encoding="utf-8"))
                    time.sleep(0.1)

                primeiro = catalogo["diretoria"][0]
                linha = f"{primeiro['numero']} - {primeiro['nome']} ({primeiro['partido']})"
                assert linha.encode("utf-8") in saida.read_bytes()
                assert catalogo["turma"][0]["nome"].encode("utf-8") not in saida.read_bytes()
                publicador = node if nome == "Python" else python
                publicacao = subprocess.run(
                    publicador, env=env, input=f"publicar VOTACAO {topico} ALERTA Aviso na sessao\nsair\n",
                    capture_output=True, text=True, encoding="utf-8", timeout=15,
                )
                assert publicacao.returncode == 0 and "1 assinatura(s)." in publicacao.stdout, publicacao
                limite = time.monotonic() + 15
                while time.monotonic() < limite:
                    if f"[VOTACAO/{topico}] [ALERTA] Aviso na sessao".encode("utf-8") in saida.read_bytes():
                        break
                    time.sleep(0.1)
                else:
                    raise AssertionError(saida.read_text(encoding="utf-8"))
                assert sessao.poll() is None
                pedido("POST", "/assinaturas", {"clienteId": "demo", "nomeTopico": topico})
                sessao.stdin.write(f"acompanhar demo NOTIFICACAO/{topico}\n")
                sessao.stdin.flush()
                assert publicar("NOTIFICACAO", topico, "ALERTA", "Aviso do topico escolhido") == 1
                limite = time.monotonic() + 15
                aviso = f"[NOTIFICACAO/{topico}] [ALERTA] Aviso do topico escolhido".encode("utf-8")
                while aviso not in saida.read_bytes():
                    if time.monotonic() >= limite:
                        raise AssertionError(saida.read_text(encoding="utf-8"))
                    time.sleep(0.1)
                sessao.communicate("parar-acompanhamento\nsair\n", timeout=10)
                assert sessao.returncode == 0
            finally:
                parar(sessao)
            print(f"OK: sessao {nome}, confirmacao seguida de entrega automatica entre clientes.")

        parar(servidor)
        servidor = iniciar()
        busca = "/assinaturas?clienteId=ana&tipoTopico=VOTACAO&nomeTopico=turma"
        assert pedido("GET", busca)["id"] == ana
        pedido("GET", busca.replace("ana", "inexistente"), status=404)
        lote = consultar(ana)
        assert len(lote) == 1 and lote[0]["mensagem"]["mensagem"] == "Aviso da turma"
        assert [e["mensagem"]["mensagem"] for e in consultar(caio)] == ["Aviso da turma"]
        assert [e["mensagem"]["mensagem"] for e in consultar(bia)] == ["Aviso da diretoria"]
        assert [e["mensagem"]["mensagem"] for e in consultar(grupo)] == ["Aviso do grupo"]
        assert consultar(ana) == []

        pedido("DELETE", f"/assinaturas/{ana}", status=204)
        pedido("POST", f"/assinaturas/{ana}/consultas", status=404)
        assert candidatos("ana") == [{"votacaoId": "diretoria", "candidatos": catalogo["diretoria"]}]
        pedido("POST", "/publicacoes", {"tipoTopico": "VOTACAO", "nomeTopico": "turma",
                                       "categoria": "INVALIDA", "texto": "x"}, status=400)
        pedido("POST", "/confirmacoes", {}, status=400)
        print("OK: clientes HTTP, roteamento, retenção após reinício, consumo, cancelamento e validação.")
    finally:
        parar(servidor)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="teste-rest-") as diretorio:
        verificar(Path(diretorio))
