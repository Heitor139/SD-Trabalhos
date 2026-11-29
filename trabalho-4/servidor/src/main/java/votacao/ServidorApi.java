Javalin app = Javalin.create().start(8080);

app.get("/candidatos", ctx ->
    ctx.json(intermediario.listarCandidatos())
);

app.post("/assinaturas", ctx -> {
    AssinaturaRequest requisicao =
        ctx.bodyAsClass(AssinaturaRequest.class);

    ctx.status(201).json(intermediario.assinar(
        requisicao.clienteId(),
        requisicao.tipoTopico(),
        requisicao.nomeTopico()
    ));
});

app.post("/publicacoes", ctx -> {
    PublicacaoRequest requisicao =
        ctx.bodyAsClass(PublicacaoRequest.class);

    intermediario.publicar(
        requisicao.tipoTopico(),
        requisicao.nomeTopico(),
        requisicao.categoria(),
        requisicao.texto()
    );

    ctx.status(202).json(Map.of(
        "status", "publicado"
    ));
});