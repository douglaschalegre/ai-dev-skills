# apply_design_system

Use o guia SENAI, tokens e assets oficiais referenciados na task. Reutilize os componentes e estilos existentes; altere somente os componentes previstos. Ausência de guia/asset indispensável gera PLAN_CLARIFICATION_REQUIRED.

O escuro é primeira classe do guia. Superfície de conteúdo usa o token dos dois temas na mesma alteração: card, modal, tabela, barra de filtro e item de lista. No claro, `surface-raised` é `#FFFFFF`; no escuro, `#142236`, só com borda, sem sombra. `surface-subtle` segue `#FAFCFE` e `#16233A`. Não condicione o escuro a o critério ter mencionado o tema.

`bg-white`, `#FFFFFF` ou `#FAFCFE` sem o par escuro impede `READY_FOR_REVIEW`. Teal e navy seguem só onde a task mandar acento, em título, filete ou tabela. Essa cor não congela o fundo do card.

Implemente também os estados definidos nos critérios: carregamento, erro, foco, responsividade e navegação conforme aplicável. Não crie novas regras de negócio ou mude a autorização para acomodar a interface.

Verifique os fluxos alterados nos dois temas com os recursos disponíveis (preview/testes/browser). Diferencie resultado de build de inspeção visual ou funcional. Se uma verificação necessária não puder ser realizada, registre impedimento; não declare revisão de qualidade aprovada.

Use artifacts e validation do contrato único para entregar componentes e evidências.
