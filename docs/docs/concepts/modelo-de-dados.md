---
myst:
  html_meta:
    "description": "Modelo de dados do credenciamento de imprensa por edição"
    "property=og:description": "Modelo de dados do credenciamento de imprensa por edição"
    "property=og:title": "Modelo de dados"
    "keywords": "credenciamento, imprensa, edição, empresa, marca, credencial"
---

# Modelo de dados

O credenciamento é organizado por **edição** de evento. A **empresa** é a pessoa jurídica e agrega uma ou mais **marcas** (nomes fantasia), cada uma com um tipo de veículo. As **pessoas** têm conta global e são vinculadas a uma marca, com um único vínculo de empresa por vez. A **solicitação** é por empresa e edição, e cada pessoa aprovada recebe uma **credencial** por edição.

| Tipo | Onde vive | Papel |
|---|---|---|
| `Edicao` | `/edicoes` | Evento, datas da janela e estado |
| `Empresa` | `/empresas` | Espaço da empresa e dos representantes |
| `Marca` | dentro de `Empresa` | Nome fantasia + tipo de veículo |
| `Pessoa` | dentro de `Empresa` | Perfil durável vinculado a uma conta |
| `Solicitacao` | dentro de `Empresa` | Uma por empresa × edição |
| `Credencial` | dentro de `Solicitacao` | Uma por pessoa × edição, com workflow |

## Relações

```text
Edicao 1 --- N Solicitacao
Empresa 1 --- N Marca
Empresa 1 --- N Pessoa
Empresa 1 --- N Solicitacao
Solicitacao 1 --- N Credencial
Pessoa 1 --- N Credencial
Marca 1 --- N Pessoa
```

- A `Pessoa` é durável por empresa e reaproveitada nas edições seguintes.
- A `Credencial` guarda um snapshot de nome, função e marca no momento da decisão.
- A `Solicitacao` vive no espaço da empresa; o organizador consulta por edição.
- A credencial é visível apenas para a própria pessoa e para o organizador.

## Tipos de veículo

Os tipos de veículo ficam no vocabulário `lx.credenciamentopress.tipos_veiculo`, editável no painel de controle **Tipos de veículo** em `/@@tipos-veiculo`. Os termos padrão são: agência, site, TV, rádio, jornal, revista e outro.

## Workflows

- `Edicao`: `rascunho → aberta → encerrada → arquivada`, com reabertura de `encerrada` para `aberta`.
- `Credencial`: `pendente → aprovada | rejeitada`, `rejeitada → pendente` (reenvio) e `aprovada → revogada`.
- `Empresa`, `Marca`, `Pessoa`, `Solicitacao` e as pastas usam o workflow interno de estado único `ativo`.

A janela da edição exige estado `aberta` **e** data atual entre `data_abertura` e `data_fechamento` para criar solicitações, incluir credenciais e convidar pessoas. Decisões sobre credenciais pendentes continuam liberadas com a janela fechada.

## Convites e vínculo da pessoa

O representante envia um convite durante a janela da edição. O sistema cria uma conta com uma senha aleatória não compartilhada e envia um token de uso único, armazenando apenas seu hash por até sete dias. O aceite confirma nome, função e marca e define a senha; também valida que a pessoa não tenha vínculo ativo com outra empresa. O aceite e a recusa são feitos pelos serviços REST `@aceitar-convite` e `@recusar-convite`.

A pessoa pode encerrar o vínculo pelo serviço `@sair-empresa`; representantes podem removê-la por `@remover-pessoa`. Em ambos os casos, credenciais aprovadas são revogadas e preservadas no histórico. O serviço `@convidar` envia o convite a partir do perfil da pessoa.

## Papéis e permissões

| Papel | Escopo | Poderes |
|---|---|---|
| `Organizador` | global | Gerir edições, revisar credenciais e ver todo o conteúdo |
| `Representante` | local na `Empresa` | Gerir marcas, pessoas e solicitações; convidar e revogar |
| `Owner` | local na `Pessoa`/`Credencial` | Ver e editar o próprio perfil e ver a própria credencial |
| `Anonymous` | — | Sem acesso a credenciais ou ao espaço da empresa |

As permissões do domínio são `lx.credenciamentopress.addEdicao`, `addEmpresa`, `addMarca`, `addPessoa`, `addSolicitacao`, `addCredencial`, `manageEdicao`, `manageEmpresa`, `reviewCredencial`, `submitCredencial` e `revokeCredencial`.
