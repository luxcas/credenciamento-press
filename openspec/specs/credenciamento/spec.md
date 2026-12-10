# Credenciamento Specification

## Purpose

Define as solicitações de credenciamento por empresa e edição, a decisão por pessoa, as credenciais nominais e as mudanças após a conclusão.

## Requirements

### Requirement: Solicitação por empresa e edição

Cada empresa SHALL ter no máximo uma solicitação por edição, contendo uma lista nominal de pessoas, com estado agregado "em análise" ou "concluída".

#### Scenario: Criar solicitação

- **WHEN** um representante cria uma solicitação para a edição dentro da janela
- **THEN** o sistema registra a solicitação com as pessoas informadas

#### Scenario: Uma solicitação por edição

- **WHEN** um representante tenta criar uma segunda solicitação para a mesma empresa e edição
- **THEN** o sistema recusa e mantém a existente

#### Scenario: Estado em análise

- **WHEN** a solicitação tem ao menos uma pessoa pendente
- **THEN** o estado agregado é "em análise"

#### Scenario: Estado concluída

- **WHEN** todas as pessoas da solicitação estão decididas
- **THEN** o estado agregado é "concluída"

### Requirement: Aprovação por pessoa

O organizador SHALL aprovar ou rejeitar cada pessoa individualmente, e as decisões SHALL ser independentes dentro da mesma solicitação.

#### Scenario: Aprovar pessoa

- **WHEN** o organizador aprova uma pessoa pendente
- **THEN** a pessoa fica aprovada e recebe uma credencial válida

#### Scenario: Rejeitar pessoa

- **WHEN** o organizador rejeita uma pessoa pendente
- **THEN** a pessoa fica rejeitada e não recebe credencial

#### Scenario: Decisões independentes

- **WHEN** o organizador decide uma pessoa
- **THEN** as demais pessoas da solicitação mantêm seus próprios estados

### Requirement: Correção e reenvio de pessoa rejeitada

Uma pessoa rejeitada SHALL poder ser corrigida e reenviada, voltando ao estado pendente.

#### Scenario: Reenviar pessoa rejeitada

- **WHEN** um representante corrige os dados de uma pessoa rejeitada e reenvia
- **THEN** a pessoa volta a pendente para nova decisão

#### Scenario: Reenvio fora da janela

- **WHEN** um representante tenta reenviar pessoa rejeitada com a janela fechada
- **THEN** o sistema recusa o reenvio

### Requirement: Lista viva após a conclusão

Após a solicitação ser concluída, adicionar uma pessoa SHALL criar um item pendente, e remover uma pessoa aprovada SHALL revogar a credencial, preservando o histórico.

#### Scenario: Adicionar após a conclusão

- **WHEN** um representante adiciona uma pessoa após a conclusão da solicitação
- **THEN** a nova pessoa entra como pendente para decisão do organizador

#### Scenario: Remover pessoa aprovada

- **WHEN** um representante remove uma pessoa aprovada
- **THEN** a credencial dela é revogada e o histórico é preservado

#### Scenario: Adicionar com janela fechada

- **WHEN** um representante tenta adicionar pessoa com a janela fechada
- **THEN** o sistema recusa a inclusão

### Requirement: Credencial por pessoa e edição

Cada pessoa aprovada SHALL receber uma credencial única por edição, com código único, nome, função, empresa, marca e status válida ou revogada.

#### Scenario: Gerar credencial

- **WHEN** o organizador aprova uma pessoa
- **THEN** o sistema gera uma credencial com código único para a pessoa naquela edição

#### Scenario: Código único

- **WHEN** o sistema gera uma credencial
- **THEN** o código não se repete entre credenciais

#### Scenario: Revogar credencial

- **WHEN** a pessoa é removida ou sai da empresa
- **THEN** o status da credencial passa a revogada

### Requirement: Visibilidade restrita da credencial

A credencial SHALL ser visível apenas para a própria pessoa e para o organizador, e SHALL NOT haver verificação pública.

#### Scenario: Pessoa vê a própria credencial

- **WHEN** a pessoa acessa sua área
- **THEN** ela vê a própria credencial

#### Scenario: Organizador vê credenciais

- **WHEN** o organizador acessa a análise da edição
- **THEN** ele vê as credenciais das pessoas

#### Scenario: Acesso público negado

- **WHEN** alguém não autenticado tenta acessar uma credencial
- **THEN** o sistema nega o acesso

### Requirement: Notificações de decisão

O sistema SHALL notificar por e-mail a pessoa e o representante quando uma pessoa for aprovada, rejeitada ou tiver a credencial revogada.

#### Scenario: Notificar aprovação

- **WHEN** uma pessoa é aprovada
- **THEN** o sistema envia e-mail de aprovação à pessoa e ao representante

#### Scenario: Notificar rejeição

- **WHEN** uma pessoa é rejeitada
- **THEN** o sistema envia e-mail de rejeição à pessoa e ao representante

#### Scenario: Notificar revogação

- **WHEN** uma credencial é revogada
- **THEN** o sistema envia e-mail de revogação à pessoa e ao representante
