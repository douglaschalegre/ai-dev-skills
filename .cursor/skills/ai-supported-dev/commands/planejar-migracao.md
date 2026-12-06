# Planejar migração

Leia [AI Supported Dev](../SKILL.md), selecione o workflow [workflow de planejamento](../references/planejamento/workflow.md) e adote-o para o pedido enviado nesta conversa. Resolva os links de referência a partir do arquivo que contém cada link.

Receba o contrato único de entrada, produza o plano e as tasks e devolva o contrato único de saída. Grave cada task em `tasks/<task_id>.yaml`, com o workspace de execução e revisão pendente. Se o pedido não foi fornecido, solicite os campos necessários com BLOCKED / PLAN_CLARIFICATION_REQUIRED.

Use um único agente e somente leitura sobre o repositório de origem. A aprovação do plano e o despacho ao agente de implementação pertencem ao revisor e ao orquestrador.
