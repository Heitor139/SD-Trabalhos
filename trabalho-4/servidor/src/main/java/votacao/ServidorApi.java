package votacao;

import io.javalin.Javalin;
import java.io.IOException;
import java.nio.file.Path;
import java.util.Map;
import java.util.NoSuchElementException;
import votacao.api.AssinaturasApi;
import votacao.api.ConfirmacoesApi;
import votacao.api.PublicacoesApi;
import votacao.servico.EstadoNotificacoes;

public final class ServidorApi {
    public static void main(String[] args) throws IOException {
        String host = System.getProperty("servidor.host", "127.0.0.1");
        int porta = Integer.getInteger("servidor.porta", 8080);
        Path arquivo = Path.of(System.getProperty("servidor.estado", "dados/estado.bin"));
        criar(new EstadoNotificacoes(arquivo)).start(host, porta);
    }

    static Javalin criar(EstadoNotificacoes estado) {
        var app = Javalin.create();
        app.exception(IllegalArgumentException.class, (erro, ctx) ->
                ctx.status(400).json(Map.of("erro", erro.getMessage())));
        app.exception(NoSuchElementException.class, (erro, ctx) ->
                ctx.status(404).json(Map.of("erro", erro.getMessage())));
        app.exception(IOException.class, (erro, ctx) -> {
            System.err.println(erro.getMessage());
            ctx.status(500).json(Map.of("erro", "Falha ao acessar o estado."));
        });

        app.get("/saude", ctx -> ctx.json(Map.of("status", "ok")));

        new ConfirmacoesApi(estado).registrarRotas(app);
        new AssinaturasApi(estado).registrarRotas(app);
        new PublicacoesApi(estado).registrarRotas(app);

        return app;
    }
}
