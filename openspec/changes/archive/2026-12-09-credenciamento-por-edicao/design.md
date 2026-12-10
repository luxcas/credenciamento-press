# Design

## Context

O repositório é o scaffold Plone 6.2.3 headless (Volto 19) gerado pelo cookieplone, com o pacote de política `lx.credenciamentopress` no backend e o addon `volto-lx-credenciamentopress` no frontend. Não há modelo de domínio, workflow nem permissões próprias. A motivação está em `proposal.md`; os requisitos, em `specs/`.

Restrições que moldam a solução:

- Plone: contas de usuário são globais do site, não por conteúdo.
- Headless: o frontend consome a API REST do Plone.
- Sem documentos comprobatórios e sem página pública de verificação.
- Idioma pt-br; vocabulário de tipos de veículo extensível.
- Interface sob medida: os menus padrão de gestão de conteúdo do Plone não são expostos; todas as ações ficam no layout do app.

## Goals / Non-Goals

**Goals:**

- Modelar edições, empresas, marcas, pessoas, solicitações e credenciais como conteúdo Plone com workflow e permissões.
- Garantir janela de edição, decisão por pessoa, vínculo único de empresa e revogação.
- Expor tudo pela API REST para o addon Volto.
- Entregar uma interface sob medida para todos os perfis, sem a UI de gestão de conteúdo do Plone.

**Non-Goals:**

- Verificação pública de credencial (explicitamente fora).
- Upload/validação de documentos.
- Faturamento, integrações externas ou multi-tenant além do espaço da empresa.
- Aplicativo mobile nativo.

## Decisions

### D1: Modelo de conteúdo

| Tipo | Onde vive | Papel |
|---|---|---|
| `Edicao` (folderish) | `/edicoes` | Evento, datas e estado |
| `Empresa` (folderish) | `/empresas` | Espaço da empresa e dos representantes |
| `Marca` (item) | dentro de `Empresa` | Nome fantasia + tipo de veículo |
| `Pessoa` (item) | dentro de `Empresa` | Perfil durável vinculado a uma conta |
| `Solicitacao` (item) | dentro de `Empresa` | Uma por empresa × edição |
| `Credencial` (item) | dentro de `Solicitacao` | Uma por pessoa × edição, com workflow |

A `Pessoa` é durável por empresa (reaproveitada nas edições seguintes); a `Credencial` é o registro por edição, com snapshot de nome/função/marca no momento da decisão. `Solicitacao` fica no espaço da empresa porque é ali que os representantes operam; o organizador consulta por edição via catálogo.

Alternativa descartada: `Solicitacao` dentro de `Edicao`. Rejeitada porque mistura a propriedade do conteúdo com a visão de revisão e complica as permissões locais da empresa.

### D2: Workflow por pessoa

O workflow vive na `Credencial`: `pendente → aprovada | rejeitada`, `rejeitada → pendente` (reenvio) e `aprovada → revogada`. O estado agregado da `Solicitacao` ("em análise"/"concluída") é **derivado** por indexer/view, não um segundo workflow.

Alternativa descartada: workflow próprio na `Solicitacao`. Rejeitada por exigir sincronização de dois estados e criar inconsistência quando uma pessoa muda isoladamente.

### D3: Janela da edição

`Edicao` guarda `data_abertura`, `data_fechamento` e o estado. A validação de criar `Solicitacao`, adicionar `Credencial` e convidar pessoa exige `estado = aberta` **e** data atual dentro da janela. Reabrir é transição para `aberta` com ajuste de datas. Decisões sobre credenciais pendentes continuam liberadas com a janela fechada.

### D4: Identidade e convite

O representante informa o e-mail; o sistema cria a conta Plone com senha inutilizável e um token de ativação de uso único, enviado por e-mail. Ao aceitar, a pessoa define a senha e confirma os dados no objeto `Pessoa` (ligado por `userid`).

