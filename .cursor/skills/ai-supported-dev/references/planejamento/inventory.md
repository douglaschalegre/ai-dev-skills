# inventory_source

Leia o repositório de origem, a especificação e o histórico de prompts citados em `source_refs`. Use leitura e busca do Cursor. Não edite esses arquivos.

Liste, com o caminho ou a seção de cada achado:

- entidades e relações, no formato da plataforma de origem
- páginas e componentes, inclusive acoplamento a SDK
- funções e endpoints da origem
- autenticação e autorização já presentes
- regras de negócio no código, na especificação e nos prompts

Cubra as seis dimensões, mesmo quando o achado for ausência: banco de dados, backend, segurança e autenticação, integração e linguagem do frontend, regras de negócio e observabilidade. Registre a linguagem do frontend encontrada na origem. Mantê-la é migração direta, não questão aberta.

Quando a migração toca interface, leia `DESIGN-SENAI.md` e os assets oficiais indicados. Se esses materiais forem obrigatórios e estiverem ilegíveis, pare com PLAN_CLARIFICATION_REQUIRED ou DIRECTION_REQUIRED, conforme a causa.

Omita segredos, senhas, tokens e dados pessoais. No lugar do valor, cite a referência do trecho.

Não invente entidade, relação, tela, função ou regra que os insumos não mostrem. O código da origem é o comportamento validado e prevalece. A especificação e os prompts são contexto: completam o que o código não mostra e, entre os dois, vale o trecho mais recente do histórico. Registre a divergência com o código e siga o código.

O levantamento fica incompleto enquanto uma dimensão não tiver achado ou ausência explícita, com referência.
