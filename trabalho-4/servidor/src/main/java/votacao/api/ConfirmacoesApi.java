package votacao.api;

import io.javalin.Javalin;
import java.io.BufferedReader;
import java.io.IOException;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import votacao.modelo.Candidato;
import votacao.servico.EstadoNotificacoes;

public final class ConfirmacoesApi {
    private final EstadoNotificacoes estado;

    public ConfirmacoesApi(EstadoNotificacoes estado) {
        this.estado = estado;
    }

    public void registrarRotas(Javalin app) {
        app.get("/candidatos", ctx -> {
            String clienteId = ctx.queryParam("clienteId");
            List<String> votacoes = estado.ler(i -> i.votacoesAssinadas(clienteId));
            Map<String, List<Candidato>> catalogo = carregarCatalogo();
            ctx.json(votacoes.stream()
                    .map(id -> new CandidatosDaVotacao(id, catalogo.getOrDefault(id, List.of())))
                    .toList());
        });

        app.post("/confirmacoes", ctx -> {
            var pedido = ctx.bodyAsClass(ConfirmacaoRequest.class);
            var assinatura = estado.executar(i ->
                    i.registrarVotoConfirmado(pedido.clienteId(), pedido.votacaoId()));
            ctx.status(200).json(assinatura);
        });
    }

    private Map<String, List<Candidato>> carregarCatalogo() throws IOException {
        var arquivo = ConfirmacoesApi.class.getResourceAsStream("/candidatos.txt");
        if (arquivo == null) {
            throw new IOException("Arquivo candidatos.txt indisponível.");
        }
        var catalogo = new HashMap<String, List<Candidato>>();
        try (var leitor = new BufferedReader(new InputStreamReader(arquivo, StandardCharsets.UTF_8))) {
            for (String linha = leitor.readLine(); linha != null; linha = leitor.readLine()) {
                if (linha.isBlank()) {
                    continue;
                }
                String[] campos = linha.split(";", -1);
                if (campos.length != 4 || campos[0].isBlank() || campos[1].isBlank()
                        || campos[2].isBlank() || campos[3].isBlank()) {
                    throw new IOException("Linha inválida em candidatos.txt.");
                }
                var candidato = new Candidato(campos[2].strip(), campos[1].strip(), campos[3].strip());
                catalogo.computeIfAbsent(campos[0].strip(), id -> new ArrayList<>()).add(candidato);
            }
        }
        return catalogo;
    }

    public record CandidatosDaVotacao(String votacaoId, List<Candidato> candidatos) {}

    public record ConfirmacaoRequest(String clienteId, String votacaoId) {}
}
