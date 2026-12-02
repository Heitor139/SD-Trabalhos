import argparse
import json
import os
import sys
from threading import Event, Thread
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen


AJUDA = """Comandos disponíveis:
  candidatos [cliente]
  confirmar <cliente> <votacao>
  assinar <cliente> <grupo>
  publicar <VOTACAO|NOTIFICACAO> <topico> <categoria> <texto>
  consultar <id-assinatura>
  acompanhar <cliente> <tipo/topico>
  acompanhar <id-assinatura>
  parar-acompanhamento
  cancelar <id-assinatura>
  ajuda
  sair"""


def criar_parser():
    parser = argparse.ArgumentParser(description="Cliente de avisos de votação.")
    comandos = parser.add_subparsers(dest="comando", required=True)
    comandos.add_parser("candidatos").add_argument("cliente", nargs="?")
    confirmar = comandos.add_parser("confirmar")
    confirmar.add_argument("cliente")
    confirmar.add_argument("votacao")
    assinar = comandos.add_parser("assinar")
    assinar.add_argument("cliente")
    assinar.add_argument("topico")
    publicar = comandos.add_parser("publicar")
    publicar.add_argument("tipo_topico")
    publicar.add_argument("topico")
    publicar.add_argument("categoria")
    publicar.add_argument("texto", nargs="+")
    for nome in ("consultar", "cancelar"):
        comandos.add_parser(nome).add_argument("assinatura")
    return parser


def executar(args, acompanhamento=False):
    corpo = None
    metodo = "POST"
    if args.comando == "candidatos":
        caminho = "/candidatos?" + urlencode({"clienteId": args.cliente})
        metodo = "GET"
    elif args.comando == "confirmar":
        caminho = "/confirmacoes"
        corpo = {"clienteId": args.cliente, "votacaoId": args.votacao}
    elif args.comando == "assinar":
        caminho = "/assinaturas"
        corpo = {"clienteId": args.cliente, "nomeTopico": args.topico}
    elif args.comando == "publicar":
        caminho = "/publicacoes"
        corpo = {"tipoTopico": args.tipo_topico, "nomeTopico": args.topico,
                 "categoria": args.categoria, "texto": " ".join(args.texto)}
    else:
        caminho = "/assinaturas/" + quote(args.assinatura, safe="")
        if args.comando == "consultar":
            caminho += "/consultas"
        else:
            metodo = "DELETE"

    try:
        conteudo = requisitar(metodo, caminho, corpo)
        assinatura = mostrar_resultado(args.comando, conteudo, acompanhamento)
    except HTTPError as erro:
        print(f"HTTP {erro.code}: {erro.read().decode('utf-8')}", file=sys.stderr, flush=True)
        return False, None
    except (URLError, TimeoutError) as erro:
        print(f"Falha na API: {erro}", file=sys.stderr, flush=True)
        return False, None
    return True, assinatura


def requisitar(metodo, caminho, corpo=None):
    base = os.getenv("VOTACAO_API", "http://127.0.0.1:8080").rstrip("/")
    dados = json.dumps(corpo).encode("utf-8") if corpo is not None else None
    pedido = Request(base + caminho, data=dados, method=metodo,
                     headers={"Content-Type": "application/json"})
    with urlopen(pedido, timeout=5) as resposta:
        return resposta.read().decode("utf-8")


def resolver_assinatura(cliente, rotulo):
    tipo, separador, topico = rotulo.partition("/")
    if not separador or not tipo or not topico:
        print("Uso: acompanhar <cliente> <tipo/topico>")
        return None
    consulta = urlencode({"clienteId": cliente, "tipoTopico": tipo, "nomeTopico": topico})
    try:
        return json.loads(requisitar("GET", "/assinaturas?" + consulta))["id"]
    except HTTPError as erro:
        print(f"HTTP {erro.code}: {erro.read().decode('utf-8')}", file=sys.stderr)
    except (URLError, TimeoutError) as erro:
        print(f"Falha na API: {erro}", file=sys.stderr)
    return None


