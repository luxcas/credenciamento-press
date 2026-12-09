# Tasks

## 1. Fundação do backend

- [x] 1.1 Criar os content types `Edicao`, `Empresa`, `Marca`, `Pessoa`, `Solicitacao` e `Credencial` no pacote `lx.credenciamentopress`, com schemas, campos e relações do design (D1); verificar com teste de instalação que cada tipo é registrado e criável.
- [x] 1.2 Registrar o vocabulário `lx.credenciamentopress.tipos_veiculo` no registry com os termos padrão (agência, site, TV, rádio, jornal, revista, outro) e painel de controle para edição; verificar que o vocabulário retorna os termos e que um termo novo persiste.
- [x] 1.3 Criar a estrutura de conteúdo `/edicoes` e `/empresas` no setuphandler e documentar o modelo em `docs/`; verificar que, após instalar o pacote, as duas pastas existem com as permissões corretas.

## 2. Workflows e permissões

- [ ] 2.1 Definir o workflow da `Credencial` (`pendente → aprovada | rejeitada`, `rejeitada → pendente`, `aprovada → revogada`) e o indexer do estado agregado da `Solicitacao`; verificar com testes de transição que cada estado e o agregado "em análise"/"concluída" ficam corretos.
- [ ] 2.2 Criar o papel global `Organizador` e o papel local `Representante` na `Empresa`, com as permissões do design (D5), e o papel de pessoa dona do próprio `Pessoa`/`Credencial`; verificar com testes de acesso que organizador, representante, pessoa e anônimo têm exatamente os poderes previstos.
- [ ] 2.3 Implementar a validação da janela da edição (estado aberto + datas) em criar solicitação, adicionar credencial e convidar pessoa, permitindo decisões com a janela fechada; verificar com testes de data/estado cobrindo antes, dentro, depois e reabertura.

## 3. Contas, convites e vínculo

- [ ] 3.1 Implementar o convite por e-mail: criar conta Plone com senha inutilizável, token de ativação de uso único e envio do e-mail; verificar que o convite é criado e o e-mail é enfileirado no mail host de teste.
- [ ] 3.2 Implementar o aceite do convite com definição de senha e confirmação dos dados da `Pessoa` (nome, função em texto livre, marca); verificar que, após o aceite, a pessoa consegue autenticar e os dados ficam salvos.
- [ ] 3.3 Garantir um vínculo de empresa por pessoa, bloqueando o aceite quando já houver vínculo ativo e permitindo a troca após a saída; verificar com teste que o segundo vínculo é recusado e que a troca funciona.
- [ ] 3.4 Implementar a saída da pessoa e a remoção pelo representante com revogação da credencial ativa e preservação do histórico; verificar com teste que o status vira `revogada` e o registro permanece.

## 4. Credenciamento e credenciais

- [ ] 4.1 Implementar a criação da `Solicitacao` por empresa × edição (máximo uma) e a inclusão de pessoas; verificar com teste que a segunda solicitação é recusada e que as pessoas entram como `pendente`.
- [ ] 4.2 Implementar aprovação e rejeição por pessoa, com decisões independentes e transições de workflow; verificar com teste que decidir uma pessoa não altera o estado das demais.
- [ ] 4.3 Implementar a geração da `Credencial` na aprovação, com código `{ano}-{sequencial:04d}` único por edição e snapshot de nome/função/marca; verificar com teste de unicidade e de conteúdo do snapshot.
- [ ] 4.4 Implementar o reenvio de pessoa rejeitada e as mudanças após a conclusão (adicionar como pendente, remover revogando), respeitando a janela; verificar com testes de reenvio, inclusão e remoção pós-conclusão.
- [ ] 4.5 Restringir a visibilidade da credencial à própria pessoa e ao organizador, negando acesso anônimo e sem rota pública; verificar com testes de acesso que pessoa e organizador veem e anônimo recebe negação.

## 5. Notificações

- [ ] 5.1 Criar os templates e assinantes de e-mail para convite, aprovação, rejeição e revogação, disparando nas transições e registrando falhas sem bloquear a transição; verificar com testes que cada evento envia o e-mail correto e que falha de envio não desfaz a transição.

## 6. Frontend Volto

- [ ] 6.1 Implementar o app shell do addon `volto-lx-credenciamentopress` com layout por perfil e sem toolbar ou menus "Adicionar item"/"Editar" do Plone; verificar com teste de renderização que nenhuma tela exibe a UI de gestão de conteúdo.
- [ ] 6.2 Implementar o espaço da empresa com ações embutidas no layout e formulários próprios para marcas, representantes, pessoas e solicitações, consumindo a API REST; verificar com teste de componente que as ações aparecem e os formulários funcionam.
- [ ] 6.3 Implementar a área do organizador sob medida (criar/abrir/encerrar edições e analisar pessoas por edição, com botões "Aprovar"/"Rejeitar" no layout); verificar com teste de componente que a lista por edição e as decisões funcionam.
- [ ] 6.4 Implementar a área da pessoa (ver a própria credencial, editar dados e sair da empresa); verificar com teste de componente que a credencial e a ação de saída funcionam.
- [ ] 6.5 Documentar as rotas, os perfis e o fluxo do frontend em `docs/`; verificar que a documentação descreve as rotas implementadas e o build do addon passa.

## 7. Integração e validação

- [ ] 7.1 Cobrir o fluxo ponta a ponta (convite → aceite → solicitação → aprovação por pessoa → credencial → revogação) com teste de integração backend; verificar que a suíte passa.
- [ ] 7.2 Verificar que ações não expostas na interface são negadas no servidor (permissão e janela fechada) com teste de integração; verificar que a suíte passa.
- [ ] 7.3 Rodar `make check` e `openspec validate credenciamento-por-edicao` e corrigir o que falhar; verificar que ambos terminam sem erros.

## Workflow follow-up

- Arquivar a change após a revisão e a implementação serem aprovadas.
- Verificar o resultado arquivado em `openspec/specs/`.
