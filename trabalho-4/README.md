# Trabalho 4 — API de notificações de votação

O serviço de notificações do Trabalho 3 é disponibilizado por uma API REST em Java com Javalin. O intermediário central continua responsável pelas assinaturas e pela distribuição de avisos. As instruções de compilação e execução estão no [guia de execução](README-EXECUCAO.md).

## Funcionamento

1. Uma confirmação de voto cria uma assinatura no tópico da votação. Repetir uma confirmação para a mesma pessoa e votação retorna a assinatura existente.
2. A publicação informa o tipo do tópico, seu nome, a categoria do aviso e o texto. O intermediário distribui o evento a todas as assinaturas ativas daquele tópico.
3. A consulta devolve os avisos pendentes da assinatura e os retira da fila. Uma segunda consulta retorna uma lista vazia quando não houver avisos novos.

Cada rótulo combina um tipo e um nome. Assim, `VOTACAO/turma`, `VOTACAO/diretoria` e `NOTIFICACAO/turma` têm assinaturas separadas. A categoria do aviso é independente do tipo do tópico. As categorias disponíveis são `ALERTA`, `NOTIFICACAO` e `ATUALIZACAO`. Grupos de notificação aceitam inscrições voluntárias. As confirmações são simuladas e usam o identificador informado como nome da votação. A aplicação trabalha com avisos e assinaturas, sem urna ou apuração.

O intermediário roda no processo da API. Após uma confirmação bem-sucedida, a sessão cliente começa a acompanhar a assinatura retornada. A sessão acompanha uma assinatura por vez. A resposta de publicação confirma que os avisos foram armazenados para as assinaturas ativas. Ela informa a quantidade de destinatários e não depende de os clientes estarem conectados. O recebimento é assíncrono em relação ao publicador. O cliente consulta os avisos quando estiver disponível.

## Lista de candidatos

O comando `candidatos` lista os candidatos das votações assinadas pela pessoa identificada na sessão. O comando `candidatos ana` consulta as assinaturas de Ana em uma sessão nova. A consulta considera os tópicos `VOTACAO`. Grupos `NOTIFICACAO` não têm candidatos.

Cada linha de `servidor/dados/candidatos.txt` usa o formato `votacao;numero;nome;partido`. O catálogo de exemplo distribui os nomes existentes entre `turma` e `diretoria`. Uma votação assinada sem lista no arquivo aparece sem candidatos. O Maven inclui o catálogo no JAR. Alterações no arquivo entram em vigor após recompilar e reiniciar a API.

## API

As entradas e saídas com conteúdo são JSON.

| Método e caminho                   | Corpo da requisição                                       | Resposta de sucesso                            |
| ---------------------------------- | --------------------------------------------------------- | ---------------------------------------------- |
| `GET /candidatos`                  | Parâmetro de URL `clienteId`                              | `200`, candidatos por votação assinada         |
| `GET /saude`                       | —                                                         | `200`, estado da API                           |
| `POST /confirmacoes`               | `clienteId`, `votacaoId`                                  | `200`, assinatura criada ou existente          |
| `GET /assinaturas`                 | Parâmetros de URL `clienteId`, `tipoTopico`, `nomeTopico` | `200`, assinatura existente para o tópico      |
| `POST /assinaturas`                | `clienteId`, `nomeTopico`                                 | `200`, assinatura de grupo criada ou existente |
| `POST /publicacoes`                | `tipoTopico`, `nomeTopico`, `categoria`, `texto`          | `200`, quantidade de destinatários             |
| `POST /assinaturas/{id}/consultas` | —                                                         | `200`, lista de avisos consumidos              |
| `DELETE /assinaturas/{id}`         | —                                                         | `204`, assinatura cancelada                    |

A consulta usa POST porque altera a lista de pendências. Dados inválidos retornam `400`. Consultas e cancelamentos de assinaturas inexistentes retornam `404`.

## Objetos de serviço expostos pela rede

A aplicação registra três objetos Java distintos com operações acessíveis por HTTP. Os três rodam no mesmo processo Javalin e utilizam o mesmo estado do intermediário.

| Objeto            | Caminho                        | Responsabilidade                                                            |
| ----------------- | ------------------------------ | --------------------------------------------------------------------------- |
| `ConfirmacoesApi` | `/confirmacoes`, `/candidatos` | Recebe confirmações e disponibiliza a lista de candidatos.                  |
| `AssinaturasApi`  | `/assinaturas`                 | Cria assinaturas de grupo, consulta avisos pendentes e cancela assinaturas. |
| `PublicacoesApi`  | `/publicacoes`                 | Recebe publicações e distribui avisos por rótulo.                           |

A rota `/saude` permite verificar a disponibilidade da API. O `Intermediario` é um componente interno que concentra as regras de distribuição.

## Organização

| Componente            | Responsabilidade                                                                                               |
| --------------------- | -------------------------------------------------------------------------------------------------------------- |
| `ServidorApi`         | Inicia o Javalin, registra os objetos de serviço e centraliza as respostas de erro.                            |
| `Intermediario`       | Indexa assinaturas, distribui avisos pelo rótulo e consulta pendências.                                        |
| `EstadoNotificacoes`  | Carrega e salva o estado em disco. Serializa o acesso de requisições concorrentes.                             |
| `modelo/`             | Contém tópicos, mensagens, eventos, assinaturas e entidades de votação.                                        |
| `clientes/python`     | Abre uma sessão de terminal para confirmar votos, publicar, assinar, acompanhar avisos e cancelar assinaturas. |
| `clientes/javascript` | Abre uma sessão de terminal para confirmar votos, publicar, assinar, acompanhar avisos e cancelar assinaturas. |

Assinaturas e avisos pendentes sobrevivem a um reinício quando a API volta com o mesmo arquivo de estado. O arquivo é local ao servidor e deve ser usado por uma única instância. Cada operação regrava o estado completo, abordagem adequada à demonstração com poucos clientes. A consulta remove os avisos antes de enviar a resposta. Uma perda de conexão nesse intervalo pode impedir a leitura do lote. O [teste de integração](testes/teste_integracao.py) cobre retenção após reinício, isolamento dos rótulos, entrega a mais de um assinante e cancelamento.