Alternativa descartada: auto-cadastro aberto. Rejeitada por permitir vínculos indevidos.

O vínculo único de empresa é verificado no aceite por consulta ao catálogo de `Pessoa` ativa do `userid`; a checagem é repetida na gravação para reduzir corrida.

### D5: Papéis e permissões

- **Organizador** (papel global): criar/gerir `Edicao`, revisar `Credencial`, ver tudo.
- **Representante** (papel local em `Empresa`): gerir marcas, pessoas e solicitações, convidar.
- **Pessoa**: dono do próprio `Pessoa`/`Credencial`; vê a credencial, edita os próprios dados e pode sair.
- **Anônimo**: sem acesso a credenciais.

Alternativa descartada: grupo por empresa. Rejeitada no escopo inicial; papéis locais bastam.

### D6: Vocabulário de tipos de veículo

Vocabulário `lx.credenciamentopress.tipos_veiculo` no registry, com termos padrão (agência, site, TV, rádio, jornal, revista, outro) e edição por painel de controle. Alternativa descartada: lista fixa em código, por impedir extensão pelo organizador.

### D7: Código da credencial

Código legível e sequencial por edição, no formato `{ano}-{sequencial:04d}`, gerado na aprovação com contador por edição e unicidade garantida. Alternativa descartada: UUID, por ser ruim de ler/conferir internamente.

### D8: Sem verificação pública

Nenhuma permissão de visualização anônima em `Credencial`; endpoints REST exigem autenticação; o addon não expõe rota pública. Dados mínimos (nome, função, empresa, marca, edição, status), alinhado à LGPD.

### D9: Frontend headless e interface sob medida

O addon Volto entrega um **app shell próprio**, sem toolbar nem menus "Adicionar item"/"Editar" do Plone, com ações contextuais no layout e formulários React que chamam a API REST. Há três áreas: espaço da empresa (marcas, representantes, pessoas, solicitações), área do organizador (edições e análise por pessoa) e área da pessoa (credencial e perfil). O organizador também usa essas telas, sem backoffice padrão.

A interface apenas orienta; a autorização e as regras (janela, vínculo único, decisões) permanecem no servidor, que nega qualquer ação não permitida mesmo que o botão não apareça.

Alternativas descartadas: usar a UI padrão de conteúdo do Plone/Volto (rejeitada por ser confusa para o usuário final) e usar o backoffice do Plone só para o organizador (rejeitada por criar duas linguagens de interface).

### D10: Notificações

E-mails de convite, decisão (aprovação/rejeição) e revogação disparados por assinantes de eventos de workflow, usando o mail host do Plone. Falha de envio é registrada e não bloqueia a transição; há ação de reenvio.

## Risks / Trade-offs

- **Muitas `Credencial` por edição** → indexar `edicao`, `empresa`, `pessoa` e `review_state` para manter as consultas rápidas.
- **Corrida no vínculo único de empresa** → rechecagem na gravação e índice por `userid`; aceitável na escala de eventos.
- **Entrega de e-mail** → mail host configurado, log de falhas e reenvio manual.
- **Complexidade do fluxo de ativação** → reutilizar o registration tool do Plone e tokens de uso único.
- **Mudanças pós-conclusão vs. janela fechada** → regra explícita: inclusões só com janela aberta; decisões sempre liberadas.
- **LGPD** → dados mínimos, visibilidade restrita e nenhuma página pública.

## Migration Plan

Projeto novo, sem migração de dados. Instalar o pacote de política, criar a estrutura `/edicoes` e `/empresas`, registrar workflows, papéis e vocabulário. Rollback: desinstalar o add-on (conteúdo permanece, porém inerte); em desenvolvimento, recriar o site.

## Open Questions

- Lista final de tipos de veículo (o vocabulário já é extensível).
- Função da pessoa: texto livre ou vocabulário controlado.
- O organizador pode editar os dados da pessoa além de aprovar/rejeitar.
