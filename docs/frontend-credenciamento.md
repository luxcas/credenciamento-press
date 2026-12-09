# Interface do credenciamento

O addon `volto-lx-credenciamentopress` registra o app em `/credenciamento`. O shell
possui navegação própria para três áreas:

- **Empresa**: consulta o espaço acessível, cadastra marcas, convida profissionais
  (com seleção de marca e edição), cria solicitações, inclui pessoas aceitas e
  convida/remove representantes.
- **Organizador**: cria edições, aciona abertura/encerramento e decide credenciais
  pendentes por edição via `@credenciais` e aplica as transições do workflow.
- **Minha credencial**: consulta credenciais autorizadas, atualiza nome/função e
  pode encerrar o vínculo usando o perfil retornado por `@minha-pessoa`.

As áreas são montadas no layout do addon, sem toolbar, menus de conteúdo ou abas de
workflow na tela. As requisições usam a API REST do Plone e credenciais de sessão;
as permissões e validações permanecem no backend. A interface não concede acesso
a dados ou ações que o servidor não autorize.

Os endpoints de convite e solicitação exigem identificadores de edição, pessoa ou
marca e devem ser chamados no contexto do objeto correspondente.

`GET /<edicao>/@credenciais` é restrito ao perfil organizador e devolve apenas as
credenciais pertencentes à edição do contexto. `GET /@minha-pessoa` retorna somente
o perfil ativo ligado à conta autenticada; a alteração de nome/função usa o
endpoint padrão de edição do conteúdo e a saída chama `@sair-empresa` no contexto
da pessoa.

Representantes são listados por `GET /<empresa>/@representantes`; os endpoints
`@convidar-representante` e `@remover-representante` exigem o perfil local de
representante. O convite só concede esse perfil depois do aceite. Contas novas
definem senha no aceite; contas existentes precisam estar autenticadas. O backend
impede remover o último representante.
