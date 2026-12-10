# Edicoes Specification

## Purpose

Define o ciclo de vida das edições de evento e a janela temporal em que empresas podem enviar solicitações de credenciamento.

## Requirements

### Requirement: Ciclo de vida da edição

O organizador SHALL controlar a edição pelos estados rascunho, aberta, encerrada e arquivada, e somente edições abertas aceitam solicitações.

#### Scenario: Criação em rascunho

- **WHEN** o organizador cria uma edição
- **THEN** a edição fica em rascunho e não aceita solicitações

#### Scenario: Abertura

- **WHEN** o organizador abre uma edição em rascunho
- **THEN** a edição passa a aberta e pode receber solicitações dentro da janela

#### Scenario: Encerramento

- **WHEN** o organizador encerra uma edição aberta
- **THEN** a edição passa a encerrada e não aceita novas solicitações nem convites

#### Scenario: Arquivamento

- **WHEN** o organizador arquiva uma edição encerrada
- **THEN** a edição fica somente leitura e preserva o histórico

### Requirement: Janela de solicitações por datas

Cada edição SHALL ter data de abertura e de fechamento, e o sistema SHALL aceitar solicitações apenas quando a edição estiver aberta e a data atual estiver dentro da janela.

#### Scenario: Envio dentro da janela

- **WHEN** uma empresa envia solicitação com a edição aberta e a data dentro da janela
- **THEN** o sistema aceita a solicitação

#### Scenario: Envio antes da abertura

- **WHEN** uma empresa tenta enviar solicitação antes da data de abertura
- **THEN** o sistema recusa o envio

#### Scenario: Envio após o fechamento

- **WHEN** uma empresa tenta enviar solicitação após a data de fechamento
- **THEN** o sistema recusa o envio

### Requirement: Reabertura e ajuste manual

O organizador SHALL poder reabrir uma edição encerrada e ajustar as datas da janela a qualquer momento.

#### Scenario: Reabrir após o fechamento

- **WHEN** o organizador reabre uma edição encerrada
- **THEN** a edição volta a aceitar solicitações conforme a janela vigente

#### Scenario: Ajustar datas

- **WHEN** o organizador altera as datas de abertura ou fechamento
- **THEN** o sistema passa a validar envios pelas novas datas

### Requirement: Decisões pendentes após o fechamento

Fechar a janela SHALL bloquear novos envios e convites, mas SHALL permitir que o organizador conclua decisões de pessoas já pendentes até o encerramento da edição.

#### Scenario: Decidir pendentes com janela fechada

- **WHEN** a janela está fechada e existem pessoas pendentes
- **THEN** o organizador ainda pode aprovar ou rejeitar essas pessoas

#### Scenario: Bloquear novos envios com janela fechada

- **WHEN** a janela está fechada
- **THEN** o sistema recusa novas solicitações e novos convites
