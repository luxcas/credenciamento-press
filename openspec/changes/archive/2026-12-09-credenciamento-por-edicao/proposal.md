# Proposal

## Why

O projeto precisa de um sistema de credenciamento de imprensa em que empresas de comunicação solicitem, a cada edição de evento, credenciais nominais para seus profissionais. Hoje o repositório é apenas o scaffold Plone/Volto, sem nenhum modelo de domínio. Sem um fluxo estruturado, o credenciamento vira troca de e-mails e planilhas, sem histórico por edição, sem controle de quem está autorizado e sem rastrear revogações.

## What Changes

- Introduzir **edições** de evento com janela de solicitações (datas de abertura/fechamento) e estados (rascunho, aberta, encerrada, arquivada).
- Introduzir o **espaço da empresa**, onde representantes (todos com os mesmos poderes) gerenciam a empresa, suas marcas e as pessoas credenciadas.
- Modelar **marcas** (nomes fantasia) por empresa, cada uma com um tipo de veículo (agência, site, TV, rádio, jornal, revista...), para distinguir, por exemplo, Globo → GloboNews (TV) e G1 (site).
- Introduzir **solicitações de credenciamento** por empresa e edição, contendo uma lista nominal de pessoas.
- Aprovar ou rejeitar **por pessoa**; a solicitação tem estado agregado ("em análise" / "concluída").
- Criar **contas de pessoa** por convite de e-mail; a pessoa confirma os próprios dados e é vinculada a uma marca da empresa, com um único vínculo de empresa por vez.
- Manter a lista **viva após a conclusão**: adicionar pessoa gera novo item pendente; remover pessoa aprovada revoga a credencial, preservando o histórico.
- Gerar **credencial** por pessoa e edição, com código único e status (válida/revogada), visível apenas para a pessoa e o organizador. **Não há página pública de verificação.**
- **Sem documentos comprobatórios** no fluxo.
- Oferecer uma **interface sob medida** no Volto, com as ações embutidas no próprio layout e sem os menus padrão de gestão de conteúdo do Plone, para todos os perfis (representante, organizador e pessoa).

## Capabilities

### New Capabilities

- `edicoes`: ciclo de vida da edição, janela de solicitações por datas e reabertura manual pelo organizador.
- `empresas`: espaço da empresa, representantes com poderes iguais, marcas com tipo de veículo, convite e vínculo de pessoas (um vínculo por vez).
- `credenciamento`: solicitação por empresa e edição, aprovação/rejeição por pessoa, credenciais nominais, revogação e mudanças após a conclusão.
- `interface`: interface de aplicação sob medida, com ações embutidas no layout e sem os menus padrão do Plone, para todos os perfis.

### Modified Capabilities

Nenhuma — o projeto ainda não possui specs.

## Impact

- **Backend** (`lx.credenciamentopress`): tipos de conteúdo (Edição, Empresa, Marca, Solicitação, Credencial), workflow de aprovação por pessoa, permissões/roles (organizador, representante, pessoa), vocabulário de tipos de veículo, notificações por e-mail (convite, decisão, revogação).
- **Frontend** (`volto-lx-credenciamentopress`): interface sob medida com shell por perfil, ações embutidas no layout e sem toolbar/menus padrão do Plone, cobrindo espaço da empresa (marcas, representantes, solicitações, pessoas), área do organizador (edições, análise por pessoa) e área da pessoa (credencial própria).
- **Autenticação**: contas globais de pessoa criadas por convite; restrição de um vínculo de empresa por vez.
- **Sem** armazenamento de documentos e **sem** endpoint público de verificação.
