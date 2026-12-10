# Empresas Specification

## Purpose

Define o espaço da empresa, seus representantes com poderes iguais, as marcas com tipo de veículo e o vínculo de pessoas convidadas.

## Requirements

### Requirement: Espaço da empresa com representantes iguais

Cada empresa SHALL ter um espaço próprio, e todos os seus representantes SHALL ter os mesmos poderes para convidar e remover representantes, gerenciar marcas e operar solicitações.

#### Scenario: Convite de representante

- **WHEN** um representante convida outra pessoa para o espaço da empresa
- **THEN** o convidado passa a representante com os mesmos poderes

#### Scenario: Remoção de representante

- **WHEN** um representante remove outro representante
- **THEN** o removido perde o acesso ao espaço, sem privilégio especial entre eles

#### Scenario: Gestão de marcas e solicitações

- **WHEN** qualquer representante cria uma marca ou envia uma solicitação
- **THEN** a ação é permitida como se fosse de qualquer outro representante

### Requirement: Empresa agrega marcas com tipo de veículo

A empresa SHALL poder ter várias marcas, cada uma com nome fantasia e um tipo de veículo do vocabulário do sistema, como agência, site, TV, rádio, jornal ou revista.

#### Scenario: Adicionar marca

- **WHEN** um representante adiciona uma marca com nome fantasia e tipo válido
- **THEN** a marca fica disponível no espaço da empresa

#### Scenario: Tipo obrigatório do vocabulário

- **WHEN** um representante tenta salvar uma marca sem tipo ou com tipo fora do vocabulário
- **THEN** o sistema recusa a gravação

#### Scenario: Nome fantasia duplicado

- **WHEN** um representante tenta cadastrar na mesma empresa um nome fantasia já existente
- **THEN** o sistema recusa a duplicidade

### Requirement: Convite de pessoa por e-mail

Um representante SHALL adicionar uma pessoa informando o e-mail, e o sistema SHALL enviar um convite para ela aceitar, definir a senha e confirmar os próprios dados.

#### Scenario: Convite enviado

- **WHEN** um representante adiciona uma pessoa por e-mail
- **THEN** o sistema cria um convite e envia o e-mail correspondente

#### Scenario: Pessoa aceita o convite

- **WHEN** a pessoa aceita o convite
- **THEN** ela define a senha, confirma os próprios dados e fica vinculada à empresa

#### Scenario: Pessoa recusa o convite

- **WHEN** a pessoa recusa o convite
- **THEN** o vínculo não é criado e o convite fica como recusado

### Requirement: Pessoa vinculada a uma marca

Cada pessoa credenciada SHALL ser vinculada a uma marca da empresa, e a credencial SHALL exibir a empresa e a marca correspondentes.

#### Scenario: Vínculo com marca

- **WHEN** uma pessoa é vinculada a uma marca da empresa
- **THEN** a credencial dela passa a exibir a empresa e a marca

#### Scenario: Marca de outra empresa

- **WHEN** se tenta vincular uma pessoa a uma marca que não pertence à empresa
- **THEN** o sistema recusa o vínculo

### Requirement: Um vínculo de empresa por vez

Uma pessoa SHALL ter no máximo um vínculo ativo com empresa; aceitar convite de outra empresa SHALL exigir que ela saia da atual.

#### Scenario: Convite de outra empresa

- **WHEN** uma pessoa com vínculo ativo recebe convite de outra empresa
- **THEN** o sistema bloqueia a aceitação e informa que é preciso sair da empresa atual

#### Scenario: Troca de empresa

- **WHEN** a pessoa sai da empresa atual e aceita o convite de outra
- **THEN** o novo vínculo é criado e o anterior é encerrado

### Requirement: Saída de pessoa revoga credencial

Remover uma pessoa ou a própria pessoa sair SHALL revogar a credencial ativa e SHALL preservar o histórico.

#### Scenario: Representante remove pessoa

- **WHEN** um representante remove uma pessoa aprovada
- **THEN** a credencial ativa é revogada e o histórico é mantido

#### Scenario: Pessoa sai da empresa

- **WHEN** a pessoa decide sair da empresa
- **THEN** o vínculo é encerrado, a credencial ativa é revogada e o histórico é mantido
