package votacao.servico;

import java.io.IOException;
import java.io.ObjectInputFilter;
import java.io.ObjectInputStream;
import java.io.ObjectOutputStream;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardCopyOption;
import java.util.function.Function;

public final class EstadoNotificacoes {
    private static final ObjectInputFilter FILTRO = ObjectInputFilter.Config.createFilter(
            "votacao.servico.Intermediario;votacao.modelo.*;java.util.HashMap;"
                    + "java.util.Map$Entry;java.util.ArrayList;java.lang.Enum;java.lang.Object;!*");

    private final Path arquivo;

    public EstadoNotificacoes(Path arquivo) throws IOException {
        this.arquivo = arquivo.toAbsolutePath();
        Files.createDirectories(this.arquivo.getParent());
    }

    public synchronized <T> T executar(Function<Intermediario, T> operacao) throws IOException {
        Intermediario intermediario = carregar();
        T resultado = operacao.apply(intermediario);
        salvar(intermediario);
        return resultado;
    }

    public synchronized <T> T ler(Function<Intermediario, T> consulta) throws IOException {
        return consulta.apply(carregar());
    }

    private Intermediario carregar() throws IOException {
        if (Files.notExists(arquivo)) {
            return new Intermediario();
        }
        try (var entrada = new ObjectInputStream(Files.newInputStream(arquivo))) {
            entrada.setObjectInputFilter(FILTRO);
            if (entrada.readObject() instanceof Intermediario estado) {
                return estado;
            }
            throw new IOException("Arquivo de estado inválido.");
        } catch (ClassNotFoundException erro) {
            throw new IOException("Não foi possível ler o estado.", erro);
        }
    }

    private void salvar(Intermediario intermediario) throws IOException {
        Path temporario = Files.createTempFile(arquivo.getParent(), "estado-", ".tmp");
        try {
            try (var saida = new ObjectOutputStream(Files.newOutputStream(temporario))) {
                saida.writeObject(intermediario);
            }
            Files.move(temporario, arquivo, StandardCopyOption.ATOMIC_MOVE, StandardCopyOption.REPLACE_EXISTING);
        } finally {
            Files.deleteIfExists(temporario);
        }
    }
}
