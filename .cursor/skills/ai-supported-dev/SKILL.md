---
name: ai-supported-dev
description: >-
  Uso: /ai-supported-dev [operação] [caminho].
  Exemplo: /ai-supported-dev planejar-migracao pedido.yaml.
  Operações: planejar-migracao, aprovar-plano, executar-plano,
  implementar-task e criar-ambiente-docker.
---

# AI Supported Dev

Esta é uma única skill. Planejamento, implementação, orquestração e Docker são agentes internos do mesmo ecossistema, com contratos e ferramentas compartilhados.

## Escolher o workflow

Sintaxe: `/ai-supported-dev [operação] [caminho]`.

Se o pedido não identificar uma etapa, como `/ai-supported-dev` sem argumentos ou com `ajuda`, apresente a sintaxe e os cinco exemplos da tabela abaixo, explique a entrada de cada operação e peça a escolha. Nesse caso, não execute scripts nem altere arquivos. Pedidos em linguagem natural que identifiquem a etapa podem seguir diretamente para o workflow correspondente.

No Cursor, selecione `/ai-supported-dev` e escreva a operação e seus argumentos na mensagem, por exemplo `/ai-supported-dev planejar-migracao pedido.yaml`. Identifique a etapa pelo pedido ou operação e leia o comando interno e o workflow correspondente. Não execute todas as etapas por padrão.

| Pedido ou comando | Workflow interno |
| --- | --- |
| Planejar migração, [/ai-supported-dev planejar-migracao pedido.yaml](commands/planejar-migracao.md) | [Planejamento](references/planejamento/workflow.md) |
| Registrar aprovação humana, [/ai-supported-dev aprovar-plano planos/PLAN-007.md](commands/aprovar-plano.md) | [Aprovação e orquestração](references/orquestracao/workflow.md) |
| Despachar plano aprovado, [/ai-supported-dev executar-plano planos/PLAN-007.md](commands/executar-plano.md) | [Orquestração](references/orquestracao/workflow.md) |
| Executar task aprovada, [/ai-supported-dev implementar-task tasks/IMP-001.yaml](commands/implementar-task.md) | [Implementação](references/implementacao/workflow.md) |
| Preparar ambiente local, [/ai-supported-dev criar-ambiente-docker projects/app](commands/criar-ambiente-docker.md) | [Docker](references/docker/workflow.md) |

As instruções das operações pertencem a `commands/` desta skill. São recursos internos carregados conforme a etapa. A entrada no menu do Cursor é `/ai-supported-dev`; esses arquivos não registram cinco entradas separadas e dispensam `.cursor/commands/`.

Os workflows apontam para seus contratos e referências. Resolva links em relação ao arquivo que os contém. `<pasta-da-skill>` é a pasta deste `SKILL.md`, inclusive quando a skill estiver instalada em um diretório compartilhado. Scripts usam caminhos dessa instalação; `planos/`, `tasks/` e workspaces pertencem à execução em curso.

O planejamento emite revisão `pendente`. Somente um pedido humano de aprovação permite registrá-la. Todo plano pronto inclui a task que grava `azure-pipelines.yaml` no workspace. A implementação executa uma task; a orquestração abre e acompanha as sessões conforme seu workflow. Ao fechar `/ai-supported-dev executar-plano`, a orquestração grava `Dockerfile`, `docker-compose.yml` e `.env.example`. Gates externos, merge e deploy permanecem fora da skill.

## Ferramentas compartilhadas

Todos os agentes usam `scripts/` e o mesmo ambiente `.venv/<versão-do-Python>` dentro desta skill. Execute os scripts normalmente: eles criam o venv e instalam PyYAML quando necessário. O Python descobre os caminhos em cada sistema operacional. Não é necessário ativar o ambiente nem configurar variável de ambiente.

Para reutilizar entre projetos, instale esta pasta uma vez no diretório compartilhado de skills e faça os projetos usarem essa instalação, diretamente ou por link. Os scripts resolvem o caminho real da instalação, de modo que os links compartilham o mesmo venv. Cópias independentes têm ambientes independentes. Distribua a pasta completa, incluindo `commands/`, `scripts/` e `references/`; não distribua o venv.

Não adicione as dependências das ferramentas ao requirements, pyproject, lockfile ou venv da aplicação. A preparação exige Python com pip/venv, acesso ao pacote e escrita na instalação da skill. Falha nessa preparação gera `BLOCKED / DIRECTION_REQUIRED`, com evidência do impedimento.
