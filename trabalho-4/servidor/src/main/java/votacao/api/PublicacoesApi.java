package votacao.api;

import io.javalin.Javalin;
import java.util.Map;
import votacao.modelo.Alerta;
import votacao.modelo.Evento;
import votacao.modelo.Mensagem;
import votacao.modelo.Notificacao;
import votacao.modelo.Topico;
import votacao.servico.EstadoNotificacoes;

public final class PublicacoesApi {
    private final EstadoNotificacoes estado;

    public PublicacoesApi(EstadoNotificacoes estado) {
        this.estado = estado;
    }

    public void registrarRotas(Javalin app) {
        app.post("/publicacoes", ctx -> {
            var pedido = ctx.bodyAsClass(PublicacaoRequest.class);
            var topico = new Topico(pedido.tipoTopico(), pedido.nomeTopico());
            var evento = new Evento(topico, criarMensagem(pedido.categoria(), pedido.texto()));
            int destinatarios = estado.executar(i -> i.publicar(evento));
            ctx.status(200).json(Map.of("destinatarios", destinatarios));
        });
    }

    private static Mensagem criarMensagem(String categoria, String texto) {
        if (categoria == null || texto == null || texto.isBlank()) {
            throw new IllegalArgumentException("Informe a categoria e o texto do aviso.");
        }
        return switch (categoria) {
            case Mensagem.ALERTA -> new Alerta(texto);
            case Mensagem.NOTIFICACAO -> new Notificacao(texto);
            case Mensagem.ATUALIZACAO -> new Mensagem(categoria, texto);
            default -> throw new IllegalArgumentException("Categoria de mensagem inválida.");
        };
    }

    public record PublicacaoRequest(Topico.Tipo tipoTopico, String nomeTopico, String categoria, String texto) {}
}
