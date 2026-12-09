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
