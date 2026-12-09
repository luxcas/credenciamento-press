# Interface do credenciamento

O addon `volto-lx-credenciamentopress` registra o app em `/credenciamento`. O shell
possui navegação própria para três áreas:

- **Empresa**: apresenta ações de marcas, convite de pessoas e solicitações.
- **Organizador**: lista edições e apresenta ações de aprovação/rejeição.
- **Minha credencial**: consulta credenciais e oferece a ação de saída da empresa.

As áreas são montadas no layout do addon, sem toolbar, menus de conteúdo ou abas de
workflow na tela. As requisições usam a API REST do Plone e credenciais de sessão;
as permissões e validações permanecem no backend. A interface não concede acesso
a dados ou ações que o servidor não autorize.

Os endpoints de convite e solicitação exigem identificadores de edição, pessoa ou
marca e devem ser chamados no contexto do objeto correspondente.
