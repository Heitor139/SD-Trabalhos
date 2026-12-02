package votacao.api;

import io.javalin.Javalin;
import votacao.modelo.Topico;
import votacao.servico.EstadoNotificacoes;

public final class AssinaturasApi {
    private final EstadoNotificacoes estado;

    public AssinaturasApi(EstadoNotificacoes estado) {
        this.estado = estado;
    }

    public void registrarRotas(Javalin app) {
        app.get("/assinaturas", ctx -> {
            String clienteId = ctx.queryParam("clienteId");
            String tipoTopico = ctx.queryParam("tipoTopico");
            if (tipoTopico == null) {
                throw new IllegalArgumentException("Informe o tipo do tópico.");
            }
            var topico = new Topico(Topico.Tipo.valueOf(tipoTopico), ctx.queryParam("nomeTopico"));
            ctx.json(estado.ler(i -> i.buscarAssinatura(clienteId, topico)));
        });

        app.post("/assinaturas", ctx -> {
            var pedido = ctx.bodyAsClass(AssinaturaRequest.class);
            var topico = new Topico(Topico.Tipo.NOTIFICACAO, pedido.nomeTopico());
            var assinatura = estado.executar(i -> i.assinar(pedido.clienteId(), topico));
            ctx.status(200).json(assinatura);
        });

        app.post("/assinaturas/{id}/consultas", ctx -> {
            String id = ctx.pathParam("id");
            ctx.json(estado.executar(i -> i.consultarEventos(id)));
        });

        app.delete("/assinaturas/{id}", ctx -> {
            String id = ctx.pathParam("id");
            estado.executar(i -> {
                i.cancelarAssinatura(id);
                return null;
            });
            ctx.status(204);
        });
    }

    public record AssinaturaRequest(String clienteId, String nomeTopico) {}
}
