# Execução — Windows e Linux

Cada terminal é iniciado na raiz do repositório, a pasta que contém `trabalho-4`. A API requer JDK 17 ou superior e Maven. Os clientes requerem Python 3 ou Node.js 18 ou superior, conforme a implementação escolhida. O teste de integração requer ambos.

## Windows — PowerShell

**Terminal 1 — Compilação e inicialização da API**

```powershell
Set-Location trabalho-4/servidor
mvn package
java -jar target/notificacoes-api.jar
```

**Terminal 2 — Cliente Python, a partir da raiz**

```powershell
python trabalho-4/clientes/python/assinante.py
```

**Terminal 3 — Cliente JavaScript, a partir da raiz**

```powershell
node trabalho-4/clientes/javascript/publicar.mjs
```

**Teste de integração, a partir da raiz após a compilação**

```powershell
python -X utf8 trabalho-4/testes/teste_integracao.py
```

## Linux — Bash

**Terminal 1 — Compilação e inicialização da API**

```bash
cd trabalho-4/servidor
mvn package
java -jar target/notificacoes-api.jar
```

**Terminal 2 — Cliente Python, a partir da raiz**

```bash
python3 trabalho-4/clientes/python/assinante.py
```

**Terminal 3 — Cliente JavaScript, a partir da raiz**

```bash
node trabalho-4/clientes/javascript/publicar.mjs
```

**Teste de integração, a partir da raiz após a compilação**

```bash
python3 -X utf8 trabalho-4/testes/teste_integracao.py
```

## Demonstração na sessão interativa

Os clientes Python e JavaScript aceitam os mesmos comandos de sessão. No terminal 2, os comandos abaixo são digitados dentro do cliente:

```text
confirmar ana turma
candidatos
```

O comando `candidatos` exibe número, nome e partido por votação assinada pela pessoa da sessão. Em uma sessão nova, `candidatos ana` consulta a lista sem repetir a confirmação. A confirmação exibe o ID e inicia o acompanhamento da assinatura. Para retomar em outra sessão, o comando `acompanhar ana VOTACAO/turma` localiza a assinatura pelo tópico. Também é possível usar `acompanhar <id-da-assinatura>`. Cada sessão acompanha uma assinatura por vez. O acompanhamento exige uma assinatura existente. No terminal 3, é possível publicar usando outra sessão:

```text
publicar VOTACAO turma ALERTA Aviso da turma
```

O aviso aparece na sessão que acompanha a assinatura. O comando `parar-acompanhamento` suspende a consulta automática. O comando `sair` encerra a sessão. O comando `ajuda` lista as demais operações.

## Configuração de endereço e estado

O endereço padrão é `127.0.0.1:8080`. A opção `-Dservidor.porta=8081` muda a porta. A opção `-Dservidor.host=0.0.0.0` permite acesso por outra máquina na rede que alcance a porta. As opções Java antecedem `-jar`.

O arquivo padrão é `dados/estado.bin`, relativo ao diretório de execução da API. Um caminho alternativo é definido com `-Dservidor.estado=dados/teste.bin`. O mesmo caminho deve ser usado após um reinício para recuperar as assinaturas.

Para iniciar o servidor na rede local a partir de `trabalho-4/servidor`:

```text
java "-Dservidor.host=0.0.0.0" -jar target/notificacoes-api.jar
```

Na máquina cliente, `VOTACAO_API` aponta para o endereço do servidor. Exemplo com o IP `192.168.1.20`:

```powershell
$env:VOTACAO_API = "http://192.168.1.20:8080"
```

```bash
export VOTACAO_API=http://192.168.1.20:8080
```
