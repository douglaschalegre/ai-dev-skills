# define_strategy

Ordene a migração a partir dos gaps classificados. Preserve o comportamento do código da origem; especificação e histórico só completam o que ele não mostra. Defina dependências entre banco, API, SSO e interface.

Nomeie um único workspace de execução. A API e as páginas migradas ficam nesse diretório. O repositório de origem não recebe a interface e não é construído pelo Compose. A task de adaptador não preserva as páginas no legado.

Cada decisão registra o texto e a evidência: caminho, seção ou precedente. Evidência é uma referência consultada, não um resumo sem origem.

Consulte `memory_store` somente se houver integração real já autorizada. Use precedente encontrado como evidência. Sem integração, não simule consulta. Se a decisão depender de precedente ausente dos insumos e da memória, devolva DIRECTION_REQUIRED em vez de escolher.

Divergência entre código e contexto não abre questão: a decisão segue o código e cita o trecho. Sem base no código nem no contexto, não feche a decisão. Lacuna que impede o plano inteiro devolve BLOCKED, sem tasks. Lacuna parcial segue para a quebra apenas das tasks independentes.

Não redefina regra de negócio, cardinalidade ou fórmula. Não escolha stack. Mantenha a linguagem do frontend encontrada na origem e registre essa decisão com o código da origem como evidência. Não abra bloqueio nem task para trocá-la. Tradeoff com alternativas válidas e sem insumo ou precedente usa TRADEOFF_DECISION_REQUIRED, com opções, consequências e recomendação.

Feche a ordem com a task `configure_azure_pipeline`. A evidência é o template `references/implementacao/azure-pipelines.yaml`. Ela depende de todas as outras tasks emitidas. Dockerfile e Compose ficam com a orquestração, no fechamento do plano.

A estratégia fica incompleta enquanto uma task prevista não tiver decisão rastreada ou bloqueio explícito.
