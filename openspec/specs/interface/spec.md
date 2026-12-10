# Interface Specification

## Purpose

Define a interface de aplicação sob medida que expõe as ações no próprio layout e não mostra os menus padrão de gestão de conteúdo do Plone.

## Requirements

### Requirement: Ações embutidas no layout

O sistema SHALL oferecer as ações de cada perfil como botões e formulários contextuais no próprio layout, sem depender dos menus de gestão de conteúdo do Plone.

#### Scenario: Criar marca pelo layout

- **WHEN** o representante acessa o espaço da empresa
- **THEN** ele vê a ação "Nova marca" e o formulário abre dentro do layout

#### Scenario: Convidar pessoa pelo layout

- **WHEN** o representante acessa a lista de pessoas
- **THEN** ele vê a ação "Convidar pessoa" e o formulário abre dentro do layout

#### Scenario: Decidir credencial pelo layout

- **WHEN** o organizador acessa a análise de uma edição
- **THEN** ele vê as ações "Aprovar" e "Rejeitar" junto de cada pessoa

### Requirement: Sem menus padrão do Plone

A interface do usuário final SHALL NOT exibir barra de ferramentas, menus "Adicionar item" ou "Editar" nem abas de estado do Plone.

#### Scenario: Sem barra de ferramentas

- **WHEN** um usuário autenticado acessa qualquer tela do app
- **THEN** não há barra de ferramentas do Plone

#### Scenario: Sem menus de conteúdo

- **WHEN** um usuário acessa uma tela do app
- **THEN** não há menus "Adicionar item" ou "Editar" de conteúdo

#### Scenario: Estado sem abas de workflow

- **WHEN** um usuário visualiza uma credencial
- **THEN** o estado aparece como informação, não como abas de workflow do Plone

### Requirement: Telas por perfil

O sistema SHALL apresentar telas dedicadas para representante, organizador e pessoa, cada uma com as ações do respectivo perfil.

#### Scenario: Tela do representante

- **WHEN** o representante entra no app
- **THEN** ele vê o espaço da empresa com marcas, representantes, pessoas e solicitações

#### Scenario: Tela do organizador

- **WHEN** o organizador entra no app
- **THEN** ele vê as edições e a análise de pessoas por edição

#### Scenario: Tela da pessoa

- **WHEN** a pessoa credenciada entra no app
- **THEN** ela vê a própria credencial e os dados do seu perfil

### Requirement: Permissões independentes da interface

Ocultar ou não expor uma ação na interface SHALL NOT substituir a validação de permissões no servidor.

#### Scenario: Ação proibida negada no servidor

- **WHEN** um usuário tenta chamar um endpoint de ação sem permissão
- **THEN** o servidor nega a ação, mesmo que a interface não mostre o botão

#### Scenario: Janela fechada negada no servidor

- **WHEN** um usuário tenta enviar solicitação com a janela fechada
- **THEN** o servidor recusa o envio, independentemente da interface
