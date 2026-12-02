import { createInterface } from "node:readline";

const base = (process.env.VOTACAO_API || "http://127.0.0.1:8080").replace(
  /\/$/,
  "",
);

const ajuda = [
  "candidatos [cliente]",
  "confirmar <cliente> <votacao>",
  "assinar <cliente> <grupo>",
  "publicar <VOTACAO|NOTIFICACAO> <topico> <categoria> <texto>",
  "consultar <id-assinatura>",
  "acompanhar <cliente> <tipo/topico>",
  "acompanhar <id-assinatura>",
  "parar-acompanhamento",
  "cancelar <id-assinatura>",
  "ajuda",
  "sair",
].join("\n");

async function requisicao(metodo, caminho, dados) {
  const resposta = await fetch(base + caminho, {
    method: metodo,
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(dados),
    signal: AbortSignal.timeout(5000),
  });
  const corpo = await resposta.text();
  if (!resposta.ok) {
    throw new Error("HTTP " + resposta.status + ": " + corpo);
  }
  return corpo ? JSON.parse(corpo) : null;
}

function publicar([tipoTopico, nomeTopico, categoria, ...palavras]) {
  if (!tipoTopico || !nomeTopico || !categoria || !palavras.length) {
    throw new Error(
      "Uso: publicar <tipo-do-topico> <topico> <categoria> <texto>",
    );
  }
  return requisicao("POST", "/publicacoes", {
    tipoTopico,
    nomeTopico,
    categoria,
    texto: palavras.join(" "),
  });
}

function rotaAssinatura(id) {
  return "/assinaturas/" + encodeURIComponent(id);
}

async function resolverAssinatura(clienteId, rotulo) {
  const separador = rotulo.indexOf("/");
  if (separador < 1 || separador === rotulo.length - 1) {
    throw new Error("Uso: acompanhar <cliente> <tipo/topico>");
  }
  const consulta = new URLSearchParams({
    clienteId,
    tipoTopico: rotulo.slice(0, separador),
    nomeTopico: rotulo.slice(separador + 1),
  });
  const resultado = await requisicao("GET", "/assinaturas?" + consulta);
  return resultado.id;
}

async function consultar(id, silencioso = false) {
  const eventos = await requisicao("POST", rotaAssinatura(id) + "/consultas");
  if (!eventos.length && !silencioso) {
    console.log("Sem avisos.");
  }
  for (const { topico, mensagem } of eventos) {
    console.log(
      "[" +
        topico.tipo +
        "/" +
        topico.id +
        "] [" +
        mensagem.tipo +
        "] " +
        mensagem.mensagem,
    );
  }
}

async function main() {
  const entrada = createInterface({
    input: process.stdin,
    output: process.stdout,
    crlfDelay: Infinity,
  });
  let entradaFechada = false;
  entrada.on("close", () => {
    entradaFechada = true;
  });
  let assinatura = null;
  let clienteAtual = null;
  let consultaEmAndamento = null;
  const intervalo = setInterval(async () => {
    if (assinatura === null || consultaEmAndamento !== null) {
      return;
    }
    const id = assinatura;
    consultaEmAndamento = id;
    try {
      await consultar(id, true);
    } catch (erro) {
      console.error(erro.message);
      if (assinatura === id) {
        assinatura = null;
        console.log(
          "Acompanhamento interrompido. Use acompanhar para retomar.",
        );
      }
    } finally {
      consultaEmAndamento = null;
    }
  }, 2000);

  console.log("Cliente de notificações. Comandos: ajuda, sair.");
  entrada.setPrompt("> ");
  entrada.prompt();
  try {
    for await (const linha of entrada) {
      const texto = linha.trim();
      const [comando, ...args] = texto.split(/\s+/);
      const [primeiro, segundo] = args;
      try {
        if (!texto) {
          continue;
        }
        if (comando === "sair" && args.length === 0) {
          break;
        }
        if (comando === "ajuda" && args.length === 0) {
          console.log(ajuda);
        } else if (comando === "candidatos" && args.length <= 1) {
          const clienteId = primeiro ?? clienteAtual;
          if (clienteId === null) {
            console.log("Uso: candidatos <cliente>");
            continue;
          }
          const consulta = new URLSearchParams({ clienteId });
          const votacoes = await requisicao("GET", "/candidatos?" + consulta);
          if (!votacoes.length) {
            console.log("Nenhuma votação assinada.");
          }
          for (const { votacaoId, candidatos } of votacoes) {
            console.log("Votação: " + votacaoId);
            if (!candidatos.length) {
              console.log("Nenhum candidato cadastrado.");
            }
            for (const { numero, nome, partido } of candidatos) {
              console.log(numero + " - " + nome + " (" + partido + ")");
            }
          }
        } else if (comando === "publicar") {
          const resultado = await publicar(args);
          console.log(
            "Publicação registrada para " +
              resultado.destinatarios +
              " assinatura(s).",
          );
        } else if (
          (comando === "confirmar" || comando === "assinar") &&
          args.length === 2
        ) {
          const resultado =
            comando === "confirmar"
              ? await requisicao("POST", "/confirmacoes", {
                  clienteId: primeiro,
                  votacaoId: segundo,
                })
              : await requisicao("POST", "/assinaturas", {
                  clienteId: primeiro,
                  nomeTopico: segundo,
                });
          clienteAtual = primeiro;
          console.log("ID da assinatura: " + resultado.id);
          if (comando === "confirmar") {
            assinatura = resultado.id;
            console.log("Acompanhando " + assinatura + ".");
          }
        } else if (comando === "acompanhar" && args.length === 2) {
          assinatura = await resolverAssinatura(primeiro, segundo);
          clienteAtual = primeiro;
          console.log("Acompanhando " + segundo + ".");
        } else if (comando === "acompanhar" && args.length === 1) {
          assinatura = primeiro;
          console.log("Acompanhando " + assinatura + ".");
        } else if (comando === "parar-acompanhamento" && args.length === 0) {
          assinatura = null;
          console.log("Acompanhamento interrompido.");
        } else if (comando === "consultar" && args.length === 1) {
          if (assinatura === primeiro || consultaEmAndamento === primeiro) {
            console.log("A assinatura já está em acompanhamento.");
          } else {
            await consultar(primeiro);
          }
        } else if (comando === "cancelar" && args.length === 1) {
          if (assinatura === primeiro) {
            assinatura = null;
          }
          await requisicao("DELETE", rotaAssinatura(primeiro));
          console.log("Assinatura cancelada.");
        } else {
          console.log("Comando ou argumentos inválidos. Digite ajuda.");
        }
      } catch (erro) {
        console.error(erro.message);
      } finally {
        if (!entradaFechada && (comando !== "sair" || args.length !== 0)) {
          entrada.prompt();
        }
      }
    }
  } finally {
    clearInterval(intervalo);
    entrada.close();
  }
}

try {
  await main();
} catch (erro) {
  console.error(erro.message);
  process.exitCode = 1;
}