def mostrar_resultado(comando, conteudo, acompanhamento):
    if comando == "cancelar":
        print("Assinatura cancelada.", flush=True)
        return
    dados = json.loads(conteudo)
    if comando in ("confirmar", "assinar"):
        print(f"ID da assinatura: {dados['id']}", flush=True)
        return dados["id"]
    elif comando == "candidatos":
        if not dados:
            print("Nenhuma votação assinada.")
        for votacao in dados:
            print(f"Votação: {votacao['votacaoId']}")
            if not votacao["candidatos"]:
                print("Nenhum candidato cadastrado.")
            for candidato in votacao["candidatos"]:
                print(f"{candidato['numero']} - {candidato['nome']} ({candidato['partido']})")
    elif comando == "publicar":
        print(f"Publicação registrada para {dados['destinatarios']} assinatura(s).", flush=True)
    else:
        if not dados and not acompanhamento:
            print("Sem avisos.", flush=True)
        for evento in dados:
            topico = evento["topico"]
            mensagem = evento["mensagem"]
            texto = f"[{topico['tipo']}/{topico['id']}] [{mensagem['tipo']}] {mensagem['mensagem']}"
            print(texto, flush=True)


def sessao(parser):
    sair = Event()
    acompanhada = None
    cliente_atual = None

    def acompanhar():
        nonlocal acompanhada
        while not sair.wait(2):
            assinatura = acompanhada
            if assinatura is not None:
                args = argparse.Namespace(comando="consultar", assinatura=assinatura)
                sucesso, _ = executar(args, acompanhamento=True)
                if not sucesso:
                    if acompanhada == assinatura:
                        acompanhada = None
                        print("Acompanhamento interrompido. Use acompanhar para retomar.", flush=True)

    tarefa = Thread(target=acompanhar, daemon=True)
    tarefa.start()
    print("Cliente de notificações. Comandos: ajuda, sair.", flush=True)
    try:
        while True:
            partes = input("> ").split(maxsplit=4)
            if not partes:
                continue
            if partes == ["sair"]:
                return 0
            if partes == ["ajuda"]:
                print(AJUDA)
            elif partes == ["parar-acompanhamento"]:
                acompanhada = None
                print("Acompanhamento interrompido.")
            elif partes[0] == "acompanhar":
                if len(partes) == 3:
                    assinatura = resolver_assinatura(partes[1], partes[2])
                    if assinatura is None:
                        continue
                    acompanhada = assinatura
                    cliente_atual = partes[1]
                    print(f"Acompanhando {partes[2]}.", flush=True)
                elif len(partes) == 2:
                    acompanhada = partes[1]
                    print(f"Acompanhando {acompanhada}.", flush=True)
                else:
                    print("Uso: acompanhar <cliente> <tipo/topico> ou acompanhar <id-assinatura>")
            else:
                try:
                    args = parser.parse_args(partes)
                except SystemExit:
                    continue
                if args.comando in ("cancelar", "consultar") and args.assinatura == acompanhada:
                    if args.comando == "consultar":
                        print("A assinatura já está em acompanhamento.")
                        continue
                    acompanhada = None
                if args.comando == "candidatos":
                    args.cliente = args.cliente or cliente_atual
                    if args.cliente is None:
                        print("Uso: candidatos <cliente>")
                        continue
                sucesso, assinatura = executar(args)
                if sucesso and args.comando in ("confirmar", "assinar"):
                    cliente_atual = args.cliente
                if sucesso and args.comando == "confirmar":
                    acompanhada = assinatura
                    print(f"Acompanhando {acompanhada}.", flush=True)
    except (EOFError, KeyboardInterrupt):
        print()
        return 0
    finally:
        sair.set()
        tarefa.join()


def main():
    return sessao(criar_parser())


if __name__ == "__main__":
    sys.exit(main())
